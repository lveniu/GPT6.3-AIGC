"""Download one public X status video. No browser credentials or cookies."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import re

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError
import av

def status_url(post,index):
    if not isinstance(post,str) or not re.fullmatch(r'[0-9]{1,20}',post):
        raise ValueError('X 帖子 ID 无效。')
    if index is not None and (not isinstance(index,str) or not re.fullmatch(r'[1-9][0-9]{0,3}',index)):
        raise ValueError('X 视频序号无效。')
    return f'https://x.com/i/web/status/{post}'+(f'/video/{index}' if index else '')

class Quiet:
    def debug(self,*a): pass
    info=warning=error=debug

def save_x(msg,dest):
    post=msg['post'];index=msg.get('index'); url=status_url(post,index)
    dest.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dest) as td:
        stage=Path(td)/'video.mp4'
        opts=dict(quiet=True,noprogress=True,logger=Quiet(),cachedir=False,noplaylist=True,
                  playlist_items='1',allowed_extractors=['Twitter'],fixup='never',
                  format='best[protocol=https][ext=mp4]/best*[protocol=https][ext=mp4][vcodec!=none]',
                  socket_timeout=20,retries=1,extractor_retries=1,outtmpl=str(stage))
        try:
            with YoutubeDL(opts) as y:
                info=y.extract_info(url,download=False)
                if info and info.get('_type')=='playlist':
                    info=next((x for x in info['entries'] if x),None)
                if not info or info.get('extractor_key')!='Twitter':
                    raise ValueError('此帖子没有可下载的 X 视频。')
                u=urlsplit(info.get('url') or '')
                if u.scheme!='https' or u.netloc!='video.twimg.com' or info.get('ext')!='mp4':
                    raise ValueError('未取得 X 托管的 MP4。')
                y.process_info(info)
        except DownloadError as exc:
            raise ValueError('X 未能提供此段公开 MP4；请检查视频序号、帖子可见性或稍后重试。') from exc
        with av.open(str(stage)) as clip:
            if not clip.streams.video or next(clip.decode(video=0),None) is None:
                raise ValueError('下载结果未包含可解码的视频。')
        suffix='-video-'+index if index else ''
        i=0
        while True:
            name=f'X-{post}{suffix}'+(f' ({i})' if i else '')+'.mp4'
            path=dest/name
            try:stage.rename(path);return str(path)
            except FileExistsError:i+=1