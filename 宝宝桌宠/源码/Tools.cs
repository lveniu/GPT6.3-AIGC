using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

namespace BearBaby;

sealed partial class Pet
{
    readonly DispatcherTimer reminderTimer=new() { Interval=TimeSpan.FromSeconds(1) };
    long paused;
    string feedback="到点通过本机通知提醒，隐藏宝宝后也有效。";

    void SetupTools()
    {
        panel.Minutes.Text=baby.FocusMinutes.ToString();
        panel.Note.Text=baby.Note;
        panel.Tools.Click+=(_,_)=>SwitchPage(true);
        panel.RunFocus.Click+=(_,_)=>ToggleFocus();
        panel.StopFocus.Click+=(_,_)=>CancelFocus();
        panel.SetNotice.Click+=(_,_)=>ChangeNotice();
        panel.Minutes.KeyDown+=(_,args)=>{if(args.Key==System.Windows.Input.Key.Enter && !panel.Minutes.IsReadOnly){args.Handled=true;ToggleFocus();}};
        foreach(var input in new[]{panel.Note,panel.Delay})input.KeyDown+=(_,args)=>{if(args.Key==System.Windows.Input.Key.Enter && !input.IsReadOnly){args.Handled=true;ChangeNotice();}};
        panel.Water.Click+=(_,_)=>ChangeInterval(true);
        panel.Stretch.Click+=(_,_)=>ChangeInterval(false);
        reminderTimer.Tick+=(_,_)=>CheckReminders(DateTime.UtcNow);
        reminderTimer.Start();
    }

    void SwitchPage(bool tools)
    {
        panel.HomeView.Visibility=tools ? Visibility.Collapsed : Visibility.Visible;
        panel.ToolsView.Visibility=tools ? Visibility.Visible : Visibility.Collapsed;
        int origin=tab;
        Navigate(tools ? 1 : 0,tools ? "专注与提醒" : "小熊宝宝",tools ? 572 : 426,false,!tools);
        if(tools)backTo=()=>OpenTab(origin);
    }

    static string IntervalText(int minutes) => minutes==0 ? "关" : $"{minutes} 分钟";

    void RefreshTools()
    {
        bool active=focusUntil>0 || paused>0;
        panel.Minutes.IsReadOnly=active;
        panel.RunFocus.Content=paused>0 ? "继续" : active ? "暂停" : "开始";
        panel.StopFocus.Content=active ? "结束" : "重置";
        panel.Today.Text=$"今日完成 {(baby.FocusDay==DateTime.Today ? baby.CompletedMinutes : 0)} 分钟";
        panel.FocusHint.Text=$"{baby.FocusMinutes} 分钟一轮    ·    {panel.Today.Text}";
        panel.Water.Content="喝水 · "+IntervalText(baby.WaterMinutes);
        panel.Stretch.Content="起身 · "+IntervalText(baby.StretchMinutes);
        panel.SetNotice.Content=baby.Due.HasValue ? "取消提醒" : "提醒我";
        panel.Note.IsReadOnly=panel.Delay.IsReadOnly=baby.Due.HasValue;
        panel.DueLabel.Text="";
        if (baby.Due is DateTime due)
        {
            var local=due.ToLocalTime();
            panel.DueLabel.Text=local.ToString("MM/dd HH:mm:ss")+" 提醒";
            panel.Delay.Text=Math.Max(0,Math.Ceiling((due-DateTime.UtcNow).TotalMinutes)).ToString();
        }
        panel.Feedback.Text=feedback;
    }

    void Status(string text)
    {
        feedback=text;
        panel.Feedback.Text=text;
    }

    void ToggleFocus()
    {
        if (FinishFocusIfDue()) return;
        if (paused>0)
        {
            focusUntil=Now+paused;
            manualSleep=false;
            SetPose(Pose.Work,(int)paused);
            paused=0;
            Status("继续计时，已保留之前的进度。");
        }
        else if (focusUntil>0)
        {
            paused=Math.Max(1,focusUntil-Now);
            focusUntil=0;
            if (pose==Pose.Work) SetPose(Pose.Idle,8000);
            Status("已暂停，点「继续」接着计时。");
        }
        else
        {
            if (!int.TryParse(panel.Minutes.Text,out int minutes) || minutes is <1 or >180)
            {
                Status("请输入 1 到 180 之间的整数分钟数。");return;
            }
            baby.FocusMinutes=minutes;
            Status("计时已开始，整轮完成后计入今日时长。");
            Act(Pose.Work);
        }
        UpdatePanel();
    }

