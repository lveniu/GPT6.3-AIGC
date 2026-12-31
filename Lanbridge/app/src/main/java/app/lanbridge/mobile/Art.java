package app.lanbridge.mobile;

import android.content.Context;
import android.graphics.*;
import android.view.View;

final class Art extends View {
    private final Path iconPath=new Path();
    public Art(Context c){this(c,"overview",0xff143d3d);}
    final String kind;
    final int tint;
    Art(Context c,String kind,int color) { super(c); this.kind=kind; tint=color; }
    private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
    private void ridge(Canvas c,int color,float[] points) {
        Path path=new Path();
        path.moveTo(0,230);
        for(int i=0;i<points.length;i+=2) path.lineTo(points[i],points[i+1]);
        path.lineTo(380,230);
        path.close();
        p.setColor(color);
        c.drawPath(path,p);
    }
    private void scene(Canvas c) {
        c.scale(getWidth()/380f,getHeight()/230f);
        Path clip=new Path();
        clip.addRoundRect(0,0,380,230,25,25,Path.Direction.CW);
        c.clipPath(clip);
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0,0,330,180,new int[]{0xffd6eee8,0xffb3ddd6,0xffffe5bc},new float[]{0,.58f,1},Shader.TileMode.CLAMP));
        c.drawRect(0,0,380,230,p); p.setShader(null);
        p.setColor(0x42fff8da); c.drawCircle(300,85,66,p);
        p.setColor(0xcffff7d9); c.drawCircle(300,85,48,p);
        ridge(c,0xff91c8bd,new float[]{0,150,45,131,65,133,99,111,125,115,150,94,161,97,177,77,202,102,211,98,225,112,240,113,274,89,292,104,337,72,355,86,380,71});
        ridge(c,0xff66a99e,new float[]{0,121,18,124,60,104,86,119,109,122,124,134,146,120,162,124,174,116,193,122,219,99,249,124,266,130,305,109,320,118,349,100,380,103});
        ridge(c,0xff438985,new float[]{0,121,34,130,53,123,84,139,100,137,134,148,175,128,191,131,208,124,254,148,277,143,301,127,327,125,342,112,356,115,380,93});
        p.setColor(0xff94c5b5); c.drawRect(0,153,380,180,p);
        p.setColor(0x99ffeac2); c.drawRect(250,155,298,156,p); c.drawRect(255,159,305,160,p);
        ridge(c,0xff246460,new float[]{0,136,28,133,72,140,116,148,163,151,214,163,266,170,312,144,333,142,380,119});
        ridge(c,0xff113e40,new float[]{0,141,32,150,75,156,108,155,134,160,160,166,233,176,280,164,318,154,341,153,380,138});
        for (int i=0;i<62;i++) {
            float x=i*6.3f;
            float y=178-Math.abs(x-198)*.16f;
            float h=(float)(5+Math.sin(812.5*i)*4+Math.cos(123*i)*2);
            Path t=new Path();t.moveTo(x-3,y+6);t.lineTo(x,y-h);t.lineTo(x+3,y+6);t.close();c.drawPath(t,p);
        }
        p.setColor(0x650c4b49);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(1.35f);
        for(int i=0;i<3;i++) {
            float x=175+i*18, y=52-i*7+i*i;
            Path bird=new Path(); bird.moveTo(x,y);
            bird.quadTo(x+3,y,x+5,y+3);bird.quadTo(x+7,y-2,x+11,y-2);c.drawPath(bird,p);
        }
    }
    @Override protected void onDraw(Canvas c) {
        if ("scene".equals(kind)) { scene(c); return; }
        c.scale(getWidth()/24f,getHeight()/24f);
        p.setColor(tint); p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.85f);
        p.setStrokeCap(Paint.Cap.ROUND);p.setStrokeJoin(Paint.Join.ROUND);
        Path v=iconPath;v.rewind();
        switch(kind) {
            case "overview":
                c.drawRoundRect(3,3,10,12,2,2,p);c.drawRoundRect(14,3,21,8,2,2,p);
                c.drawRoundRect(3,16,10,21,2,2,p);c.drawRoundRect(14,12,21,21,2,2,p); break;
            case "nodes":
                c.drawCircle(12,5,2.7f,p); c.drawCircle(5,18,2.7f,p); c.drawCircle(19,18,2.7f,p);
                c.drawLine(10.4f,7.5f,6.4f,15.5f,p);c.drawLine(13.6f,7.5f,17.6f,15.5f,p);c.drawLine(8,18,16,18,p);break;
            case "profiles":
                v.moveTo(3,7);v.lineTo(12,2.5f);v.lineTo(21,7);v.lineTo(12,11.5f);v.close();
                v.moveTo(3,12);v.lineTo(12,16.5f);v.lineTo(21,12);
                v.moveTo(3,17);v.lineTo(12,21.5f);v.lineTo(21,17);break;
            case "power":
                c.drawArc(3.5f,3.5f,20.5f,20.5f,-52,284,false,p); c.drawLine(12,2,12,11,p);break;
            case "plus": c.drawLine(12,5,12,19,p); c.drawLine(5,12,19,12,p);break;
            case "file":
                v.moveTo(14,2);v.lineTo(5,2);v.lineTo(5,22);v.lineTo(19,22);v.lineTo(19,7);v.close();
                v.moveTo(14,2);v.lineTo(14,7);v.lineTo(19,7);c.drawLine(9,12,15,12,p);c.drawLine(9,16,13,16,p);break;
            case "right": v.moveTo(9,6);v.lineTo(15,12);v.lineTo(9,18);break;
            case "info": c.drawCircle(12,12,9,p);c.drawLine(12,11,12,16.4f,p);c.drawPoint(12,7.4f,p);break;
            case "check": v.moveTo(4,12);v.lineTo(10,18);v.lineTo(20,6);break;
            case "refresh": c.drawArc(4,4,20,20,4,292,false,p);v.moveTo(12,9);v.lineTo(17,5);v.lineTo(13,1);break;
            case "clock":
                c.drawCircle(12,12,9,p);v.moveTo(12,6);v.lineTo(12,12);v.lineTo(16,14);break;
            case "down": case "up":
                if ("up".equals(kind)) c.rotate(180,12,12);
                c.drawLine(12,4,12,20,p); v.moveTo(5,13);v.lineTo(12,20);v.lineTo(19,13); break;
            default: break;
        }
        c.drawPath(v,p);
    }
}
