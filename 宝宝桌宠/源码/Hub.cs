using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Input;
using System.Windows.Media.Animation;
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
    bool pinned,positioned,confirmExit;
    long confirmUntil;
    Action? backTo;
    Point? movedPanel;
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
            var button=KeyButton(names[selected],()=>OpenTab(selected));
            button.Margin=new Thickness(0);button.Padding=new Thickness(0);
            button.ToolTip=$"{names[selected]}  Ctrl+{selected+1}";
            panel.Tabs.Children.Add(button);
        }
        panel.Back.Click+=(_,_)=>GoBack();
        panel.Avatar.Click+=(_,_)=>Wardrobe();
        panel.Pin.Click+=(_,_)=>{
            pinned=!pinned;
            panel.Topmost=pinned;
            panel.Pin.Background=pinned?Paint("#205E53"):Brushes.Transparent;
            panel.Pin.Foreground=pinned?Brushes.White:Paint("#294640");
            panel.Pin.ToolTip=pinned?"已置顶，点击取消置顶":"固定面板到最前方";
        };
        panel.TitleGroup.MouseLeftButtonDown+=(_,args)=>{
            if(args.ClickCount==2){movedPanel=null;positioned=false;PositionPanel();return;}
            if(args.LeftButton!=MouseButtonState.Pressed)return;
            panel.DragMove();movedPanel=new Point(panel.Left,panel.Top);PositionPanel();
        };
        panel.PreviewKeyDown+=(_,args)=>{
            if(args.Key==Key.Escape){GoBack();args.Handled=true;}
            if(Keyboard.Modifiers==ModifierKeys.Control && args.Key>=Key.D1 && args.Key<=Key.D4){OpenTab(args.Key-Key.D1);args.Handled=true;}
        };
        panel.PreviewMouseDown+=(_,args)=>{if(args.ChangedButton==MouseButton.XButton1 && backTo!=null){GoBack();args.Handled=true;}};
        panel.PreviewDragLeave+=(_,_)=>panel.DropCue.Visibility=Visibility.Collapsed;
        panel.AllowDrop=true;
        panel.PreviewDrop+=ReceiveDrop;Drop+=ReceiveDrop;
        panel.PreviewDragOver+=DragPreview;DragOver+=DragPreview;
        SourceInitialized+=(_,_)=>HookClipboard();
        player.MediaFailed+=(_,_)=>Notice("录音无法播放，请换一个音频文件");
    }
    void ShutdownExtras(){UnhookClipboard();player.Close();}
    void ExtrasTick(DateTime local)
    {
        if(confirmExit && Now>=confirmUntil)ResetExit();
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
    void GoBack()
    {
        if(confirmExit){ResetExit();return;}
        if(backTo==null)panel.Hide();else Guard(backTo);
    }
    void ResetExit(){confirmExit=false;panel.Quit.Content="退出程序";panel.Quit.Background=Brushes.Transparent;}
    void LeavePage()
    {
        var finish=onLeave;onLeave=null;live=null;finish?.Invoke();
    }
    void Navigate(int index,string title,int height=518,bool custom=true,bool root=false)
    {
        LeavePage();tab=index;ResetExit();
        backTo=root?null:()=>OpenTab(index);
        panel.NavBar.Visibility=panel.Avatar.Visibility=root?Visibility.Visible:Visibility.Collapsed;
        panel.Back.Visibility=root?Visibility.Collapsed:Visibility.Visible;
        panel.TitleGroup.Margin=new Thickness(root?78:54,0,78,5);
        panel.DropCue.Visibility=Visibility.Collapsed;
        panel.Page.Children.Clear();panel.Hint.Text="";
        if (custom) panel.HomeView.Visibility=panel.ToolsView.Visibility=Visibility.Collapsed;
        panel.Page.Visibility=custom ? Visibility.Visible : Visibility.Collapsed;
        panel.Heading.Text=title;
        panel.Height=Math.Min(root?504:Math.Max(474,height-18),Area().Height);
        panel.Viewport.ScrollToTop();
        for (int slot=0;slot<4;slot++)
        {
            var button=(Button)panel.Tabs.Children[slot];
            button.Background=index==slot?Paint("#236558"):Brushes.Transparent;
            button.Foreground=index==slot?Brushes.White:Paint("#50655D");
            button.FontWeight=index==slot ? FontWeights.Bold : FontWeights.Normal;
        }
        UpdatePanel();PositionPanel();
        if(proofFolder==null && panel.IsVisible && SystemParameters.ClientAreaAnimation)
            panel.Viewport.BeginAnimation(OpacityProperty,new DoubleAnimation(.72,1,TimeSpan.FromMilliseconds(115)){FillBehavior=FillBehavior.Stop});
    }
    void Notice(string text){panel.Hint.Text=text;panel.Hint.ToolTip=text;}
    T Add<T>(T element) where T:FrameworkElement {panel.Page.Children.Add(element);return element;}
    TextBlock Label(string text,bool strong=false)=>Add(new TextBlock{Text=text,TextWrapping=TextWrapping.Wrap,FontSize=strong?14:12,FontWeight=strong?FontWeights.Bold:FontWeights.Normal,Foreground=Paint(strong?"#244A41":"#5A6C65"),Margin=new Thickness(3,7,3,6)});
    TextBox Field(string text,string hint,int height=38)
    {
        var input=Add(new TextBox{Text=text,ToolTip=hint,Height=height,TextWrapping=height>40?TextWrapping.Wrap:TextWrapping.NoWrap,AcceptsReturn=height>40,VerticalScrollBarVisibility=height>40?ScrollBarVisibility.Auto:ScrollBarVisibility.Disabled,VerticalContentAlignment=height>40?VerticalAlignment.Top:VerticalAlignment.Center,Padding=new Thickness(7,5,7,4),Margin=new Thickness(2,3,2,3)});
        input.Tag=hint;System.Windows.Automation.AutomationProperties.SetName(input,hint);return input;
    }
    void Guard(Action run)
    {
        try { run(); }
        catch(Exception error) {Notice(error.Message);}
    }
    Button KeyButton(string text,Action run,string tint="#EDF2EF")
    {
        var item=new Button{Content=text,Margin=new Thickness(3,0,3,0),Background=Paint(tint),Padding=new Thickness(0)};
        if(text!="")System.Windows.Automation.AutomationProperties.SetName(item,text);
        if(tint=="#205E53")item.Foreground=Brushes.White;
        item.Click+=(_,_)=>Guard(run);return item;
    }
    void Row(params UIElement[] items)
    {
        var row=Add(new UniformGrid{Rows=1,Columns=items.Length,Margin=new Thickness(0,3,0,3)});
        foreach(var element in items)row.Children.Add(element);
    }
    Button Switch(string title,Func<bool> read,Action<bool> write)
    {
        var button=KeyButton(title,()=>{},"#F1F5F2");
        var knob=new Border{CornerRadius=new CornerRadius(8),Width=16,Height=16,Background=Brushes.White,Margin=new Thickness(3,0,3,0)};
        var track=new Border{CornerRadius=new CornerRadius(11),Width=37,Height=22,Child=knob,HorizontalAlignment=HorizontalAlignment.Right};
        button.HorizontalContentAlignment=HorizontalAlignment.Stretch;
        button.Content=new Grid{Margin=new Thickness(12,0,11,0),Children={new TextBlock{Text=title,VerticalAlignment=VerticalAlignment.Center},track}};
        void Refresh(){bool enabled=read();track.Background=Paint(enabled?"#248470":"#95A6A0");knob.HorizontalAlignment=enabled?HorizontalAlignment.Right:HorizontalAlignment.Left;System.Windows.Automation.AutomationProperties.SetItemStatus(button,enabled?"开":"关");}
        button.Click+=(_,_)=>Guard(()=>{write(!read());Save();Refresh();});Refresh();return button;
    }
    Button Tile(string icon,string label,Action run,string tint="#F4EEE6")
    {
        var button=KeyButton(label,run,tint);button.Height=78;
        var symbol=new System.Windows.Shapes.Path{Data=Geometry.Parse(icon),Stretch=Stretch.Uniform,Stroke=Paint("#305F55"),StrokeThickness=1.7,StrokeStartLineCap=PenLineCap.Round,StrokeEndLineCap=PenLineCap.Round,StrokeLineJoin=PenLineJoin.Round,Width=23,Height=23,HorizontalAlignment=HorizontalAlignment.Center,Margin=new Thickness(0,0,0,7)};
        button.Content=new StackPanel{Children={symbol,new TextBlock{Text=label,HorizontalAlignment=HorizontalAlignment.Center}}};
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
        Navigate(3,"偏好设置",root:true);
        Label("桌面显示",true);
        Row(Switch("鼠标穿透",()=>baby.PassThrough,ApplyPassThrough),Switch("登录自启",IsStartup,SetStartup));
        Row(KeyButton("大小 · "+sizeNames[baby.Scale-1],()=>{ChangeSize(baby.Scale%4+1);Settings();}),Switch("自由漫游",()=>baby.Roam,value=>{baby.Roam=value;anchor=Left;if(pose==Pose.Walk)SetPose(Pose.Idle,6000);}));
        Label("陪伴与隐私",true);
        Row(Switch("对话气泡",()=>!baby.Quiet,value=>{baby.Quiet=!value;if(!value)bubble.Visibility=Visibility.Hidden;}),Switch("剪贴板记录",()=>baby.Listen,SetListener));
        Row(KeyButton("主动关心    ›",Greetings,"#FCEBD9"),KeyButton("声音与音量    ›",Audio,"#E7EEFA"));
        Notice("开启穿透后，右键托盘小熊可恢复鼠标操作。");
    }
    void Utilities()
    {
        Navigate(1,"常用工具",root:true);
        Row(Tile("M7,4 H4 Q2,4 2,6 V21 H20 V6 Q20,4 18,4 H15 M7,2 H15 V6 H7 Z M7,11 H15 M7,16 H12","剪贴板",Clips,"#E2F1EB"),Tile("M3,3 H23 V18 H3 Z M13,18 V22 M8,22 H18 M6,11 H9 L11,7 14,14 16,10 H20","电脑性能",Performance,"#E5EDFB"),Tile("M3,2 H16 L21,7 V22 H3 Z M15,2 V8 H21 M7,12 H16 M7,17 H13","工作记录",()=>Journal(DateTime.Today),"#FCEAD5"));
        Row(Tile("M2,12 A10,10 0 1 1 22,12 A10,10 0 1 1 2,12 M12,6 V12 L17,15","时间戳",()=>Timestamps(""),"#F5E9F0"),Tile("M2,4 H9 L12,7 H22 V20 H2 Z M2,11 H22","暂存架",Shelf,"#FAF0DC"),Tile("M3,14 A9,9 0 1 1 21,14 A9,9 0 1 1 3,14 M9,1 H15 M12,1 V5 M19,7 L21,5 M12,14 L16,10","专注提醒",()=>SwitchPage(true),"#EDE9F9"));
        var drop=Add(KeyButton("选择文件",()=>Files(Pick("所有文件|*.*",true)),"#EFF8F2"));
        drop.Height=88;drop.Margin=new Thickness(3,10,3,0);drop.HorizontalContentAlignment=HorizontalAlignment.Stretch;
        var area=new Grid{Height=84};
        area.Children.Add(new System.Windows.Shapes.Rectangle{RadiusX=12,RadiusY=12,Stroke=Paint("#6EAC96"),StrokeDashArray=[5,4],Margin=new Thickness(1)});
        area.Children.Add(new System.Windows.Shapes.Path{Data=Geometry.Parse("M2,16 L2,22 26,22 26,16 M14,17 L14,1 M7,8 L14,1 21,8"),Stroke=Paint("#246E5D"),StrokeThickness=2,StrokeLineJoin=PenLineJoin.Round,HorizontalAlignment=HorizontalAlignment.Left,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(22,0,0,0)});
        area.Children.Add(new StackPanel{VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(67,0,0,0),Children={new TextBlock{Text="拖到这里，或点击选择文件",FontSize=14,FontWeight=FontWeights.Bold},new TextBlock{Text="图片、文件、日志、文字和链接",FontSize=12,Margin=new Thickness(0,5,0,0),Foreground=Paint("#526D62")}}});
        drop.Content=area;
    }
}
