from art import *
import art
from PIL import ImageFilter
for variant in range(3):
    sheet('cloud'+str(variant),190,86)
    puffs=[]
    for index in range(24):
        col=rand(23,165);value=math.sin(math.pi*(col-22)/144);radius=round(7+value*rand(5,17));row=int(60-value*rand(5,32))
        puffs.append((col,row,radius))
    for index in range(30):
        col=rand(8,180);radius=min(col-1,188-col,rand(6,20));puffs.append((col,rand(55,63),radius))
    for col,row,radius in puffs:
        oval(col,row,radius,int(radius*.86),'9ad9ef')
    for col,row,radius in puffs:
        oval(col-1,row-2,radius-1,int(radius*.79),'d0f2f7')
    for col,row,radius in sorted(puffs,key=lambda item:item[1], reverse=True):
        oval(col-2,row-4,radius-2,max(1,int(radius*.71)),'fffef0')
        oval(col-1,row,radius-2,max(1,int(radius*.6)),'f3fcfc')
    for index in range(20):
        col=rand(8,150);row=rand(65,81);rect(col,row,rand(10,36),rand(1,3),pick(['caf1f9','f6fffd','dcf9f7']))
    art.image.save('cloud'+str(variant)+'.png')
for variant in range(3):
    sheet('satellite'+str(variant),104,112)
    for col in range(10,95):
        height=round(math.sqrt(1-((col-52)/43)**2)*10)
        depth=int(height*(3.1+math.sin(col*.23)*.56+math.cos(col*.46)*.45))+rand(0,4)
        rect(col,62,1,depth,pick(['67435c','8e5654','68415a','774559']))
        rect(col,62-height,1,height*2+rand(4,8),'327a4a');rect(col,62-height,1,height*2+rand(1,4),'70b842');rect(col,62-height,1,height*2,'b3dc50')
    for count in range(8):
        col=rand(18,86);rect(col,71,1,rand(6,17),'2c714b');tuft(col,68,True)
    if variant==2:
        tree(54,59,23,2);bush(29,63,4);bush(77,65,6)
        for col in range(29,71,4):flower(col,rand(65,69))
    else:
        for col in range(21,90,10):fir(col,rand(55,63),rand(12,32))
        if variant:tree(56,62,16,1)
        else:fir(47,62,52)
        bush(23,62,5);bush(73,62,9)
    art.image.save('isle'+str(variant)+'.png')
sheet('aerostat',40,54)
for row in range(36):
    span=round(17*math.sqrt(max(0,1-((row-16)/17)**2))) if row<19 else round(17-(row-18)**1.42*.222)
    span=max(5,span)
    rect(19-span,row+1,2*span+1,1,'894254')
    for col in range(-span+1,span):
        stripe=abs(col/span);shadow=col>span*.4 or row>=28
        dot(19+col,row+1,('eaa568' if shadow else 'ffefb0') if .23<stripe<.64 else ('c64036' if shadow else 'f76539'))
