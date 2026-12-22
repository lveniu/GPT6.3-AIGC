"""Bridge for the pinned yt-dlp release: use native downloaders and a DLL merger."""
import heapq
import importlib
import os
import tempfile
from pathlib import Path
from contextlib import ExitStack

import av
from yt_dlp.postprocessor.common import PostProcessor
from yt_dlp.utils import PostProcessingError

class LibraryMergerPP(PostProcessor):
    available = True

    def can_merge(self):
        return True

    def run(self, info):
        sources = info["__files_to_merge"]
        target = Path(info["filepath"])
        fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=target.suffix)
        os.close(fd)
        try:
            with ExitStack() as stack:
                inputs = [stack.enter_context(av.open(path)) for path in sources]
                out = stack.enter_context(av.open(tmp, "w"))
                queues = []
                for container, fmt in zip(inputs, info["requested_formats"], strict=True):
                    for kind, codec in (("video","vcodec"), ("audio","acodec")):
                        if fmt.get(codec) == "none":
                            continue
                        stream = next((s for s in container.streams if s.type == kind), None)
                        if stream is None:
                            if fmt.get(codec):
                                raise ValueError("Missing " + kind + " track")
                            continue
                        dest = out.add_stream_from_template(stream)
                        queues.append(self._packets(container, stream, dest))
                if not queues:
                    raise ValueError("No media streams")
                for _, packet, dest in heapq.merge(*queues, key=lambda x: x[0]):
                    packet.stream = dest
                    out.mux(packet)
            os.replace(tmp, target)
        except Exception as exc:
            raise PostProcessingError(str(exc)) from exc
        finally:
            Path(tmp).unlink(missing_ok=True)
        return sources, info

    @staticmethod
    def _packets(container, stream, dest):
        for packet in container.demux(stream):
            if packet.dts is not None:
                yield packet.dts * packet.time_base, packet, dest

def configure_engine():
    # yt-dlp has no public merger factory. Only replace the merger in our process.
    importlib.import_module("yt_dlp.YoutubeDL").FFmpegMergerPP = LibraryMergerPP

def download_options(directory, progress_hook=None):
    return dict(paths={"home": str(directory)}, format="bv+ba/b/bv",
                merge_output_format="mkv", hls_prefer_native=True, fixup="never",
                ffmpeg_location=str(Path(av.__file__).parent),
                outtmpl={"default": "%(title).120B [%(id)s].%(ext)s"},
                quiet=True, noprogress=True, no_color=True, windowsfilenames=True,
                socket_timeout=30, progress_hooks=[progress_hook] if progress_hook else [])
