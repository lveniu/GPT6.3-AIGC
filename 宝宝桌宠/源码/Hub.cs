using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Interop;
using System.Windows.Media;
using System.Runtime.InteropServices;
using Microsoft.Win32;
using Forms=System.Windows.Forms;

namespace BearBaby;

sealed partial class Life
{
    public bool PassThrough {get;set;}
    public bool Listen {get;set;}
    public bool Caring {get;set;}=true;
    public bool Voice {get;set;}
    public int Volume {get;set;}=45;
    public string[] Times {get;set;}=["09:00","12:00","15:00","17:50","23:00"];
    public string[] Messages {get;set;}=["爸爸，今天也要加油哦！","爸爸该吃午饭啦！","爸爸，喝口水再忙吧～","爸爸什么时候回来抱我呀？","宝宝都睡着了，爸爸也早点睡吧"];
    public bool[] Enabled {get;set;}=[true,true,true,true,true];
    public string[] Recordings {get;set;}=["","","","",""];
    public Dictionary<string,DateTime> Sent {get;set;}=new();
    public DateTime? Birthday {get;set;}
    public int Suit {get;set;}
    public List<Snapshot> Album {get;set;}=new();
    public bool DailyPhoto {get;set;}
    public string Portrait {get;set;}="";
    public string Author {get;set;}="";
    public List<string> Projects {get;set;}=new();
    public bool SyncLog {get;set;}
    public List<string> Shelf {get;set;}=new();
}

sealed partial class Pet
{
    readonly Forms.ToolStripMenuItem passItem=new("鼠标穿透");
    bool argsStartup,dialogOpen;
    int tab;
    Action? onLeave,live;
    string Local(string name)=>Path.Combine(Path.GetDirectoryName(savePath)!,name);
    const string RunKey=@"Software\Microsoft\Windows\CurrentVersion\Run";
    const string RunName="BearBabyPet";
    [DllImport("user32.dll", EntryPoint="GetWindowLongPtrW")] static extern nint WindowStyleBits(nint window,int index);
    [DllImport("user32.dll", EntryPoint="SetWindowLongPtrW",SetLastError=true)] static extern nint WindowStyleBits(nint window,int index,nint value);
    nint Handle=>new WindowInteropHelper(this).Handle;
    bool IsStartup()
    {
        using var key=Registry.CurrentUser.OpenSubKey(RunKey);
        return string.Equals(key?.GetValue(RunName) as string,$"\"{Environment.ProcessPath}\"",StringComparison.OrdinalIgnoreCase);
    }
    void SetStartup(bool enable)
    {
        if(proofFolder!=null) return;
        try
        {
            using var key=Registry.CurrentUser.CreateSubKey(RunKey);
            if(enable) key.SetValue(RunName,$"\"{Environment.ProcessPath}\"");
            else if(IsStartup()) key.DeleteValue(RunName,false);
        }
        catch(Exception error){Notice(error.Message);}
    }
    void ApplyPassThrough(bool enable)
    {
        var flags=WindowStyleBits(Handle,-20);
        WindowStyleBits(Handle,-20,enable ? flags|32 : flags&~32);
        baby.PassThrough=(WindowStyleBits(Handle,-20)&32)!=0;
        passItem.Checked=baby.PassThrough;
        AllowDrop=!baby.PassThrough;
        if (baby.PassThrough!=enable) Notice("窗口未能切换穿透，请重试");
        Save();
    }

