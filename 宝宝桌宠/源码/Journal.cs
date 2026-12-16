using System;
using System.Diagnostics;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Controls;
using System.Windows.Threading;
using System.Xml.Linq;

namespace BearBaby;

sealed partial class Pet
{
    bool syncing;
    DateTime journalDay=DateTime.Today;
    string DailyFile(DateTime day,string kind="notes")=>Local($"Journal/{day:yyyy-MM-dd}.{kind}.txt");
    string ReadDay(DateTime day,string kind="notes")
    {
        string path=DailyFile(day,kind);
        return File.Exists(path)?File.ReadAllText(path):"";
    }
    static void WriteLocal(string path,string content)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path+".tmp",content);File.Move(path+".tmp",path,true);
    }
    string Report(DateTime day,string text)
    {
        string list=ReadDay(day,"svn");
        return $"{day:yyyy-MM-dd} 工作记录\r\n\r\n"+text.Trim()+(list.Length==0?"":"\r\n\r\nSVN 提交\r\n"+list);
    }
    void Journal(DateTime day)
    {
        Navigate(1,"每日工作记录",596);
        journalDay=day;
        Row(KeyButton("前一天",()=>Journal(day.AddDays(-1))),KeyButton(day.ToString("MM 月 dd 日"),()=>Journal(DateTime.Today),"#D1F0E6"),KeyButton("后一天",()=>Journal(day.AddDays(1))));
        Label($"{day:yyyy-MM-dd}     ·     写下今天的进展，自动保存在本机");
        var notes=Field(ReadDay(day),"工作内容",120);
        var flush=new DispatcherTimer {Interval=TimeSpan.FromMilliseconds(500)};
        bool dirty=false;
        void Persist(){flush.Stop();if(!dirty)return;WriteLocal(DailyFile(day),notes.Text);dirty=false;Notice("本机已保存");}
        flush.Tick+=(_,_)=>Guard(Persist);
        notes.TextChanged+=(_,_)=>{dirty=true;Notice("正在保存…");flush.Stop();flush.Start();};
        onLeave=()=>Guard(Persist);
        Row(KeyButton("复制日报",()=>Copy(Report(day,notes.Text)),"#205E53"),KeyButton("导出文本",()=>{
            string? target=Target($"{day:yyyyMMdd}-工作记录.txt","文本|*.txt");if(target!=null)File.WriteAllText(target,Report(day,notes.Text));
        }));
        var svn=Field(ReadDay(day,"svn"),"SVN 记录",83);svn.IsReadOnly=true;
        if(svn.Text=="")svn.Text="尚未同步这一天的 SVN 提交。";
        Row(KeyButton("选择项目",Projects),KeyButton("同步当天 SVN",async ()=>{await SyncDay(day,true);Guard(()=>svn.Text=ReadDay(day,"svn"));},"#DBEEE6"));
        Notice("点击中间日期回到今天。同步不会改写手记。");
    }
    void Projects()
    {
        Navigate(1,"SVN 项目",523);
        backTo=()=>Journal(journalDay);
        Label("作者筛选，留空包含所有作者。仅查询已选工作副本在仓库中的提交。");
        var author=Field(baby.Author,"SVN 作者");
        author.TextChanged+=(_,_)=>{baby.Author=author.Text.Trim();};onLeave=Save;
        Row(KeyButton("添加项目",()=>{var path=Folder();if(path==null)return;if(!baby.Projects.Contains(path,StringComparer.OrdinalIgnoreCase))baby.Projects.Add(path);Save();Projects();}),Switch("自动同步",()=>baby.SyncLog,value=>{baby.SyncLog=value;autoFetched=false;}));
        Label("开启后，运行期间每半小时同步当天记录，使用已有 SVN 登录状态。");
        foreach(string path in baby.Projects.ToArray())
        {
            Label(path);Row(KeyButton("移出列表",()=>{baby.Projects.Remove(path);Save();Projects();}));
        }
        Row(KeyButton("返回工作记录",()=>Journal(journalDay)));
    }
    static IEnumerable<string> Entries(string xml,DateTime day,string author,string project)
    {
        foreach(var entry in XDocument.Parse(xml).Descendants("logentry"))
        {
            var stamp=DateTimeOffset.Parse(entry.Element("date")!.Value,CultureInfo.InvariantCulture).LocalDateTime;
            string user=entry.Element("author")?.Value??"";
            if(stamp.Date!=day.Date || (author!="" && author!=user))continue;
            yield return $"{stamp:HH:mm}  {project}  r{entry.Attribute("revision")?.Value}  {user}  {entry.Element("msg")?.Value.Trim()}";
        }
    }
    static async Task<string> FetchLog(string folder,DateTime day)
    {
        string client=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"TortoiseSVN","bin","svn.exe");
        if(!File.Exists(client))throw new FileNotFoundException("找不到 TortoiseSVN 的 svn.exe");
        var options=new ProcessStartInfo(client){WorkingDirectory=folder,UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8};
        foreach(string item in new[]{"log","--non-interactive","--xml","-r",$"{{{day:yyyy-MM-dd}}}:{{{day.AddDays(1):yyyy-MM-dd}}}","--","."})options.ArgumentList.Add(item);
        using var process=Process.Start(options)!;
        var xml=process.StandardOutput.ReadToEndAsync();var error=process.StandardError.ReadToEndAsync();
        using var timeout=new System.Threading.CancellationTokenSource(25000);
        try{await process.WaitForExitAsync(timeout.Token);}catch(OperationCanceledException){process.Kill();throw new TimeoutException("SVN 查询超时，保留上次记录");}
        await error;
        if(process.ExitCode!=0)throw new IOException($"{Path.GetFileName(folder)} 查询失败，请检查工作副本和已有 SVN 登录状态");
        return await xml;
    }
    async Task SyncDay(DateTime day,bool manual)
    {
        if(syncing || baby.Projects.Count==0){if(manual)Notice(syncing?"同步中，请稍候":"先选择一个 SVN 工作副本");return;}
        syncing=true;
        try
        {
            if(manual)Notice("正在读取提交记录…");
            var lines=new List<string>();var author=baby.Author;
            var projects=baby.Projects.ToArray();
            foreach(string folder in projects)
                lines.AddRange(Entries(await FetchLog(folder,day),day,author,Path.GetFileName(folder)));
            if(author!=baby.Author || !projects.SequenceEqual(baby.Projects)) {if(manual)Notice("项目或作者已变更，请重新同步");return;}
            var records=lines.Distinct().Order().ToArray();
            WriteLocal(DailyFile(day,"svn"),string.Join(Environment.NewLine,records));
            if(manual)Notice($"同步完成，共 {records.Length} 条");
        }
        catch(Exception error){if(manual)Notice(error.Message);else Guard(()=>WriteLocal(Local("sync-error.txt"),DateTime.Now+" "+error.Message));}
        finally{syncing=false;}
    }
}
