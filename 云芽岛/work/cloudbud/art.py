from PIL import Image, ImageDraw
import random, math
from pathlib import Path

random.seed(19)
rand = random.randint
pick = random.choice
layers=[]
ink='372f47'
pine='205053'
wood='734034'
cream='ffedb4'
def sheet(name,width=400,height=300):
    global image,pen
    image=Image.new('RGBA',(width,height))
    pen=ImageDraw.Draw(image)
    layers.append((name,image))
def rect(left,top,width,height,color):
    if width>0 and height>0: pen.rectangle((left,top,left+width-1,top+height-1),'#'+color)
def oval(cx,cy,rx,ry,color): pen.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),'#'+color)
def line(points,color,width=1): pen.line(points,'#'+color,width)
def poly(points,color,edge=None): pen.polygon(points,'#'+color,outline=('#'+edge) if edge else None)
def dot(cx,cy,color): rect(cx,cy,1,1,color)
def post(cx,cy):
    rect(cx-2,cy-10,5,12,wood);rect(cx-1,cy-9,3,10,'c67941');rect(cx-1,cy-9,1,9,'f5b95b');rect(cx-1,cy-10,3,2,'ffdb86');dot(cx,cy-5,wood)
def fence(left,top,count,step=12,dy=0):
    for level in [-7,-3]:
        line([(left,top+level),(left+count*step,top+level+count*dy)],wood,3)
        line([(left,top+level-1),(left+count*step,top+level+count*dy-1)],'e79c53')
    for index in range(count+1):post(left+step*index,top+dy*index)
def tuft(cx,cy,light=False):
    colour=pick(['faff8a','e5f77d','c6e861'] if light else ['63af44','69ac3d','77bb46'])
    rect(cx,cy,rand(2,4),1,colour);dot(cx-1,cy-1,colour);rect(cx+1,cy-2,1,2,colour)
def flower(cx,cy,colour=None):
    rect(cx,cy-3,1,4,'3f913e');rect(cx-2,cy-1,2,1,'4f9e3f');dot(cx+1,cy-2,'438652')
    colour=colour or pick(['fffada','ffef85','fffade','fffbdc','ff8167'])
    rect(cx-1,cy-4,3,1,colour);rect(cx,cy-5,1,3,colour);dot(cx,cy-4,'ffaf32')
