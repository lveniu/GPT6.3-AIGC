from PIL import Image, ImageDraw, ImageFilter
import math, random, numpy as np
from pathlib import Path

folder=Path('moon')
random.seed(238)
rand=random.randint
pick=random.choice
def new(width,height):
    global art,brush
    art=Image.new('RGBA',(width,height));brush=ImageDraw.Draw(art)
def save(name):art.save(folder/(name+'.png'))
def dot(col,row,color):brush.point((round(col),round(row)),'#'+color)
def box(col,row,wide,tall,color):brush.rectangle((round(col),round(row),round(col+wide-1),round(row+tall-1)),'#'+color)
def oval(col,row,wide,tall,color):brush.ellipse((round(col-wide),round(row-tall),round(col+wide),round(row+tall)),'#'+color)
def line(points,color,weight=1):brush.line(points,'#'+color,weight)
def poly(points,color,border=None):brush.polygon(points,'#'+color,outline=('#'+border) if border else None)
def curve(first,second,third,last):
    return [tuple(round(sum(coord*factor for coord,factor in zip(axis,[(1-ratio)**3,3*ratio*(1-ratio)**2,3*ratio**2*(1-ratio),ratio**3]))) for axis in zip(first,second,third,last)) for ratio in np.linspace(0,1,82)]
def arc(*coords):return [tuple(pair) for pair in curve(*coords)]
def glint(col,row,length,shade):
    box(col-length,row,length*2+1,1,shade);box(col,row-length-1,1,length*2+3,shade)
    if length>2:box(col-1,row-1,3,3,shade);dot(col,row,'fff9d5')
