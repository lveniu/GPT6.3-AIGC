using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Collections.Generic;
using System.Text.Json;
using System.Text.Encodings.Web;
using System.Threading.Tasks;
using System.Threading;

namespace BearBaby;

sealed partial class Pet
{
    void DragPreview(object sender,DragEventArgs args)
    {
        args.Effects=args.Data.GetDataPresent(DataFormats.FileDrop) || args.Data.GetDataPresent(DataFormats.UnicodeText) ? DragDropEffects.Copy : DragDropEffects.None;
        if(sender==panel)
        {
            panel.DropTitle.Text=args.Data.GetDataPresent(DataFormats.FileDrop)?"松开，选择文件操作":"松开，处理这段文字";
            panel.DropCue.Visibility=args.Effects==DragDropEffects.Copy?Visibility.Visible:Visibility.Collapsed;
        }
        args.Handled=true;
    }
    void ReceiveDrop(object sender,DragEventArgs args)
    {
        panel.DropCue.Visibility=Visibility.Collapsed;
        args.Handled=true;args.Effects=DragDropEffects.Copy;
        Guard(()=>OpenDrop(args.Data));
    }
    void OpenDrop(IDataObject data)
    {
        ShowPanel();
        if(data.GetDataPresent(DataFormats.FileDrop) && data.GetData(DataFormats.FileDrop) is string[] paths) Files(paths);
        else if(data.GetData(DataFormats.UnicodeText) is string text) ProcessText(text);
    }
    void Store(IEnumerable<string> items)
    {
        baby.Shelf=items.Concat(baby.Shelf).Distinct().ToList();Save();Shelf();
    }
    void Shelf()
    {
        Navigate(1,"暂存架",510);
        Label("仅保存路径或链接。移出暂存架会保留原文件。");
        if (baby.Shelf.Count==0)Label("把文件、文件夹或网页链接拖到宝宝身上。 ",true);
        foreach(string path in baby.Shelf.ToList())
        {
            bool folder=Directory.Exists(path),file=File.Exists(path);
            Label(path);
            Row(KeyButton("复制",()=>Copy(path)),KeyButton(folder?"打开目录":file?"处理文件":"查看",()=>{
                if(folder)Process.Start(new ProcessStartInfo("explorer.exe"){UseShellExecute=false,ArgumentList={path}});
                else {if(file)Files([path]);else ProcessText(path);backTo=Shelf;}
            }),KeyButton("移出",()=>{baby.Shelf.Remove(path);Save();Shelf();}));
        }
    }
    static string FormatJson(string text,bool pretty)
    {
        using var data=JsonDocument.Parse(text);
        return JsonSerializer.Serialize(data.RootElement,new JsonSerializerOptions{WriteIndented=pretty,Encoder=JavaScriptEncoder.UnsafeRelaxedJsonEscaping});
    }
    void ProcessText(string text)
    {
        if(long.TryParse(text,out _)){Timestamps(text);return;}
        Navigate(1,"文本助手",541);
        var input=Field(text,"待处理文本",176);
        Row(KeyButton("整理 JSON",()=>input.Text=FormatJson(input.Text,true)),KeyButton("压缩 JSON",()=>input.Text=FormatJson(input.Text,false)),KeyButton("复制",()=>Copy(input.Text)));
        Row(KeyButton("写入今日记录",()=>{
            var day=DateTime.Today;
            WriteLocal(DailyFile(day),(ReadDay(day)+Environment.NewLine+input.Text).Trim());Journal(day);
        },"#D3EFE3"),KeyButton("收藏链接",()=>{
            if(!Uri.TryCreate(input.Text,UriKind.Absolute,out var uri) || uri.Scheme is not ("http" or "https")) {Notice("请输入完整的网页链接");return;}
            Store([input.Text]);
        }));
        Row(KeyButton("转换时间",()=>{var draft=input.Text;var parent=backTo;Timestamps(draft);backTo=()=>{ProcessText(draft);backTo=parent;};}),KeyButton("提取异常",()=>{var lines=LogLines(input.Text.Split('\n'));if(lines==""){Notice("没有匹配的异常行，已保留原文");return;}input.Text=lines;}));
    }
    static string LogLines(IEnumerable<string> lines)
    {
        string[] terms=["error","fatal","exception","crash","失败","错误","异常"];
        return string.Join(Environment.NewLine,lines.Where(line=>terms.Any(term=>line.Contains(term,StringComparison.OrdinalIgnoreCase))).Take(500));
    }
    static void NewOutput(string target,Action<Stream> write)
    {
        if(File.Exists(target))throw new IOException("文件已存在，请另选一个名称。");
        string temporary=Path.Combine(Path.GetDirectoryName(target)!,Path.GetRandomFileName());
        using(var file=new FileStream(temporary,FileMode.CreateNew))
        {
            try{write(file);}catch{file.Close();File.Delete(temporary);throw;}
        }
        try{File.Move(temporary,target);}catch{File.Delete(temporary);throw;}
    }
    static void ZipFiles(string[] paths,string target)=>NewOutput(target,file=>{
        using var zip=new ZipArchive(file,ZipArchiveMode.Create,true);
        for(int index=0;index<paths.Length;index++)zip.CreateEntryFromFile(paths[index],$"{index+1:000}-{Path.GetFileName(paths[index])}");
    });
    async void ExportArchive(string[] paths)
    {
        try{var output=Target("文件合集.zip","ZIP 文件|*.zip");if(output==null)return;Notice("正在打包…");await Task.Run(()=>ZipFiles(paths,output));Notice("已打包");}catch(Exception error){Notice(error.Message);}
    }
    static void WriteImage(BitmapSource photo,string target,bool jpg)
    {
        BitmapEncoder encoder=jpg ? new JpegBitmapEncoder{QualityLevel=82} : new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(photo));NewOutput(target,encoder.Save);
    }
    void Files(string[] paths)
    {
        if (paths.Length==0)return;
        Navigate(1,"文件助手",557);
        Label(paths.Length==1?Path.GetFileName(paths[0]):$"共 {paths.Length} 项，保留原件",true);
        Row(KeyButton("放入暂存架",()=>Store(paths),"#CFEDE4"),KeyButton("复制路径",()=>Copy(string.Join(Environment.NewLine,paths))));
        if(!paths.All(File.Exists)) {Label("文件夹可作为快捷入口存放在暂存架。");return;}
        var path=paths[0];
        if(paths.All(item=>new[]{".jpg",".jpeg",".png",".bmp",".gif",".tif",".tiff"}.Contains(Path.GetExtension(item).ToLowerInvariant())))
        {
            Row(KeyButton("加入成长相册",()=>ImportPhotos(paths),"#FFE8CD"),KeyButton("制作成长 GIF",()=>ExportMemories(paths.Select(item=>new Snapshot(item,PhotoDate(item))).ToList())));
            Label("输出宽度（像素），保持比例。动图取首帧。 ");
            var width=Field("1024","目标宽度");
            async void ConvertImages(bool jpg)
            {
                try
                {
                    if(!int.TryParse(width.Text,out int pixels) || pixels<1 || pixels>8192){Notice("请选择 1–8192 像素");return;}
                    string? target=Folder();if(target==null)return;
                    Notice("正在另存图片…");
                    await InBackground(()=>{
                        for(int index=0;index<paths.Length;index++)WriteImage(ReadPhoto(paths[index],pixels),Path.Combine(target,$"{index+1:000}-{Path.GetFileNameWithoutExtension(paths[index])}.{(jpg?"jpg":"png")}"),jpg);
                    });
                    Notice("已另存图片，原图未改动");
                }catch(Exception error){Notice(error.Message);}
            }
            Row(KeyButton("另存 PNG",()=>ConvertImages(false)),KeyButton("压缩为 JPG",()=>ConvertImages(true)));
        }
        else if(paths.Length==1 && Path.GetExtension(path).ToLowerInvariant() is ".json" or ".txt" or ".log" or ".md")
        {
            Row(KeyButton("打开文本",()=>{if(new FileInfo(path).Length>2000000){Notice("文本超过 2 MB，请使用提取异常");return;}ProcessText(File.ReadAllText(path));}),KeyButton("提取异常",async ()=>{
                try {var lines=await Task.Run(()=>LogLines(File.ReadLines(path)));if(lines!="") ProcessText(lines);else Notice("没有找到异常关键词");}catch(Exception error){Notice(error.Message);}
            }));
        }
        Label("批量另存，按前缀和序号命名。 ");var prefix=Field("整理","命名前缀");
        Row(KeyButton("批量改名副本",async ()=>{
            try{
                string name=prefix.Text;
                if(name.IndexOfAny(Path.GetInvalidFileNameChars())>=0){Notice("前缀含无效字符");return;}
                string? folder=Folder();if(folder==null)return;
                Notice("正在创建副本…");await Task.Run(()=>CopyBatch(paths,folder,name));Notice("副本已保存");
            }catch(Exception error){Notice(error.Message);}
        }),KeyButton("打包 ZIP",()=>ExportArchive(paths)));
    }
    static void CopyBatch(string[] paths,string folder,string name)
    {
        for(int index=0;index<paths.Length;index++)File.Copy(paths[index],Path.Combine(folder,$"{name}-{index+1:000}{Path.GetExtension(paths[index])}"));
    }
    static BitmapSource MemoryCard(Snapshot item)
    {
        var photo=ReadPhoto(item.Path,600);
        double factor=Math.Min(480d/photo.PixelWidth,428d/photo.PixelHeight);
        double width=photo.PixelWidth*factor,height=photo.PixelHeight*factor;
        var visual=new DrawingVisual();using(var draw=visual.RenderOpen())
        {
            draw.DrawRectangle(Paint("#FFFAEE"),null,new Rect(0,0,480,480));
            draw.DrawImage(photo,new Rect((480-width)/2,(428-height)/2,width,height));
            var date=new FormattedText(item.Day.ToString("yyyy  /  MM  /  dd"),System.Globalization.CultureInfo.InvariantCulture,FlowDirection.LeftToRight,new Typeface("Segoe UI"),20,Paint("#745444"),1);
            draw.DrawText(date,new Point((480-date.Width)/2,439));
        }
        var result=new RenderTargetBitmap(480,480,96,96,PixelFormats.Pbgra32);result.Render(visual);result.Freeze();return result;
    }
    static void CreateGif(List<Snapshot> items,string target)=>NewOutput(target,output=>
    {
        bool first=true;
        foreach(var item in items.OrderBy(item=>item.Day))
        {
            var gif=new GifBitmapEncoder();gif.Frames.Add(BitmapFrame.Create(MemoryCard(item)));
            using var buffer=new MemoryStream();gif.Save(buffer);var bytes=buffer.ToArray();
            int offset=13;
            if((bytes[10]&128)!=0)offset+=6<<(bytes[10]&7);
            if(first)
            {
                output.Write("GIF89a"u8);output.Write(bytes,6,7);output.WriteByte(0x21);output.WriteByte(0xff);output.WriteByte(11);
                output.Write("NETSCAPE2.0"u8);output.Write([3,1,0,0,0]);first=false;
            }
            while(bytes[offset]==0x21)
            {
                offset+=2;
                while(bytes[offset]!=0)offset+=bytes[offset]+1;
                offset++;
            }
            if(bytes[offset]!=0x2c || bytes[^1]!=0x3b)throw new InvalidDataException("无法识别动画帧");
            output.Write([0x21,0xf9,4,4,160,0,0,0]);
            if((bytes[offset+9]&128)==0)
            {
                if((bytes[10]&128)==0)throw new InvalidDataException("缺少动画调色板");
                output.Write(bytes,offset,9);output.WriteByte((byte)(128|(bytes[10]&7)));
                output.Write(bytes,13,6<<(bytes[10]&7));offset+=10;
            }
            output.Write(bytes,offset,bytes.Length-offset-1);
        }
        output.WriteByte(0x3b);
    });
    static Task InBackground(Action work)
    {
        var completion=new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var thread=new Thread(()=>{try{work();completion.SetResult();}catch(Exception error){completion.SetException(error);}});
        thread.SetApartmentState(ApartmentState.STA);thread.Start();return completion.Task;
    }
    async void ExportMemories(List<Snapshot> items)
    {
        try
        {
            if(items.Count==0){Notice("先添加照片");return;}
            var target=Target("成长时光.gif","成长动画|*.gif");if(target==null)return;
            var photos=items.ToList();Notice("正在制作成长动画…");
            await InBackground(()=>CreateGif(photos,target));Notice($"已导出 {photos.Count} 张照片的成长合集");
        }catch(Exception error){Notice(error.Message);}
    }
}