    static Brush Paint(string hex)=>new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex));
    static readonly string[] names=["小窝","工具","成长","设置"];
    void SetupExtras()
    {
        for(int index=0;index<4;index++)
        {
            int selected=index;
            panel.Tabs.Children.Add(KeyButton(names[selected],()=>OpenTab(selected)));
        }
        panel.AllowDrop=true;
        panel.PreviewDrop+=ReceiveDrop;Drop+=ReceiveDrop;
        panel.PreviewDragOver+=DragPreview;DragOver+=DragPreview;
        SourceInitialized+=(_,_)=>HookClipboard();
        player.MediaFailed+=(_,_)=>Notice("录音无法播放，请换一个音频文件");
    }
    void ShutdownExtras(){UnhookClipboard();player.Close();}
    void ExtrasTick(DateTime local)
    {
        if (panel.IsVisible) live?.Invoke();
        if (local.Minute==lastMinute && local.Hour==lastHour && local.Date==lastDate) return;
        if (local.Date!=lastDate && baby.DailyPhoto) LoadOutfit();
        lastMinute=local.Minute;lastHour=local.Hour;lastDate=local.Date;
        if(proofFolder==null)CareTick(local);
        if (baby.SyncLog && proofFolder==null && (local.Minute%30==0 || !autoFetched))
        {
            autoFetched=true;
            _=SyncDay(local.Date,false);
        }
    }
    int lastMinute=-1,lastHour=-1;
    DateTime lastDate=DateTime.Today;
    bool autoFetched;
    void OpenTab(int index)
    {
        switch(index){case 0:SwitchPage(false);break;case 1:Utilities();break;case 2:Growth();break;case 3:Settings();break;}
    }
    void LeavePage()
    {
        var finish=onLeave;onLeave=null;live=null;finish?.Invoke();
    }
    void Navigate(int index,string title,int height=518,bool custom=true)
    {
        LeavePage();tab=index;
        panel.Page.Children.Clear();panel.Hint.Text="";
        if (custom) panel.HomeView.Visibility=panel.ToolsView.Visibility=Visibility.Collapsed;
        panel.Page.Visibility=custom ? Visibility.Visible : Visibility.Collapsed;
        panel.Heading.Text=title;
        panel.Height=Math.Min(height,Area().Height);
        panel.Viewport.ScrollToTop();
        for (int slot=0;slot<4;slot++)
        {
            var button=(Button)panel.Tabs.Children[slot];
            button.Background=Paint(index==slot ? "#CEF0E4" : "#F6F1E7");
            button.Foreground=Paint(index==slot ? "#155E54" : "#755F52");
            button.FontWeight=index==slot ? FontWeights.Bold : FontWeights.Normal;
        }
        UpdatePanel();PositionPanel();
    }
    void Notice(string text){panel.Hint.Text=text;panel.Hint.ToolTip=text;}
    T Add<T>(T element) where T:FrameworkElement {panel.Page.Children.Add(element);return element;}
    TextBlock Label(string text,bool strong=false)=>Add(new TextBlock{Text=text,TextWrapping=TextWrapping.Wrap,FontSize=strong?14:12,FontWeight=strong?FontWeights.Bold:FontWeights.Normal,Foreground=Paint(strong?"#47342D":"#785F50"),Margin=new Thickness(3,7,3,6)});
    TextBox Field(string text,string hint,int height=38)
    {
        var input=Add(new TextBox{Text=text,ToolTip=hint,Height=height,TextWrapping=height>40?TextWrapping.Wrap:TextWrapping.NoWrap,AcceptsReturn=height>40,VerticalScrollBarVisibility=height>40?ScrollBarVisibility.Auto:ScrollBarVisibility.Disabled,VerticalContentAlignment=height>40?VerticalAlignment.Top:VerticalAlignment.Center,Padding=new Thickness(7,5,7,4),Margin=new Thickness(2,3,2,3)});
        System.Windows.Automation.AutomationProperties.SetName(input,hint);return input;
    }
    void Guard(Action run)
    {
        try { run(); }
        catch(Exception error) {Notice(error.Message);}
    }
    Button KeyButton(string text,Action run,string tint="#F4EDE2")
    {
        var item=new Button{Content=text,Margin=new Thickness(2,0,2,0),Background=Paint(tint)};
        item.Click+=(_,_)=>Guard(run);return item;
    }
    void Row(params UIElement[] items)
    {
        var row=Add(new UniformGrid{Rows=1,Columns=items.Length,Margin=new Thickness(0,3,0,3)});
        foreach(var element in items)row.Children.Add(element);
    }
    Button Switch(string title,Func<bool> read,Action<bool> write)
    {
        var button=KeyButton("",()=>{});
        void Refresh(){bool enabled=read();button.Content=title+(enabled?"  ·  开":"  ·  关");button.Background=Paint(enabled?"#DAF2E8":"#F4EDE2");}
        button.Click+=(_,_)=>Guard(()=>{write(!read());Save();Refresh();});Refresh();return button;
    }
    Button Tile(string icon,string label,Action run,string tint="#F4EEE6")
    {
        var button=KeyButton("",run,tint);button.Height=73;
        button.Content=new StackPanel{Children={new TextBlock{FontFamily=new FontFamily("Segoe MDL2 Assets"),Text=icon,FontSize=20,HorizontalAlignment=HorizontalAlignment.Center,Foreground=Paint("#365F58"),Margin=new Thickness(0,0,0,6)},new TextBlock{Text=label,HorizontalAlignment=HorizontalAlignment.Center}}};
        return button;
    }
    T Dialog<T>(Func<T> run)
    {
        dialogOpen=true;
        try{return run();}finally{dialogOpen=false;panel.Activate();}
    }
    string[] Pick(string filter,bool multi=false)=>Dialog(()=>{
        var picker=new OpenFileDialog{Filter=filter,Multiselect=multi};return picker.ShowDialog(panel)==true ? picker.FileNames : Array.Empty<string>();});
    string? Folder()=>Dialog(()=>{var picker=new OpenFolderDialog();return picker.ShowDialog(panel)==true ? picker.FolderName : null;});
    string? Target(string name,string filter)=>Dialog(()=>{var picker=new SaveFileDialog{FileName=name,Filter=filter,OverwritePrompt=true};return picker.ShowDialog(panel)==true ? picker.FileName : null;});
    void Settings()
    {
        Navigate(3,"偏好设置",482);
        Label("桌面",true);
        Row(Switch("鼠标穿透",()=>baby.PassThrough,ApplyPassThrough),Switch("登录自启",IsStartup,SetStartup));
        Row(KeyButton("大小 · "+sizeNames[baby.Scale-1],()=>{ChangeSize(baby.Scale%4+1);Settings();}),Switch("自由漫游",()=>baby.Roam,value=>{baby.Roam=value;anchor=Left;if(pose==Pose.Walk)SetPose(Pose.Idle,6000);}));
        Label("穿透后，右键托盘小熊可恢复鼠标操作。");
        Label("陪伴",true);
        Row(KeyButton("主动关心",Greetings,"#FFE5C7"),KeyButton("声音与音量",Audio,"#E5EDF9"));
        Row(Switch("气泡",()=>!baby.Quiet,value=>{baby.Quiet=!value;if(!value)bubble.Visibility=Visibility.Hidden;}),KeyButton("剪贴板权限",Clips));
    }
    void Utilities()
    {
        Navigate(1,"常用工具",450);
        Row(Tile("\uE8BD","剪贴板",Clips,"#E2F1EB"),Tile("\uE9D9","性能",Performance,"#E5EDFB"),Tile("\uE70B","工作记录",()=>Journal(DateTime.Today),"#FCEAD5"));
        Row(Tile("\uE823","时间戳",()=>Timestamps("")),Tile("\uE8B7","暂存架",Shelf),Tile("\uE916","专注提醒",()=>SwitchPage(true)));
        Row(KeyButton("万能拖拽助手  ·  选择文件",()=>Files(Pick("所有文件|*.*",true)),"#D7F0E7"));
        Label("拖给宝宝或面板，可处理文件、图片、日志、链接、文本和 JSON。开启穿透时请拖到面板。");
    }
}