line([(10,11),(11,8),(15,5)],'fff1b8',2)
rect(13,36,13,3,wood);rect(14,37,11,1,'f0aa4e')
for col in [15,23]:rect(col,39,1,5,wood)
rect(14,44,11,7,wood);rect(15,45,9,4,'df8141');rect(14,44,11,2,'ffc560');rect(19,45,1,5,wood)
art.image.save('balloon.png')
sheet('sprites',192,48)
palette=dict(k='382b40',r='db4a2b',o='ff843b',y='ffcc52',w='fff4cb',b='4279aa',c='69d5d8',g='57a336',l='b3d93c',t='96603b',p='ffad7c',a='704136',d='265365',s='9d6438',u='a2eafa',m='ed7b7c')
def sprite(index,rows):
    for row,text in enumerate(rows.split()):
        for col,symbol in enumerate(text):
            if symbol in palette:dot(index%8*24+col+(24-len(text))//2,24*(index//8)+(24-len(rows.split()))//2+row,palette[symbol])
sprite(0,'''.......kkkkk..... ......kyyyyok.... .....kywwwwyk.... .....kytttttk.... .....ktttattk.... .....kttttttk.... .....kaaaawwk.... .....kttttttk.... ....ktttwaatk.... ..kktttttttak.... .kottwwttaaak.... kyyotttaaaaak.... kttttaaaaaaak.... kkkkkkkkkkkkk.... kddddddkkdddk.... .kkkkkk..kkk.....''')
sprite(1,'''...........kk..... ..........klgk.kk. .......kk.klgkklgk ......kllkklggggk. .......kggkggkkk.. ....kkkkkgkgk..... ...koyyyyokk...... ..koywwyoook...... ..kooyyoorok...... .koyooorrok....... .kooroorok........ kyoororok......... koororkk.......... korokk............ krkk.............. kk................''')
sprite(2,'''.......kkkkkk..... ......kuuuucck.... .....kck....kbk... .....kbk....kbk... .....kkkkkkkkkkk.. kk..kcccccccbkbk.. kuk.kcuwuuucbkbk.. .kuckcuuuuccbkck.. ..kcccuuucccbkck.. ...kbcccccccbkk... ....kbccccbbbkk... ....kbbbbbbbbk.... .....kkkkkkkk.....''')
sprite(3,'''..kk........kk.. ..kykk....kkok.. ..koyykkkkyoak.. ..kppoyyyyoapk.. .koyyyyooyyyook. .kyyoyyooyyoyok. kyykkyywwyykkyok kyykkywwwwykkook kyppwwwkkwwwppok .kwwwwkwwkwwwwk. ..kwwwwwwwwwwk.. ...kkwwwwwwkk... .....kkkkkk.....''')
sprite(4,'''......kkkkk...... .....kuuuucckk... .....kwuuuuucck.. .....kuuccbbuuck ......kbbkkkbcuk ......ktak..kbbk .....ktyak...kk. ....ktyak....... ...ktyak........ ..ktyak......... .ktyak.......... ktyak........... koak............ .kk.............''')
sprite(5,'''....kk....... ...kggk..kk.. ...klggkkllk. ....kgggggk.. .....kgkkk... ....kggk..... ...kkgkk..... .kkloyyokk... kgglllgllgkk. kggggggggggk. .kttttttttk.. ..kattttak... ...kkaakk.... .....kk......''')
sprite(6,'''.....kk..... ..k..yy..k.. ..y.kkkk.y.. ...kyyyyk... ..kywwyyok.. kykywyyyokyk kykyyyyookyk ..kyyoorok.. ...kooook... ..y.kkkk.y.. ..k..yy..k.. .....kk.....''')
sprite(7,'''..kk......... ..kck........ ..kcck....... ..kccck...... ..kcbbk..kk.. ..kcbbk..kck. .kkccck..kck. kcckbbk..kck. kccckbkkkkck. kdcckbbbbcck. .kddkbbbbck.. ..kk.kdddk... ......kkk....''')
sprite(8,'''....kkkkkkk.... ...kyyyyyoak... ..kywwyyyooak.. ..kyyyyyoooak.. ..krrrrrrrrrk.. kkkyyyyyyyyykkk kyyyyyyyyyyyyyk .kkkkkkkkkkkkk. ..kattpppppak.. ..katppppppak.. ..kpppkppkppk.. ..kpmwkwwkmpk.. ...kwwwwwwwk... ...krrrrrrk.... ..krokcckork... ..kwkbcckbwk... ..kpkbbbbkpk... ...kkddddkk.... ....kaakak..... ....kkk.kkk....''')
sprite(9,'''...kk....kk...... ...kykkkkok...... ...koyoyook...kk. ..kyyyywyook..kok ..kykwwwkwok..kwk ..kwwwwwwwok..kok ...kyyyyyoookkok. ...kwwyooyooyok.. ...kwwwwwwowwk... ...kwwkkwwkkwk... ....kk..kk..k....''')
sprite(10,'''.....k....... ....klk.kkk.. .kk.kgkkllk.. kllkklkggk... .kgggggkk.... ...kkgk...... ....kgk...... ....kgk......''')
sprite(11,'''.....kk..... ....klgk.kk. .kk.klgkklgk kllkkgggggk. .kggkgkkkk.. ..kkggkk.... ..koyoook... .koyyyorok.. .koyoorrok.. ..kooorok... ..krorkk.... ...kkk......''')
sprite(12,'''..kk.kk.. .krrkrrk. krmrrrrrk krwrrrrrk krrrrrrrk .krrrrrk. ..krrrk.. ...krk... ....k....''')
sprite(13,'''.....kk..... .....kk..... ....kwwk.... ....kyyk.... ..kkkyykkk.. kwwyyyyyywwk ..kkkyykkk.. ....kyyk.... ....kwwk.... .....kk..... .....kk.....''')
sprite(14,'''....kkkkk.... ...kyyyyk.... .kkkyoookkkk. kccccccccccck kccckkkkkccck kcckduuudkcck kcckduubdkcck kcckdbbbdkcck kbbckkkkccbbk .kkkkkkkkkkk.''')
sprite(15,'''..kkkk.kkkk.. .kyyyykowwwk. kyyyyykowwwwk kyookykowookk kyyyyykowwwwk kyookykowookk kyyyyykowwwwk kyookykowookk kyyyyykowwwwk kkkkkkokkkkkk .....kkk.....''')
art.image.save('sprites.png')
