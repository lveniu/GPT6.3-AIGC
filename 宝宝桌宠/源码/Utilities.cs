using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Net.NetworkInformation;
using System.Diagnostics;

namespace BearBaby;

sealed partial class Pet
{
    readonly List<string> history=new();
    readonly HashSet<string> favorites=new();
    Action? updateClips;
    HwndSource? source;
    [DllImport("user32.dll")] static extern bool AddClipboardFormatListener(nint window);
    [DllImport("user32.dll")] static extern bool RemoveClipboardFormatListener(nint window);
    void HookClipboard()
    {
        if (proofFolder!=null)return;
        source=HwndSource.FromHwnd(Handle);source.AddHook(ClipboardMessage);
        if(baby.Listen) SetListener(true);
    }
    void UnhookClipboard()
    {
        if(source==null || source.IsDisposed) return;
        if(baby.Listen) RemoveClipboardFormatListener(source.Handle);
        source.RemoveHook(ClipboardMessage);
    }
    void SetListener(bool enabled)
    {
        baby.Listen=enabled && (proofFolder!=null || AddClipboardFormatListener(Handle));
        if(!baby.Listen)
        {
            if(proofFolder==null)RemoveClipboardFormatListener(Handle);
            history.Clear();favorites.Clear();
            if(enabled)Notice("无法启动剪贴板监听");
        }
        updateClips?.Invoke();
    }
    nint ClipboardMessage(nint window,int code,nint first,nint second,ref bool handled)
    {
        if(code==0x31D && baby.Listen) Dispatcher.BeginInvoke(()=>{
            if(!baby.Listen)return;
            try
            {
                var data=Clipboard.GetDataObject();
                if(data==null || !CanRemember(data)) return;
                if(data.GetData(DataFormats.UnicodeText) is string text) KeepClip(text);
            }catch(Exception){Notice("剪贴板暂时无法读取");}
        });
        return 0;
    }
    static bool CanRemember(IDataObject data)
    {
        if(data.GetDataPresent("ExcludeClipboardContentFromMonitorProcessing",false))return false;
        const string format="CanIncludeInClipboardHistory";
        if(!data.GetDataPresent(format,false))return true;
        return data.GetData(format,false) switch {
            MemoryStream stream when stream.Length==4=>BitConverter.ToUInt32(stream.ToArray())==1,
            byte[] bytes when bytes.Length==4=>BitConverter.ToUInt32(bytes)==1,
            1 or 1u=>true,_=>false
        };
    }
    void KeepClip(string text)
    {
        if(!baby.Listen || string.IsNullOrWhiteSpace(text) || text.Length>65536)return;
        history.Remove(text);history.Insert(0,text);
        if(history.Count>50)history.RemoveAt(history.FindLastIndex(item=>!favorites.Contains(item)));
        updateClips?.Invoke();
    }
    void Copy(string text){if(text.Length>0){Clipboard.SetText(text);Notice("已复制");}}
    void Clips()
    {
        Navigate(1,"剪贴板",546);
        var toggle=Switch("记录文本",()=>baby.Listen,SetListener);
        Row(toggle,KeyButton("清空记录",()=>{history.Clear();favorites.Clear();updateClips?.Invoke();}));
        Label("只在内存里保留 50 条，关闭记录或退出即清空。复制密码等私密信息前请先关闭。");
        var search=Field("","搜索复制过的文字");
        var list=Add(new ListBox{Height=159,Margin=new Thickness(2,6,2,6),Background=Paint("#FFF9F0"),BorderThickness=new Thickness(0)});
        ScrollViewer.SetHorizontalScrollBarVisibility(list,ScrollBarVisibility.Disabled);
        string? Selection()=>(list.SelectedItem as ListBoxItem)?.Tag as string;
        updateClips=()=>{
            if(!baby.Listen && search.Text.Length>0)search.Clear();
            var old=Selection();list.Items.Clear();
            foreach(var clip in history.Where(item=>item.Contains(search.Text,StringComparison.OrdinalIgnoreCase)).OrderByDescending(favorites.Contains))
            {
                var line=clip[..Math.Min(90,clip.Length)].ReplaceLineEndings(" ");
                var entry=new ListBoxItem{Tag=clip,Content=(favorites.Contains(clip)?"★  ":"")+line,Padding=new Thickness(6,7,6,7)};
                list.Items.Add(entry);if(old==clip)list.SelectedItem=entry;
            }
            if(list.SelectedIndex<0 && list.Items.Count>0)list.SelectedIndex=0;
            Notice(baby.Listen?$"搜索结果 {list.Items.Count} 条   ·   双击复制":"尚未记录，开启后从下一次复制开始");
        };
        onLeave=()=>updateClips=null;
        search.TextChanged+=(_,_)=>updateClips?.Invoke();
        list.MouseDoubleClick+=(_,_)=>Guard(()=>Copy(Selection()??""));
        var copy=KeyButton("复制",()=>Copy(Selection()??""),"#205E53");
        var star=KeyButton("收藏",()=>{if(Selection() is string item){if(!favorites.Remove(item))favorites.Add(item);updateClips?.Invoke();}});
        var process=KeyButton("处理",()=>{if(Selection() is string text){ProcessText(text);backTo=Clips;}});
        void SelectionState(){copy.IsEnabled=star.IsEnabled=process.IsEnabled=Selection()!=null;star.Content=Selection() is string value && favorites.Contains(value)?"取消收藏":"收藏";}
        list.SelectionChanged+=(_,_)=>SelectionState();
        list.KeyDown+=(_,args)=>{if(args.Key==System.Windows.Input.Key.Enter && Selection() is string value){args.Handled=true;Guard(()=>Copy(value));}};
        Row(copy,star,process);SelectionState();
        updateClips();
    }
    static DateTimeOffset ParseStamp(string raw,string unit="自动")
    {
        string text=raw.Trim();
        if(long.TryParse(text,out long value))return unit=="毫秒" || (unit=="自动" && text.TrimStart('-','+').Length>10) ? DateTimeOffset.FromUnixTimeMilliseconds(value) : DateTimeOffset.FromUnixTimeSeconds(value);
        if(DateTime.TryParseExact(text,["yyyy-MM-dd HH:mm:ss.fff","yyyy-MM-dd HH:mm:ss","yyyy-MM-dd HH:mm","yyyy-MM-dd"],CultureInfo.InvariantCulture,DateTimeStyles.None,out var date))return new DateTimeOffset(date,TimeSpan.FromHours(8));
        throw new FormatException("请输入秒、毫秒或北京时间，例如 2026-12-15 09:00");
    }
    void Timestamps(string initial)
    {
        Navigate(1,"时间戳转换",557);
        Label("输入时间戳或北京时间，回车转换。");
        var input=Field(initial==""?DateTimeOffset.UtcNow.ToUnixTimeMilliseconds().ToString():initial,"时间或时间戳");
        string[] captions=["北京","UTC","秒","毫秒"];
        var results=new List<TextBlock>();
        var actions=new List<Button>();
        var all=KeyButton("复制全部",()=>Copy(string.Join(Environment.NewLine,results.Select((item,index)=>captions[index]+"  "+item.Text))));
        Row(KeyButton("自动转换",()=>ConvertValue("自动"),"#205E53"),KeyButton("按秒",()=>ConvertValue("秒")),KeyButton("按毫秒",()=>ConvertValue("毫秒")));
        foreach(string caption in captions)
        {
            var row=Add(new DockPanel{Margin=new Thickness(4,3,3,2)});
            var result=new TextBlock{FontFamily=new System.Windows.Media.FontFamily("Consolas"),FontSize=14,VerticalAlignment=VerticalAlignment.Center};
            var copy=KeyButton("复制",()=>Copy(result.Text));copy.Width=57;copy.ToolTip="复制"+caption;
            DockPanel.SetDock(copy,Dock.Right);row.Children.Add(copy);
            row.Children.Add(new TextBlock{Text=caption,Width=49,Foreground=Paint("#47695D"),VerticalAlignment=VerticalAlignment.Center});
            row.Children.Add(result);results.Add(result);actions.Add(copy);
        }
        Row(KeyButton("当前时间",()=>{input.Text=DateTimeOffset.UtcNow.ToUnixTimeMilliseconds().ToString();ConvertValue("自动");}),all);
        void ClearResult(){foreach(var item in results)item.Text="";foreach(var action in actions)action.IsEnabled=false;all.IsEnabled=false;}
        void ConvertValue(string mode)
        {
            ClearResult();var stamp=ParseStamp(input.Text,mode);
            results[0].Text=stamp.ToOffset(TimeSpan.FromHours(8)).ToString("yyyy-MM-dd HH:mm:ss.fff");
            results[1].Text=stamp.UtcDateTime.ToString("yyyy-MM-dd HH:mm:ss.fff");
            results[2].Text=stamp.ToUnixTimeSeconds().ToString();results[3].Text=stamp.ToUnixTimeMilliseconds().ToString();
            foreach(var action in actions)action.IsEnabled=true;all.IsEnabled=true;
            Notice("日期示例  2026-12-15 09:00:00");
        }
        input.TextChanged+=(_,_)=>{ClearResult();Notice("回车自动转换，或指定单位");};
        input.KeyDown+=(_,args)=>{if(args.Key==System.Windows.Input.Key.Enter){args.Handled=true;Guard(()=>ConvertValue("自动"));}};
        Guard(()=>ConvertValue("自动"));input.Focus();input.SelectAll();
    }
    [DllImport("kernel32.dll")]static extern bool GetSystemTimes(out long idle,out long kernel,out long user);
    [StructLayout(LayoutKind.Sequential)] struct Memory {public uint Length,Load;public ulong Total,Free,Page,FreePage,Virtual,FreeVirtual,Extra;}
    [DllImport("kernel32.dll")]static extern bool GlobalMemoryStatusEx(ref Memory memory);
    static (long idle,long total,long received,long sent,long time) Sample()
    {
        if(!GetSystemTimes(out long idle,out long kernel,out long user))throw new InvalidOperationException("无法读取系统使用率");
        long received=0,sent=0;
        foreach(var network in NetworkInterface.GetAllNetworkInterfaces().Where(item=>item.OperationalStatus==OperationalStatus.Up && item.NetworkInterfaceType!=NetworkInterfaceType.Loopback))
        {
            var counts=network.GetIPStatistics();received+=counts.BytesReceived;sent+=counts.BytesSent;
        }
        return (idle,kernel+user,received,sent,Stopwatch.GetTimestamp());
    }
    void Performance()
    {
        Navigate(1,"电脑性能",506);
        var cpu=Label("正在采样…",true);
        ProgressBar Meter(string color)=>Add(new ProgressBar{Foreground=Paint(color),Margin=new Thickness(3,1,3,9)});
        var utilization=Meter("#379B86");var ram=Label("",true);var memoryMeter=Meter("#EC964D");
        var speed=Label("",true);Label("本地磁盘",true);
        var drives=DriveInfo.GetDrives().Where(item=>item.DriveType==DriveType.Fixed && item.IsReady).Select(item=>(item,label:Label(""))).ToArray();
        var previous=Sample();
        void ShowStats()
        {
            var sample=Sample();double seconds=Stopwatch.GetElapsedTime(previous.time,sample.time).TotalSeconds;
            if(seconds>=.25 && sample.total>previous.total)
            {
                utilization.Value=100*(1-(sample.idle-previous.idle)/(double)(sample.total-previous.total));cpu.Text=$"CPU      {utilization.Value:F1}%";
                speed.Text=$"↓ {Math.Max(0,sample.received-previous.received)/seconds/1024:N0} KB/s      ↑ {Math.Max(0,sample.sent-previous.sent)/seconds/1024:N0} KB/s";
                previous=sample;
            }
            var memory=new Memory{Length=(uint)Marshal.SizeOf<Memory>()};
            if(!GlobalMemoryStatusEx(ref memory))throw new InvalidOperationException("无法读取物理内存");
            ram.Text=$"内存     {(memory.Total-memory.Free)/1073741824d:F1} / {memory.Total/1073741824d:F1} GB    {memory.Load}%";memoryMeter.Value=memory.Load;
            foreach(var drive in drives)drive.label.Text=$"{drive.item.Name}    可用 {drive.item.AvailableFreeSpace/1073741824d:F1} GB     共 {drive.item.TotalSize/1073741824d:F1} GB";
        }
        live=()=>Guard(ShowStats);live();Notice("仅打开此页时每秒刷新，网速按活动网卡合计");
    }
}
