package app.lanbridge.mobile;

import android.content.*;
import android.net.Uri;
import android.system.Os;
import android.util.AtomicFile;
import org.json.*;
import org.snakeyaml.engine.v2.api.*;
import org.snakeyaml.engine.v2.schema.CoreSchema;

import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.*;
import java.util.concurrent.TimeUnit;
import javax.net.ssl.HttpsURLConnection;

final class Profiles {
    static final int LIMIT = 4 * 1024 * 1024;
    static final class Problem extends IOException {
        Problem(String message) { super(message); }
    }
    final Context app;
    final SharedPreferences prefs;
    private final File base;
    Profiles(Context c) {
        app = c.getApplicationContext();
        prefs = app.getSharedPreferences("profiles", Context.MODE_PRIVATE);
        base = new File(app.getNoBackupFilesDir(), "profiles");
    }
    static String message(Throwable e) {
        return e instanceof Problem ? e.getMessage() : "操作未完成，请检查网络、配置格式和可用空间。";
    }
    static String token() { return UUID.randomUUID().toString().replace("-", ""); }
    String active() { return prefs.getString("active", ""); }
    String mode() { return prefs.getString("mode","rule"); }
    void mode(String name) { prefs.edit().putString("mode",name).apply(); }
    String name(String id) { return prefs.getString("n."+id, "尚未添加配置"); }
    boolean remote(String id) { return prefs.getBoolean("r."+id,false); }
    long time(String id) { return prefs.getLong("t."+id, 0); }
    List<String> list() {
        List<String> ids = new ArrayList<>();
        for (String key : prefs.getAll().keySet()) if (key.startsWith("n.")) ids.add(key.substring(2));
        ids.sort((a,b)->Long.compare(time(b),time(a)));
        return ids;
    }
    void choose(String id) {
        if (prefs.contains("n."+id)) prefs.edit().putString("active",id).apply();
    }
    File dir(String id) throws Problem {
        if (!id.matches("[0-9a-f]{32}")) throw new Problem("请先添加配置。");
        return new File(base,id);
    }
    void remove(String id) throws Exception {
        File d=dir(id);
        List<String> ids=list();
        ids.remove(id);
        SharedPreferences.Editor edit = prefs.edit().remove("n."+id).remove("r."+id).remove("t."+id);
        if (active().equals(id)) edit.putString("active",ids.isEmpty()?"":ids.get(0));
        if (!edit.commit()) throw new Problem("无法更新配置列表。");
        erase(d);
    }
    private static void erase(File f) throws IOException {
        if (Files.isSymbolicLink(f.toPath())) { Files.deleteIfExists(f.toPath()); return; }
        File[] entries=f.listFiles();
        if (entries!=null) for (File item:entries) erase(item);
        Files.deleteIfExists(f.toPath());
    }
    static byte[] read(InputStream stream,int max) throws IOException {
        if (stream==null) throw new Problem("无法打开文件。");
        try (InputStream in=stream; ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] b = new byte[16384];
            int n;
            while ((n=in.read(b))!=-1) {
                if (out.size()+n>max) throw new Problem("内容过大，配置文件最多支持 4 MB。");
                out.write(b,0,n);
            }
            return out.toByteArray();
        }
    }
    private static String download(String address) throws IOException {
        URL next;
        try { next=new URL(address); }
        catch (Exception e) { throw new Problem("请填写完整的 HTTPS 订阅地址。"); }
        for(int i=0;i<6;i++) {
            if (!"https".equalsIgnoreCase(next.getProtocol()) || next.getHost().isEmpty())
                throw new Problem("订阅和跳转地址均须使用 HTTPS。");
            HttpsURLConnection c=(HttpsURLConnection) next.openConnection(Proxy.NO_PROXY);
            c.setConnectTimeout(12000);
            c.setReadTimeout(20000);
            c.setInstanceFollowRedirects(false);
            c.setUseCaches(false);
            c.setRequestProperty("User-Agent","clash.meta/v1.19.36");
            try {
                int code=c.getResponseCode();
                Diagnostics.event("subscription.response","http="+code+" redirect="+i);
                if (code>=300 && code<400 && c.getHeaderField("Location")!=null) {
                    next=new URL(next,c.getHeaderField("Location"));
                    continue;
                }
                if (code!=200) throw new Problem("订阅服务器返回 HTTP "+code+"，请检查链接或有效期。");
                return new String(read(c.getInputStream(), LIMIT),StandardCharsets.UTF_8);
            } finally { c.disconnect(); }
        }
        throw new Problem("订阅地址跳转次数过多。");
    }
    private static final class Converter {
        final IdentityHashMap<Object,Boolean> stack = new IdentityHashMap<>();
        int nodes,chars;
        Object json(Object v,int depth) throws Exception {
            if (++nodes>180000 || depth>75) throw new Problem("配置过于复杂，请精简后重试。");
            if (v==null) return JSONObject.NULL;
            if (!(v instanceof Map || v instanceof List)) {
                chars+=v.toString().length();
                if (chars>8*LIMIT) throw new Problem("配置展开后过大。");
                return v;
            }
            if (stack.put(v,true)!=null) throw new Problem("配置包含循环引用。");
            try {
                if (v instanceof List) {
                    JSONArray result=new JSONArray();
                    for (Object o:(List<?>)v) result.put(json(o,depth+1));
                    return result;
                }
                Map<?,?> source=(Map<?,?>)v;
                JSONObject result=new JSONObject();
                if (source.containsKey("<<")) {
                    Object merges=source.get("<<");
                    for (Object m:merges instanceof List?(List<?>)merges:Collections.singletonList(merges)) {
                        JSONObject obj=(JSONObject)json(m,depth+1);
                        for (Iterator<String> it=obj.keys();it.hasNext();) {
                            String key=it.next();
                            if (!result.has(key)) result.put(key,obj.get(key));
                        }
                    }
                }
                for (Map.Entry<?,?> e:source.entrySet()) {
                    if ("<<".equals(e.getKey())) continue;
                    String k=String.valueOf(e.getKey());
                    chars+=k.length();
                    result.put(k,json(e.getValue(),depth+1));
                }
                return result;
            } finally { stack.remove(v); }
        }
    }
    static JSONObject parse(String input) throws Exception {
        LoadSettings settings=LoadSettings.builder().setSchema(new CoreSchema())
                .setAllowDuplicateKeys(false).setMaxAliasesForCollections(1000)
                .setCodePointLimit(LIMIT).build();
        JSONObject cfg;
        try {
            Object decoded=new Load(settings).loadFromString(input);
            if (!(decoded instanceof Map)) throw new Problem("需要 Clash YAML 配置。请将订阅格式切换为 Clash 或 Mihomo。");
            cfg=(JSONObject)new Converter().json(decoded,0);
        } catch (Problem e) { throw e; }
        catch (StackOverflowError | Exception e) { throw new Problem("YAML 解析失败，请检查格式、缩进和重复字段。"); }
        JSONArray proxies=cfg.optJSONArray("proxies"), groups=cfg.optJSONArray("proxy-groups");
        JSONObject providers=cfg.optJSONObject("proxy-providers");
        boolean nodes=(proxies!=null && proxies.length()>0) || (providers!=null && providers.length()>0);
        if (!nodes && (groups==null || groups.length()==0) && cfg.optJSONArray("rules")==null)
            throw new Problem("配置中没有节点、代理组或分流规则。");
        if (nodes && (cfg.optJSONArray("rules")==null || cfg.optJSONArray("rules").length()==0)) {
            String group;
            if (groups!=null && groups.length()>0) group=groups.getJSONObject(0).getString("name");
            else {
                group="岚桥 · 节点选择";
                JSONObject auto=new JSONObject().put("name",group).put("type","select").put("include-all",true);
                cfg.put("proxy-groups",new JSONArray().put(auto));
            }
            cfg.put("rules",new JSONArray().put("MATCH,"+group));
        }
        // Android owns the VPN, the local SOCKS port and the controller. Never import listeners.
        for (String k: new String[]{"port","socks-port","mixed-port","redir-port","tproxy-port","tun",
                "tuic-server","ss-config","vmess-config","listeners","tunnels","iptables","ntp",
                "external-controller","external-controller-unix","external-controller-pipe","external-controller-tls",
                "external-controller-cors","external-controller-routing-mark","external-ui","external-ui-name",
                "external-ui-url","external-doh-server","secret","tcp-concurrent-inbound","interface-name",
                "routing-mark","skip-auth-prefixes","authentication","tls","geox-url","lan-allowed-ips",
                "lan-disallowed-ips","global-client-fingerprint"}) cfg.remove(k);
        cfg.put("allow-lan",false).put("bind-address","127.0.0.1").put("geo-auto-update",false)
            .put("find-process-mode","off").put("log-level","warning").put("ipv6",false)
            .put("profile",new JSONObject().put("store-selected",true));
        JSONObject dns=cfg.optJSONObject("dns");
        if (dns==null) { dns=new JSONObject(); cfg.put("dns",dns); }
        dns.remove("listen");
        dns.put("enable",true).put("ipv6",false).put("enhanced-mode","redir-host");
        if (!dns.has("nameserver") || (dns.optJSONArray("nameserver")!=null && dns.optJSONArray("nameserver").length()==0))
            dns.put("nameserver",new JSONArray().put("223.5.5.5").put("1.1.1.1"));
        // Store fetched providers only inside this profile's cache.
        for (String key:new String[]{"proxy-providers","rule-providers"}) {
            JSONObject all=cfg.optJSONObject(key);
            if (all==null) continue;
            int index=0;
            for (Iterator<String> it=all.keys();it.hasNext();) {
                JSONObject provider=all.getJSONObject(it.next());
                String type=provider.optString("type");
                if ("file".equalsIgnoreCase(type))
                    throw new Problem("配置依赖外部本地文件，请改用内联节点或远程规则集。");
                if ("http".equalsIgnoreCase(type))
                    provider.put("path","./providers/"+key+"-"+(++index)+".bin");
            }
        }
        return cfg;
    }
    private void installData(File d, JSONObject cfg) throws Exception {
        String geoip = cfg.optBoolean("geodata-mode",false) ? "geoip.dat" : "geoip.metadb";
        for (String name:new String[]{geoip,"geosite.dat"}) {
            File original=new File(base,name);
            if (!original.exists()) {
                File tmp=new File(base,name+".part");
                try(InputStream in=app.getAssets().open(name); FileOutputStream out=new FileOutputStream(tmp)) {
                    byte[] buffer=new byte[32768]; int n;
                    while((n=in.read(buffer))!=-1) out.write(buffer,0,n);
                }
                Os.rename(tmp.getPath(),original.getPath());
            }
            File target=new File(d,name);
            if(!target.exists()) Files.copy(original.toPath(),target.toPath());
        }
    }
    private JSONObject stored(String id) throws Exception {
        return new JSONObject(new String(new AtomicFile(new File(dir(id),"input.json")).readFully(),StandardCharsets.UTF_8));
    }
    JSONObject runtime(String id) throws Exception {
        JSONObject cfg=stored(id).getJSONObject("config").put("mode",mode());
        installData(dir(id),cfg);
        return cfg;
    }
    void refresh(String id) throws Exception {
        String url=stored(id).getString("url");
        save(name(id),url,null,id);
    }
    void save(String label,String address,Uri file,String old) throws Exception {
        long begin=Diagnostics.now();
        String stage=file==null?"subscription":"file";
        Diagnostics.event("profile.start","source="+stage+" update="+(old!=null));
        try {
            String data=file==null?download(address):
                new String(read(app.getContentResolver().openInputStream(file),LIMIT),StandardCharsets.UTF_8);
            stage="yaml";
            JSONObject cfg=parse(data);
            Diagnostics.event("profile.parsed",Diagnostics.took(begin));
            stage="storage";
            String id=token();
            File d=dir(id);
            if (!d.mkdirs()) throw new Problem("无法创建配置目录。");
            boolean committed=false;
            try {
                installData(d,cfg);
                stage="validate";
                Process check=launch(d,cfg,true);
                try {
                    if (!check.waitFor(45,TimeUnit.SECONDS)) {
                        Diagnostics.event("error_msg","stage=validate reason=TIMEOUT");
                        throw new Problem("校验超时，请检查网络和远程规则集。");
                    }
                    Diagnostics.event("profile.checked","exit="+check.exitValue()+" "+Diagnostics.took(begin));
                    if (check.exitValue()!=0) throw new Problem("Mihomo 校验失败，请检查节点、规则和外部依赖。");
                } finally { if (check.isAlive()) check.destroyForcibly(); }
                stage="storage";
                String value=new JSONObject().put("url",address).put("config",cfg).toString();
                AtomicFile store=new AtomicFile(new File(d,"input.json"));
                FileOutputStream out=store.startWrite();
                try { out.write(value.getBytes(StandardCharsets.UTF_8)); store.finishWrite(out); }
                catch(IOException ex) { store.failWrite(out); throw ex; }
                SharedPreferences.Editor edit=prefs.edit().putString("n."+id,label).putBoolean("r."+id,file==null)
                        .putLong("t."+id,System.currentTimeMillis());
                if (old==null || old.equals(active())) edit.putString("active",id);
                if (old!=null) edit.remove("n."+old).remove("t."+old).remove("r."+old);
                if (!edit.commit()) throw new Problem("保存失败，请检查可用空间。");
                committed=true;
                Diagnostics.event("profile.saved",Diagnostics.took(begin));
                stage="cleanup";
                if (old!=null) erase(dir(old));
            } finally { if (!committed) erase(d); }
        } catch(Exception e) {Diagnostics.fail(stage,e,begin);throw e;}
    }
    Process launch(File home,JSONObject cfg,boolean test) throws Exception {
        File binary=new File(app.getApplicationInfo().nativeLibraryDir,"libmihomo.so");
        List<String> args=new ArrayList<>(Arrays.asList(binary.getPath(),"-d",home.getPath(),"-f","-"));
        if (test) args.add("-t");
        ProcessBuilder builder=new ProcessBuilder(args).directory(home).redirectErrorStream(true);
        builder.environment().put("HOME",home.getPath());
        builder.environment().put("TMPDIR",app.getCacheDir().getPath());
        builder.environment().put("GOMEMLIMIT","128MiB");
        builder.environment().put("GOMAXPROCS","3");
        Process p=builder.start();
        // Only constant categories leave the drain. No raw lines are persisted.
        new Thread(()->Diagnostics.drain(p.getInputStream(),test),"core-output").start();
        try (OutputStream output=p.getOutputStream()) {
            // Android JSON escapes every slash. Mihomo's YAML reader rejects that JSON escape.
            output.write(cfg.toString().replace("\\/","/").getBytes(StandardCharsets.UTF_8));
        } catch (Exception e) { p.destroyForcibly(); throw e; }
        return p;
    }
}
