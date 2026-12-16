using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Forms = System.Windows.Forms;

namespace BearBaby;

public partial class Care : Window
{
    public Care() { InitializeComponent(); }
}

sealed partial class Pet : Window
{
    [StructLayout(LayoutKind.Sequential)]
    struct InputInfo { public uint Size; public uint Last; }
    [DllImport("user32.dll")]
    static extern bool GetLastInputInfo(ref InputInfo info);
    static uint IdleSeconds()
    {
        var info = new InputInfo {Size = (uint)Marshal.SizeOf<InputInfo>()};
        return GetLastInputInfo(ref info) ? unchecked((uint)Environment.TickCount - info.Last)/1000 : 0;
    }

    static readonly int[] intervals = [230,140,130,170,115,260,160,150,170];
    static readonly int[] sizes = [124,184,244,320];
    readonly BitmapSource[,] frames = new BitmapSource[9,12];
    readonly Image sprite = new() {VerticalAlignment=VerticalAlignment.Bottom, Cursor=Cursors.Hand, RenderTransformOrigin=new Point(0.5,0.5)};
    readonly TextBlock message = new() {FontFamily=new FontFamily("Microsoft YaHei UI"), FontSize=12,TextAlignment=TextAlignment.Center,Foreground=new SolidColorBrush(Color.FromRgb(74,48,42))};
    readonly Border bubble = new() {Background=new SolidColorBrush(Color.FromRgb(255,249,224)), Padding=new Thickness(10,6,10,6),BorderThickness=new Thickness(1),BorderBrush=new SolidColorBrush(Color.FromRgb(222,181,142)),CornerRadius=new CornerRadius(13),HorizontalAlignment=HorizontalAlignment.Center,VerticalAlignment=VerticalAlignment.Top,Visibility=Visibility.Hidden,IsHitTestVisible=false};
    readonly DispatcherTimer timer = new();
    readonly Stopwatch clock = Stopwatch.StartNew();
    readonly Care panel = new();
    readonly Forms.NotifyIcon tray = new();
    readonly Life baby;
    readonly string savePath;
    readonly string? proofFolder;
    long start, until, bubbleUntil, nextMinute, lastTalk, focusUntil, nextCountdown;
    double anchor, walkFrom, walkTo;
    bool pressed, dragging, exiting, manualSleep, failedSave;
    Point grab, original;
    Pose pose;
    int lastFrame = -1;
    long Now => clock.ElapsedMilliseconds;
    static readonly string[] sizeNames = ["迷你","标准","大号","特大"];

    [STAThread]
    static int Main(string[] args)
    {
        string? proof = args.Length==2 && args[0]=="--verify" ? Path.GetFullPath(args[1]) : null;
        using var signal = new EventWaitHandle(false,EventResetMode.AutoReset,proof==null ? @"Local\BearBabyPet_Show_1" : null,out bool first);
        if (!first) { signal.Set(); return 0; }
        var app = new Application {ShutdownMode=ShutdownMode.OnMainWindowClose};
        var pet = new Pet(proof) { argsStartup=args is ["--enable-startup"] };
        if (args is ["--smaller"]) pet.ChangeSize(pet.baby.Scale-1);
        var listener = ThreadPool.RegisterWaitForSingleObject(signal,(_,_)=>pet.Dispatcher.BeginInvoke(pet.Restore),null,Timeout.Infinite,false);
        int code = app.Run(pet);
        listener.Unregister(null);
        return code;
    }

