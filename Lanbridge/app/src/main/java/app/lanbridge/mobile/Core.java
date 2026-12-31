package app.lanbridge.mobile;

import android.net.LocalSocket;
import android.net.LocalSocketAddress;
import android.net.Uri;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import org.json.*;

final class Core {
    private final String path;
    private final java.util.Map<String,Integer> order=new java.util.HashMap<>();
    Core(File socket,JSONArray groups) {
        path=socket.getAbsolutePath();
        if (groups!=null) for(int i=0;i<groups.length();i++){
            JSONObject group=groups.optJSONObject(i);
            if(group!=null) order.put(group.optString("name"),i);
        }
    }
    int groupPosition(String name) { return order.getOrDefault(name,Integer.MAX_VALUE); }
    // HTTP/1.0 over a UNIX socket inside the app-private directory. No public controller port.
    JSONObject call(String method,String endpoint,JSONObject body) throws Exception {
        long begin=Diagnostics.now();
        String op=endpoint.contains("/delay?")?"delay":endpoint.startsWith("/proxies/")?"select":
                endpoint.equals("/proxies")?"groups":"config";
        try (LocalSocket local=new LocalSocket()) {
            local.connect(new LocalSocketAddress(path,LocalSocketAddress.Namespace.FILESYSTEM));
            local.setSoTimeout(8500);
            byte[] data=body==null?new byte[0]:body.toString().getBytes(StandardCharsets.UTF_8);
            String req=method+" "+endpoint+" HTTP/1.0\r\nHost: localhost\r\nConnection: close\r\n"
                    +"Content-Type: application/json\r\nContent-Length: "+data.length+"\r\n\r\n";
            OutputStream out=local.getOutputStream();
            out.write(req.getBytes(StandardCharsets.US_ASCII));
            out.write(data);
            out.flush();
            String reply=new String(Profiles.read(local.getInputStream(),12*1024*1024),StandardCharsets.UTF_8);
            int pos=reply.indexOf("\r\n\r\n");
            if (pos>=12 && reply.startsWith("HTTP/1.") && reply.substring(9,12).matches("[0-9]{3}"))
                Diagnostics.event("control."+op,"http="+reply.substring(9,12)+" "+Diagnostics.took(begin));
            if (pos<0 || !reply.startsWith("HTTP/1.") || reply.charAt(9)!='2')
                throw new Profiles.Problem("内核未接受操作，请刷新后重试。");
            String value=reply.substring(pos+4).trim();
            return value.isEmpty()?new JSONObject():new JSONObject(value);
        }catch(Exception e){Diagnostics.fail("control."+op,e,begin);throw e;}
    }
    JSONObject proxies() throws Exception { return call("GET","/proxies",null).getJSONObject("proxies"); }
    void select(String group,String node) throws Exception {
        call("PUT","/proxies/"+Uri.encode(group),new JSONObject().put("name",node));
    }
    void mode(String value) throws Exception {
        call("PATCH","/configs",new JSONObject().put("mode",value));
        if (!value.equalsIgnoreCase(call("GET","/configs",null).getString("mode")))
            throw new Profiles.Problem("当前模式未生效。");
    }
    int latency(String name) throws Exception {
        String url=Uri.encode("https://www.gstatic.com/generate_204");
        return call("GET","/proxies/"+Uri.encode(name)+"/delay?timeout=5000&url="+url,null).getInt("delay");
    }
    static int freePort() throws IOException {
        InetAddress loop=InetAddress.getByName("127.0.0.1");
        try (ServerSocket tcp=new ServerSocket(0,1,loop);
             DatagramSocket udp=new DatagramSocket(tcp.getLocalPort(),loop)) {
            return tcp.getLocalPort();
        }
    }
    static boolean authenticate(int port,String key) throws IOException {
        try(Socket s=new Socket()) {
            s.connect(new InetSocketAddress("127.0.0.1",port),900);
            s.setSoTimeout(1300);
            OutputStream out=s.getOutputStream();
            InputStream in=s.getInputStream();
            out.write(new byte[]{5,1,2});
            if (in.read()!=5 || in.read()!=2) return false;
            out.write(new byte[]{1,3,'v','p','n',(byte)key.length()});
            out.write(key.getBytes(StandardCharsets.US_ASCII));
            return in.read()==1 && in.read()==0;
        }
    }
}
