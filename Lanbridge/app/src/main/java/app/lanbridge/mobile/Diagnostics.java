package app.lanbridge.mobile;

import android.content.Context;
import android.net.*;
import android.os.Build;
import android.os.SystemClock;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import javax.net.ssl.SSLException;

/** Private, bounded event log. Never pass a URL, a profile field or raw error text to event(). */
final class Diagnostics {
    private Diagnostics() {}
    private static final int LIMIT=128*1024;
    private static final AtomicInteger lost=new AtomicInteger();
    private static final ThreadPoolExecutor io=new ThreadPoolExecutor(1,1,0,TimeUnit.SECONDS,
            new ArrayBlockingQueue<>(256),r->new Thread(r,"diagnostic-writer"));
    private static final String start=UUID.randomUUID().toString().substring(0,8);
    private static volatile File dir;
    private static volatile int session;
    private static String previous="";
    private static long last;
    private static int repeats;
    private static File current(){return new File(dir,"events.txt");}
    private static File prior(){return new File(dir,"events.1.txt");}
    static synchronized void init(Context context) {
        if(dir!=null)return;
        try {
            dir=new File(context.getApplicationContext().getNoBackupFilesDir(),"diagnostics");
            event("app.start","v="+BuildConfig.VERSION_NAME+" api="+Build.VERSION.SDK_INT
                    +" bits="+(android.os.Process.is64Bit()?64:32));
        } catch(RuntimeException ignored){lost.incrementAndGet();}
    }
    static long now(){return SystemClock.elapsedRealtime();}
    static String took(long begin){return "ms="+(now()-begin);}
    static synchronized void begin(String mode) {
        session++;
        event("vpn.start","mode="+safeMode(mode));
    }
    static String safeMode(String mode) {
        return "direct".equals(mode)?"direct":"global".equals(mode)?"global":"rule".equals(mode)?"rule":"other";
    }
    static void event(String code,String fields) {
        if(dir==null)return;
        String line=Instant.now()+" t="+now()+" run="+start+"."+session+" "+code+" "+fields;
        try { io.execute(()->write(line)); }
        catch(RejectedExecutionException ignored){lost.incrementAndGet();}
    }
    private static void write(String line) {
        int missed=lost.getAndSet(0);
        try {
            if(!dir.isDirectory() && !dir.mkdirs())throw new IOException();
            byte[] b=(line+(missed==0?"":" log_dropped="+missed)+"\n").getBytes(StandardCharsets.UTF_8);
            if(current().length()+b.length>LIMIT)
                Files.move(current().toPath(),prior().toPath(),StandardCopyOption.REPLACE_EXISTING);
            try(FileOutputStream f=new FileOutputStream(current(),true)){f.write(b);}
        }catch(IOException | RuntimeException ignored){lost.addAndGet(missed+1);}
    }
    // Call only from a worker. Serialize inspection and removal with all preceding writes.
    static String read() throws Exception {
        flush();
        return io.submit(()->{
            if(dir==null || lost.get()!=0)throw new IOException();
            StringBuilder result=new StringBuilder();
            for(File f:new File[]{prior(),current()}) if(f.isFile())
                result.append(new String(Profiles.read(new FileInputStream(f),LIMIT),StandardCharsets.UTF_8));
            return result.toString();
        }).get(5,TimeUnit.SECONDS);
    }
    static void clear() throws Exception {
        Future<Boolean> cleared;
        synchronized(Diagnostics.class) {
            repeats=0;previous="";
            cleared=io.submit(()->{
                if(dir==null)throw new IOException();
                Files.deleteIfExists(prior().toPath());Files.deleteIfExists(current().toPath());
                lost.set(0);return true;
            });
        }
        cleared.get(5,TimeUnit.SECONDS);
    }
    static void fail(String stage,Throwable e,long begin) {
        String reason="OTHER";
        for(int n=0;n<8 && e!=null;n++,e=e.getCause()){
            if(e instanceof UnknownHostException){reason="DNS";break;}
            if(e instanceof SocketTimeoutException || e instanceof TimeoutException){reason="TIMEOUT";break;}
            if(e instanceof NoRouteToHostException){reason="NO_ROUTE";break;}
            if(e instanceof ConnectException){reason="CONNECT";break;}
            if(e instanceof SSLException){reason="TLS";break;}
            if(e instanceof SecurityException){reason="PERMISSION";break;}
            if(e instanceof FileNotFoundException){reason="FILE";break;}
            if(e instanceof LinkageError){reason="NATIVE";break;}
            if(e instanceof Profiles.Problem)reason="REJECTED";
            else if(e instanceof IOException)reason="IO";
        }
        event("error_msg","stage="+stage+" reason="+reason+" "+took(begin));
    }
    // Drain the core continuously, even when the writer queue is full. Retain only fixed categories.
    static void drain(InputStream stream,boolean check){
        try(Reader r=new InputStreamReader(stream,StandardCharsets.UTF_8)) {
            char[] b=new char[2048];
            StringBuilder line=new StringBuilder();
            int n;
            while((n=r.read(b))>0) for(int j=0;j<n;j++){
                if(b[j]=='\n'){classify(line.toString(),check);line.setLength(0);}
                else if(line.length()<4096)line.append(b[j]);
            }
            if(line.length()>0)classify(line.toString(),check);
        }catch(IOException ignored){}finally{flush();}
    }
    private static void classify(String raw,boolean check) {
        String s=raw.toLowerCase(Locale.ROOT);
        boolean tcp=s.contains("[tcp]"),udp=s.contains("[udp]");
        if(!(s.contains("level=warning") || s.contains("level=error") || s.contains("level=fatal")
                || s.contains("error:") || s.contains("configuration file test failed")))return;
        String stage=check?"validate":tcp?"tcp":udp?"udp":s.contains("provider")?"provider":"core";
        int at=s.indexOf(" error: ");
        if(at>=0)s=s.substring(at+8);
        String reason;
        if(s.contains("http need auth") || s.contains("proxy authentication required"))reason="PROXY_AUTH";
        else if(s.contains("connection refused"))reason="REFUSED";
        else if(s.contains("network is unreachable") || s.contains("no route to host"))reason="NO_ROUTE";
        else if(s.contains("no such host") || s.contains("dns resolve") || s.contains("dns lookup") || s.contains("all dns requests failed"))reason="DNS";
        else if(s.contains("x509:"))reason="CERTIFICATE";
        else if(s.contains("tls:") || s.contains("handshake failure"))reason="TLS";
        else if(s.contains("timeout") || s.contains("deadline exceeded"))reason="TIMEOUT";
        else if(s.contains("connection reset") || s.contains("broken pipe"))reason="RESET";
        else if(s.contains("eof"))reason="EOF";
        else if(s.contains("address already in use"))reason="PORT_BUSY";
        else if(s.contains("authentication failed"))reason="AUTH";
        else if(s.contains("no space left"))reason="STORAGE";
        else reason="OTHER";
        warning("stage="+stage+" reason="+reason);
    }
    private static synchronized void warning(String fields){
        long t=now();
        if(fields.equals(previous) && t-last<3000){repeats++;return;}
        flush();previous=fields;last=t;event("error_msg",fields);
    }
    static synchronized void flush(){
        if(repeats>0)event("error_msg",previous+" additional="+repeats);
        repeats=0;previous="";
    }
    static final class NetworkWatch extends ConnectivityManager.NetworkCallback {
        private ConnectivityManager cm;
        private String prior="";
        // The default network may remain VPN while every physical link is down.
        private final ConnectivityManager.NetworkCallback links=new ConnectivityManager.NetworkCallback(){
            private final java.util.Map<Network,String> seen=new java.util.HashMap<>();
            @Override public synchronized void onCapabilitiesChanged(Network n,NetworkCapabilities c){
                String value=info(c);
                if(!value.equals(seen.put(n,value)))event("net.link",value+" count="+seen.size());
            }
            @Override public synchronized void onLost(Network n){
                String value=seen.remove(n);
                event("net.link_lost",(value==null?"":value+" ")+"count="+seen.size());
            }
        };
        void start(Context c){
            try{
                cm=c.getSystemService(ConnectivityManager.class);
                cm.registerDefaultNetworkCallback(this);
                NetworkRequest request=new NetworkRequest.Builder()
                        .addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                        .addCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN).build();
                cm.registerNetworkCallback(request,links);
                Network active=cm.getActiveNetwork();
                if(active==null)event("net.none","at=start");
                else note(cm.getNetworkCapabilities(active));
            }catch(RuntimeException ignored){event("error_msg","stage=network_monitor reason=START");}
        }
        private synchronized void note(NetworkCapabilities c){
            if(c==null)return;
            String f=info(c);
            if(!f.equals(prior)){event("net.default",f);prior=f;}
        }
        private static String info(NetworkCapabilities c){
            String t=c.hasTransport(NetworkCapabilities.TRANSPORT_VPN)?"vpn":
                    c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)?"wifi":
                    c.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)?"cellular":
                    c.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)?"ethernet":"other";
            return "transport="+t+" validated="+c.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED)
                    +" metered="+!c.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
                    +" portal="+c.hasCapability(NetworkCapabilities.NET_CAPABILITY_CAPTIVE_PORTAL);
        }
        @Override public void onCapabilitiesChanged(Network n,NetworkCapabilities c){note(c);}
        @Override public synchronized void onLost(Network n){prior="";event("net.lost","default");}
        void stop(){
            try{if(cm!=null)cm.unregisterNetworkCallback(links);}
            catch(RuntimeException ignored){event("error_msg","stage=link_monitor reason=STOP");}
            try{if(cm!=null)cm.unregisterNetworkCallback(this);}
            catch(RuntimeException ignored){event("error_msg","stage=network_monitor reason=STOP");}
        }
    }
}
