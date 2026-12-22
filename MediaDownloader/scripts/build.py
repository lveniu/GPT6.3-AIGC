from pathlib import Path
import subprocess, sys, sysconfig, os, tempfile
root = Path(__file__).resolve().parents[1]
site = Path(sysconfig.get_path("platlib"))
dist = root/"dist"
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile",
    "--windowed", "--name", "MediaDownloader-DLL", "--specpath", str(root/"build"),
    "--collect-submodules", "yt_dlp.extractor", "--collect-all", "av",
    "--add-binary", str(site/"av.libs"/"*.dll")+";av.libs",
    "--add-data", str(root/"src"/"fixtures")+";fixtures",
    str(root/"src"/"app.py")], cwd=root, check=True)
with tempfile.TemporaryDirectory() as temp:
    env = dict(os.environ, PATH=os.environ["SystemRoot"]+"\\System32", NO_PROXY="127.0.0.1,localhost")
    subprocess.run([str(dist/"MediaDownloader-DLL.exe"), "--self-check"],
                   cwd=temp, env=env, check=True, timeout=60)
