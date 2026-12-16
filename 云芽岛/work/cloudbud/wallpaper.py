from pathlib import Path
import json
import base64
import zipfile
from PIL import Image

root = Path(__file__).resolve().parent
dest = root.parents[1] / 'outputs' / '云芽岛动态壁纸'
dest.mkdir(exist_ok=True)
pack = root / 'lively-cloudbud'
pack.mkdir(exist_ok=True)

def text(name):
    return (root / name).read_text(encoding='utf8')

def section(source, start, end):
    return source[source.index(start):source.index(end, source.index(start))]

def metadata(name, values):
    (pack / name).write_text(json.dumps(values, ensure_ascii=False, indent=2), encoding='utf8')

assets = {image.stem: image for image in (root / 'moon').glob('*.png')}
assets['sprites'] = root / 'detail' / 'sprites.png'
images = {name: 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode() for name, path in assets.items()}
base, world, festival = map(text, ['world.html', 'world.js', 'festival.js'])
renderer = '\n'.join([
    section(base, 'const round=', 'let state='),
    section(base, 'function blit(', 'function sprinkle('),
    section(base, 'function move(', 'function tend('),
    section(world, 'const mod=', 'function sky('),
    section(world, 'function cascade(', 'let lastCondition='),
    festival[festival.index('function starfall('):],
    'function draw(){const night=true,dusk=false;nightSky();',
    section(world, 'ctx.save();ctx.translate(left,topEdge);', ' if(route.length)')
        .replace('route.length||keys.size', 'moving'),
    section(world, ' for(let index=0;index<8;index++){\n   const col=60+', 'function hit(')
])
renderer = renderer.replace("blit('nebula',0,0,width,height);", "blit('nebula',0,0,width,height);aurora();")
renderer = renderer.replace('sin(clock*.15)*Math.min(width*.14,62)', 'sin(clock*.068)*Math.min(width*.126,88)')
page = text('wallpaper.html').replace('__ASSETS__', json.dumps(images)).replace('__RENDERER__', renderer)
for target in [pack / 'index.html', dest / '星鲸巡游.html']:
    target.write_text(page, encoding='utf8')
metadata('LivelyInfo.json', {'AppVersion':'2.2.1.0', 'Title':'云芽岛 · 星鲸巡游', 'Desc':'灯塔掠过极光，小橘沿着溪边散步。每隔一会儿，星鲸会带来一场流星雨。', 'Author':'云芽岛', 'Type':1, 'FileName':'index.html', 'Arguments':'--pause-event true', 'IsAbsolutePath':False, 'Thumbnail':'thumbnail.jpg', 'Preview':'preview.gif'})
metadata('LivelyProperties.json', {
    'interactive': {'type':'checkbox','text':'鼠标互动 · 许愿、摸猫、风车与花瓣','value':True},
    'rate': {'type':'dropdown','text':'动画帧率','value':1,'items':['15 帧 · 省电','24 帧 · 标准','30 帧 · 流畅']},
    'showers': {'type':'checkbox','text':'定时流星雨','value':True},
    'village': {'type':'checkbox','text':'樱花小岛与木桥','value':False},
    'dim': {'type':'slider','text':'桌面压暗程度（%）','min':0,'max':60,'tick':5,'value':8}
})
if (root / 'wall-frames' / '047.png').exists():
    frames = []
    for number in range(48):
        with Image.open(root / 'wall-frames' / f'{number:03}.png') as source:
            frames.append(source.convert('RGB'))
    frames[14].save(pack / 'thumbnail.jpg', quality=94)
    frames[0].save(pack / 'preview.gif', save_all=True, append_images=frames[1:], loop=0, duration=100, optimize=False)
    with zipfile.ZipFile(dest / '云芽岛-星鲸巡游-Lively.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for name in ['LivelyInfo.json','LivelyProperties.json','index.html','thumbnail.jpg','preview.gif']:
            archive.write(pack / name, name)
print(dest)
