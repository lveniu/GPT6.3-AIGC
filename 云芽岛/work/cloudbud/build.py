from pathlib import Path
import json,base64
from PIL import Image
root=Path(__file__).parent
dest=root.parent.parent/'outputs'/'云芽岛'
images={}
for name in 'land rotor sprites cloud0 cloud1 cloud2 isle0 isle1 isle2 balloon'.split():
    path=root/'detail'/(name+'.png')
    if name=='rotor':
        target=Image.open(root/'rotor.png').resize((168,168),Image.Resampling.BOX)
        target.putalpha(target.getchannel('A').point(lambda value:255 if value>100 else 0))
        path=root/'sails.png'
        target.save(path)
    images[name]='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')
for path in sorted((root/'moon').glob('*.png')):
    images[path.stem]='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')
code='\n'.join((root/name).read_text(encoding='utf8') for name in ['festival.js','world.js'])
source=(root/'world.html').read_text(encoding='utf8').replace('__IMAGES__',json.dumps(images)).replace('__WORLD__',code)
(dest/'云芽岛.html').write_text(source,encoding='utf8')
