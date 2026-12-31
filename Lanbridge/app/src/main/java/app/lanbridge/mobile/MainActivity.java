package app.lanbridge.mobile;

import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.*;
import android.graphics.drawable.*;
import android.net.*;
import android.os.*;
import android.provider.OpenableColumns;
import android.database.Cursor;
import android.text.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.util.*;
import java.text.SimpleDateFormat;
import java.util.concurrent.*;
import java.nio.charset.StandardCharsets;

public final class MainActivity extends Activity {
    private static final int INK=0xff143d3d, SOFT=0xff617a78, TEAL=0xff146c62, TINT=0xffdff3e9,
            BG=0xfff4f7f6, WHITE=0xffffffff, RED=0xffa13b30, W=-1, H=-2;
    private static final int PICK=41, VPN=42, NOTIFY=43, EXPORT=44;
    private static final ExecutorService REPORTS=Executors.newSingleThreadExecutor();
    private static final String[] MODES={"rule","global","direct"};
    private static final String[] LABELS={"规则","全局","直连"};
    private static final String[] HELP={"由当前配置的分流规则决定每个请求的去向。","所有请求使用 GLOBAL 组，请确认已选择节点。","所有请求直接访问，不经过代理节点。"};
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static final ExecutorService CHECKS=Executors.newFixedThreadPool(3);
    private static volatile boolean saving;
    private final Handler main=new Handler(Looper.getMainLooper());
    private Profiles profiles;
    private LinearLayout root,body;
    private TextView duration,up,down;
    private int page,lastState=-1;
    private boolean visible,fetching;
    private String group="",query="";
    private JSONObject proxies;
    private Core owner;
    private final Map<String,String> delays=new HashMap<>();
    private NodeList adapter;
    private String lastActive="",lastError="";
    private boolean lastBusy;
    private String fetchError;
    private static volatile String saveResult;
    private final Runnable ticker=new Runnable(){
        @Override public void run() {
            if (!visible) return;
            if (saveResult!=null) {
                String s=saveResult;saveResult=null;toast(s);lastState=-1;
            }
            if(lastState!=Tunnel.state || lastBusy!=saving || !lastActive.equals(profiles.active()) || !lastError.equals(Tunnel.error)) render();
            if (duration!=null && Tunnel.state==Tunnel.RUNNING) {
                long sec=(SystemClock.elapsedRealtime()-Tunnel.since)/1000;
                duration.setText(String.format(Locale.ROOT,"%02d:%02d:%02d",sec/3600,(sec/60)%60,sec%60));
                up.setText(size(Tunnel.up));down.setText(size(Tunnel.down));
            }
            main.postDelayed(this,500);
        }
    };
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        Diagnostics.init(this);
        profiles=new Profiles(this);
        page=saved==null?0:saved.getInt("page");
        root=col();root.setBackgroundColor(BG);
        root.setFocusableInTouchMode(true);
        root.setOnApplyWindowInsetsListener((v,i)->{
            if(Build.VERSION.SDK_INT>=30) {
                Insets area=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
                v.setPadding(area.left,area.top,area.right,area.bottom);
            } else {
                v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());
            }
            return i;
        });
        if (Build.VERSION.SDK_INT>=30) getWindow().setDecorFitsSystemWindows(false);
        else {
            int flags=View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    |View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            if(Build.VERSION.SDK_INT>=27) flags|=View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            getWindow().getDecorView().setSystemUiVisibility(flags);
        }
        setContentView(root);
    }
    @Override protected void onResume() { super.onResume(); visible=true; render(); main.removeCallbacks(ticker); ticker.run(); }
    @Override protected void onPause() { visible=false;main.removeCallbacks(ticker);super.onPause(); }
    @Override protected void onSaveInstanceState(Bundle out){super.onSaveInstanceState(out);out.putInt("page",page);}
    @Override public void onBackPressed(){if(page!=0) go(0); else super.onBackPressed();}
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private int dim(int n){return n<0?n:dp(n);}
    private LinearLayout col(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    private LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    private void pad(View v,int x,int y){v.setPadding(dp(x),dp(y),dp(x),dp(y));}
    private <T extends View>T add(LinearLayout l,T v,int w,int h,int top,float weight) {
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(dim(w),dim(h),weight);
        p.topMargin=dp(top); l.addView(v,p);return v;
    }
    private <T extends View>T add(LinearLayout l,T v,int w,int h){return add(l,v,w,h,0,0);}
    private void gap(LinearLayout l,int n){add(l,new Space(this),n,n);}
    private TextView txt(String s,int size,int color,boolean bold) {
        TextView t=new TextView(this);
        t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setIncludeFontPadding(false);
        t.setGravity(Gravity.CENTER_VERTICAL);t.setLineSpacing(dp(2),1);
        if(bold)t.setTypeface(Typeface.create("sans-serif-medium",Typeface.BOLD));
        return t;
    }
    private TextView single(String s,int size,int color,boolean bold){
        TextView t=txt(s,size,color,bold);t.setSingleLine(true);t.setEllipsize(TextUtils.TruncateAt.END);return t;
    }
    private GradientDrawable bg(int color,int radius){
        GradientDrawable d=new GradientDrawable(); d.setColor(color);d.setCornerRadius(dp(radius));return d;
    }
    private <T extends View>T tap(T v,Runnable f){
        v.setOnClickListener(a->f.run());v.setFocusable(true);
        v.setForeground(new RippleDrawable(android.content.res.ColorStateList.valueOf(0x25257064),null,bg(WHITE,16)));
        return v;
    }
    private TextView action(String label,boolean main,Runnable f) {
        TextView t=single(label,15,main?WHITE:TEAL,true);
        t.setGravity(Gravity.CENTER);t.setBackground(bg(main?INK:TINT,15));pad(t,12,0);return tap(t,f);
    }
    private View icon(String key,String title,int color,Runnable f) {
        Art a=new Art(this,key,color);a.setContentDescription(title);pad(a,0,0);
        FrameLayout box=new FrameLayout(this);
        box.addView(a,new FrameLayout.LayoutParams(dp(23),dp(23),Gravity.CENTER));
        return tap(box,f);
    }
    private TextView hint(String s){TextView t=txt(s,13,SOFT,false);t.setLineSpacing(dp(4),1);return add(body,t,W,H,12,0);}
    private void section(String s){add(body,txt(s,16,INK,true),W,H,22,0);}
    private void toast(String s){if(!isDestroyed())Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    private static String size(long b){
        String[] units={"B","KB","MB","GB","TB"};double value=b;int n=0;
        while(value>=1024 && n<units.length-1){value/=1024;n++;}
        return String.format(Locale.ROOT,n==0||value>=100?"%.0f %s":"%.1f %s",value,units[n]);
    }
    private void go(int n){ page=n;query="";render(); }
    private void render() {
        if(!visible || isDestroyed()) return;
        lastState=Tunnel.state; lastBusy=saving;lastActive=profiles.active();lastError=Tunnel.error;
        if(owner!=Tunnel.api) {owner=Tunnel.api;proxies=null;group="";delays.clear();fetchError=null;query="";}
        root.removeAllViews();duration=null;adapter=null;
        // Older window managers otherwise focus the search field on every resume.
        root.requestFocus();
        LinearLayout middle=col(); add(root,middle,W,0,0,1);
        body=col();body.setPadding(dp(20),dp(10),dp(20),dp(20));
        if(page!=1){
            ScrollView scroll=new ScrollView(this);scroll.setVerticalScrollBarEnabled(false);
            scroll.addView(body,new ScrollView.LayoutParams(W,H));add(middle,scroll,W,W);
        } else { add(middle,body,W,W);body.setPadding(dp(20),dp(10),dp(20),0); }
        LinearLayout top=add(body,row(),W,52);
        if(page==0){
            ImageView logo=add(top,new ImageView(this),35,35);
            logo.setImageResource(R.drawable.ic_mark);gap(top,10);
        }
        add(top,txt(new String[]{"岚桥","代理节点","配置管理"}[page],22,INK,true),0,H,0,1);
        if(page==0) add(top,action("诊断",false,this::diagnostics),72,38);
        if(page==1 && owner!=null) add(top,icon("refresh","刷新代理组",TEAL,()->load(true)),44,44);
        else add(top,icon("info","关于岚桥",INK,this::about),44,44);
        if(page==0) home(); else if(page==1) nodes(); else profilesPage();
        LinearLayout nav=add(root,row(),W,70);nav.setBackgroundColor(WHITE);nav.setElevation(dp(5));
        String[] ids={"overview","nodes","profiles"}, names={"概览","节点","配置"};
        for(int i=0;i<3;i++){
            int j=i; int color=i==page?TEAL:SOFT;
            LinearLayout item=add(nav,col(),0,W,0,1);item.setGravity(Gravity.CENTER);
            FrameLayout wrap=add(item,new FrameLayout(this),58,32);
            if(i==page)wrap.setBackground(bg(TINT,18));
            wrap.addView(new Art(this,ids[i],color),new FrameLayout.LayoutParams(dp(21),dp(21),Gravity.CENTER));
            add(item,txt(names[i],12,color,i==page),H,H,3,0);
            item.setSelected(i==page);tap(item,()->go(j));
        }
        if (owner!=null && proxies==null && !fetching && fetchError==null && page!=2) load(false);
    }
    private void home(){
        boolean on=lastState==Tunnel.RUNNING, off=lastState==Tunnel.IDLE, empty=lastActive.isEmpty();
        FrameLayout hero=add(body,new FrameLayout(this),W,222,10,0);
        hero.addView(new Art(this,"scene",0),new FrameLayout.LayoutParams(W,W));
        LinearLayout content=col();pad(content,20,17);
        hero.addView(content,new FrameLayout.LayoutParams(W,W));
        LinearLayout upper=add(content,row(),W,98);
        LinearLayout copy=add(upper,col(),0,H,0,1);
        TextView tag=txt("MIHOMO   /   VPN",11,TEAL,true);tag.setLetterSpacing(.10f);
        add(copy,tag,H,H);
        String status=on?"已连接":off?"未连接":lastState==Tunnel.STARTING?"连接中":"正在断开";
        add(copy,single(status,29,INK,true),W,H,5,0);
        String helper=on?"轻触断开":off?(empty?"添加配置后开始使用":"轻触电源连接"):"请稍候…";
        add(copy,single(helper,13,INK,false),W,H,5,0);
        FrameLayout power=add(upper,new FrameLayout(this),78,78);
        power.setBackground(bg(0x70ffffff,50));
        FrameLayout inner=new FrameLayout(this);inner.setBackground(bg(on?0xffa8f3ba:INK,50));
        power.addView(inner,new FrameLayout.LayoutParams(dp(64),dp(64),Gravity.CENTER));
        inner.addView(new Art(this,"power",on?INK:WHITE),new FrameLayout.LayoutParams(dp(31),dp(31),Gravity.CENTER));
        power.setContentDescription(on?"断开 VPN":empty?"添加配置":"连接 VPN");tap(power,this::toggle);
        add(content,new Space(this),W,0,0,1);
        LinearLayout strip=add(content,row(),W,43);
        down=stat(strip,"down","下载",on?size(Tunnel.down):"—");
        up=stat(strip,"up","上传",on?size(Tunnel.up):"—");
        duration=stat(strip,"clock","时长",on?"00:00:00":"—");
        if(off&&!Tunnel.error.isEmpty()) {
            TextView warn=txt(Tunnel.error,14,RED,false);pad(warn,14,12);warn.setBackground(bg(0xffffebe7,15));add(body,warn,W,H,12,0);
        }
        section("代理模式");
        LinearLayout modes=add(body,row(),W,52,10,0);modes.setBackground(bg(0xffe5edeb,16));pad(modes,4,4);
        int pos=Math.max(0,Arrays.asList(MODES).indexOf(profiles.mode()));
        for(int i=0;i<3;i++){
            int j=i; TextView t=single(LABELS[i],15,pos==i?INK:SOFT,pos==i);
            t.setGravity(Gravity.CENTER);t.setSelected(i==pos);if(pos==i)t.setBackground(bg(WHITE,13));
            tap(t,()->setMode(j));add(modes,t,0,W,0,1);
        }
        hint(HELP[pos]);
        section("当前配置");
        if(empty) {
            card("profiles","导入订阅或本地配置","支持 HTTPS 订阅与 Clash YAML 文件",()->go(2));
            add(body,action("添加配置",true,()->go(2)),W,50,14,0);
        } else {
            card("profiles",profiles.name(lastActive),profiles.remote(lastActive)?"远程订阅":"本地文件",()->go(2));
            String title="代理节点", sub=on?"查看代理组和延迟":"连接后可选择节点、测试延迟";
            if(on && proxies!=null) {
                String name=primary();
                JSONObject g=proxies.optJSONObject(name);
                if(g!=null){title=g.optString("now","代理节点");sub=name+"  ·  管理节点";}
            }
            card("nodes",title,sub,()->go(1));
            if(on && pos==1 && proxies!=null && proxies.optJSONObject("GLOBAL")!=null
                    && "DIRECT".equals(proxies.optJSONObject("GLOBAL").optString("now")))
                hint("GLOBAL 当前使用 DIRECT，流量将直连。点上方节点卡片选择代理。");
        }
    }
    private TextView stat(LinearLayout strip,String icon,String name,String value){
        LinearLayout block=add(strip,col(),0,H,0,1);
        LinearLayout h=add(block,row(),W,H);add(h,new Art(this,icon,0xffa5dfce),14,14);gap(h,4);
        add(h,txt(name,12,0xffc4e3dc,false),H,H);
        TextView v=single(value,15,WHITE,true);v.setTypeface(Typeface.create("sans-serif-medium",Typeface.NORMAL));
        return add(block,v,W,H,4,0);
    }
    private void card(String mark,String title,String subtitle,Runnable fn){
        LinearLayout line=add(body,row(),W,H,11,0);pad(line,15,16);line.setBackground(bg(WHITE,19));
        FrameLayout well=add(line,new FrameLayout(this),43,43);well.setBackground(bg(TINT,14));
        well.addView(new Art(this,mark,TEAL),new FrameLayout.LayoutParams(dp(22),dp(22),Gravity.CENTER));
        gap(line,13); LinearLayout copy=add(line,col(),0,H,0,1);
        add(copy,single(title,16,INK,true),W,H);add(copy,txt(subtitle,12,SOFT,false),W,H,5,0);
        gap(line,6);add(line,new Art(this,"right",SOFT),18,18);tap(line,fn);
    }
    private void toggle(){
        if(saving){toast("正在校验配置，请稍候。");return;}
        if(Tunnel.state==Tunnel.RUNNING || Tunnel.state==Tunnel.STARTING){
            startService(new Intent(this,Tunnel.class).setAction(Tunnel.END));return;
        }
        if(Tunnel.state!=Tunnel.IDLE)return;
        if(profiles.active().isEmpty()){go(2);return;}
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED
                && !profiles.prefs.getBoolean("asked",false)){
            profiles.prefs.edit().putBoolean("asked",true).apply();
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},NOTIFY);
        } else permission();
    }
    private void permission(){
        try {
            Intent intent=VpnService.prepare(this);
            Diagnostics.event("vpn.permission","prompt="+(intent!=null));
            if(intent!=null)startActivityForResult(intent,VPN);else connect();
        } catch (ActivityNotFoundException | SecurityException e) {
            Diagnostics.event("error_msg","stage=permission reason=DENIED");
            toast("系统未提供 VPN 授权，请检查系统的 VPN 设置和设备管理限制。");
        }
    }
    private void connect(){
        if(saving || profiles.active().isEmpty())return;
        try{startForegroundService(new Intent(this,Tunnel.class));}
        catch(Exception e){Diagnostics.event("error_msg","stage=service reason=START");toast("无法启动服务，请检查 VPN 权限。");}
    }
    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        super.onRequestPermissionsResult(code,permissions,results); if(code==NOTIFY)permission();
    }
    @Override public void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);
        if(code==EXPORT && result==RESULT_OK && data!=null && data.getData()!=null)exportLog(data.getData());
        if(code==VPN){Diagnostics.event("vpn.consent","granted="+(result==RESULT_OK));if(result==RESULT_OK)connect();else toast("没有获得 VPN 授权，尚未连接。");}
        if(code==PICK&&result==RESULT_OK&&data!=null&&data.getData()!=null){
            Uri uri=data.getData();String name="本地配置";
            try(Cursor cursor=getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){
                if(cursor!=null&&cursor.moveToFirst()&&!cursor.isNull(0))name=cursor.getString(0);
            }catch(Exception ignored){}
            String label=name;
            change(()->profiles.save(label,"",uri,null),"已导入并选用本地配置");
        }
    }
    interface Job { void run() throws Exception; }
    private boolean editable(){
        if(saving){toast("配置正在校验，请稍候。");return false;}
        if(Tunnel.state!=Tunnel.IDLE){toast("请先在概览页断开 VPN，再修改配置。");return false;}
        return true;
    }
    private void change(Job job,String success){
        if(!editable())return;
        saving=true;render();
        IO.execute(()->{
            String message=success;
            try { job.run(); Tunnel.error=""; }
            catch(Exception e){message=Profiles.message(e);}
            finally { saveResult=message; saving=false; }
        });
    }
    private void profilesPage(){
        if(saving) {
            ProgressBar progress=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);
            progress.setIndeterminate(true);add(body,progress,W,8,8,0);hint("正在处理配置，请稍候…");
        } else {
            card("plus","添加订阅","粘贴 HTTPS 订阅链接",this::subscribe);
            card("file","从文件导入","选择手机中的 .yaml 或 .yml 文件",()->{
                if(!editable())return;
                Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE);
                try {
                    startActivityForResult(i,PICK);
                } catch(ActivityNotFoundException | SecurityException e) {
                    // Some OEM builds ship a file picker but no DocumentsUI provider.
                    try {
                        startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT)
                                .setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),PICK);
                    } catch(ActivityNotFoundException | SecurityException second) {
                        toast("系统无法打开文件选择器，请检查文件管理器是否已启用。");
                    }
                }
            });
        }
        List<String> ids=profiles.list();
        section("我的配置  ·  "+ids.size());
        if(ids.isEmpty()){
            hint("请使用可信来源的 Clash 或 Mihomo 配置。岚桥不提供代理节点，订阅链接只保存在本机。");
        }
        if(Tunnel.state!=Tunnel.IDLE)hint("请先断开 VPN，再导入、更新、切换或删除配置。");
        for(String id:ids){
            boolean current=lastActive.equals(id);
            LinearLayout box=add(body,col(),W,H,12,0);box.setBackground(bg(WHITE,18));pad(box,15,14);
            LinearLayout head=add(box,row(),W,H);
            add(head,single(profiles.name(id),16,INK,true),0,28,0,1);
            if(current){
                TextView tag=txt("使用中",12,TEAL,true);tag.setBackground(bg(TINT,10));pad(tag,10,5);add(head,tag,H,H);
            }
            String date=new SimpleDateFormat("yyyy-MM-dd  HH:mm",Locale.CHINA).format(new Date(profiles.time(id)));
            add(box,txt((profiles.remote(id)?"订阅":"文件")+"   ·   "+date,13,SOFT,false),W,H,6,0);
            LinearLayout ops=add(box,row(),W,44,11,0);
            add(ops,action(current?"返回概览":"选用",true,()->{
                if(current){go(0);return;}
                if(editable()){profiles.choose(id);Tunnel.error="";go(0);}
            }),0,W,0,1);
            if(profiles.remote(id)){
                gap(ops,8);add(ops,action("更新",false,()->change(()->profiles.refresh(id),"订阅已更新")),0,W,0,1);
            }
            gap(ops,8);
            TextView remove=action("删除",false,()->{
                if(editable())new AlertDialog.Builder(this).setTitle("删除配置？").setMessage(profiles.name(id)+" 及其缓存将从本机删除。")
                        .setNegativeButton("取消",null).setPositiveButton("删除",(d,i)->change(()->profiles.remove(id),"已删除配置")).show();
            });
            remove.setTextColor(RED);remove.setBackground(bg(0xffffefec,15));add(ops,remove,72,W);
        }
    }
    private void subscribe(){
        if(!editable())return;
        LinearLayout panel=col();pad(panel,22,8);
        EditText title=new EditText(this);title.setHint("名称（选填）");title.setSingleLine(true);title.setTextSize(16);
        add(panel,title,W,54);
        EditText url=new EditText(this);url.setHint("https://…");url.setTextSize(16);
        url.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        url.setSingleLine(true);url.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        add(panel,url,W,54,8,0);
        add(panel,txt("请使用 Clash 格式的订阅。链接会保存在本机，更新时会再次访问该地址。",13,SOFT,false),W,H,12,0);
        AlertDialog d=new AlertDialog.Builder(this).setTitle("添加订阅").setView(panel)
                .setNegativeButton("取消",null).setPositiveButton("导入",null).create();
        d.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        d.show();
        d.getButton(DialogInterface.BUTTON_POSITIVE).setOnClickListener(v->{
            String link=url.getText().toString().trim();
            Uri u=Uri.parse(link);
            if(!"https".equalsIgnoreCase(u.getScheme())||TextUtils.isEmpty(u.getHost())){url.setError("请输入 HTTPS 订阅地址");return;}
            String label=title.getText().toString().trim();
            String name=label.isEmpty()?u.getHost():label;
            d.dismiss();change(()->profiles.save(name,link,null,null),"已导入并选用订阅");
        });
    }

    private void setMode(int index){
        if(saving || (Tunnel.state!=Tunnel.IDLE && Tunnel.state!=Tunnel.RUNNING))return;
        Core core=Tunnel.api;
        if(core==null){profiles.mode(MODES[index]);render();return;}
        IO.execute(()->{
            try{core.mode(MODES[index]);profiles.mode(MODES[index]);Diagnostics.event("mode.applied","mode="+MODES[index]);main.post(()->{group="";render();});}
            catch(Exception e){main.post(()->toast(Profiles.message(e)));}
        });
    }
    private void load(boolean manual){
        Core core=Tunnel.api;
        if(core==null || fetching) return;
        fetching=true;
        IO.execute(()->{
            try{
                JSONObject result=core.proxies();
                main.post(()->{
                    fetching=false;
                    if(core==Tunnel.api) {proxies=result;fetchError=null;if(manual)toast("节点已刷新");}
                    render();
                });
            }catch(Exception e){main.post(()->{
                fetching=false;if(core==Tunnel.api)fetchError="无法读取代理组，请刷新重试。";render();
            });}
        });
    }
    private List<String> groups(){
        List<String> names=new ArrayList<>();
        if(proxies!=null)for(Iterator<String> it=proxies.keys();it.hasNext();){
            String key=it.next();JSONObject p=proxies.optJSONObject(key);
            if(p!=null&&p.optJSONArray("all")!=null&&!p.optBoolean("hidden",false))names.add(key);
        }
        // The controller's JSON object is sorted by name, not by YAML order.
        if (owner!=null) names.sort(Comparator.comparingInt(owner::groupPosition));
        names.sort((a,b)->Integer.compare(rank(a),rank(b)));
        return names;
    }
    private int rank(String name){
        if(name.equals("GLOBAL"))return profiles.mode().equals("global")?-1:2;
        return "Selector".equals(proxies.optJSONObject(name).optString("type"))?0:1;
    }
    private String primary(){List<String> all=groups();return all.isEmpty()?"":all.get(0);}
    private void nodes(){
        if(owner==null) {
            card("nodes","尚未连接","连接 VPN 后可读取真实代理组和节点。",()->go(0));
            add(body,action("前往概览",true,()->go(0)),W,50,15,0);
            return;
        }
        if(fetchError!=null)hint(fetchError);
        if(proxies==null){if(fetchError==null)hint("正在读取代理组…");return;}
        List<String> all=groups();
        if(all.isEmpty()){hint("当前配置没有可见代理组。");return;}
        if(!all.contains(group))group=all.get(0);
        LinearLayout pane=add(body,col(),W,H,8,0);pane.setBackground(bg(INK,19));pad(pane,16,15);
        LinearLayout select=add(pane,row(),W,45);
        LinearLayout desc=add(select,col(),0,H,0,1);
        add(desc,txt("代理组  ·  "+all.size(),12,0xffb0ded2,false),W,H);
        add(desc,single(group,18,WHITE,true),W,H,4,0);
        gap(select,12);
        TextView picker=action("切换组",false,()->{
            new AlertDialog.Builder(this).setTitle("选择代理组")
                    .setItems(all.toArray(new String[0]),(d,i)->{group=all.get(i);query="";render();}).show();
        });
        add(select,picker,H,41);
        JSONObject selected=proxies.optJSONObject(group);
        String now=selected.optString("now","");
        add(pane,single(now.isEmpty()?"按策略自动分配":"当前  ·  "+now,13,0xffc6efe1,false),W,H,10,0);
        TextView help;
        if(profiles.mode().equals("direct"))help=hint("当前为直连模式，选择节点不会改变流量去向。");
        else if(!"Selector".equals(selected.optString("type")))help=hint("这个代理组由内核按策略自动选择。");
        else help=hint("轻触节点切换，轻触右侧的「测速」检查延迟。");
        EditText search=add(body,new EditText(this),W,48,12,0);
        search.setHint("搜索节点");search.setTextSize(15);search.setSingleLine();search.setBackground(bg(WHITE,14));
        search.setTextColor(INK);search.setHintTextColor(SOFT);pad(search,14,0);search.setText(query);
        // Keep search results visible when a soft keyboard reduces a small screen.
        body.addOnLayoutChangeListener((view,l,t,r,b,ol,ot,or,ob)->{
            Rect visibleFrame=new Rect();
            view.getWindowVisibleDisplayFrame(visibleFrame);
            boolean keyboard=Build.VERSION.SDK_INT>=30 && view.getRootWindowInsets()!=null
                    ? view.getRootWindowInsets().isVisible(WindowInsets.Type.ime())
                    : view.getRootView().getHeight()-visibleFrame.bottom>dp(110);
            int visibility=(keyboard && b-t<dp(410)) ? View.GONE : View.VISIBLE;
            // Defer to the next frame so API 26 remeasures the list before any keystroke.
            if (pane.getVisibility()!=visibility) view.post(()->{
                pane.setVisibility(visibility);
                help.setVisibility(visibility);
            });
        });
        ListView list=add(body,new ListView(this),W,0,10,1);
        list.setDivider(new ColorDrawable(BG));list.setDividerHeight(dp(7));list.setVerticalScrollBarEnabled(false);
        TextView none=add(body,txt("没有匹配的节点",15,SOFT,false),W,H,14,0);list.setEmptyView(none);
        NodeList rows=new NodeList(selected);adapter=rows;list.setAdapter(rows);
        search.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence text,int a,int b,int c){}
            public void onTextChanged(CharSequence text,int a,int b,int c){query=text.toString();rows.filter();}
            public void afterTextChanged(Editable text){}
        });
    }
    private void chooseNode(String name){
        Core core=owner;String selected=group;
        if(core==null)return;
        IO.execute(()->{
            try {
                core.select(selected,name);
                JSONObject result=core.proxies();
                if(!name.equals(result.getJSONObject(selected).optString("now")))
                    throw new Profiles.Problem("节点未切换，请刷新后重试。");
                main.post(()->{
                    if(core!=Tunnel.api)return;
                    Diagnostics.event("node.applied","direct="+name.equals("DIRECT"));
                    proxies=result;toast("已切换至 "+name);render();
                });
            }catch(Exception e){main.post(()->toast(Profiles.message(e)));}
        });
    }
    private void check(String name){
        Core core=owner;
        if(core==null || "测试中".equals(delays.get(name)))return;
        delays.put(name,"测试中");if(adapter!=null)adapter.notifyDataSetChanged();
        CHECKS.execute(()->{
            String result;
            long begin=Diagnostics.now();
            try {int delay=core.latency(name);result=delay+" ms";Diagnostics.event("latency.ok","delay_ms="+delay+" "+Diagnostics.took(begin));}
            catch(Exception e){result="失败";Diagnostics.fail("latency",e,begin);}
            String text=result;
            main.post(()->{
                if(core!=Tunnel.api)return;
                delays.put(name,text);if(adapter!=null)adapter.notifyDataSetChanged();
            });
        });
    }
    private final class NodeList extends BaseAdapter {
        final JSONArray list;
        final String now;
        final boolean select;
        final List<String> matched=new ArrayList<>();
        NodeList(JSONObject obj){
            list=obj.optJSONArray("all"); now=obj.optString("now");select="Selector".equals(obj.optString("type"));filter();
        }
        void filter(){
            matched.clear();
            for(int i=0;i<list.length();i++){
                String s=list.optString(i);
                if(s.toLowerCase(Locale.ROOT).contains(query.trim().toLowerCase(Locale.ROOT))) matched.add(s);
            }
            notifyDataSetChanged();
        }
        public int getCount(){return matched.size();}
        public String getItem(int i){return matched.get(i);}
        public long getItemId(int i){return i;}
        public View getView(int i,View recycled,ViewGroup parent){
            String name=getItem(i);boolean selected=name.equals(now);
            LinearLayout row=row();pad(row,12,11);row.setBackground(bg(selected?TINT:WHITE,15));
            FrameLayout mark=add(row,new FrameLayout(MainActivity.this),24,24);
            if(selected){
                mark.setBackground(bg(TEAL,12));
                mark.addView(new Art(MainActivity.this,"check",WHITE),new FrameLayout.LayoutParams(dp(16),dp(16),Gravity.CENTER));
            }else{
                GradientDrawable stroke=bg(0,12);stroke.setStroke(dp(1),0xffbcd1ce);mark.setBackground(stroke);
            }
            gap(row,11);
            LinearLayout copy=add(row,col(),0,H,0,1);
            add(copy,single(name,15,INK,true),W,H);
            JSONObject item=proxies.optJSONObject(name);
            String kind=item==null?"":item.optString("type","");
            add(copy,single((selected?"已选  ·  ":"")+kind,12,SOFT,false),W,H,4,0);
            gap(row,6);
            String latency=delays.getOrDefault(name,"测速");
            TextView test=action(latency,false,()->check(name));test.setTextSize(13);
            test.setBackground(bg(selected?WHITE:BG,12));
            if("失败".equals(latency))test.setTextColor(RED);
            add(row,test,H,43);
            if(select)tap(row,()->chooseNode(name));
            row.setSelected(selected);return row;
        }
    }
    private void diagnostics(){
        REPORTS.execute(()->{
            try{
                String data=Diagnostics.read();
                main.post(()->{if(visible && !isDestroyed() && !isFinishing())showReport(data);});
            }catch(Exception e){main.post(()->toast("日志读取失败，请检查可用空间。"));}
        });
    }
    private void showReport(String data){
        ScrollView view=new ScrollView(this);
        LinearLayout panel=col();pad(panel,22,8);view.addView(panel);
        add(panel,txt("仅保存在本机，最多 256 KiB。记录时间、系统版本、网络类型、连接阶段、流量总量和错误分类。导出前请检查内容。",13,SOFT,false),W,H);
        add(panel,txt("PROXY_AUTH  代理要求认证\nTIMEOUT  等待超时    EOF  对端关闭\nREFUSED  连接被拒    NO_ROUTE  无路由\nCORE_EXIT  内核已退出，设备可能直连",13,INK,false),W,H,14,0);
        add(panel,txt("最近记录 · UTC 时间 · 新记录在上",13,TEAL,true),W,H,16,0);
        String[] lines=data.split("\n");
        StringBuilder preview=new StringBuilder();
        for(int i=lines.length-1;i>=Math.max(0,lines.length-32);i--)preview.append(lines[i]).append("\n\n");
        TextView recent=txt(data.isEmpty()?"暂无记录":preview.toString(),12,INK,false);
        recent.setTypeface(Typeface.MONOSPACE);recent.setTextIsSelectable(true);
        add(panel,recent,W,H,10,0);
        new AlertDialog.Builder(this).setTitle("通信诊断").setView(view)
                .setNegativeButton("关闭",null)
                .setNeutralButton("清除",(d,i)->confirmClear())
                .setPositiveButton("导出日志",(d,i)->{
                    Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                            .setType("text/plain").putExtra(Intent.EXTRA_TITLE,"Lanbridge-"+System.currentTimeMillis()+".txt");
                    try{startActivityForResult(intent,EXPORT);}
                    catch(ActivityNotFoundException | SecurityException e){toast("无法打开系统文件保存窗口。");}
                }).show();
    }
    private void confirmClear(){
        new AlertDialog.Builder(this).setTitle("清除本机诊断日志？")
                .setMessage("已导出的文件仍保留在你选择的位置。新的连接事件会继续记录。")
                .setNegativeButton("取消",null).setPositiveButton("确认清除",(d,i)->REPORTS.execute(()->{
                    try{Diagnostics.clear();main.post(()->toast("已清除本机日志"));}
                    catch(Exception e){main.post(()->toast("未能清除全部日志。"));}
                })).show();
    }
    private void exportLog(Uri destination){
        REPORTS.execute(()->{
            try {
                byte[] data=Diagnostics.read().getBytes(StandardCharsets.UTF_8);
                try(java.io.OutputStream out=getContentResolver().openOutputStream(destination,"wt")){
                    if(out==null)throw new java.io.IOException();
                    out.write(data);
                }
                main.post(()->toast("已导出诊断日志"));
            }catch(Exception e){main.post(()->toast("未能导出日志，请检查保存位置和可用空间。"));}
        });
    }

    private void about(){
        new AlertDialog.Builder(this).setTitle("岚桥  ·  "+BuildConfig.VERSION_NAME)
            .setMessage("独立开发的安卓客户端，与 Clash Verge Rev 官方无关联。\n\n"
                    +"内核  Mihomo v1.19.36\n隧道  hev-socks5-tunnel 2.21.0\n配置  SnakeYAML Engine 3.2\n\n"
                    +"连接后，其他应用的 IPv4 流量交给本机内核分流。IPv6 未启用。VPN 已连接仅表示本地通道已启动，节点能否访问可用测速检查。\n\n"
                    +"请只导入可信配置。网络请求可能发往订阅、规则集、DNS 和代理服务商。手动测速会访问 www.gstatic.com。应用不上传使用统计。")
            .setPositiveButton("知道了",null).setNeutralButton("开源许可",(d,i)->licenses())
            .setNegativeButton("设备信息",(d,i)->deviceInfo()).show();
    }
    private void deviceInfo(){
        String abi=android.os.Process.is64Bit()?"64 位":"32 位";
        String details=Build.MANUFACTURER+"  "+Build.MODEL+"\n"
                +"安卓兼容接口  API "+Build.VERSION.SDK_INT+"\n"
                +"应用进程  "+abi+"\n"
                +"支持的架构  "+TextUtils.join("、",Build.SUPPORTED_ABIS)
                +"\n\n若锁屏后 VPN 中断，可在系统设置里检查岚桥的后台运行和电池限制。"
                +"华为设备也可在设置中搜索「应用启动管理」。";
        new AlertDialog.Builder(this).setTitle("设备信息").setMessage(details)
            .setPositiveButton("关闭",null).setNeutralButton("应用设置",(d,i)->{
                try {
                    startActivity(new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package",getPackageName(),null)));
                } catch (ActivityNotFoundException | SecurityException e) {
                    toast("请在系统设置中打开岚桥的应用信息。");
                }
            }).show();
    }
    private void licenses(){
        String[] items={"岚桥、Mihomo 和规则数据 · GPL 3.0","hev-socks5-tunnel · MIT","SnakeYAML Engine · Apache 2.0"};
        new AlertDialog.Builder(this).setTitle("开源许可").setItems(items,(d,i)->{
            try{
                String name=new String[]{"GPL-3.0","HEV","Apache-2.0"}[i];
                String s=new String(Profiles.read(getAssets().open("licenses/"+name+".txt"),100000),StandardCharsets.UTF_8);
                new AlertDialog.Builder(this).setTitle(items[i]).setMessage(s).setPositiveButton("关闭",null).show();
            }catch(Exception e){toast("无法读取许可文件。");}
        }).show();
    }
}