    Pet(string? proof)
    {
        proofFolder = proof;
        savePath = Path.Combine(proof ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"BearBabyPet"),"life.json");
        baby = Life.Read(savePath);
        WindowStyle=WindowStyle.None;
        ResizeMode=ResizeMode.NoResize;
        AllowsTransparency=true;
        ShowActivated=false;
        Topmost=true;
        ShowInTaskbar=false;
        Background=Brushes.Transparent;
        Title="宝宝桌宠";
        UseLayoutRounding=true;
        WindowStartupLocation=WindowStartupLocation.Manual;
        LoadOutfit();
        RenderOptions.SetBitmapScalingMode(sprite,BitmapScalingMode.HighQuality);
        message.TextWrapping=TextWrapping.Wrap;
        bubble.Child=message;
        Content=new Grid {Children={sprite,bubble}};
        ResizePet(false);
        var area = SystemParameters.WorkArea;
        Left=baby.HomeLeft ?? area.Right-Width-335;
        Top=baby.HomeTop ?? area.Bottom-Height-14;
        ClampLocation();
        anchor=Left;
        sprite.MouseLeftButtonDown+=(_,args)=>{
            panel.Hide();
            original=new Point(Left,Top);
            grab=PointToScreen(args.GetPosition(this));
            pressed=sprite.CaptureMouse();
        };
        sprite.MouseMove+=(_,args)=>{
            if (!pressed) return;
            var delta=PointToScreen(args.GetPosition(this))-grab;
            if (!dragging && delta.Length<5) return;
            if (!dragging) { dragging=true; manualSleep=false; SetPose(Pose.Lift,int.MaxValue); Sound(2); }
            var scale=VisualTreeHelper.GetDpi(this);
            Left=original.X+delta.X/scale.DpiScaleX;
            Top=original.Y+delta.Y/scale.DpiScaleY;
        };
        sprite.MouseLeftButtonUp+=(_,_)=>Release(true);
        sprite.LostMouseCapture+=(_,_)=>Release(false);
        sprite.MouseRightButtonUp+=(_,_)=>ShowPanel();
        sprite.MouseWheel+=(_,args)=>{
            if (pressed || args.Delta==0) return;
            ChangeSize(baby.Scale+Math.Sign(args.Delta));
            args.Handled=true;
        };
        SetupPanel();
        SetupTools();
        SetupExtras();
        if (proof==null) SetupTray();
        timer.Tick+=(_,_)=>Tick();
        Loaded+=(_,_)=>{
            SetPose(Pose.Idle,9000);
            if (argsStartup) SetStartup(true);
            ApplyPassThrough(baby.PassThrough);
            Say(baby.PassThrough ? "托盘可关闭穿透" : "右键打开我的小窝",5000);
            nextMinute=Now+60000;
            if (proof==null) timer.Start();
            else Dispatcher.BeginInvoke(DispatcherPriority.ApplicationIdle,Verify);
        };
        Closed+=(_,_)=>{
            exiting=true;
            timer.Stop();LeavePage();Save();
            reminderTimer.Stop();
            ShutdownExtras();
            tray.Visible=false;
            tray.ContextMenuStrip?.Dispose();
            tray.Icon?.Dispose(); tray.Dispose();
            panel.Close();
        };
        Microsoft.Win32.SystemEvents.DisplaySettingsChanged+=DisplayChanged;
        Closed+=(_,_)=>Microsoft.Win32.SystemEvents.DisplaySettingsChanged-=DisplayChanged;
    }

    void DisplayChanged(object? sender,EventArgs args) => Dispatcher.BeginInvoke(()=>{ClampLocation();anchor=Left;panel.Hide();});

    void Release(bool click)
    {
        if (!pressed) return;
        pressed=false;
        sprite.ReleaseMouseCapture();
        if (dragging)
        {
            dragging=false; ClampLocation(); anchor=Left;
            SetPose(Pose.Idle,6000); Save();
        }
        else if (click) Act(Pose.Love);
    }

    void SetupTray()
    {
        using var stream=Application.GetResourceStream(new Uri("pack://application:,,,/Art/baby.ico")).Stream;
        using var icon=new System.Drawing.Icon(stream,32,32);
        tray.Icon=(System.Drawing.Icon)icon.Clone();
        tray.Text="宝宝桌宠 · 单击显示或隐藏";
        tray.ContextMenuStrip=new Forms.ContextMenuStrip();
        tray.ContextMenuStrip.Items.Add(passItem);
        passItem.Click+=(_,_)=>ApplyPassThrough(!baby.PassThrough);
        tray.ContextMenuStrip.Items.Add("打开小窝",null,(_,_)=>{Restore();ShowPanel();});
        tray.ContextMenuStrip.Items.Add("专注与提醒",null,(_,_)=>{Restore();ShowPanel();SwitchPage(true);});
        tray.ContextMenuStrip.Items.Add("回到屏幕右下角",null,(_,_)=>{
            Restore();panel.Hide();
            var area=SystemParameters.WorkArea;
            anchor=Left=area.Right-Width-35;Top=area.Bottom-Height-14;
            SetPose(Pose.Idle,8000);manualSleep=false;Save();
        });
        tray.ContextMenuStrip.Items.Add("退出宝宝桌宠",null,(_,_)=>Close());
        tray.MouseClick+=(_,args)=>{if (args.Button==Forms.MouseButtons.Left) { if(IsVisible) HideBaby(); else Restore(); }};
        tray.Visible=true;
    }

    void SetupPanel()
    {
        panel.Portrait.Source=frames[0,0];
        panel.Dismiss.Click+=(_,_)=>panel.Hide();
        panel.Deactivated+=(_,_)=>{if (proofFolder==null && !exiting && !dialogOpen && !pinned && backTo==null && tab==0) panel.Hide();};
        panel.IsVisibleChanged+=(_,_)=>{if (!panel.IsVisible){LeavePage();positioned=false;}};
        panel.Closing+=(_,args)=>{if (!exiting) {args.Cancel=true;panel.Hide();}};
        panel.Feed.Click+=(_,_)=>Act(Pose.Eat);
        panel.Play.Click+=(_,_)=>Act(Pose.Play);
        panel.Work.Click+=(_,_)=>Act(Pose.Work);
        panel.Nap.Click+=(_,_)=>Act(manualSleep || pose==Pose.Sleep ? Pose.Love : Pose.Sleep);
        panel.Quit.Click+=(_,_)=>{
            if(confirmExit && Now<confirmUntil){Close();return;}
            confirmExit=true;confirmUntil=Now+4000;panel.Quit.Content="确认退出？";panel.Quit.Background=Paint("#FFE5DF");
        };
        panel.HidePet.Click+=(_,_)=>HideBaby();
        panel.Quiet.Click+=(_,_)=>{
            baby.Quiet=!baby.Quiet;
            if(baby.Quiet) bubble.Visibility=Visibility.Hidden;
            Save();UpdatePanel();
        };
    }

    void ChangeSize(int requested)
    {
        int scale=Math.Clamp(requested,1,sizes.Length);
        if (scale==baby.Scale) return;
        if (pose==Pose.Walk) SetPose(Pose.Idle,6000);
        baby.Scale=scale;
        ResizePet(true);Save();
        if (panel.IsVisible) { UpdatePanel();PositionPanel(); }
    }

    void ResizePet(bool keepFeet)
    {
        double oldWidth=Width,oldHeight=Height;
        sprite.Width=sprite.Height=sizes[baby.Scale-1];
        Width=Math.Max(168,sprite.Width);Height=sprite.Height+37;
        if (!keepFeet) return;
        Left+=(oldWidth-Width)/2;Top+=oldHeight-Height;
        ClampLocation();anchor=Left;
    }

    Rect Area()
    {
        var scale=VisualTreeHelper.GetDpi(this);
        var point=new System.Drawing.Point((int)((Left+Width/2)*scale.DpiScaleX),(int)((Top+Height/2)*scale.DpiScaleY));
        var area=Forms.Screen.FromPoint(point).WorkingArea;
        return new Rect(area.Left/scale.DpiScaleX,area.Top/scale.DpiScaleY,area.Width/scale.DpiScaleX,area.Height/scale.DpiScaleY);
    }

    void ClampLocation()
    {
        var area=Area();
        Left=Math.Clamp(Left,area.Left,Math.Max(area.Left,area.Right-Width));
        Top=Math.Clamp(Top,area.Top,Math.Max(area.Top,area.Bottom-Height));
    }

    void PositionPanel()
    {
        var area=Area();
        double preferredLeft=movedPanel?.X??(positioned?panel.Left:Left+(Width-panel.Width)/2);
        panel.Left=Math.Clamp(preferredLeft,area.Left,Math.Max(area.Left,area.Right-panel.Width));
        double above=Top+35-panel.Height;
        double below=Top+Height-5;
        double preferredTop=movedPanel?.Y??(positioned?panel.Top:above>=area.Top?above:below);
        panel.Top=Math.Clamp(preferredTop,area.Top,Math.Max(area.Top,area.Bottom-panel.Height));
        positioned=true;
    }

    void UpdatePanel()
    {
        baby.Advance(DateTime.UtcNow);
        string[] states=["发呆中","漫游中","好开心","喝奶中","摇铃中","睡着了","陪你工作","抱抱我","打哈欠"];
        panel.Summary.Text=$"相伴第 {baby.Days} 天  ·  {states[(int)pose]}";
        panel.WorkText.Text=paused>0 ? "继续" : focusUntil>Now ? "结束" : "专注";
        panel.Work.ToolTip=$"专注 {baby.FocusMinutes} 分钟，可在专注与提醒中调整";
        RefreshTools();
        UpdateCountdown();
        panel.FoodText.Text=$"饱腹   {baby.Food:F0}";panel.Food.Value=baby.Food;
        panel.JoyText.Text=$"心情   {baby.Joy:F0}";panel.Joy.Value=baby.Joy;
        panel.NapText.Text=manualSleep || pose==Pose.Sleep ? "叫醒" : "睡觉";
        panel.Quiet.Content=baby.Quiet ? "开启气泡" : "关闭气泡";
    }

    void UpdateCountdown()
    {
        if (focusUntil<=Now && paused==0) return;
        long seconds=(Math.Max(0,paused>0 ? paused : focusUntil-Now)+999)/1000;
        panel.Summary.Text=$"相伴第 {baby.Days} 天  ·  {(paused>0 ? "暂停" : "专注")} {seconds/60:00}:{seconds%60:00}";
        nextCountdown=Now+500;
    }

    void ShowPanel()
    {
        if (dragging) return;
        if (pose==Pose.Walk) SetPose(Pose.Idle,8000);
        SwitchPage(false);panel.Show();panel.Activate();
    }

    void HideBaby() { panel.Hide();timer.Stop();Hide();Save(); }
    void Restore() { if (!IsVisible) Show();ClampLocation();Tick();timer.Start(); }

    void Save()
    {
        baby.HomeLeft=anchor;baby.HomeTop=Top;
        if (!baby.Save(savePath) && !failedSave)
        {
            failedSave=true;
            tray.ShowBalloonTip(4000,"宝宝桌宠","无法保存进度，请检查本地应用数据目录的写入权限。",Forms.ToolTipIcon.Warning);
        }
    }

    void Say(string text,int duration=3000)
    {
        if (baby.Quiet) return;
        message.Text=text; bubble.Visibility=Visibility.Visible;
        bubbleUntil=Now+duration;lastTalk=Now;
    }

    void Act(Pose action)
    {
        lastTouch=Now;spokeIdle=false;
        panel.Hide();
        if (action==Pose.Work && paused>0) { ToggleFocus(); return; }
        if (action==Pose.Work && focusUntil>Now)
        {
            CancelFocus();
            Say("计时已结束，歇一会儿吧");
            return;
        }
        if (action==Pose.Work) focusUntil=Now+baby.FocusMinutes*60000;
        manualSleep=action==Pose.Sleep;
        if (action==Pose.Love) Sound(0);
        baby.Interact(action);
        if (manualSleep) SetPose(Pose.Yawn,12*intervals[(int)Pose.Yawn]);
        else SetPose(action,action switch {Pose.Eat=>4600,Pose.Play=>7200,Pose.Work=>baby.FocusMinutes*60000,_=>2500});
        Say(action switch {
            Pose.Work=>$"陪你专注 {baby.FocusMinutes} 分钟",Pose.Sleep=>"晚安，摸摸我就醒",
            Pose.Play=>"叮铃铃，真好玩！",Pose.Eat=>baby.Food>=99?"肚皮圆滚滚～":"咕嘟咕嘟～",
            _=>Random.Shared.Next(3) switch {0=>"咯咯咯～",1=>"再摸一下嘛",_=>"今天也喜欢你"}});
        Save();
    }

    void SetPose(Pose action,int duration)
    {
        if (action==Pose.Sleep && pose!=Pose.Sleep) Sound(3);
        pose=action;start=Now;until=start+duration;lastFrame=-1;
        if(action==Pose.Walk)
        {
            var area=Area();walkFrom=Left;
            double direction=Left>anchor+40 ? -1 : Left<anchor-40 ? 1 : Random.Shared.Next(2)*2-1;
            if (Left+direction*85<area.Left || Left+direction*85+Width>area.Right) direction*=-1;
            walkTo=Math.Clamp(Left+direction*90,area.Left,Math.Max(area.Left,area.Right-Width));
        }
        timer.Interval=TimeSpan.FromMilliseconds(pose==Pose.Walk ? 32 : intervals[(int)pose]);
        Animate();
    }

    void Animate()
    {
        long elapsed=Now-start;
        int frame=(int)(elapsed/intervals[(int)pose]%12);
        if(frame!=lastFrame) {sprite.Source=frames[(int)pose,frame];lastFrame=frame;}
        if(pose==Pose.Walk && !pressed)
        {
            double portion=Math.Min(1,elapsed/(double)(until-start));
            Left=Math.Round(walkFrom+(walkTo-walkFrom)*portion);
        }
    }

    void Tick()
    {
        if (Now>=bubbleUntil && bubble.IsVisible) bubble.Visibility=Visibility.Hidden;
        if (Now>=nextMinute)
        {
            baby.Advance(DateTime.UtcNow);nextMinute=Now+60000; Save();
            if(panel.IsVisible) UpdatePanel();
        }
        Animate();
        FinishFocusIfDue();
        if (panel.IsVisible && Now>=nextCountdown && focusUntil>0) UpdateCountdown();
        if (pressed || panel.IsVisible) return;
        if (manualSleep)
        {
            if (pose==Pose.Yawn && Now>=until) SetPose(Pose.Sleep,int.MaxValue);
            return;
        }
        if (pose==Pose.Sleep && IdleSeconds()<3) {SetPose(Pose.Idle,6500);Say("你回来啦！");return;}
        if (Now<until) return;
        if (focusUntil>Now) {SetPose(Pose.Work,(int)Math.Max(1,focusUntil-Now));return;}
        var choice=pose is Pose.Idle or Pose.Sleep or Pose.Yawn ? baby.Choose(IdleSeconds(),DateTime.Now.Hour,Random.Shared.Next(100)) : Pose.Idle;
        if (pose==Pose.Idle && choice==Pose.Sleep) choice=Pose.Yawn;
        else if (pose==Pose.Yawn && choice!=Pose.Sleep) choice=Pose.Idle;
        SetPose(choice,choice switch {Pose.Walk=>3200,Pose.Work=>12500,Pose.Yawn=>2040,Pose.Play=>5000,Pose.Sleep=>12000,_=>Random.Shared.Next(7,16)*1000});
        if (Now-lastTalk>12*60000 && choice==Pose.Idle)
        {
            if (baby.Food<25) Say("可以喝奶了吗？");
            else if (baby.Joy<35) Say("来陪我玩会儿吧");
            else if (DateTime.Now.Hour>=23) Say("记得早点休息哦");
        }
    }
}
