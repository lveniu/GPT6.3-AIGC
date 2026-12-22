import os, sys, threading, queue, time, subprocess
from pathlib import Path
from urllib.parse import urlsplit
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from yt_dlp import YoutubeDL
from yt_dlp.extractor import get_info_extractor

from media_engine import configure_engine, download_options
configure_engine()
if "--self-check" in sys.argv:
    from smoke import check
    check()
    sys.exit(0)
root=tk.Tk()
root.title("视频下载器 · Reddit / X")
root.geometry("580x325"); root.minsize(510,325)
box=ttk.Frame(root,padding=22); box.pack(fill="both",expand=True); box.columnconfigure(0,weight=1)
url=tk.StringVar(); folder=tk.StringVar(value=str(Path.home()/"Downloads")); status=tk.StringVar(value="准备就绪"); events=queue.Queue()
def label(s,row):
    ttk.Label(box,text=s).grid(row=row,column=0,columnspan=2,sticky="w",pady=(8,4))
label("Reddit 或 X 帖子链接",0)
entry=ttk.Entry(box,textvariable=url); entry.grid(row=1,column=0,columnspan=2,sticky="ew"); entry.focus()
label("保存到",2)
ttk.Entry(box,textvariable=folder).grid(row=3,column=0,sticky="ew")
def browse():
    d=filedialog.askdirectory()
    if d: folder.set(d)
ttk.Button(box,text="选择目录",command=browse).grid(row=3,column=1,padx=(8,0))
def worker(u,d):
    try:
        Path(d).mkdir(parents=True,exist_ok=True)
        last=[0.]
        def hook(p):
            if p["status"]=="finished": events.put(("progress","下载完成，正在处理文件…")); return
            if time.monotonic()-last[0]<0.4: return
            last[0]=time.monotonic()
            total=p.get("total_bytes") or p.get("total_bytes_estimate")
            events.put(("progress","正在下载："+("%.0f%%"%(100*p.get("downloaded_bytes",0)/total) if total else "%.1f MB"%(p.get("downloaded_bytes",0)/1048576))))
        with YoutubeDL(download_options(d, hook)) as y:
            rc=y.download([u])
        if rc: raise RuntimeError("下载未完成")
        events.put(("done",d))
    except Exception as e: events.put(("error",str(e)))
def start():
    u=url.get().strip(); d=folder.get().strip()
    try:
        v=urlsplit(u); host=v.hostname or ""
        valid=v.scheme in ("http","https") and any(host==s or host.endswith("."+s) for s in ("reddit.com","redd.it","x.com","twitter.com"))
    except ValueError: valid=False
    if not valid or not d: messagebox.showwarning("检查输入","请输入 Reddit 或 X 的完整帖子链接，并选择保存目录。"); return
    btn.state(["disabled"]); status.set("正在读取帖子…"); threading.Thread(target=worker,args=(u,d),daemon=True).start()
def poll():
    while not events.empty():
        kind,value=events.get()
        if kind=="progress": status.set(value)
        else:
            btn.state(["!disabled"])
            if kind=="done": status.set("已完成："+value)
            else: status.set("下载失败"); messagebox.showerror("下载失败",value)
    root.after(150,poll)
btn=ttk.Button(box,text="开始下载",command=start); btn.grid(row=4,column=0,sticky="w",pady=18)
ttk.Label(box,textvariable=status,wraplength=445).grid(row=5,column=0,columnspan=2,sticky="w")
def close():
    if not btn.instate(["disabled"]) or messagebox.askyesno("退出","下载尚未结束，确定退出吗？"): root.destroy()
root.protocol("WM_DELETE_WINDOW",close); poll(); root.mainloop()


