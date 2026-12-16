from PIL import Image,ImageDraw,ImageFilter,ImageChops
import math,random
from pathlib import Path
import numpy as np

dest=Path('detail')
random.seed(162)
rand=random.randint
pick=random.choice
def scale2(bitmap):
    source=np.asarray(bitmap)
    padded=np.pad(source,((1,1),(1,1),(0,0)),mode='edge')
    north=padded[:-2,1:-1];south=padded[2:,1:-1];west=padded[1:-1,:-2];east=padded[1:-1,2:]
    result=source.repeat(2,0).repeat(2,1)
    change=(north!=south).any(2)&(west!=east).any(2)
    for row,vertical in enumerate([north,south]):
        for col,horizontal in enumerate([west,east]):
            mask=change&(vertical==horizontal).all(2)
            result[row::2,col::2][mask]=vertical[mask]
    return Image.fromarray(result)
def start(name=None,size=(800,600)):
    global image,pen
    image=scale2(Image.open(name+'.png')) if name else Image.new('RGBA',size)
    pen=ImageDraw.Draw(image)
def pixel(col,row,colour):pen.point((round(col),round(row)),'#'+colour)
def box(col,row,wide,tall,colour):
    if wide>0 and tall>0:pen.rectangle((round(col),round(row),round(col+wide-1),round(row+tall-1)),'#'+colour)
def oval(col,row,wide,tall,colour):pen.ellipse((round(col-wide),round(row-tall),round(col+wide),round(row+tall)),'#'+colour)
def line(points,colour,width=1):pen.line(points,'#'+colour,width)
def poly(points,colour,outline=None):pen.polygon(points,'#'+colour,outline='#'+outline if outline else None)
def done(name):image.save(dest/(name+'.png'))
def vine(col,row,length,light=False):
    dark,mid,leaf,tip=('245148','2b7750','62a737','aace43') if not light else ('245345','318244','71b239','d8df53')
    for offset in range(length):
        if rand(1,4)==1:col+=pick([-1,1])
        box(col,row+offset,2,2,dark)
        if offset%5==1:
            sign=pick([-1,1]);place=col+2*sign
            oval(place,row+offset,3,2,dark);oval(place,row+offset-1,2,2,mid);box(place-1,row+offset-2,3,2,leaf);pixel(place-1,row+offset-2,tip)
def blossom(col,row,colour):
    line([(col,row),(col+1,row-5)],'317744',2);line([(col,row-1),(col-4,row-3)],'469544',2);line([(col+1,row-3),(col+4,row-5)],'76a937',2)
    oval(col+1,row-6,3,2,'98613c');box(col-2,row-8,7,3,colour);box(col,row-10,3,7,colour);box(col,row-8,3,2,'ffad28');pixel(col,row-8,'fff48b')
def lantern(col,row):
    box(col-1,row-7,3,8,'623643');box(col-5,row-2,11,4,'502f36');box(col-4,row,9,11,'66332b');box(col-3,row+1,6,8,'ff962a');box(col-2,row+2,4,5,'ffef83');box(col-5,row+9,11,2,'472d36');box(col-4,row+10,7,1,'df8936');pixel(col-1,row+3,'fffcd9')
start('Cliffs')
original=np.array(image)
bottom=[];rim=[]
for col in range(800):
    green=np.where((original[:,col,1]>188)&(original[:,col,2]<130)&(original[:,col,3]>0))[0]
    ledge=max(green,default=0);rim.append(int(ledge))
    row=int(ledge)
    while row<592 and original[row+1,col,3]:row+=1
    bottom.append(row)
