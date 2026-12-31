"""Rebuild the local API 26 AAR with NDK r29, a JDK and the bundled full source archive."""
from pathlib import Path
import os
import subprocess
import sys
import zipfile

source=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
ndk=Path(os.environ["ANDROID_NDK_HOME"]).resolve()
builder=ndk/("ndk-build.cmd" if os.name=="nt" else "ndk-build")
root.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(source/"hev-socks5-tunnel-2.21.0-full.zip") as z:
    z.extractall(root)
def run(*args):
    subprocess.run([str(x) for x in args],check=True,cwd=root)
run(builder,"-j8","APP_PLATFORM=android-26","APP_MODULES=hev-socks5-tunnel","REV_ID=2.21.0")
(root/"classes").mkdir(exist_ok=True)
run("javac","--release","8","-d","classes","jni/android/hev/htproxy/TProxyService.java")
run("jar","cf","classes.jar","-C","classes","hev/htproxy/TProxyService.class")
target=source.parent/"app/vendor/hev-socks5-tunnel-api26.aar"
temp=root/target.name
with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("AndroidManifest.xml",'<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="hev.socks5.tunnel"><uses-sdk android:minSdkVersion="26" /></manifest>')
    z.writestr("proguard.txt","-keep class hev.htproxy.** { *; }\n")
    z.write(root/"classes.jar","classes.jar")
    for abi in ("arm64-v8a","armeabi-v7a","x86_64","x86"):
        lib=abi+"/libhev-socks5-tunnel.so"
        z.write(root/"libs"/lib,"jni/"+lib)
target.write_bytes(temp.read_bytes())
print("Built",target.name)