def tree(cx,cy,size=22,style=0):
    colors=[['205448','267246','40953c','69b53c','a3d443','d5e761'],['164951','1b6956','268759','48a849','82cd4b','bde85c'],['743e60','ad4260','d86075','f9868b','ffaaa1','ffdac0']][style]
    oval(cx+4,cy,size+2,size//4,'62a13d');oval(cx,cy,size//2,3,'46833e')
    rect(cx-4,cy-size,9,size+1,ink);rect(cx-3,cy-size,6,size,'814632');rect(cx-3,cy-size,2,size,'bb6639')
    for sign in [-1,1]:
        line([(cx,cy-4),(cx+11*sign,cy-size+2)],wood,3);line([(cx,cy-2),(cx+7*sign,cy)],wood,2)
    base=cy-size-6
    clusters=[(-.61,.06,.46),(.61,.04,.47),(-.38,-.47,.53),(.37,-.51,.56),(.0,-.76,.44),(.04,.21,.56)]
    for level in range(2):
        for dx,dy,rs in clusters:
            col=cx+round(dx*size);row=base+round(dy*size);radius=round(rs*size)
            if not level: oval(col,row,radius+1,radius,colors[0]);continue
            oval(col,row,radius-1,radius-1,colors[1]);oval(col-1,row-2,radius-2,radius-3,colors[2]);oval(col-2,row-3,radius-3,radius-4,colors[3])
            for count in range(radius*3):
                angle=random.random()*math.tau;dist=random.random()**.5*(radius-1)
                xpos=col+int(math.cos(angle)*dist);ypos=row+int(math.sin(angle)*dist)
                shade=max(1,min(5,round(3-(xpos-col)*.07-(ypos-row)*.19+random.uniform(-1,1))))
                oval(xpos,ypos,rand(1,3),rand(1,2),colors[shade])
                if shade>=4:rect(xpos-1,ypos-1,2,1,colors[5])
    if style==0:
        for dx,dy in [(-.65,.02),(-.32,-.41),(.25,-.65),(.59,.04),(-.14,.28),(.34,.17)]:
            col=cx+round(dx*size);row=base+round(dy*size);oval(col,row,2,2,'983934');rect(col-1,row-2,3,4,'fb5637');dot(col-1,row-1,'ffe787');rect(col,row-4,1,2,wood)
def fir(cx,cy,size):
    rect(cx-2,cy-12,5,13,ink);rect(cx-1,cy-10,2,10,'95563c')
    for idx in range(3):
        row=cy-5-idx*(size//5);span=int(size*(.28-idx*.047))
        for col in range(-span,span+1):
            height=int((span-abs(col))*1.7)+rand(1,4);leaf=row-abs(col)//4
            rect(cx+col,leaf-height,1,height,pine);rect(cx+col,leaf-height,1,max(1,height-3),['207459','248655','3ca14d'][idx]);rect(cx+col,leaf-height,1,rand(1,4),['359354','52af4f','91ca4e'][idx])
def bush(cx,cy,size):
    for offset in range(-size,size+1,4):
        radius=rand(3,6);row=cy-rand(1,4);col=cx+offset
        oval(col,row,radius,radius,'27664a');oval(col,row-2,radius-1,radius-1,'428e42');oval(col-1,row-3,radius-2,radius-2,'74b636');rect(col-2,row-5,3,1,'c0d83d')
def rock(cx,cy,radius):
    poly([(cx-radius,cy-1),(cx-radius+2,cy-radius),(cx+radius//3,cy-radius-1),(cx+radius,cy-3),(cx+radius-1,cy+1),(cx-radius+2,cy+1)],'676079',ink)
    poly([(cx-radius+1,cy-2),(cx-radius+3,cy-radius),(cx+radius//3,cy-radius),(cx+radius-3,cy-4),(cx,cy-3)],'b0a4a1');rect(cx-radius+3,cy-radius, max(2,radius-2),1,'efdbbd')
sheet('Cliffs')
edges={}
for col in range(29,372):
    factor=math.sqrt(max(0,1-((col-200)/172)**2))
    bottom=round(153+factor*61+math.sin(col*.066)*4+math.sin(col*.144)*2+math.sin(col*.31)*1.5)
    top=round(153-factor*61+math.sin(col*.09)*3+math.sin(col*.24)*2)
    edges[col]=(top,bottom)
for col in range(29,372):
    top,bottom=edges[col];factor=math.sqrt(max(0,1-((col-200)/172)**2))
    depth=max(7,int(factor*(39+9*math.cos(col*.059)+6*math.sin(col*.23))+rand(-2,2)))
    rect(col,bottom-6,1,depth+6,'42354e')
for col in range(30,370,4):
    top,bottom=edges[col];factor=math.sqrt(max(0,1-((col-200)/172)**2))
    depth=max(6,int(factor*(36+9*math.cos(col*.059)+6*math.sin(col*.23))+rand(-4,4)))
    span=rand(5,12);shade=pick(['704049','864846','693b47','9c5341','75424b'])
    poly([(col,bottom-7),(col+span,bottom-7),(col+span-1,bottom+depth-6),(col+2,bottom+depth),(col,bottom+depth-3)],shade,'49354a')
    rect(col+1,bottom,2,depth-4,'a65c42');rect(col+2,bottom+4,span-3,depth//2,'ae6041')
    for index in range(4):rect(col+rand(0,span-2),bottom+rand(4,depth),rand(1,4),rand(1,3),pick(['52364a','894447','cb7845']))
for col in edges:
    top,bottom=edges[col];depth=round(8+math.cos(col*.29)*2+math.sin(col*.55)*2)+rand(0,3)
    rect(col,top-1,1,bottom-top+depth+2,pine);rect(col,top+1,1,bottom-top+depth-1,'388043');rect(col,bottom-2,1,depth//2+2,'5cac3e');rect(col,top+1,1,bottom-top+1,'a1d64f');rect(col,bottom-1,1,rand(1,4),'c4ec62')
for index in range(82):
    col=rand(32,369);row=edges[col][1]+5
    if 111<col<141:continue
    length=rand(4,19);rect(col,row,1,length,'286346')
    for offset in range(1,length,3):rect(col+pick([-1,0]),row+offset,2,2,pick(['387c44','61aa43','84c13c']))
for index in range(30):
    col=rand(41,354);row=edges[col][1]+rand(31,66)
    if not 105<col<150:rock(col,row,rand(2,4))
sheet('Meadow')
for index in range(530):
    col=rand(35,365);top,bottom=edges[col];row=rand(top+3,bottom-2)
    if index%3:rect(col,row,rand(2,6),rand(1,2),pick(['b9df52','aed948','92c94a','c3e961','8bc447']))
    else:tuft(col,row,index%2)
paths=[[(157,141),(161,155),(186,166),(214,168),(235,154),(274,140),(300,143)],[(185,165),(146,175),(88,174),(66,166)],[(211,167),(226,182),(254,188),(284,181)]]
for width,colour in [(16,'86ba42'),(14,'d7b054'),(11,'f4cf78')]:
    for path in paths:
        for start,end in zip(path,path[1:]):
            for step in range(32):
                col=round(start[0]+(end[0]-start[0])*step/32);row=round(start[1]+(end[1]-start[1])*step/32)
                oval(col,row,width//2,width//3,colour)
for index in range(110):
    path=pick(paths);spot=rand(1,len(path)-1);ratio=random.random();col,row=[round(start*(1-ratio)+end*ratio) for start,end in zip(path[spot-1],path[spot])];rect(col+rand(-4,4),row+rand(-4,4),rand(1,4),1,pick(['e1ab58','ffea9e']))
for index in range(75):
    col=rand(41,360);row=edges[col][1]-rand(1,14)
    if not 100<col<151:flower(col,row)
stream=[(77,130),(81,142),(96,150),(108,152),(113,160),(111,181),(118,189),(124,193),(124,204)]
for width,colour in [(30,'6a9f45'),(27,'946045'),(25,'36829a'),(22,'1bbbc3'),(17,'4adfd4')]:
    for start,end in zip(stream,stream[1:]):
        for step in range(15):
            col=round(start[0]+(end[0]-start[0])*step/15);row=round(start[1]+(end[1]-start[1])*step/15)
            oval(col,row,width//2,width//4,colour)
for index in range(34):
    col,row=pick(stream[1:]);rect(col+rand(-9,6),row+rand(-3,3),rand(2,6),1,pick(['b6fff0','81fae1','22c5cf']))
for col,row in [(91,155),(102,159),(127,155),(133,185),(107,190),(142,199),(104,196),(87,153)]:rock(col,row,rand(3,7))
for col in range(90,136,5):
    row=168+round(((col-113)/14)**2);rect(col,row,5,13,wood);rect(col,row,4,10,'da8546');rect(col,row,4,2,'ffd282');rect(col+1,row+4,1,5,'efad64')
fence(92,171,3,14,0)
for col in [92,134]:post(col,182)
sheet('Grove')
for col in range(66,350,15):fir(col,edges[col][0]+13,rand(28,51))
for col in range(62,349,18):bush(col,edges[col][0]+15,10)
for col,row,size,style in [(102,125,24,1),(65,145,23,0),(219,125,24,0),(326,141,24,1),(350,159,16,0)]:tree(col,row,size,style)
fence(192,139,4,12,-1);fence(302,151,3,12,1)
for col,row in [(47,158),(71,155),(199,137),(235,134),(306,146),(343,169),(317,182),(74,189),(160,201)]:bush(col,row,8)
for col,row in [(54,166),(63,158),(79,162),(84,159),(97,135),(209,149),(229,145),(243,139),(334,160),(325,174),(312,156),(256,202),(261,202),(155,188),(189,196)]:
    for count in range(5):flower(col+rand(-5,5),row+rand(-3,2))
def window(cx,cy,span=12):
    rect(cx-span//2-2,cy-2,span+4,16,wood);rect(cx-span//2,cy,span,12,'274457');rect(cx-span//2+1,cy+1,span-2,10,'468591');rect(cx-span//2+1,cy+1,span-2,3,'94d9bc');rect(cx-1,cy,2,12,wood);rect(cx-span//2,cy+5,span,2,wood);rect(cx-span//2-3,cy+12,span+6,2,'b46135');rect(cx-span//2-3,cy+12,span+6,1,'ffc875')
def roof(left,top,span,levels):
    for dy in range(levels):
        shift=round((levels-dy)*.7);rect(left+shift,top+dy,span,1,'873537')
        for dx in range(0,span-5,7):
            col=left+shift+dx+(dy//5%2)*3
            rect(col,top+dy,6,1,['fcb65e','f68041','e06234','d44e30','ac3b30'][dy%5])
            if dy%5==1:rect(col+1,top+dy,3,1,'ff9d4a')
    rect(left-1,top+levels,span+3,4,ink);rect(left-1,top+levels,span+3,2,'ad4d30')
sheet('Cottage')
oval(154,144,51,8,'72a440');rect(119,102,77,43,ink);rect(121,105,73,38,'edab64');rect(124,109,67,29,'ffe49f');rect(121,139,73,4,'895042')
for col in [122,131,165,191]:rect(col,104,3,35,wood)
rect(171,61,12,29,ink);rect(173,63,8,28,'b76344');rect(173,64,3,24,'ee9f60');rect(169,59,16,6,wood);rect(170,59,14,3,'eea161');rect(172,59,10,1,'713d36')
roof(111,74,86,34)
poly([(115,112),(150,70),(183,112),(179,114),(150,79),(120,114)],ink)
poly([(122,110),(150,77),(177,110),(177,139),(122,139)],'ffdf98')
for col in [124,174]:rect(col,109,4,32,wood)
rect(128,108,46,4,wood);rect(148,79,4,31,wood)
for sign in [-1,1]:
    line([(150,69),(150+sign*34,110)],ink,9);line([(150,69),(150+sign*34,110)],'b2432c',6);line([(150,67),(150+sign*34,108)],'ff9040',3);line([(150,66),(150+sign*34,107)],'ffd16c')
    for count in range(1,8):rect(149+sign*count*4,68+count*5,3,2,'e05b2b')
oval(150,97,9,9,wood);oval(150,97,7,7,'ffb953');oval(150,97,6,6,'315066');oval(149,96,4,4,'6eb8b1');rect(149,91,2,13,wood);rect(144,96,13,2,wood)
window(135,117,9);window(184,117,8)
rect(146,122,19,21,ink);oval(155,122,9,9,wood);rect(147,122,17,20,wood);oval(155,122,7,7,'b05930');rect(148,123,15,18,'b05930')
for col in [149,153,157,161]:rect(col,122,1,19,'dd8241')
rect(151,119,9,8,wood);rect(152,120,7,5,'ffce66');rect(155,120,1,6,wood);rect(159,132,2,2,'ffe793')
for count in range(3):rect(143-count*2,142+count*3,25+count*4,3,wood);rect(143-count*2,142+count*3,25+count*4,2,'e9a361')
for col in [132,182]:
    rect(col-6,134,14,6,'a25133');rect(col-7,134,16,2,'e5783f')
    for offset in [-5,-2,1,4]:flower(col+offset,135,'ff6041' if offset%2 else 'fff4c1')
bush(119,145,6);bush(191,145,6)
rect(180,146,3,12,wood);rect(174,140,14,9,ink);rect(175,141,12,6,'db4132');rect(175,141,12,2,'ff7d45');rect(177,144,6,1,ink);rect(185,136,1,8,wood);rect(185,136,5,3,'ffdd68')
sheet('Mill and farm')
oval(279,138,30,6,'649638')
poly([(263,86),(291,86),(301,137),(253,137)],'995b49',ink)
poly([(264,87),(288,87),(297,134),(255,134)],'e0ab73');poly([(264,87),(280,87),(285,134),(256,134)],'ffe7b0')
for col,row in [(265,113),(282,106),(286,119),(260,131),(267,109),(289,129),(267,121),(259,125)]:rect(col,row,4,2,'cf9262')
for row,span in [(103,21),(105,21),(134,24)]:rect(277-span,row,span*2,2,wood)
rect(269,122,14,15,wood);oval(276,122,7,7,wood);rect(271,121,10,15,'a45a36');rect(272,121,2,15,'dc8044');rect(279,128,2,2,'ffdc62')
poly([(252,90),(260,74),(277,61),(294,74),(302,90)],'a73d32',ink)
poly([(255,87),(262,74),(277,62),(285,77),(287,87)],'eb5d31');line([(256,85),(264,73),(277,63)],'ffa541',3)
for row in [78,83,88]:rect(260-(row-78)//2,row,33+(row-78),1,'8c3731')
rect(251,89,52,4,wood);rect(252,89,50,1,'ffae57');rect(276,50,2,14,wood);poly([(278,50),(293,53),(278,56)],'fa5238');rect(278,51,7,1,'ffcd67')
for col in [257,293]:bush(col,137,4)
for col,row in [(243,174),(273,174),(303,174),(258,191),(288,191)]:
    oval(col,row,14,7,'7eac42');rect(col-12,row-6,25,12,'70422e');rect(col-11,row-6,23,10,'af6634')
    for offset in range(-9,10,6):rect(col+offset,row-5,3,9,'833e27');rect(col+offset+3,row-5,1,9,'dc8e48')
    for count in range(7):dot(col+rand(-11,11),row+rand(-5,3),'f6ba5d')
fence(239,163,6,12,-1)
for col,row in [(39,151),(56,177),(92,185),(141,200),(196,206),(308,191),(336,178)]:rock(col,row,rand(3,7))
for col,row in [(174,192),(189,189),(221,199),(67,181),(151,199),(315,185)]:
    rect(col-1,row-3,3,4,cream);oval(col,row-4,4,2,'ac3835');rect(col-2,row-6,5,2,'ff6340');dot(col-1,row-6,cream);dot(col+2,row-5,cream)
for name,canvas in layers:canvas.save(name+'.png')
merged=Image.new('RGBA',(400,300))
for name,canvas in layers:merged.alpha_composite(canvas)
merged.resize((1200,900),0).save('check.png')