    void CancelFocus()
    {
        if (FinishFocusIfDue()) return;
        if (focusUntil==0 && paused==0)
        {
            baby.FocusMinutes=25;panel.Minutes.Text="25";
            Status("已恢复默认的 25 分钟。 ");Save();
        }
        else
        {
            paused=focusUntil=0;
            if (pose==Pose.Work) SetPose(Pose.Idle,6000);
            Status("已提前结束，本轮不计入今日时长。");
        }
        UpdatePanel();
    }

    bool FinishFocusIfDue()
    {
        if (focusUntil==0 || Now<focusUntil) return false;
        focusUntil=0;
        if (baby.FocusDay!=DateTime.Today) baby.CompletedMinutes=0;
        baby.FocusDay=DateTime.Today;
        baby.CompletedMinutes+=baby.FocusMinutes;
        if (pose==Pose.Work) SetPose(Pose.Idle,8000);
        Status($"刚完成 {baby.FocusMinutes} 分钟专注，休息一下吧。");
        if (!baby.Quiet) Notify("专注结束，伸个懒腰吧");
        Save();UpdatePanel();
        return true;
    }

    void ChangeNotice()
    {
        if (baby.Due.HasValue)
        {
            baby.Due=null;baby.Note="";
            Status("临时提醒已取消。");
        }
        else
        {
            if (string.IsNullOrWhiteSpace(panel.Note.Text)) {Status("先写下要提醒的事。");return;}
            if (!int.TryParse(panel.Delay.Text,out int minutes) || minutes is <1 or >1440)
            {
                Status("请输入 1 到 1440 之间的整数分钟数。");return;
            }
            baby.Note=panel.Note.Text.Trim();
            baby.Due=DateTime.UtcNow.AddMinutes(minutes);
            Status("已设置。提醒文字会显示在 Windows 通知中。");
        }
        Save();RefreshTools();
    }

    void ChangeInterval(bool water)
    {
        int previous=water ? baby.WaterMinutes : baby.StretchMinutes;
        int minutes=previous switch {0=>30,30=>45,45=>60,60=>90,_=>0};
        DateTime due=DateTime.UtcNow.AddMinutes(minutes);
        if (water) {baby.WaterMinutes=minutes;baby.WaterDue=due;}
        else {baby.StretchMinutes=minutes;baby.StretchDue=due;}
        string name=water ? "喝水" : "起身";
        Status(minutes==0 ? $"已关闭{name}提醒。" : $"每 {minutes} 分钟提醒{name}，下次在 {due.ToLocalTime():HH:mm}。 ");
        Save();RefreshTools();
    }

    void Notify(string text)
    {
        if (text.Length<=11 && IsVisible) Say(text,6000);
        if (proofFolder==null) tray.ShowBalloonTip(8000,"小熊宝宝",text,Forms.ToolTipIcon.Info);
    }

    void CheckReminders(DateTime now)
    {
        ExtrasTick(now.ToLocalTime());
        FinishFocusIfDue();
        var notices=new List<string>();
        if (baby.Due<=now)
        {
            notices.Add(baby.Note);
            baby.Due=null;baby.Note="";
            panel.Note.Clear();panel.Delay.Text="10";
        }
        if (baby.WaterMinutes>0 && baby.WaterDue<=now)
        {
            notices.Add("喝口水吧");baby.WaterDue=now.AddMinutes(baby.WaterMinutes);
        }
        if (baby.StretchMinutes>0 && baby.StretchDue<=now)
        {
            notices.Add("起来活动一下吧");baby.StretchDue=now.AddMinutes(baby.StretchMinutes);
        }
        if (notices.Count>0)
        {
            string text=string.Join(" · ",notices);
            Status(text);Notify(text);Save();
        }
        if (panel.ToolsView.IsVisible) RefreshTools();
    }
}
