from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile, threading
import av
from yt_dlp import YoutubeDL
from media_engine import download_options

def check():
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    handler = partial(Quiet, directory=str(Path(__file__).parent/"fixtures"))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/" % server.server_port
        try:
            with YoutubeDL(download_options(tmp)) as y:
                y.process_ie_result(dict(id="smoke",title="check",extractor="local",webpage_url=base,extractor_key="Local",
                    formats=[dict(format_id="v",url=base+"video.mp4",ext="mp4",vcodec="h264",acodec="none"),
                             dict(format_id="a",url=base+"audio.m4a",ext="m4a",acodec="aac",vcodec="none")]))
            with av.open(str(next(Path(tmp).glob("*.mkv")))) as c:
                assert [s.type for s in c.streams] == ["video", "audio"]
                counts = {s.type:0 for s in c.streams}
                for packet in c.demux():
                    counts[packet.stream.type] += len(packet.decode())
                assert all(counts.values()), counts
        finally:
            server.shutdown()