for col in range(62,738):
    edge=rim[col];depth=bottom[col]-edge
    if depth<6:continue
    phase=(col//15)%5
    for row in range(edge+5,bottom[col]):
        red,green,blue,alpha=map(int,original[row,col])
        if green>=red:continue
        fraction=(row-edge)/depth
        shade=(.84+.16*math.sin(col*.09))*(1-.21*fraction)
        image.putpixel((col,row),(round(red*shade+8),round(green*shade+6),round(blue*shade+22*fraction+4),alpha))
for index in range(1500):
    col=rand(69,728);edge=rim[col];depth=bottom[col]-edge
    if depth<20:continue
    row=rand(edge+10,bottom[col]-3);red,green,blue,alpha=image.getpixel((col,row))
    if red<=green or not alpha:continue
    length=rand(2,7);colour=pick(['d58651','b36848','60364c','6e4253','92524c','4a354f'])
    box(col,row,length,rand(1,3),colour);box(col,row+2,2,rand(1,3),pick(['774554','573149']))
for index in range(100):
    col=rand(67,728);row=rim[col]
    if 220<col<275 or row<210:continue
    vine(col,row-1,rand(6,25)+(rand(10,32) if index%5==0 else 0),True)
for col in range(70,730,3):
    row=rim[col]
    if row<200 or 218<col<278:continue
    box(col,row-rand(1,4),rand(3,7),rand(1,3),pick(['b7df4f','e1ed70','a5d347','e1f098']))
done('Cliffs')
start('Meadow')
for index in range(2950):
    col=rand(70,730);row=rand(205,437);colour=image.getpixel((col,row));base=original[row,col];red,green,blue=map(int,colour[:3] if colour[3] else base[:3])
    if green>red and green>152 and blue<110:
        tone=pick(['7bbc43','90c848','b9df54','d0ed72','d1ec67','add548'])
        box(col,row,rand(1,4),1,tone)
        if rand(0,3)==1:line([(col,row-2),(col+1,row),(col+3,row-1)],tone)
    if red>211 and green>143 and blue<145:
        box(col,row,rand(1,5),rand(1,2),pick(['ffe497','e5b566','f8da8a','dda65a']))
for col,row in [(282,330),(297,321),(325,322),(341,325),(370,334),(402,337),(428,334),(460,312),(477,303),(508,289),(171,347),(142,341),(416,353),(447,367)]:
    for offset in range(2):
        spot=col+rand(-7,7);depth=row+rand(-4,4);span=rand(4,9);oval(spot,depth,span,3,'be9053');oval(spot,depth-2,span-1,3,'efc990');box(spot-span+2,depth-4,span,1,'fff2b5')
for index in range(86):
    col=rand(146,268);row=rand(277,397);red,green,blue,alpha=image.getpixel((col,row))
    if alpha and green>157 and blue>162:box(col,row,rand(2,9),1,pick(['cafffc','9ff8e7','41cede','14bacc']))
for col in range(182,270,10):
    row=339+round(((col-226)/28)**2*2)
    for offset in range(4):box(col+rand(0,5),row+rand(3,10),1,rand(3,8),pick(['f9ba69','ae5a35']))
    box(col+2,row+15,2,2,'653a36');pixel(col+2,row+15,'ffd794')
for col,row in [(106,346),(156,366),(205,374),(291,393),(326,387),(362,408),(392,414),(466,399),(539,400),(617,367),(657,354),(438,289),(423,298),(112,315),(186,306),(267,302)]:
    for index in range(9):
        place=col+rand(-12,12);base=row+rand(-7,8)
        if index%3==0:blossom(place,base,pick(['fffdf0','fff2ab','ff907a','ffffff','ffa4ac']))
        else:line([(place-3,base-4),(place,base),(place+1,base-5)],pick(['65a337','489351','85b534']),2)
done('Meadow')
start();
for col,row,wide,tall in [(305,284,99,19),(345,291,58,12),(553,277,64,13),(139,287,51,12),(448,254,46,13),(662,285,47,12),(705,316,30,8),(224,358,50,10),(603,317,76,6),(223,383,16,6)]:
    oval(col+9,row+3,wide,tall,'32563e50');oval(col+4,row,round(wide*.76),round(tall*.75),'2a473c69')
for col,row in [(486,348),(546,348),(606,348),(516,382),(576,382)]:oval(col+3,row+4,30,13,'42663277')
done('Shadows')
start('Grove')
leaf_source=np.asarray(image).copy()
for index in range(5700):
    col=rand(76,729);row=rand(118,380)
    red,green,blue,alpha=map(int,leaf_source[row,col]);
    if not alpha or green<red+8 or green<75:continue
    glow=rand(-34,34);length=rand(1,4)
    colour=''.join(format(max(0,min(255,value)),'02x') for value in [red+glow,green+glow,blue+glow//3])
    box(col,row,length,1,colour)
    if index%4==0:line([(col-1,row-2),(col+1,row),(col+3,row-2)],colour)
for cx,cy,size in [(65,145,23),(219,125,24),(350,159,16)]:
    for dx,dy in [(-.65,.02),(-.32,-.41),(.25,-.65),(.59,.04),(-.14,.28),(.34,.17)]:
        col=2*(cx+round(dx*size))+1;row=2*(cy-size-6+round(dy*size))+1
        oval(col+1,row+2,6,5,'346443');oval(col,row,5,5,'9a3436');oval(col-1,row-1,4,4,'e43d2b');oval(col-2,row-2,3,2,'ff6a35');box(col-3,row-3,2,2,'fff4bd');line([(col,row-4),(col+1,row-7)],'622f31',2);line([(col+2,row-6),(col+6,row-8)],'d7e854',2)
for col,row in [(116,290),(205,258),(433,250),(659,283),(702,318)]:
    for offset in range(6):box(col+rand(0,8),row-rand(5,18),1,rand(2,5),'a96633')
done('Grove')
start('Cottage')
for row in range(119,148,6):
    for col in range(344,360):
        if (col+row//6*7)%12==0:box(col,row,1,6,'824039')
    box(344,row,17,1,'743536');box(344,row+1,16,1,'f9ab64')
box(340,118,27,2,'ffd590');box(343,120,21,2,'773232')
for row in range(8):
    depth=147+row*9;startcol=300-row*3;end=422-row*6
    for col in range(startcol,end-6,12):
        place=col+(row%2)*4;shade=pick(['d44c2c','dd542b','ea6530','e85b29','cd4328'])
        poly([(place+4,depth),(place+15,depth),(place+11,depth+9),(place+9,depth+10),(place,depth+10),(place,depth+7)],shade,'973631');box(place+4,depth+1,10,2,'ff9650');line([(place+4,depth+3),(place+2,depth+7)],'ff7842',2);box(place+2,depth+8,6,1,'b33b26')
    box(end-4,depth,4,8,'ffb957')
line([(302,144),(422,144),(423,151)],'823634',5);box(302,143,121,2,'ffb669')
for col in range(306,421,12):box(col,144,2,4,'a83c29')
poly([(346,213),(397,213),(396,220),(385,227),(350,227)],'9c5535');box(357,219,36,3,'693737');box(359,222,31,1,'feaa5b')
for col in [361,380,390]:box(col,218,4,7,'653237');box(col,219,1,5,'ffa858')
poly([(300,148),(352,214),(248,214)],'ffdf98');poly([(300,148),(352,214),(342,214),(300,160)],'eeb66a');box(298,154,5,60,'87442b')
for col,row in [(259,232),(328,234),(264,226),(281,213),(315,214),(340,241),(376,254),(273,204),(333,228)]:
    box(col,row,6,3,'e9ac61');box(col+6,row+3,4,2,'f4bf71')
for direction in [-1,1]:
    def slope(shift):return [(300,136+shift),(300+direction*42,187+shift),(300+direction*65,213+shift),(300+direction*76,217+shift)]
    for shift,colour,weight in [(5,'4d2830',16),(3,'95402a',12),(2,'f47431',8),(-2,'ffb445',4),(-4,'ffdd86',2)]:line(slope(shift),colour,weight)
    for idx in range(10):
        col=300+direction*(idx*7);row=137+round(idx*8.3);line([(col,row-3),(col-direction*3,row+3)],'9f3422',2);box(col,row-3,2,2,'fff2a7')
    line([(300+direction*12,216),(300+direction*33,192)],'84402b',4)
    line([(300+direction*12,214),(300+direction*33,190)],'d17839',1)
for radius,colour in [(19,'683329'),(17,'bc5c2c'),(15,'ffb95c'),(13,'452c38'),(11,'377384')]:oval(300,194,radius,radius,colour)
for offset in range(8):line([(292+offset,192),(298+offset,185)],'7ecbc7')
for offset in [-1,1]:line([(300+offset*7,186),(300-offset*7,202)],'a25b31',2)
box(299,182,3,25,'562e31');box(288,193,25,3,'562e31');box(300,183,1,23,'efa452');box(289,193,23,1,'efa452')
for col in [270,368]:
    box(col-11,232,23,29,'67342f');box(col-9,234,19,25,'ffbc62');box(col-8,235,17,23,'25465b');box(col-7,237,15,20,'478998');box(col-7,248,15,9,'315570');line([(col-6,244),(col,237)],'8fe1cd',2);line([(col+1,246),(col+7,240)],'a5f3d3',2)
    box(col-1,234,3,24,'633334');box(col-8,245,17,3,'633334');box(col,235,1,22,'f9a352');box(col-7,245,15,1,'ffd486')
    box(col-14,258,29,4,'a25035');box(col-14,258,29,1,'ffdc95')
    box(col-12,269,25,10,'763e30');box(col-12,269,25,2,'eb8743')
    for offset in range(-10,12,5):box(col+offset,272,3,5,'bf6032')
    for offset in range(-11,12,3):blossom(col+offset,rand(268,275),pick(['fff9b5','ff7966','ff4e46','fff7d2']))
for col in [250,284,333,349,385]:
    box(col,224,5,54,'743226');box(col,224,1,53,'dd8940');box(col+4,224,1,54,'4c2932')
    for index in range(8):box(col+rand(1,3),rand(225,273),1,rand(2,6),'a75b30')
for idx in range(11):
    angle=idx*math.pi/10;oval(311+math.cos(angle)*20,246-math.sin(angle)*20,3,3,'89442c')
    oval(311+math.cos(angle)*20,245-math.sin(angle)*20,2,2,'ebb76d')
for col in range(296,326,5):
    box(col,255,1,26,'642c2d');box(col+1,256,1,24,'e17b3c')
for row in [254,277]:box(296,row,29,3,'813528');box(297,row,28,1,'ed9046')
box(302,237,18,15,'6e342a');box(304,239,14,11,'ff973d');box(305,240,12,8,'ffde78');box(310,239,2,11,'88412b');box(304,244,14,1,'813528');oval(320,266,3,3,'67322c');oval(320,265,2,2,'ffa63a');pixel(319,264,'fff6ab')
for idx in range(3):
    row=285+idx*6;box(287-4*idx,row,48+idx*8,2,'ffde9b');box(287-idx*4,row+4,48+idx*8,1,'653634');box(297+rand(0,21),row,1,3,'995336')
for col in [243,249,253,260,374,380,390,394,397]:vine(col,218,rand(5,24),True)
for col in [286,339]:lantern(col,237)
box(349,284,25,9,'c5412b');box(351,282,21,3,'ff8d45');box(353,285,12,2,'743636');box(355,288,8,4,'ffebaf');box(370,275,2,17,'6b3432');box(371,273,8,5,'ffdd65')
done('Cottage')
start('Mill and farm')
for idx in range(8):
    row=128+idx*7;span=9+idx*5
    for col in range(554-span,554+span):
        offset=col-554;value=math.floor((offset/span+1)*5)
        colour=['ffbc54','ff9e41','f36a31','eb5227','e34b23','da4021','c83724','af3331','9f2f2b','8e2a2d'][min(value,9)]
        box(col,row,1,7,colour);box(col,row+6,1,1,'943028');pixel(col,row,'fb8035')
        if (col+idx*5)%11==0:box(col,row+1,1,5,'a93923')
box(550,121,9,8,'633733');box(551,122,6,4,'fbb03b')
box(503,180,102,6,'683332');box(503,179,102,3,'ff9654');box(510,186,90,5,'a96537')
for row in range(193,266,6):
    for col in range(531-(row-190)//6,578+(row-190)//6,10):
        if rand(0,4)!=0:continue
        box(col,row,rand(4,8),3,pick(['e8ba7a','d99e63','fad493'] if col<568 else ['ce8f59','edb277','ae714c']))
for col in [534,575]:
    oval(col,223,5,5,'7f4430');box(col-5,223,11,11,'86452f');box(col-3,222,7,10,'3c6472');box(col-2,222,5,3,'a1ddd3');box(col-6,233,13,2,'f8aa4f')
for idx in range(13):
    col=510+idx*7;box(col,192,3,16,'77392e');box(col,193,1,14,'ffb967');box(col-1,191,5,3,'ac612d');box(col,191,3,1,'ffce69')
box(508,193,91,3,'6e3628');box(509,193,90,1,'ffb558');box(505,206,98,5,'7b3a2b');box(505,206,98,2,'ffb661')
for col in range(544,562,4):box(col,243,2,26,'67332c');box(col+1,243,1,26,'d88035')
for row in [246,265]:box(543,row,18,3,'543039');box(543,row,18,1,'dfa048')
lantern(570,246)
for col in [506,513,591,598]:vine(col,207,rand(9,22))
for col,row in [(486,348),(546,348),(606,348),(516,382),(576,382)]:
    for offset in range(-24,25,8):
        box(col+offset,row-12,7,23,'995434');box(col+offset+1,row-10,5,18,'733529');box(col+offset+1,row-10,2,18,'542c2b');box(col+offset+6,row-11,2,20,'bd7034')
    for index in range(40):box(col+rand(-23,23),row+rand(-11,9),rand(1,2),1,pick(['d08a4e','5a3025','a36336']))
    for offset in [-13,10]:
        box(col-26,row+offset,53,5,'623023');box(col-25,row+offset,51,3,'ba6730');box(col-23,row+offset,48,1,'ec9d48');
        for sign in [-1,1]:box(col+sign*24-2,row+offset-1,5,5,'884222');box(col+sign*24-1,row+offset-1,3,2,'ffd47f');pixel(col+sign*24,row+offset+1,'653c35')
for col,row in [(645,339),(635,348),(650,350),(630,359),(205,303),(463,309),(364,394),(390,390)]:blossom(col,row,pick(['fffaba','ff8c63','ffe469']))
done('Mill and farm')
start();
for col,row in [(120,346),(423,308),(653,324),(313,381),(394,306)]:
    for sign in [-1,1]:
        for depth in range(4):line([(col,row),(col+sign*rand(2,8),row-rand(4,9))],pick(['82b832','4a9236','b5d94b']),2)
for col,row in [(386,283),(612,279),(141,326)]:
    oval(col+3,row+1,13,4,'588941');oval(col,row-1,10,4,'542a30');box(col-10,row-21,21,20,'5f322e');box(col-9,row-20,19,19,'99502b')
    for offset in [-8,-4,0,4]:box(col+offset,row-20,2,18,'cd7636')
    for offset in [-16,-5]:box(col-11,row+offset,23,4,'3f3641');box(col-10,row+offset,16,1,'9b9a83');box(col-7,row+offset,5,1,'e1c288')
    oval(col,row-21,10,4,'5b3030');oval(col,row-22,9,3,'f5aa58');oval(col,row-22,7,2,'814027');box(col-5,row-23,11,1,'b66533')
for col,row in [(443,392),(471,400),(668,337),(152,365),(301,402)]:
    for offset in [0,1,2]:
        depth=row-rand(0,5);place=col+rand(-6,6);box(place,depth-11,2,11,'597f36');box(place-1,depth-13,4,6,'9460a2');box(place,depth-15,2,5,'dba7ee');box(place-1,depth-12,2,2,'fff1eb')
for col,row in [(365,410),(641,368),(193,383),(259,299),(351,390),(456,307),(681,338)]:
    for offset in range(8):box(col+rand(-8,8),row-rand(0,7),2,2,pick(['fff4ce','f7d35b','ffac51']))
done('Garden details')
names=['Cliffs','Meadow','Shadows','Grove','Cottage','Mill and farm','Garden details']
composite=Image.new('RGBA',(800,600),'#97dafa')
for name in names:composite.alpha_composite(Image.open(dest/(name+'.png')))
composite.crop((40,92,760,548)).resize((1440,912),0).save('inspection.png')
for name in ['isle0','isle1','isle2','balloon']:
    start(name)
    if name=='isle2':
        for index in range(170):
            col=rand(59,154);row=rand(21,84);red,green,blue,alpha=image.getpixel((col,row))
            if alpha and red>170 and blue>81:box(col,row,rand(2,4),1,pick(['ffdfce','ff9292','ffc3b6']))
    if name=='balloon':
        for col in [25,52]:line([(col,68),(col+(-5 if col>35 else 5),90)],'784134',1)
        for col in range(12,67):
            row=49+round(4*abs(math.sin((col-12)*math.pi/18)));box(col,row,1,2,'fff1b1')
        for col in [12,30,48,66]:poly([(col-3,53),(col+3,53),(col,60)],'e7452e')
    done(name)
for idx in range(3):
    start(size=(380,172));puffs=[]
    for count in range(38):
        col=rand(25,355);factor=math.sin(math.pi*(col-18)/350);radius=min(rand(19,54),col-4,376-col);row=128-round(factor**2*rand(4,72));puffs.append((col,row,radius))
    for col,row,radius in puffs:
        oval(col,row,radius,round(radius*.83),'a0d6f0')
    for colour,dx,dy,reduce in [('c1e6f5',-1,-3,2),('e2f6f9',-2,-6,5),('fffef2',-3,-8,6)]:
        for col,row,radius in puffs:oval(col+dx,row+dy,radius-reduce,round((radius-reduce)*.82),colour)
    for col,row,radius in sorted(puffs,key=lambda value:value[1]):
        oval(col+1,row+7,radius-5,round((radius-6)*.66),'e6f7fa');oval(col-2,row+4,radius-6,round((radius-8)*.68),'f7fcf8')
    for count in range(22):
        col=rand(28,345);row=rand(125,161);box(col,row,rand(10,58),rand(1,3),pick(['bde9f6','e4f7fa','fcfcf4']))
    done('cloud'+str(idx))
start('sprites')
def paint(rows,slot,palette):
    left=slot%8*48;top=slot//8*48;box(left,top,48,48,'00000000')
    for row,text in enumerate(rows):
        for col,key in enumerate(text):
            if key in palette:pixel(left+col+(48-max(map(len,rows)))//2,top+row+(48-len(rows))//2,palette[key])
paint('''
.............kkkkkkkk...........
..........kkkyyyyyyyokk.........
.........kyywwwwyyyyyyok........
........kywwyyyyyyyyyoyok.......
.......kyyyyyyyoyyyyyyyook......
.......kyyyoyyyyyyyoyyoook......
.......kyyyyyyyyyyyyyyyoook.....
.......kddddddddddddddddddk.....
......kkrrrrrrrrrrrrrrrrrdkk....
....kkyyyyyyyyyyyyyyyyyyyoookk..
..kkywyywywwyyyyyyyyyyoyyooyook.
.kyyyoyyyyyyyoyyyooyooooooookk..
.kkooooooootttttttttttttttkk....
...kkkkkktttttttttttttttttk.....
.....kttaataasaaaaaataattak.....
.....ktatttaaaaappppaaaaatk.....
....kttattapppppppppppptttk.....
....ktataappppppppppppppttk.....
....ktatapppppppppppppppatk.....
....ktattppppkkpppppkkpppak.....
....kpaatppppkwpppppkwpppak.....
....kpaptppppkkpppppkkppppk.....
.....kpatppmmppppppppppmmpk.....
......kkappppppppkkppppppk......
.......ktkppppppppppppppk.......
......kkkkktttttttttttkk........
.....krrddkkrrrrrrrrrdkk........
....krrddkrrrdddddddddrk........
....krrdkwwbkrrrrrrkbwwwk.......
....kddkwwwbkwwrrwwkbwwwk.......
....kdkpppwcbbbbbbbbcwwppk......
....kdkpppwbcybbbbbycbwppk......
.....kkpppkbbccccccbbbkppk......
......kkkkkbbuubbuubbbkkk.......
..........kbbuuuuuubbbk.........
.........kbbbbbbbbbbbbk.........
.........kbbbbkkkbbbbbk.........
.........kdddk...kddddk.........
........kttttk...ktttttk........
........kkkkkk...kkkkkkk........
'''.strip().split(),8,dict(k='38273a',y='ffd059',o='dc8732',t='79382a',a='4d2a2a',p='ffce99',w='fff3cf',d='902d24',r='ee4b28',m='ff8d73',b='266992',c='55b3cd',u='3287ab'))
paint('''
....kkk..........kkk................
....kyokk......kkook................
....kyyykkkkkkkkoyok................
....kypoyyyoyyoyypok................
...kkypyyyooyyooyyokk.........kkk...
...kyyyooyyyyyyyyyyok.......kkyyok..
..kyyyyyyywwyyyyyyyyok.....kyyyook..
..kyykkyywwwwyyykkyoook....kyookkk..
.kyyykkywwwwwwyykkyyoook...kwook....
.kyyykkywwwwwwyykkyyoook...kwwwk....
.kyppwwwwwwwwwwwwwwppook...kwwwk....
.kwwwwwwwwkkwwwwwwwwwook...kyyok....
.kwwwwwwwkwwkwwwwwwwwyookkkyyook....
..kwwwwwwwwwwwwwwwwwyoyyyyooyok.....
...kkwwwwwwwwwwwwwwyooyyyooyook.....
....kkwwwwwwwwwwwyyyyyyyyooyok......
.....krrrrrrrrrrryyyyyyyyyyook......
.....kyyywwywwwyyyyyywwwyyoook......
.....kyyywwywwwwwwwwwwwwwwwok.......
.....kyyywwywwwwwwwwwwwwwwwok.......
.....kwwwkkwwwkkkkkkkkwwwkwwk.......
.....kwwwkkwwwk......kwwwkwwk.......
......kkk..kkk........kkk.kk........
'''.strip().split(),9,dict(k='452c39',y='ffae42',o='d76221',p='ff9884',w='fff4da',r='cb4032'))
done('sprites')
