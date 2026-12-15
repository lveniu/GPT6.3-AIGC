using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Globalization;
using System.Collections.Generic;

namespace BearBaby;

sealed record Snapshot(string Path,DateTime Day,int Mood=-1);

sealed partial class Pet
{
    static readonly string[] outfits=["小熊","小兔","熊猫","小老虎","圣诞","新春","宇航员","程序员"];
    static readonly string[] scenes=["摸摸头","久未互动","抱起来","睡着了","下班前"];
    readonly MediaPlayer player=new();
    long lastTouch,lastVoice=-60000;
    bool spokeIdle;
    const string Images="照片|*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.tif;*.tiff";
    static BitmapImage Art(string file)=>new(new Uri("pack://application:,,,/Art/"+file+".png"));
    static BitmapSource ReadPhoto(string path,int width=900)
    {
        using var stream=File.OpenRead(path);
        var bitmap=new BitmapImage();bitmap.BeginInit();bitmap.CacheOption=BitmapCacheOption.OnLoad;
        bitmap.DecodePixelWidth=width;bitmap.StreamSource=stream;bitmap.EndInit();bitmap.Freeze();return bitmap;
    }
    static BitmapSource Compose(BitmapSource suit,BitmapSource photo,int row,int frame)
    {
        double wave=Math.Sin(frame*Math.PI/6);
        double[] amplitude=[-3,7,5,-4,7,1,2,5,3],offset=[0,0,-4,4,0,10,0,0,2];
        double lift=row switch {1=>Math.Round(7*Math.Cos(frame*Math.PI/3)),2=>Math.Round(3*wave)-Math.Round(12*Math.Max(0,wave)),7=>Math.Round(3*wave)-7,_=>Math.Round(3*wave)};
        var visual=new DrawingVisual();
        using(var draw=visual.RenderOpen())
        {
            draw.PushTransform(new ScaleTransform(.8,.8));
            draw.PushTransform(new TranslateTransform(0,lift));
            draw.PushTransform(new RotateTransform(-amplitude[row]*wave-offset[row],200,177));
            draw.PushClip(new EllipseGeometry(new Point(201,174),110,120));
            double factor=Math.Max(207d/photo.PixelWidth,232d/photo.PixelHeight);
            var width=photo.PixelWidth*factor;var height=photo.PixelHeight*factor;
            draw.DrawImage(photo,new Rect(202-width/2,174-height/2,width,height));
            draw.Pop();draw.Pop();draw.Pop();draw.Pop();
            draw.DrawImage(new CroppedBitmap(suit,new Int32Rect(frame*256,row*256,256,256)),new Rect(0,0,320,320));
        }
        var bitmap=new RenderTargetBitmap(320,320,96,96,PixelFormats.Pbgra32);bitmap.Render(visual);bitmap.Freeze();return bitmap;
    }
    BitmapSource FaceFor(int mood)
    {
        string? file=baby.Album.LastOrDefault(item=>item.Mood==mood)?.Path;
        if (mood==1)
        {
            if(baby.DailyPhoto && baby.Album.Count>0) file=baby.Album[new Random(DateTime.Today.GetHashCode()).Next(baby.Album.Count)].Path;
            else if(baby.Portrait!="") file=baby.Portrait;
        }
        if(file!=null && File.Exists(file))
        {
            try{return ReadPhoto(file,450);}catch(Exception error){Notice(error.Message);}
        }
        return Art($"face{mood}");
    }
    void LoadOutfit()
    {
        baby.Suit=Math.Clamp(baby.Suit,0,7);
        var suit=Art($"suit{baby.Suit}");
        int[] moods=[1,1,0,1,0,3,1,0,2];
        var faces=Enumerable.Range(0,4).Select(FaceFor).ToArray();
        for(int row=0;row<9;row++) for(int frame=0;frame<12;frame++) frames[row,frame]=Compose(suit,faces[moods[row]],row,frame);
        lastFrame=-1;panel.Portrait.Source=frames[0,0];sprite.Source=frames[(int)pose,0];
    }
    void Wardrobe()
    {
        Navigate(2,"换装",478);
        var face=FaceFor(1);
        for(int pair=0;pair<2;pair++)
        {
            var buttons=new List<Button>();
            for(int slot=0;slot<4;slot++)
            {
                int selected=pair*4+slot;
                var button=KeyButton("",()=>{baby.Suit=selected;LoadOutfit();Save();Wardrobe();},selected==baby.Suit?"#CEEFDF":"#F4EFE6");
                button.Height=106;
                button.Content=new StackPanel{Children={new Image{Width=69,Height=69,Source=Compose(Art($"suit{selected}"),face,0,0)},new TextBlock{Text=outfits[selected],HorizontalAlignment=HorizontalAlignment.Center}}};
                buttons.Add(button);
            }
            Row(buttons.ToArray());
        }
        Label("点选即换装，全部保留宝宝的日常动作。");
    }
    void Sound(int index,bool preview=false)
    {
        if(!preview && (!baby.Voice || !IsVisible || Now-lastVoice<2500)) return;
        string path=baby.Recordings[index];
        if(!File.Exists(path)){if(preview)Notice("请先选择录音文件");return;}
        player.Stop();player.Open(new Uri(path));player.Volume=baby.Volume/100d;player.Play();lastVoice=Now;
    }
    void Audio()
    {
        Navigate(3,"声音与音量",558);
        Row(Switch("声音",()=>baby.Voice,value=>{baby.Voice=value;if(!value)player.Stop();}),KeyButton("停止播放",player.Stop));
        var value=Label($"音量    {baby.Volume}%");
        var volume=Add(new Slider{Minimum=0,Maximum=100,Value=baby.Volume,Margin=new Thickness(6)});
        volume.ValueChanged+=(_,_)=>{baby.Volume=(int)volume.Value;player.Volume=baby.Volume/100d;value.Text=$"音量    {baby.Volume}%";};
        onLeave=Save;
        for(int slot=0;slot<scenes.Length;slot++)
        {
            int index=slot;
            var select=KeyButton(scenes[index],()=>{
                var path=Pick("录音|*.mp3;*.wav;*.wma;*.m4a").FirstOrDefault();if(path==null)return;
                baby.Recordings[index]=path;Save();Audio();
            },baby.Recordings[index]==""?"#F4EDE2":"#CDEDE4");
            select.ToolTip=baby.Recordings[index];
            Row(select,KeyButton("试听",()=>Sound(index,true)),KeyButton("解绑",()=>{player.Stop();baby.Recordings[index]="";Save();Audio();}));
        }
        Label("点左侧场景选录音。仅记住本地路径，解绑保留原文件。");
    }
    void Greetings()
    {
        Navigate(3,"主动关心",582);
        Row(Switch("日常关心",()=>baby.Caring,value=>baby.Caring=value),KeyButton("试一句",()=>{panel.Hide();Say(baby.Messages[0],5000);}));
        Label("按本机时间每天一次，取消勾选可单独关闭。");
        var toggle=new CheckBox[5];var times=new TextBox[5];var notes=new TextBox[5];
        string[] labels=["早安","午饭","下午","下班","晚安"];
        for(int index=0;index<5;index++)
        {
            var row=Add(new DockPanel{Margin=new Thickness(1,4,1,4)});
            toggle[index]=new CheckBox{Content=labels[index],IsChecked=baby.Enabled[index],Width=61,VerticalAlignment=VerticalAlignment.Center};
            times[index]=new TextBox{Text=baby.Times[index],MaxLength=5,Width=61,Margin=new Thickness(0,0,5,0)};
            notes[index]=new TextBox{Text=baby.Messages[index],MaxLength=42,ToolTip=baby.Messages[index]};
            row.Children.Add(toggle[index]);row.Children.Add(times[index]);row.Children.Add(notes[index]);
        }
        Row(KeyButton("保存时间和话语",()=>{
            if(times.Any(box=>!TimeOnly.TryParseExact(box.Text,"HH:mm",CultureInfo.InvariantCulture,DateTimeStyles.None,out _)) || notes.Any(box=>string.IsNullOrWhiteSpace(box.Text))) {Notice("请填写 24 小时时间和每句关心话语");return;}
            baby.Times=times.Select(box=>box.Text).ToArray();baby.Messages=notes.Select(box=>box.Text).ToArray();baby.Enabled=toggle.Select(box=>box.IsChecked==true).ToArray();Save();Notice("已保存，关闭气泡时保持安静");
        },"#CDEDE4"));
    }
    static int Months(DateTime birth,DateTime today)
    {
        int months=(today.Year-birth.Year)*12+today.Month-birth.Month;
        return birth.AddMonths(months)>today ? months-1 : months;
    }
    static string Milestone(DateTime birth,DateTime day)
    {
        int months=Months(birth,day);
        if(day==birth.AddDays(99)) return "今天是宝宝的第 100 天！";
        if(months<1 || day!=birth.AddMonths(months))return "";
        return months==1?"宝宝今天满月啦！":months%12==0?$"宝宝 {months/12} 周岁快乐！":$"宝宝今天满 {months} 个月啦！";
    }
    void CareTick(DateTime local)
    {
        if(!IsVisible || baby.Quiet || !baby.Caring)return;
        if(Now-lastTouch>45*60000 && !spokeIdle && pose!=Pose.Sleep && IdleSeconds()<60){Sound(1);spokeIdle=true;}
        var lines=new List<string>();
        for(int index=0;index<5;index++)
        {
            if(!baby.Enabled[index] || local.ToString("HH:mm",CultureInfo.InvariantCulture)!=baby.Times[index] || baby.Sent.GetValueOrDefault(scenes[index])==local.Date)continue;
            lines.Add(baby.Messages[index]);baby.Sent[scenes[index]]=local.Date;
            if(index==3)Sound(4);
        }
        if(baby.Birthday is DateTime born && local.Hour>=8 && baby.Sent.GetValueOrDefault("birthday")!=local.Date)
        {
            var milestone=Milestone(born,local.Date);
            if(milestone!=""){lines.Add(milestone);baby.Sent["birthday"]=local.Date;}
        }
        if(lines.Count>0){Say(string.Join("  ",lines),10000);Save();}
    }
    void Growth()
    {
        Navigate(2,"成长时光",520);
        var date=DateTime.Today;
        if(baby.Birthday is DateTime born)
        {
            int months=Months(born,date);
            Label($"出生第 {(date-born).Days+1} 天    ·    {months} 个月零 {(date-born.AddMonths(months)).Days} 天",true);
            var events=new[]{("满月",born.AddMonths(1)),("百天",born.AddDays(99)),("周岁",born.AddYears(1)),($"满 {months+1} 个月",born.AddMonths(months+1))};
            Label(string.Join("   ",events.Where(item=>item.Item2>=date).DistinctBy(item=>item.Item2).Select(item=>$"{item.Item1} {(item.Item2-date).Days} 天后")));
        }
        else Label("填写生日（年-月-日），查看月龄、满月、百天和周岁倒计时。 ");
        var birthday=Field(baby.Birthday?.ToString("yyyy-MM-dd")??"","出生日期 yyyy-MM-dd");
        Row(KeyButton("保存生日",()=>{if(!ParseDay(birthday.Text,out var value)){Notice("请按 2026-01-31 格式输入已到的日期");return;}baby.Birthday=value;Save();Growth();},"#FCE6C7"),KeyButton("清空生日",()=>{baby.Birthday=null;Save();Growth();}));
        Row(Tile("\uE91B","衣橱",Wardrobe,"#E7F3E8"),Tile("\uEB9F",$"相册 · {baby.Album.Count}",Album,"#FCE8D9"),Tile("\uE767","录音",Audio,"#E8E8FA"));
        Row(KeyButton("导入照片",()=>ImportPhotos(Pick(Images,true))),KeyButton("去年今天",()=>Browse(baby.Album.Where(item=>item.Day==date.AddYears(-1)).ToList(),0,"去年今天")));
        Label("生日按出生当日为第 1 天计算。照片可在相册里改日期或设为表情。 ");
    }
    static bool ParseDay(string text,out DateTime day)=>DateTime.TryParseExact(text,"yyyy-MM-dd",CultureInfo.InvariantCulture,DateTimeStyles.None,out day) && day<=DateTime.Today;
    static DateTime PhotoDate(string path)
    {
        try
        {
            using var stream=File.OpenRead(path);
            var decoder=BitmapDecoder.Create(stream,BitmapCreateOptions.DelayCreation,BitmapCacheOption.None);
            if(decoder.Frames[0].Metadata is BitmapMetadata info && DateTime.TryParse(info.DateTaken,out var date))return date.Date;
        }catch(Exception){}
        return File.GetLastWriteTime(path).Date;
    }
    void ImportPhotos(string[] paths)
    {
        int added=0;
        foreach(var path in paths)
        {
            if(baby.Album.Any(item=>item.Path.Equals(path,StringComparison.OrdinalIgnoreCase))) continue;
            try {ReadPhoto(path,160);baby.Album.Add(new(path,PhotoDate(path)));added++;}catch(Exception error){Notice(error.Message);}
        }
        if(added>0 && baby.DailyPhoto)LoadOutfit();
        Save();Album();Notice($"已新增 {added} 张，重复或无法读取的照片已跳过。");
    }
    void Album()
    {
        Navigate(2,"成长相册",540);
        Row(KeyButton("添加照片",()=>ImportPhotos(Pick(Images,true))),Switch("每日换头像",()=>baby.DailyPhoto,value=>{baby.DailyPhoto=value;LoadOutfit();}));
        Row(KeyButton("播放成长动画",()=>Browse(baby.Album.OrderBy(item=>item.Day).ToList(),0,"成长动画",true)),KeyButton("导出 GIF",()=>ExportMemories(baby.Album)));
        if(baby.Album.Count>0)Row(KeyButton("打包原图 ZIP",()=>ExportArchive(baby.Album.OrderBy(item=>item.Day).Select(item=>item.Path).ToArray())));
        if(baby.Album.Count==0)Label("把照片拖给宝宝，或点添加照片。相册使用本机原图路径，换头像时建议选居中的脸部特写。 ");
        foreach(var group in baby.Album.GroupBy(item=>item.Day.ToString("yyyy 年 MM 月")).OrderByDescending(item=>item.Key))
        {
            var list=group.OrderBy(item=>item.Day).ToList();
            Row(KeyButton($"{group.Key}     {list.Count} 张     ›",()=>Browse(list,0,group.Key),"#E5F2EB"));
        }
        Row(KeyButton("恢复四种原始表情",()=>{baby.DailyPhoto=false;baby.Portrait="";baby.Album=baby.Album.Select(item=>item with {Mood=-1}).ToList();Save();LoadOutfit();Album();}));
    }
    void Browse(List<Snapshot> items,int current,string title,bool play=false)
    {
        Navigate(2,title,615);
        if(items.Count==0){Label("这一天还没有照片。先把照片加入成长相册吧。");Row(KeyButton("回相册",Album));return;}
        var entry=items[current];
        var photo=Add(new Image{Height=184,Stretch=Stretch.Uniform});
        void Display(){try{photo.Source=ReadPhoto(items[current].Path,540);}catch(Exception){photo.Source=null;Notice("找不到照片，请检查原图位置");}}
        Display();
        var caption=Label($"{entry.Day:yyyy-MM-dd}   ·   {current+1} / {items.Count}");
        if(play)
        {
            long due=Now+1800;
            live=()=>{if(Now<due)return;current=(current+1)%items.Count;Display();caption.Text=$"{items[current].Day:yyyy-MM-dd}   ·   {current+1} / {items.Count}";due=Now+1800;};
            Row(KeyButton("回相册",Album),KeyButton("导出 GIF",()=>ExportMemories(items)));return;
        }
        Row(KeyButton("上一张",()=>Browse(items,(current+items.Count-1)%items.Count,title)),KeyButton("回相册",Album),KeyButton("下一张",()=>Browse(items,(current+1)%items.Count,title)));
        var date=Field(entry.Day.ToString("yyyy-MM-dd"),"拍摄日期");
        Row(KeyButton("保存日期",()=>{if(!ParseDay(date.Text,out var day)){Notice("日期格式为 yyyy-MM-dd");return;}baby.Album[baby.Album.IndexOf(entry)]=entry with {Day=day};Save();Album();}),KeyButton("移出相册",()=>{baby.Album.Remove(entry);if(baby.Portrait==entry.Path)baby.Portrait="";Save();LoadOutfit();Album();}));
        var actions=new List<Button>();
        foreach(var pair in new[]{("开心",0),("日常",1),("犯困",2),("睡觉",3)})
        {
            actions.Add(KeyButton(pair.Item1,()=>{
                var slot=baby.Album.IndexOf(entry);
                baby.Album=baby.Album.Select(item=>item.Mood==pair.Item2?item with {Mood=-1}:item).ToList();
                baby.Album[slot]=entry with {Mood=pair.Item2};
                if(pair.Item2==1) {baby.Portrait="";baby.DailyPhoto=false;}
                Save();LoadOutfit();Album();Notice("已设为"+pair.Item1+"表情");
            },entry.Mood==pair.Item2?"#C9E9DB":"#F7EADA"));
        }
        Label("将这张照片设为宝宝的表情");Row(actions.ToArray());
    }
}
