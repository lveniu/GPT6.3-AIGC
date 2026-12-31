package app.lanbridge.mobile;

import android.app.*;
import android.content.*;
import android.net.VpnService;
import android.os.*;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.concurrent.*;
import hev.htproxy.TProxyService;

public final class Tunnel extends VpnService {
    static final String END="app.lanbridge.mobile.END";
    static final int IDLE=0, STARTING=1, RUNNING=2, STOPPING=3;
    static volatile int state=IDLE;
    static volatile String error="";
    static volatile Core api;
    static volatile long up,down,since;
    private static final String CHANNEL="vpn";
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private volatile boolean cancel;
    private ParcelFileDescriptor vpn;
    private java.lang.Process process;
    private boolean bridge;
    private File bridgeFile, socket;
    private Notification notice(String text) {
        int flags=PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE;
        PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class),flags);
        PendingIntent stop=PendingIntent.getService(this,1,new Intent(this,Tunnel.class).setAction(END),flags);
        return new Notification.Builder(this,CHANNEL).setSmallIcon(R.drawable.ic_vpn)
            .setContentTitle("岚桥").setContentText(text).setContentIntent(open)
            .setOnlyAlertOnce(true).setOngoing(true).setCategory(Notification.CATEGORY_SERVICE)
            .addAction(new Notification.Action.Builder(null,"断开",stop).build()).build();
    }
    @Override public int onStartCommand(Intent intent,int flags,int startId) {
        Diagnostics.init(this);
        if (intent==null || END.equals(intent.getAction())) {
            Diagnostics.event("vpn.stop_request","state="+state);
            cancel=true;
            if (state==IDLE) stopSelf();
            else state=STOPPING;
            return START_NOT_STICKY;
        }
        if (state!=IDLE) return START_NOT_STICKY;
        Diagnostics.begin(new Profiles(this).mode());
        cancel=false; state=STARTING; error=""; up=down=0;
        NotificationManager nm=getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(CHANNEL,"VPN 连接状态",NotificationManager.IMPORTANCE_LOW));
        try {
            startForeground(1,notice("正在启动 VPN…"));
            worker.execute(this::run);
        } catch(RuntimeException e) {
            Diagnostics.event("error_msg","stage=foreground reason=START");
            error="系统未允许 VPN 前台服务，请重新授权。"; state=IDLE; stopSelf();
        }
        return START_NOT_STICKY;
    }
    private void run() {
        long begin=Diagnostics.now(), sample=begin;
        Diagnostics.NetworkWatch watch=new Diagnostics.NetworkWatch();
        String stage="runtime";
        try {
            watch.start(this);
            Profiles profiles=new Profiles(this);
            String id=profiles.active();
            File d=profiles.dir(id);
            JSONObject cfg=profiles.runtime(id);
            int port=Core.freePort();
            String key=Profiles.token();
            socket=new File(d,"ctl.sock");
            Core core=new Core(socket,cfg.optJSONArray("proxy-groups"));
            cfg.put("external-controller-unix",socket.getAbsolutePath()).put("socks-port",port)
                .put("authentication",new JSONArray().put("vpn:"+key));
            stage="launch";
            process=profiles.launch(d,cfg,false);
            Diagnostics.event("core.spawn",Diagnostics.took(begin));
            stage="control";
            long deadline=SystemClock.elapsedRealtime()+45000;
            while (!cancel) {
                if (!process.isAlive()) throw new Profiles.Problem("内核已退出，请检查配置和远程规则集。");
                if (SystemClock.elapsedRealtime()>deadline)
                    throw new Profiles.Problem("内核启动超时，请检查网络、节点和规则集。");
                try {
                    if (socket.exists() && core.call("GET","/configs",null).optInt("socks-port")==port
                            && Core.authenticate(port,key)) break;
                } catch(IOException ignored) { /* control socket may still be starting */ }
                Thread.sleep(180);
            }
            if (cancel) return;
            Diagnostics.event("core.authenticated",Diagnostics.took(begin));
            stage="vpn_permission";
            // The local DNS mapper passes original hostnames to Mihomo for domain rules.
            String yaml="tunnel:\n  mtu: 1500\n  ipv4: 198.18.0.1\n"
                    +"socks5:\n  port: "+port+"\n  address: 127.0.0.1\n  udp: 'udp'\n"
                    +"  username: 'vpn'\n  password: '"+key+"'\n"
                    +"mapdns:\n  address: 198.18.0.2\n  port: 53\n  network: 198.19.0.0\n"
                    +"  netmask: 255.255.0.0\n  cache-size: 8192\n"
                    +"misc:\n  log-level: error\n  max-session-count: 1024\n";
            bridgeFile=new File(d,"tunnel.yaml");
            Files.write(bridgeFile.toPath(),yaml.getBytes(StandardCharsets.UTF_8));
            if (prepare(this)!=null) throw new Profiles.Problem("需要系统 VPN 权限，请重新连接。");
            Builder builder=new Builder().setSession("岚桥").setMtu(1500)
                    .addAddress("198.18.0.1",30).addRoute("0.0.0.0",0)
                    .addDnsServer("198.18.0.2").addDisallowedApplication(getPackageName())
                    .setBlocking(false)
                    .setConfigureIntent(PendingIntent.getActivity(this,0,new Intent(this,MainActivity.class),
                            PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT));
            // Android 8 and 9 always use the underlying network's metering policy.
            if (Build.VERSION.SDK_INT>=29) builder.setMetered(false);
            stage="establish";
            vpn=builder.establish();
            if (vpn==null) throw new Profiles.Problem("VPN 授权已失效，请重新连接。");
            Diagnostics.event("vpn.established",Diagnostics.took(begin));
            stage="bridge";
            bridge=TProxyService.TProxyStartService(bridgeFile.getPath(),vpn.getFd());
            Thread.sleep(320);
            if (!bridge || !TProxyService.TProxyIsRunning() || !process.isAlive())
                throw new Profiles.Problem("无法建立 VPN 数据通道。");
            Files.deleteIfExists(bridgeFile.toPath());
            if (cancel) return;
            api=core; since=SystemClock.elapsedRealtime(); sample=since; state=RUNNING;
            stage="running";
            Diagnostics.event("vpn.local_ready",Diagnostics.took(begin));
            getSystemService(NotificationManager.class).notify(1,notice("VPN 已连接 · "+profiles.name(id)));
            while (!cancel) {
                if (!process.isAlive() || !TProxyService.TProxyIsRunning()) {
                    if(process.isAlive())stage="bridge_stopped";
                    throw new Profiles.Problem("代理服务已停止，VPN 已断开。");
                }
                long[] stats=TProxyService.TProxyGetStats();
                up=stats[1]; down=stats[3];
                if(Diagnostics.now()-sample>=30000) {
                    sample=Diagnostics.now();
                    Diagnostics.flush();
                    Diagnostics.event("vpn.traffic","tx="+up+" rx="+down+" "+Diagnostics.took(since));
                }
                Thread.sleep(400);
            }
        } catch (LinkageError e) {
            Diagnostics.fail(stage,e,begin);
            error="设备无法加载隧道组件，请检查系统版本和处理器架构。";
        } catch (Exception e) {
            if (!cancel) {
                if(process!=null && !process.isAlive())
                    Diagnostics.event("error_msg","stage="+stage+" reason=CORE_EXIT exit="+process.exitValue()+" "+Diagnostics.took(begin));
                else if(stage.equals("bridge_stopped"))
                    Diagnostics.event("error_msg","stage="+stage+" reason=BRIDGE_STOP");
                else Diagnostics.fail(stage,e,begin);
                error=Profiles.message(e);
            }
        } finally {
            watch.stop();
            Diagnostics.flush();
            Diagnostics.event("vpn.stopping","stage="+stage+" cancel="+cancel+" tx="+up+" rx="+down+" "+Diagnostics.took(begin));
            api=null;
            if (bridge) { TProxyService.TProxyStopService(); bridge=false; }
            if (vpn!=null) { try { vpn.close(); Diagnostics.event("vpn.closed",""); } catch (IOException e) {Diagnostics.fail("close",e,begin);} vpn=null; }
            if (process!=null) {
                process.destroy();
                try { process.waitFor(1200,TimeUnit.MILLISECONDS); } catch(InterruptedException ignored) {}
                if (process.isAlive()) process.destroyForcibly();
                process=null;
            }
            try {
                if (socket!=null) Files.deleteIfExists(socket.toPath());
                if (bridgeFile!=null) Files.deleteIfExists(bridgeFile.toPath());
            } catch (IOException ignored) {}
            new Handler(Looper.getMainLooper()).post(()->{
                stopForeground(STOP_FOREGROUND_REMOVE);
                state=IDLE;
                Diagnostics.event("vpn.idle",Diagnostics.took(begin));
                stopSelf();
            });
        }
    }
    @Override public void onRevoke() { Diagnostics.event("vpn.revoked",""); cancel=true; }
    @Override public void onDestroy() {
        cancel=true;
        worker.shutdown();
        super.onDestroy();
    }
}
