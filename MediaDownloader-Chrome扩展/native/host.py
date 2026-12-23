"""Reddit DASH adapter. No browser credentials are accepted or stored."""
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, build_opener, Request
import heapq, json, os, re, shutil, struct, sys, tempfile, winreg
import xml.etree.ElementTree as ET
import av

def checked(url):
    u=urlsplit(url)
    if (u.scheme != 'https' or u.netloc != 'v.redd.it'
        or not re.fullmatch(r'/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',u.path)
        or u.path.rsplit('/',1)[1] in {'.','..'} or u.fragment):
        raise ValueError('不是支持的 Reddit 视频资源地址。')
    return u

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def fetch(url):
    checked(url)
    return build_opener(NoRedirect()).open(Request(url,headers={'User-Agent':'RedditVideoDesktop/1.0'}),timeout=35)

def tracks(xml, url):
    checked(url)
    root=ET.fromstring(xml)
    selected={}
    for a in root.findall('.//{*}AdaptationSet'):
        for r in a.findall('{*}Representation'):
            mime=r.get('mimeType') or a.get('mimeType') or ''
            kind=mime.split('/')[0] or a.get('contentType')
            if kind not in ('video','audio'): continue
            base=r.findtext('{*}BaseURL')
            if not base or any(e.tag.split('}')[-1] in ('SegmentTemplate','SegmentList') for parent in (a,r) for e in parent): 
                raise ValueError('暂不支持此分段清单。')
            media=urljoin(url,base.strip())
            if checked(media).path.split('/')[1]!=checked(url).path.split('/')[1]:
                raise ValueError('媒体路径与帖子清单不匹配。')
            score=(int(r.get('height') or 0),int(r.get('bandwidth') or 0))
            if kind not in selected or score>selected[kind][0]:selected[kind]=(score,media)
    if 'video' not in selected:raise ValueError('清单未提供可下载的视频轨。')
    return {k:v[1] for k,v in selected.items()}

def packets(c,s,d):
    for p in c.demux(s):
        if p.dts is not None:yield p.dts*p.time_base,p,d

def merge(inputs,target):
    with ExitStack() as stack:
        q=[]; cs={k:stack.enter_context(av.open(str(f))) for k,f in inputs.items()}
        out=stack.enter_context(av.open(str(target),'w'))
        for kind,c in cs.items():
            s=next((s for s in c.streams if s.type==kind),None)
            if s is None:raise ValueError('文件中缺少清单指定的轨道。')
            q.append(packets(c,s,out.add_stream_from_template(s)))
        for _,p,d in heapq.merge(*q,key=lambda item:item[0]):
            p.stream=d;out.mux(p)
    with av.open(str(target)) as c:
        if {s.type for s in c.streams}!=set(inputs):raise ValueError('输出轨道校验失败。')

def downloads():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders') as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k,'{374DE290-123F-4565-9164-39C4925E467B}')[0]))
    except OSError:return Path.home()/'Downloads'

def save(m,folder=None,opener=fetch):
    post=m['id'];url=m['dash']
    if not re.fullmatch('[a-z0-9]{1,16}',post):raise ValueError('帖子 ID 无效。')
    checked(url)
    with opener(url) as f:xml=f.read(2_000_001)
    if len(xml)>2_000_000:raise ValueError('视频清单过大。')
    selected=tracks(xml,url)
    dest=folder or downloads();dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as td:
        tmp=Path(td); src={}
        for kind,media in selected.items():
            src[kind]=tmp/(kind+'.mp4')
            with opener(media) as stream,src[kind].open('wb') as out:shutil.copyfileobj(stream,out,262144)
        stage=tmp/'result.mkv';merge(src,stage)
        i=0
        while True:
            suffix=f' ({i})' if i else ''
            path=dest/f'Reddit-{post}{suffix}.mkv'
            try:stage.rename(path);return str(path)
            except FileExistsError:i+=1

def main():
    try:
        n=struct.unpack('<I',sys.stdin.buffer.read(4))[0]
        if not 0<n<=65536:raise ValueError('请求大小无效。')
        msg=json.loads(sys.stdin.buffer.read(n))
        if msg.get('kind')=='x-post':
            from x_media import save_x
            path=save_x(msg,downloads())
        else:
            path=save(msg)
        result={'ok':True,'path':path}
    except Exception as exc:result={'ok':False,'error':str(exc)}
    b=json.dumps(result,ensure_ascii=True).encode()
    sys.stdout.buffer.write(struct.pack('<I',len(b))+b);sys.stdout.buffer.flush()

if __name__=='__main__': main()