def fir(col,row,height):
    box(col-1,row-8,3,8,'32295b')
    for index in range(3):
        depth=row-index*height//5;wide=round(height*(.27-.05*index))
        poly([(col-wide,depth),(col,depth-height//2),(col+wide,depth)],'183559');poly([(col-wide,depth-1),(col,depth-height//2),(col+1,depth-4)],'258193');line([(col-wide,depth-1),(col,depth-height//2)],'6af2ca')
def hull():
    new(330,148)
    top=arc((9,87),(10,60),(46,44),(99,46))+arc((99,46),(168,45),(200,89),(255,65))+arc((255,65),(270,58),(271,50),(278,47))
    lower=arc((281,55),(269,76),(249,86),(209,89))+arc((209,89),(163,92),(138,131),(63,116))+arc((63,116),(29,109),(10,103),(9,87))
    poly(top+lower,'25478b','bafaff')
    mask=art.getchannel('A')
    for col in range(9,282):
        extent=np.nonzero(np.asarray(mask)[:,col])[0]
        if len(extent)<3:continue
        start,end=extent[0],extent[-1]
        for row in range(start+1,end):
            ratio=(row-start)/(end-start)
            step=ratio+.035*math.sin(col*.105+row*.17)+random.random()*.019
            color=next(tint for limit,tint in [(0.045,'8affff'),(.095,'49e9f0'),(.16,'23c6df'),(.25,'1aa2d1'),(.39,'157cc1'),(.53,'2254a5'),(.66,'2e3a86'),(.84,'302b6e'),(1.1,'6155a5')] if step<limit)
            dot(col,row,color)
    jaw=arc((11,88),(39,98),(63,93),(88,94))+arc((88,94),(124,96),(164,83),(203,85))
    poly(jaw+arc((203,85),(172,93),(140,121),(92,119))+arc((92,119),(37,117),(14,102),(11,88)),'b0edec')
    line(jaw,'132e65',2);line([(col,row+2) for col,row in jaw],'fff5ce')
    for index in range(12):
        start=19+index*7;end=38+index*10
        line(arc((start,95),(start+5,101),(end-11,109+min(8,index)),(end,round(116-(end-91)**2/220))),'5094b6')
    line(lower,'66fff2');line(top,'c3fcff',2)
    for index in range(200):
        col=rand(17,254);row=rand(42,91)
        if mask.getpixel((col,row)) and mask.getpixel((col,row-5)) and mask.getpixel((col,row+3)):
            box(col,row,rand(1,3),1,pick(['63eae9','539fc9','a9fff8','4878c1']))
    for idx in range(4):
        offset=idx*3;line(arc((20,76-offset),(56,51-offset),(101,59-offset),(120,63-offset)),['8effff','5ce5f1','a2ffff','71e9ff'][idx])
    poly(arc((274,58),(272,39),(230,49),(224,14))+arc((224,14),(238,23),(270,15),(278,45))+arc((278,45),(284,20),(309,26),(324,9))+arc((324,9),(319,49),(294,41),(280,57)),'197bbe','86f6f8')
    for sign,tip in [(-1,224),(1,324)]:
        for index in range(5):
            line(arc((278,52),(278+sign*(12-index),29+index*4),(tip-sign*18,38-index*4),(tip-sign*index,14+index)),['3955a0','368fce','55ceee','78f7ee','fff2a1'][index])
    edge=arc((92,92),(104,96),(119,132),(176,139))+arc((176,139),(157,127),(156,99),(129,88))
    poly(edge,'2465a8','92f7fb')
    for index in range(7):line(arc((99+4*index,92),(116+index*5,103),(124+index*5,130),(169,136-index)),['93fbfc','43dfed','1abcc8','1e96be','1d84ad','294893','275aa2'][index])
    oval(63,84,6,6,'2963a0');oval(63,84,5,5,'a2f9ed');oval(63,84,4,4,'111c44');oval(62,82,1,1,'ffffff');dot(65,86,'66eeff')
    line([(55,80),(59,77),(65,76),(69,78)],'112e5e',2);box(47,88,8,1,'ffae9c')
    for col,row in [(36,76),(80,69),(134,77),(164,74),(193,82),(234,76),(259,68),(250,34),(301,32),(133,113)]:glint(col,row,2,'f9ffd0')
    for col,row in [(75,49),(125,51),(175,67),(219,75)]:
        coords=arc((col,row),(col+5,row+28),(col+28,row+24),(col+46,row+6))
        line(coords,'ffb854');
        for idx in [6,18,31,48,62,76]:
            place,depth=coords[idx];oval(place,depth,1,1,'fff8ad')
    for col,row in [(101,69),(148,72),(195,86)]:glint(col,row,3,'ffdf7d')
    for col,row in [(69,45),(81,43),(140,49),(152,54),(159,56)]:fir(col,row,rand(14,27))
    for col in range(57,165):
        row=round(44+(col-94)**2*.0027);box(col,row-rand(1,4),1,rand(4,7),'153963');box(col,row-rand(3,5),1,2,pick(['6eb285','64e8bb','befc9e']))
    for col in [86,123]:
        box(col,32,14,11,'633453');box(col+1,34,11,7,'bf5151');box(col+3,35,4,5,'ffeb75');box(col+9,35,2,4,'ffefa2');poly([(col-2,33),(col+6,24),(col+16,33)],'c34e57','432853');line([(col-2,32),(col+6,24),(col+15,32)],'ffbd69',2)
    poly([(99,43),(104,16),(116,16),(121,44)],'f4d5a0','4f2c51');poly([(113,18),(116,18),(120,43),(114,43)],'9a5362');box(103,26,15,5,'cf5144');box(107,34,5,8,'422b50');box(108,35,3,4,'ffdb76')
    box(100,16,20,4,'442c54');box(102,7,16,10,'d17a53');box(103,8,14,7,'ffce4c');box(105,8,9,7,'fffac2');box(110,8,1,8,'ba6836');poly([(99,8),(110,1),(121,8)],'d83c41','472454');line([(100,7),(110,1),(119,7)],'ffad65');box(109,0,2,3,'ffe27b');box(99,16,22,1,'ffcb63')
    line([(71,37),(74,18),(92,30)],'8df4ef');line([(71,15),(71,39)],'ffca69');poly([(72,16),(86,17),(79,21),(72,22)],'ff664e');glint(71,14,2,'ffedad')
    save('whale')
def heavens():
    rng=np.random.default_rng(73);wide,tall=1344,840
    rows,cols=np.mgrid[:tall,:wide];depth=rows/tall;cross=cols/wide
    noise=sum(np.asarray(Image.fromarray(rng.random((count,count*2)).astype('float32')).resize((wide,tall),Image.Resampling.BICUBIC))*amplitude for count,amplitude in [(4,.46),(9,.28),(19,.15),(39,.08),(87,.07),(184,.04)])
    palette=np.array([[9,16,54],[21,40,98],[48,82,149],[110,91,177],[233,131,160],[251,180,139],[74,91,157],[25,37,88],[9,17,56]],float)
    color=np.stack([np.interp(depth,[0,.17,.31,.405,.49,.55,.65,.85,1],channel) for channel in palette.T],axis=2)
    band=np.exp(-((depth-(.39-cross*.47)+.38*(noise-.54))/.15)**2)
    color+=((noise-.28)*band)[:,:,None]*[98,148,204]
    for index in range(3):
        height=.23+.076*index+.07*np.sin(cross*8.2+index*.65)+.022*np.sin(cross*16+.5)+.014*np.sin(cross*25)
        strength=np.exp(-np.abs(depth-height)*np.where(depth>height,75,12))*(.55+.23*np.sin(cols*.12+index*.45)+.18*np.sin(cols*.029))
        color+=strength[:,:,None]*[[0,104,109],[4,140,101],[40,72,111]][index]
    color+=((noise-.5)*24)[:,:,None]
    background=Image.fromarray(np.clip(color,0,255).astype('uint8'))
    draw=ImageDraw.Draw(background)
    for index in range(3700):
        col=rand(0,wide-1);row=rand(0,436)
        if random.random()>.32+band[row,col]*.8:continue
        ink=pick(['#79c2ee','#a5f8ff','#dbf2ff','#fffacd','#b78cee','#71a0dd'])
        draw.point((col,row),ink)
        if index%18==0:draw.line([(col-1,row),(col+1,row)],ink);draw.line([(col,row-2),(col,row+2)],ink)
    for level in range(4):
        ridge=np.array([rand(-36,36) for index in range(45)])
        for col in range(wide):
            row=round(425+level*41+np.interp(col,np.linspace(0,wide,45),ridge)+23*math.sin(col*.022+level*3)+rand(-2,2))
            draw.line((col,row,col,tall),['#7767a0','#544f90','#353e78','#182960'][level])
    background.save(folder/'nebula.png')
def bough(name,flip):
    new(345,242)
    for branch in range(7):
        endcol=rand(67,311);endrow=rand(16,131)
        points=arc((-10,230),(35,120),(endcol*.77,endrow+62),(endcol,endrow))
        for index in range(0,80,3):
            line(points[index:index+5],'352344',max(2,17-index//5));line([(col,row-3) for col,row in points[index:index+5]],'793960',max(1,5-index//18))
        for idx in range(30,82,9):
            col,row=points[idx];side=pick([-1,1]);location=col+rand(-20,30);height=row+side*rand(12,30);line([(col,row),(location,height)],'412d47',3)
            for count in range(13):
                place=location+rand(-26,26);depth=height+rand(-13,15);radius=rand(4,13)
                oval(place,depth,radius,radius*.71,'853858');oval(place-1,depth-2,radius-1,radius*.64,pick(['bf506f','d55b79','b74268']));oval(place-2,depth-5,radius*.74,radius*.4,pick(['ff9f99','f78a90','ed6a82']))
                for offset in range(6):box(place+rand(-6,6),depth+rand(-10,0),rand(2,4),rand(1,3),pick(['ffe3c1','ffafb4','ff8c98','ed7396']))
    for count in range(72):
        col=rand(4,300);row=rand(4,225)
        if not art.getpixel((col,row))[3]:continue
        for index in range(5):
            angle=index*math.tau/5;oval(col+math.cos(angle)*4,row+math.sin(angle)*4,3,3,'ffb5af');box(col+math.cos(angle)*5,row+math.sin(angle)*5,2,2,'ffebd1')
        box(col-1,row-1,3,3,'ffdc61')
    result=art.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip else art
    result.save(folder/(name+'.png'))
def grade():
    source=Image.open('detail/land.png').convert('RGBA');front=np.asarray(source).astype(float);depth,across=np.mgrid[:600,:800]
    red,green,blue=front[:,:,:3].transpose(2,0,1)
    twilight=np.stack([red*.63+blue*.16+9,green*.54+blue*.29+4,blue*.65+green*.33+36],axis=-1)
    grass=(green>red*1.02)&(blue<green*.8)
    twilight[grass]=np.stack([red*.36+12,green*.66+8,blue*.85+green*.33+24],axis=-1)[grass]
    stream=(blue>146)&(green>143)&(red<131)
    twilight[stream]=front[:,:,:3][stream]*[.68,.94,1.12]
    shadows=np.clip((depth-408)/115,0,1)[:,:,None]
    twilight=twilight*(1-shadows*.51)+shadows*[0,2,23]
    for col,row,wide,tall,strength in [(306,251,109,97,.85),(560,240,60,75,.78),(191,335,45,40,.86),(433,331,65,77,.68),(584,327,102,68,.55),(86,305,38,69,.73),(685,300,52,56,.72),(272,366,45,35,.56)]:
        attenuation=np.exp(-(((across-col)/wide)**2+((depth-row)/tall)**2)*1.75)[:,:,None]*strength
        twilight=twilight*(1-attenuation)+front[:,:,:3]*[1.06,.93,.76]*attenuation
    edge=source.getchannel('A');rim=np.maximum(0,np.array(edge,dtype=float)-np.roll(np.array(edge,dtype=float),2,axis=0))/255
    twilight+=rim[:,:,None]*[27,74,75]
    sunset=Image.fromarray(np.clip(twilight,0,255).astype('uint8'));sunset.putalpha(edge);sunset.save(folder/'fair.png')
    for name in ['isle0','isle1','isle2','cloud0','cloud1','cloud2','rotor']:
        existing=Image.open('sails.png' if name=='rotor' else 'detail/'+name+'.png').convert('RGBA');palette=np.asarray(existing).astype(float);color=palette[:,:,:3]
        if name.startswith('cloud'):
            ramp=np.clip((color[:,:,0]-128)/122,0,1);color[:]=np.stack([32+ramp*92,43+ramp*82,93+ramp*105],axis=-1)
        elif name=='rotor':color[:]=color*[.85,.78,.79]+[18,12,36]
        else:color[:]=color*[.53,.54,.71]+[15,9,46]
        Image.fromarray(np.clip(palette,0,255).astype('uint8')).save(folder/('blue'+name+'.png'))
def animation():
    src=Image.open('detail/sprites.png');new(48*8,48*2)
    for frame in range(8):
        phase=math.tau*frame/8;walker=src.crop((0,48,48,96));kitty=src.crop((48,48,96,96));leg=round(2*math.sin(phase));bob=round(math.cos(phase*2))
        draw=ImageDraw.Draw(kitty);draw.rectangle((32,10,47,25),fill='#00000000');draw.rectangle((29,12,47,22),fill='#00000000')
        tail=arc((31,27),(42,26),(33+round(6*math.sin(phase)),16),(39+round(3*math.sin(phase)),15+round(math.cos(phase)*2)))
        draw.line(tail,fill='#492441',width=6);draw.line(tail,fill='#ff9527',width=4);draw.line(tail[56:],fill='#ffe9c3',width=4);draw.line(tail[28:39],fill='#c84a15',width=4)
        if frame==6:
            for col in [11,22]:
                draw.rectangle((col-1,19,col+3,22),fill='#ffb442');draw.line((col-1,21,col+3,21),fill='#502942')
        for index in [0,1]:
            frameart=kitty if index else walker
            cutoff=33 if index else 39;split=23 if index else 24
            result=Image.new('RGBA',(48,48));result.alpha_composite(frameart.crop((0,0,48,cutoff)),(0,0));result.alpha_composite(frameart.crop((0,cutoff,split,48)),(leg,cutoff-max(0,bob)));result.alpha_composite(frameart.crop((split,cutoff,48,48)),(split-leg,cutoff-max(0,-bob)))
            art.alpha_composite(result,(frame*48,index*48))
    save('stride')
hull();heavens();bough('leftBloom',False);bough('rightBloom',True);grade();animation()
