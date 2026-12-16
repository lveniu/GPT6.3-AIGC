using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Threading.Tasks;
using System.Windows.Controls.Primitives;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace BearBaby;

sealed partial class Pet
{
    async void Verify()
    {
        string folder=proofFolder!;
        Directory.CreateDirectory(folder);
        string log=Path.Combine(folder,"checks.txt");
        void Check(bool success,string label)
        {
            if(!success) throw new InvalidOperationException(label);
            File.AppendAllText(log,"PASS "+label+Environment.NewLine);
        }
        void Click(Button button) => button.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        Button Control(string title)=>panel.Page.Children.OfType<UniformGrid>().SelectMany(row=>row.Children.OfType<Button>()).First(button=>System.Windows.Automation.AutomationProperties.GetName(button).StartsWith(title));
        void PageShot(string name)
        {
            Capture(panel,name);
            Check(panel.IsVisible && panel.Page.ActualWidth>275 && panel.Page.ActualHeight>0,name+" layout, scroll "+panel.Viewport.ScrollableHeight);
        }
        void Capture(Window window,string name)
        {
            window.UpdateLayout();
            var image=new RenderTargetBitmap((int)window.Width,(int)window.Height,96,96,PixelFormats.Pbgra32);
            image.Render(window);
            var encoder=new PngBitmapEncoder();
            encoder.Frames.Add(BitmapFrame.Create(image));
            using var stream=File.Create(Path.Combine(folder,name+".png"));
            encoder.Save(stream);
        }
        try
        {
            Check(frames.Length==108 && frames[8,11].PixelHeight==320,"108 embedded frames");
            Check(baby.Choose(185,12,22)==Pose.Sleep && baby.Choose(35,23,30)==Pose.Sleep,"day and night idle sleep");
            Check(baby.Choose(1,13,17)==Pose.Work,"active computer companion");
            Capture(this,"pet");ShowPanel();Capture(panel,"panel");
            Check(panel.IsVisible && panel.Quit.ActualHeight>=40,"care panel layout");
            Check(panel.Viewport.ScrollableHeight==0,"home fits");
            double food=baby.Food;
            Click(panel.Feed);Check(pose==Pose.Eat && baby.Food>food && !panel.IsVisible,"feed");
            ShowPanel();Click(panel.Play);Check(pose==Pose.Play && baby.Joy>90,"baby rattle");
            ShowPanel();Click(panel.Work);Check(pose==Pose.Work && until-start==1500000,"focus timer");
            long deadline=focusUntil;
            Act(Pose.Love);until=Now-1;Tick();
            Check(pose==Pose.Work && focusUntil==deadline,"petting preserves focus deadline");
            ShowPanel();Check(panel.WorkText.Text=="结束" && panel.Summary.Text.Contains("专注"),"focus countdown");
            Click(panel.Work);Check(focusUntil==0 && pose==Pose.Idle,"cancel focus");
            Act(Pose.Work);focusUntil=Now-1;Tick();
            Check(focusUntil==0 && pose==Pose.Idle && message.Text.Contains("专注结束"),"focus completion");
            ShowPanel();Click(panel.Nap);Check(manualSleep && pose==Pose.Yawn,"yawn before nap");
            until=Now-1;Tick();Check(manualSleep && pose==Pose.Sleep,"manual nap");
            Capture(this,"nap");
            ShowPanel();Click(panel.Nap);Check(!manualSleep && pose==Pose.Love,"wake");
            ShowPanel();Settings();Click(Control("大小"));Click(Control("自由漫游"));SwitchPage(false);Click(panel.Quiet);
            Check(baby.Scale==3 && !baby.Roam && baby.Quiet && bubble.Visibility==Visibility.Hidden,"change size, roam, bubbles");
            var restored=Life.Read(savePath);
            Check(restored.Scale==3 && restored.Quiet && !restored.Roam && restored.HomeLeft==anchor,"restore preferences");
            restored.Advance(DateTime.UtcNow.AddHours(2));
            Check(restored.Food<baby.Food-29 && restored.Joy<baby.Joy-15,"elapsed care decay");
            Click(panel.HidePet);Check(!IsVisible && !timer.IsEnabled,"hide and pause");
            Restore();Check(IsVisible && timer.IsEnabled,"restore");
            ChangeSize(4);double bottom=Top+Height;ChangeSize(baby.Scale-1);
            Check(sprite.Width==244 && Math.Abs(Top+Height-bottom)<1 && Life.Read(savePath).Scale==3,"shrink by one and preserve base position");
            ChangeSize(0);Check(baby.Scale==1,"minimum wheel size");ChangeSize(3);
            ShowPanel();Click(panel.Tools);Capture(panel,"tools");
            Check(panel.ToolsView.IsVisible && panel.Back.TranslatePoint(new Point(0,panel.Back.ActualHeight),panel).Y < panel.Height-13,"tools layout");
            Check(baby.CompletedMinutes==25 && baby.WaterMinutes==0 && baby.StretchMinutes==0,"complete one session and no default reminders");
            panel.Minutes.Text="0";Click(panel.RunFocus);Check(focusUntil==0 && panel.IsVisible,"reject zero duration");
            panel.Minutes.Text="120";Click(panel.RunFocus);ShowPanel();Click(panel.Tools);
            Check(focusUntil>Now && panel.Summary.Text.Contains("120:00"),"two-hour countdown");
            Click(panel.RunFocus);Check(paused>7198000 && focusUntil==0,"pause focus");
            Click(panel.RunFocus);Check(paused==0 && focusUntil>Now,"resume focus");
            Click(panel.StopFocus);Check(focusUntil==0 && baby.CompletedMinutes==25,"no credit on cancellation");
            baby.FocusDay=DateTime.Today.AddDays(-1);panel.Minutes.Text="15";Click(panel.RunFocus);HideBaby();
            focusUntil=Now-1;CheckReminders(DateTime.UtcNow);
            Check(!IsVisible && baby.CompletedMinutes==15 && baby.FocusDay==DateTime.Today,"hidden completion and daily rollover");
            Restore();ShowPanel();Click(panel.Tools);
            panel.Note.Text="  ";Click(panel.SetNotice);Check(baby.Due==null,"reject blank reminder");
            panel.Note.Text="五分钟后回电话";panel.Delay.Text="5";Click(panel.SetNotice);
            Check(Life.Read(savePath).Due==baby.Due && baby.Due>DateTime.UtcNow,"one-time reminder persisted");
            Click(panel.SetNotice);Check(!baby.Due.HasValue && !panel.Note.IsReadOnly,"cancel reminder");
            panel.Note.Text="记得回电话";panel.Delay.Text="5";Click(panel.SetNotice);
            Click(panel.Water);Click(panel.Stretch);Click(panel.Stretch);
            Check(baby.WaterMinutes==30 && baby.StretchMinutes==45,"separate recurring intervals");
            Capture(panel,"scheduled");HideBaby();
            var later=DateTime.UtcNow.AddMinutes(6);CheckReminders(later);
            Check(baby.Due==null && baby.Note=="" && feedback=="记得回电话" && reminderTimer.IsEnabled,"deliver one-time reminder while hidden");
            later=later.AddMinutes(25);CheckReminders(later);
            Check(baby.WaterDue==later.AddMinutes(30) && feedback.Contains("喝口水"),"reschedule water reminder");
            later=later.AddMinutes(15);CheckReminders(later);
            Check(baby.StretchDue==later.AddMinutes(45) && feedback.Contains("起来活动"),"reschedule stretch reminder");
            Restore();ShowPanel();Click(panel.Tools);
            for (int count=0;count<4;count++) Click(panel.Water);
            Check(Life.Read(savePath).WaterMinutes==0,"disable recurring reminder");
            Click(panel.Back);Check(panel.HomeView.IsVisible && panel.Feed.IsVisible,"return to care panel");panel.Hide();
            SetPose(Pose.Walk,3200);start-=1700;Animate();Check(Math.Abs(walkFrom-Left)>5,"walk across desktop");
            Left=-50000; Top=-50000; ClampLocation();Check(Area().Contains(new Point(Left,Top)),"off-screen recovery");
            timer.Stop();reminderTimer.Stop();baby.Quiet=false;SetPose(Pose.Idle,7000);ShowPanel();
            Check(panel.Tabs.Children.Count==4,"four navigation tabs");
            double rootTop=panel.Top,rootHeight=panel.Height;
            Click(panel.Quit);Check(confirmExit && IsVisible,"exit needs second click");GoBack();Check(!confirmExit && panel.IsVisible,"escape cancels exit");
            Click(panel.Pin);Check(pinned && panel.Topmost,"pin panel");Click(panel.Pin);Check(!pinned && !panel.Topmost,"unpin panel");
            Click(panel.Avatar);Click(panel.Back);Check(panel.HomeView.IsVisible,"avatar opens wardrobe with return");
            Click((Button)panel.Tabs.Children[1]);PageShot("utilities");
            Check(panel.Top==rootTop && panel.Height==rootHeight,"stable tools tab");
            Check(panel.Viewport.ScrollableHeight==0,"tools fit");
            Click(Control("专注提醒"));Click(panel.Back);Check(panel.NavBar.IsVisible && tab==1,"focus returns to tools");
            Click((Button)panel.Tabs.Children[3]);PageShot("settings");
            Check(panel.Top==rootTop && panel.Height==rootHeight,"stable settings tab");
            Check(panel.Viewport.ScrollableHeight==0,"settings fit");
            Click(Control("鼠标穿透"));Check(passItem.Checked && !AllowDrop && (WindowStyleBits(Handle,-20)&32)!=0,"click-through enabled");
            ApplyPassThrough(false);Check(AllowDrop && !passItem.Checked && (WindowStyleBits(Handle,-20)&32)==0,"click-through restored");
            Greetings();PageShot("greetings");Audio();PageShot("audio");Sound(0,true);Check(panel.Hint.Text.Contains("先选择"),"missing audio handled");
            var day=DateTime.Today;var birth=new DateTime(2024,1,31);
            Check(Months(birth,birth.AddMonths(1))==1 && Milestone(birth,birth.AddMonths(1)).Contains("满月") && Milestone(birth,birth.AddDays(99)).Contains("100") && Milestone(birth,birth.AddYears(1)).Contains("周岁"),"family milestones and short months");
            for(int index=0;index<5;index++)
            {
                var time=day.Add(TimeSpan.Parse(baby.Times[index]));CareTick(time);
                Check(message.Text==baby.Messages[index],"greeting "+index);message.Text="";CareTick(time);Check(message.Text=="","no duplicate "+index);
            }
            baby.Quiet=true;CareTick(day.AddDays(1).AddHours(9));baby.Quiet=false;
            Check(message.Text=="","quiet suppresses greetings");
            HideBaby();CareTick(day.AddDays(1).AddHours(9));Check(message.Text=="","hidden suppresses greetings");
            Restore();timer.Stop();ShowPanel();Click((Button)panel.Tabs.Children[2]);PageShot("growth");
            Check(panel.NavBar.IsVisible && panel.Height==rootHeight,"stable growth tab");
            Check(panel.Viewport.ScrollableHeight==0,"growth fits");
            Click(Control("设置宝宝生日"));PageShot("birthday");var birthBox=panel.Page.Children.OfType<TextBox>().Single();birthBox.Text="2999-12-31";Click(Control("保存生日"));Check(baby.Birthday==null,"future birthday rejected");
            var calendar=panel.Page.Children.OfType<Calendar>().Single();calendar.SelectedDate=birth;Check(birthBox.Text=="2024-01-31","calendar populates date");
            Check(calendar.BlackoutDates.Contains(DateTime.Today.AddDays(1)) && panel.Viewport.ScrollableHeight==0,"calendar fits and future dates disabled");
            birthBox.Text="2024-02-01";Check(calendar.SelectedDate==birth.AddDays(1),"typed date updates calendar");birthBox.Text="2024-01-31";
            Click(Control("保存生日"));Check(baby.Birthday==birth && panel.NavBar.IsVisible,"birthday saved");PageShot("milestones");
            Click(Control("录音"));GoBack();Check(tab==2 && panel.NavBar.IsVisible,"audio returns to growth");
            Wardrobe();PageShot("wardrobe");
            for(int index=0;index<8;index++)
            {
                long before=Now;baby.Suit=index;LoadOutfit();
                byte[] pixels=new byte[320*320*4];frames[0,0].CopyPixels(pixels,1280,0);
                Check(pixels[3]==0 && pixels[4*(140*320+160)+3]==255 && frames.Cast<BitmapSource>().All(frame=>frame.IsFrozen),$"outfit {index}, 108 frames, {Now-before}ms");
                WriteImage(frames[0,0],Local($"suit{index}.png"),false);
                await Task.Delay(35);
            }
            Clips();SetListener(true);KeepClip("样例");KeepClip("样例");Click(Control("收藏"));
            for(int index=0;index<52;index++)KeepClip("模拟文字 "+index);
            Check(history.Count==50 && favorites.SetEquals(["样例"]) && history.Contains("样例"),"clipboard bounded and pinned");
            var clipData=new DataObject();clipData.SetData("CanIncludeInClipboardHistory",new MemoryStream(BitConverter.GetBytes(0)));
            Check(!CanRemember(clipData),"private clipboard excluded");clipData.SetData("CanIncludeInClipboardHistory",new MemoryStream(BitConverter.GetBytes(1)));
            Check(CanRemember(clipData),"permitted clipboard allowed");
            panel.Page.Children.OfType<TextBox>().Single().Text="样例";PageShot("clips");
            var list=panel.Page.Children.OfType<ListBox>().Single();Check(list.Items.Count==1,"clipboard search");SetListener(false);
            Check(history.Count==0 && favorites.Count==0 && list.Items.Count==0,"clipboard switched off and cleared");
            Check(ParseStamp("0")==ParseStamp("1970-01-01 08:00") && ParseStamp("1700000000")==ParseStamp("1700000000000") && ParseStamp("1970-01-01 08:00:00.123").ToUnixTimeMilliseconds()==123,"timestamps Beijing seconds and milliseconds");
            OpenDrop(new DataObject(DataFormats.UnicodeText,"1700000000000"));PageShot("timestamp");Check(panel.Heading.Text.Contains("时间戳"),"dropped timestamp routing");
            var stampInput=panel.Page.Children.OfType<TextBox>().Single();stampInput.Text="0";Check(!Control("复制全部").IsEnabled,"stale timestamp actions disabled");Click(Control("自动转换"));Check(Control("复制全部").IsEnabled,"converted time actions enabled");
            Performance();await Task.Delay(400);live!();PageShot("performance");
            var stats=string.Join(" ",panel.Page.Children.OfType<TextBlock>().Select(item=>item.Text));
            Check(stats.Contains("CPU") && stats.Contains("内存") && stats.Contains("KB/s") && stats.Contains("可用"),"cpu ram network disk sampled");
            Journal(day);panel.Page.Children.OfType<TextBox>().First().Text="完成桌宠验收";Journal(day.AddDays(-1));
            Check(ReadDay(day)=="完成桌宠验收" && ReadDay(day.AddDays(-1))=="","daily autosave and day isolation");Projects();PageShot("projects");
            GoBack();Check(journalDay==day.AddDays(-1) && panel.Heading.Text=="每日工作记录","project settings preserve journal day");
            if(Environment.GetEnvironmentVariable("PET_VERIFY_LOCAL_WC") is string repo)
            {
                baby.Projects.Add(repo);baby.Author="petcheck";await SyncDay(day,true);await SyncDay(day,true);
                string report=Report(day,ReadDay(day));
                Check(report.Contains("桌宠验收") && report.Contains("中文日报验证") && !report.Contains("otherpet") && ReadDay(day,"svn").Split('\n').Length==1,"SVN author, repeated sync and report: "+panel.Hint.Text);
                baby.Author="";await SyncDay(day,true);Check(ReadDay(day,"svn").Contains("otherpet"),"SVN all authors");
                baby.Projects.Clear();
            }
            Journal(day);PageShot("journal");
            string[] photos=[Local("suit0.png"),Local("suit1.png")];ImportPhotos(photos);ImportPhotos(photos);PageShot("album");
            Check(baby.Album.Count==2,"album import and deduplication");Browse(baby.Album,0,"成长相册");PageShot("photo");Click(Control("开心"));
            Check(baby.Album[0].Mood==0 && FaceFor(0).PixelWidth==450,"custom expression");
            await InBackground(()=>CreateGif(baby.Album,Local("album.gif")));using(var file=File.OpenRead(Local("album.gif")))
            {
                var gif=new GifBitmapDecoder(file,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
                Check(gif.Frames.Count==2 && gif.Frames[0].PixelHeight==480,"two photo GIF");
                Check(gif.Frames.All(frame=>((BitmapMetadata)frame.Metadata).GetQuery("/grctlext/Delay") is ushort delay && delay==160),"GIF delay 1.6s");
            }
            OpenDrop(new DataObject(DataFormats.FileDrop,photos));PageShot("files");Check(panel.Heading.Text=="文件助手","dropped photo routing");
            Store(photos);Store(photos);PageShot("shelf");Check(baby.Shelf.Count==2,"file shelf deduplication");
            CopyBatch(photos,folder,"照片");Check(File.ReadAllBytes(Local("照片-002.png")).SequenceEqual(File.ReadAllBytes(photos[1])),"renamed photo copy");
            bool protectedOriginal=false;
            try{WriteImage(frames[0,0],photos[0],true);}catch(IOException){protectedOriginal=true;}
            Check(protectedOriginal && File.ReadAllBytes(Local("照片-001.png")).SequenceEqual(File.ReadAllBytes(photos[0])),"refuse overwrite");
            ZipFiles(photos,Local("archive.zip"));using(var archive=ZipFile.OpenRead(Local("archive.zip")))Check(archive.Entries.Count==2 && archive.Entries.All(item=>item.Length>0),"ZIP creation");
            WriteImage(ReadPhoto(photos[0],120),Local("resized.jpg"),true);
            Check(ReadPhoto(Local("resized.jpg"),0).PixelWidth==120 && ReadPhoto(photos[0],0).PixelWidth==320,"JPEG resize preserves original");
            ProcessText("{\"宝宝\":1}");Click(Control("整理 JSON"));PageShot("text");Click(Control("压缩 JSON"));
            Click(Control("提取异常"));Click(Control("转换时间"));GoBack();Check(panel.Heading.Text=="文本助手","text draft returns from conversion");
            Check(panel.Page.Children.OfType<TextBox>().Single().Text=="{\"宝宝\":1}" && LogLines(["ok","异常","Error"])=="异常"+Environment.NewLine+"Error","JSON and log processing");
            panel.Hide();
        }
        catch(Exception error)
        {
            File.AppendAllText(log,error.ToString());
            Application.Current.Shutdown(2);
            return;
        }
        Close();
    }
}
