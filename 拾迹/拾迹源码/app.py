import ctypes
import os
import queue
import sqlite3
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from PIL import ImageTk
from engine import export, frames, search, show_time, terms
from fast_index import Catalog
from folders import discover_folders, result_path, reveal_file


NAVY, TEAL, GRAY, BG = '#162f3b', '#067962', '#526b77', '#f1f5f6'
FONT = 'Microsoft YaHei UI'


def label(parent, text, size=10, color=NAVY, bold=False, **kwargs):
    return tk.Label(parent, text=text, bg=parent['bg'], fg=color, font=(FONT, size, 'bold' if bold else 'normal'), **kwargs)


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, font=(FONT, 10, 'bold' if primary else 'normal'),
                     bg=TEAL if primary else '#e7eff0', fg='white' if primary else NAVY,
                     activebackground='#0a6656' if primary else '#d6e7e5', activeforeground='white' if primary else NAVY,
                     cursor='hand2', command=command, relief='flat', bd=0, padx=12, pady=6)


def row(parent, pady=0):
    frame = tk.Frame(parent, bg=parent['bg'])
    frame.pack(fill='x', pady=pady)
    return frame


class Window:
    def __init__(self, root):
        self.root = root
        root.title('拾迹   ·   微信资料搜索   /   目录选择版')
        root.configure(bg=BG)
        root.geometry(f'{min(1240,root.winfo_screenwidth()-40)}x{min(820,root.winfo_screenheight()-85)}')
        root.minsize(965, 630)
        root.option_add('*Font', ('Microsoft YaHei UI', 10))
        self.chatpaths, self.paste = [], ''
        self.items, self.checked, self.issues = [], set(), []
        self.events, self.cancel = queue.Queue(), threading.Event()
        self.running = self.saving = False
        self.catalog, self.restart = Catalog(), False
        self.persist = tk.BooleanVar()
        self.filter = '全部'
        self.folder = tk.StringVar()
        self.folder_edited = False
        self.folder.trace_add('write', self.load_choice)
        self.closing = False
        self.keyword, self.start, self.end = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.docs, self.image, self.video = tk.BooleanVar(value=True), tk.BooleanVar(), tk.BooleanVar()
        self.dat = tk.BooleanVar()
        self.threshold, self.minutes = tk.StringVar(value='模糊 75%'), tk.StringVar(value='2')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Treeview', rowheight=35, font=(FONT, 10), borderwidth=0, foreground=NAVY, background='white', fieldbackground='white')
        style.map('Treeview', background=[('selected','#d9f1ea')], foreground=[('selected', '#084e45')])
        style.configure('Treeview.Heading', background='#eaf0f1', foreground=GRAY, relief='flat', font=(FONT, 9), padding=6)
        style.configure('TEntry', padding=6, bordercolor='#ccdadd', lightcolor='white', darkcolor='white')
        style.configure('TCombobox', padding=5, arrowsize=12)
        header = tk.Frame(root, bg=NAVY, padx=23, pady=12)
        header.pack(fill='x')
        label(header, '拾迹', 17, 'white', True).pack(side='left')
        label(header, '  /   微信资料搜索', 11, '#c4d9de').pack(side='left', padx=5)
        label(header, '本机处理    ·    只读搜索', 9, '#a7e7d2').pack(side='right')
        main = tk.Frame(root, bg=BG)
        main.pack(fill='both', expand=True, padx=18, pady=12)
        controls = tk.Frame(main, bg='white', padx=14, pady=10)
        controls.pack(fill='x')
        top = row(controls)
        label(top, '附件目录', 10, NAVY, True).pack(side='left', padx=(0,10))
        self.folder_field = ttk.Entry(top, textvariable=self.folder, width=10)
        self.folder_field.pack(side='left', expand=True, fill='x')
        self.folder_button = tk.Menubutton(top, bg='#e7eff0', fg=NAVY, font=(FONT, 10), cursor='hand2', padx=10, pady=6, relief='flat')
        self.folder_menu = tk.Menu(self.folder_button, tearoff=False, font=(FONT, 10))
        self.folder_button.config(menu=self.folder_menu)
        self.folder_button.pack(side='left', padx=5)
        button(top, '浏览…', self.pick).pack(side='left', padx=3)
        self.import_btn = button(top, '导入聊天', self.load)
        self.import_btn.pack(side='left', padx=3)
        self.paste_btn = button(top, '粘贴聊天', self.paste_dialog)
        self.paste_btn.pack(side='left', padx=3)
        button(top, '清空来源', self.clear).pack(side='left', padx=(3,0))
        middle = row(controls, (10,6))
        label(middle, '搜索文字', 10, NAVY, True).pack(side='left', padx=(0,10))
        field = ttk.Entry(middle, textvariable=self.keyword, font=(FONT, 12))
        field.pack(side='left', fill='x', expand=True)
        field.focus_set()
        field.bind('<Return>', self.change_query)
        ttk.Combobox(middle, textvariable=self.threshold, values=['包含原文','模糊 85%','模糊 75%','宽松 65%'], state='readonly', width=10).pack(side='left', padx=6)
        self.go = button(middle, '  搜索  ', self.begin, True)
        self.go.pack(side='left')
        options = row(controls)
        for caption, flag in [('文档正文', self.docs), ('图片识字', self.image), ('视频抽帧识字', self.video), ('检查 DAT', self.dat)]:
            tk.Checkbutton(options, text=caption, variable=flag, bg='white', fg=NAVY, activebackground='white', font=(FONT, 9)).pack(side='left', padx=(0,7))
        label(options, '时间范围', 9, GRAY).pack(side='left', padx=(5,4))
        for flag, caption in [(self.start,'至'), (self.end,'')]:
            ttk.Entry(options, textvariable=flag, width=11).pack(side='left')
            label(options, caption, 9, GRAY).pack(side='left', padx=3)
        label(options, '关联前后', 9, GRAY).pack(side='left', padx=4)
        ttk.Combobox(options, textvariable=self.minutes, values=['0','1','2','5','10','30'], state='readonly', width=3).pack(side='left')
        label(options, '分钟', 9, GRAY).pack(side='left', padx=3)
        tips = row(controls, (4,0))
        self.index_choice = tk.Checkbutton(tips, text='加密保存识字和正文（记住此目录）', variable=self.persist, command=self.save_choice, bg='white', activebackground='white', fg=NAVY, font=(FONT,9))
        self.index_choice.pack(side='left')
        tk.Button(tips, text='清除索引', relief='flat', bg='white', fg=TEAL, cursor='hand2', font=(FONT,9), command=self.erase_index).pack(side='left')
        label(tips,'空格分词需同时出现    ·    日期如 2026-12-15    ·    搜索中按回车可换词',9,GRAY).pack(side='left',padx=10)
        bottom = tk.Frame(main, bg=BG)
        bottom.pack(side='bottom', fill='x', pady=(8,0))
        self.save = button(bottom, '导出已选  0', self.save_selected, True)
        self.save.pack(side='right')
        self.log = button(bottom, '扫描详情', self.show_log)
        self.log.pack(side='right', padx=8)
        self.status = label(bottom, '请确认附件目录。聊天文字需要另行导入或粘贴。', 9, GRAY, anchor='w')
        self.status.pack(side='left', expand=True, fill='x')
        self.scan_folders(initial=True)
        tabs = row(main, 10)
        self.tabs = {}
        for category in ('全部', '聊天', '图片', '视频', '文档', '关联候选'):
            tab = button(tabs, category, lambda value=category: self.change_filter(value))
            tab.pack(side='left', padx=(0,5))
            self.tabs[category] = tab
        button(tabs, '取消勾选', lambda: self.choose_all(False)).pack(side='right')
        button(tabs, '勾选当前列表', lambda: self.choose_all(True)).pack(side='right', padx=5)
        body = tk.Frame(main, bg=BG)
        body.pack(fill='both', expand=True)
        pane = tk.Frame(body, bg='white', width=338, padx=13, pady=12)
        pane.pack(side='right', fill='y', padx=(12,0))
        pane.pack_propagate(False)
        self.heading = label(pane,'匹配详情',11,NAVY,True,anchor='w')
        self.heading.pack(fill='x')
        self.media = label(pane,'')
        self.open_btn = button(pane,'打开所在文件夹',self.reveal)
        self.preview = ScrolledText(pane, wrap='word', relief='flat', fg=GRAY, font=(FONT,10), padx=3, pady=6, spacing2=4, width=1)
        self.preview.pack(fill='both', expand=True, pady=4)
        self.intro()
        table = tk.Frame(body, bg='white')
        table.pack(side='left', fill='both', expand=True)
        cols = ('check','type','title','reason','time')
        self.tree = ttk.Treeview(table, columns=cols, show='headings', selectmode='browse')
        for key, title, width in zip(cols, ('选','类型','文件名 / 会话','匹配依据','日期与时间'), (40,54,230,152,136)):
            self.tree.heading(key, text=title, anchor='w' if key=='title' else 'center')
            self.tree.column(key, width=width, minwidth=68 if key=='title' else width, stretch=key=='title', anchor='w' if key=='title' else 'center')
        self.tree.tag_configure('candidate', foreground='#99551a', background='#fff9ef')
        self.tree.tag_configure('stripe',background='#f6f9fa')
        bar = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y')
        self.tree.pack(fill='both',expand=True)
        self.tree.bind('<Button-1>', self.toggle)
        self.result_menu = tk.Menu(self.tree, tearoff=False, font=(FONT, 10))
        self.tree.bind('<Button-3>', self.result_context)
        self.tree.bind('<space>', lambda event: self.toggle_id(self.tree.focus()))
        self.tree.bind('<<TreeviewSelect>>', self.present)
        self.change_filter('全部')
        root.after(90, self.poll)
        root.protocol('WM_DELETE_WINDOW', self.close)

    def close(self):
        if self.saving:
            messagebox.showinfo('正在导出','请等待文件复制完成。')
            return
        self.cancel.set()
        if self.running:
            self.restart = False
            self.closing = True
            self.root.withdraw()
            return
        self.catalog.reset()
        self.root.destroy()

    def scan_folders(self, initial=False):
        self.folder_button.config(text='扫描中…', state='disabled')

        def scan():
            try:
                self.events.put(('folders', (discover_folders(), initial)))
            except Exception as error:
                self.events.put(('folder_error', str(error)))

        threading.Thread(target=scan, daemon=True).start()

    def show_folders(self, folders, initial):
        self.folder_menu.delete(0, 'end')
        for path in folders:
            self.folder_menu.add_command(label=f'{path.parent.name}    ·    {path}', command=lambda value=path: self.set_folder(value))
        if not folders:
            self.folder_menu.add_command(label='未发现微信附件目录，可点「浏览」手动选择', state='disabled')
        self.folder_menu.add_separator()
        self.folder_menu.add_command(label='重新扫描目录', command=self.scan_folders)
        self.folder_menu.add_command(label='清空附件目录，仅查聊天', command=lambda: self.set_folder(''))
        self.folder_button.config(text=f'发现 {len(folders)} 个 ▾', state='normal')
        if initial and not self.folder_edited and not self.running and not self.chatpaths and not self.paste:
            if len(folders) == 1:
                self.set_folder(folders[0])
            elif len(folders) > 1:
                self.status.config(text='发现多个微信目录，请点「发现」选择要搜索的账号。')
            else:
                self.status.config(text='未发现微信附件目录，可点「浏览」手动选择。')

    def set_folder(self, path):
        self.folder.set(str(path))
        self.folder_field.xview_moveto(1)
        if not self.running and not self.saving:
            self.status.config(text='已选择附件目录，点击搜索生效。' if path else '已清空附件目录，仅搜索导入或粘贴的聊天。')

    def load_choice(self, *args):
        self.folder_edited = True
        folder = self.folder.get().strip().strip('"')
        try:
            self.persist.set(bool(folder) and self.catalog.saved_choice(Path(folder)))
        except (OSError, sqlite3.Error):
            self.persist.set(False)
            self.status.config(text='目录设置未能读取，本次默认只使用内存。')

    def save_choice(self):
        folder = self.folder.get().strip().strip('"')
        if not folder or not Path(folder).is_dir():
            self.persist.set(False)
            self.status.config(text='请先选择附件目录。')
            return
        try:
            self.catalog.set_choice(Path(folder), self.persist.get())
            self.status.config(text='已记住此目录，搜索时加密保存识字和正文。' if self.persist.get() else '只使用本次内存，已保存的索引可手动清除。')
        except (OSError, sqlite3.Error) as error:
            self.load_choice()
            messagebox.showwarning('无法保存目录设置', str(error))

    def pick(self):
        directory = filedialog.askdirectory(title='选择微信 msg 目录或其他附件目录')
        if directory:
            self.set_folder(Path(directory))

    def erase_index(self):
        if self.running:
            messagebox.showinfo('清除索引','请先停止当前搜索。')
            return
        if messagebox.askyesno('清除索引','清除所有目录的格式记录和加密内容索引？原始文件会保留。'):
            try:
                self.catalog.erase()
                self.persist.set(False)
                self.status.config(text='本机索引已清除。')
            except OSError as error:
                messagebox.showerror('索引未能清除', str(error))

    def change_query(self, event=None):
        if self.running:
            self.restart = True
            self.cancel.set()
            self.status.config(text='正在切换关键词，已完成的识别会保留…')
        else:
            self.begin()

    def clear(self):
        if self.running or self.saving:
            return
        self.folder.set('')
        self.paste = ''
        self.chatpaths.clear()
        self.catalog.reset()
        self.import_btn.config(text='导入聊天')
        self.paste_btn.config(text='粘贴聊天')
        self.reset()
        self.status.config(text='已清空本次来源与结果，原文件保留。')

    def load(self):
        paths = filedialog.askopenfilenames(title='导入明文聊天记录，支持多选', filetypes=[('聊天记录','*.txt *.csv *.json *.jsonl')])
        if paths:
            self.chatpaths = list(dict.fromkeys(self.chatpaths + [Path(path) for path in paths]))
            self.import_btn.config(text=f'已导入 {len(self.chatpaths)} 份')
            self.status.config(text='已添加 ' + '、'.join(path.name for path in self.chatpaths)[:60] + '，点击搜索生效。')

    def paste_dialog(self):
        dialog = tk.Toplevel(self.root, bg='white', padx=16, pady=14)
        dialog.title('粘贴聊天记录')
        dialog.geometry('660x435')
        dialog.transient(self.root)
        dialog.grab_set()
        label(dialog, '粘贴一段会话，尽量保留日期、时间和文件名', 11, NAVY, True).pack(anchor='w')
        label(dialog, '示例    2026-12-15 09:30 小林：把昨天的报价单发我一下。', 9, GRAY).pack(anchor='w',pady=6)
        text = ScrolledText(dialog, wrap='word', font=(FONT,10), height=10, width=40, undo=True)
        text.insert('1.0', self.paste)
        text.pack(fill='both', expand=True)
        text.focus_set()

        def accept():
            self.paste = text.get('1.0','end-1c').strip()
            self.paste_btn.config(text='已粘贴 ✓' if self.paste else '粘贴聊天')
            dialog.destroy()

        button(dialog, '使用这段聊天', accept, True).pack(anchor='e',pady=(10,0))

    def intro(self):
        self.heading.config(text='如何找回资料')
        self.media.pack_forget()
        self.open_btn.pack_forget()
        self.write('01    确认附件目录\n点「发现」选择微信账号或重新扫描，也可点「浏览」手动选择。\n\n02    加入聊天线索\n粘贴原文或导入 TXT、CSV、JSON、JSONL。不会直接读取加密消息库。\n\n03    输入记得的文字\n例如「露营 合照」。命中聊天后，前后 3 条消息中的同名文件和时间相近的附件会列为候选。\n\n04    核对后勾选导出\n右键结果可定位原文件。橙色候选可能来自其他会话，请查看依据。')

    def write(self, content):
        self.preview.config(state='normal')
        self.preview.delete('1.0','end')
        self.preview.insert('1.0', content)
        self.preview.config(state='disabled')

    def reset(self):
        self.items.clear()
        self.checked.clear()
        self.issues.clear()
        self.change_filter('全部')
        self.intro()
        self.count()

    def begin(self):
        if self.running:
            self.restart = False
            self.cancel.set()
            self.go.config(text='停止中…')
            return
        if self.saving:
            return
        try:
            terms(self.keyword.get())
            folder = self.folder.get().strip().strip('"')
            if folder and not Path(folder).is_dir():
                raise ValueError('附件目录不存在，请重新选择。')
            sources = self.chatpaths + ([self.paste] if self.paste else [])
            if not folder and not sources:
                raise ValueError('请先选择附件目录，或导入、粘贴聊天。')
            try:
                start, end = [datetime.strptime(value.get().strip(), '%Y-%m-%d').date() if value.get().strip() else None for value in (self.start,self.end)]
            except ValueError:
                raise ValueError('请用 2026-12-15 这样的日期格式，或留空。')
            if start and end and start > end:
                raise ValueError('开始日期不能晚于结束日期。')
            config = dict(folder=Path(folder) if folder else None, chats=sources, query=self.keyword.get(),
                          catalog=self.catalog, persist=self.persist.get(),
                          threshold=100 if self.threshold.get()=='包含原文' else int(self.threshold.get()[-3:-1]),
                          minutes=int(self.minutes.get()), start=start, end=end, docs=self.docs.get(), dat=self.dat.get(),
                          ocr=[kind for kind, flag in [('图片',self.image), ('视频',self.video)] if flag.get()])
        except ValueError as error:
            messagebox.showinfo('请检查搜索条件', str(error))
            return
        self.reset()
        self.running = True
        self.index_choice.config(state='disabled')
        self.cancel.clear()
        self.go.config(text='停止搜索')
        self.status.config(text='正在读取搜索来源…')

        def run():
            try:
                result = search(config, self.cancel, lambda name, data: self.events.put((name,data)))
                self.events.put(('done', result[1:]))
            except Exception as error:
                self.events.put(('error', str(error)))

        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        added = False
        for iteration in range(350):
            try:
                action, data = self.events.get_nowait()
            except queue.Empty:
                break
            if action == 'folders':
                self.show_folders(*data)
            elif action == 'folder_error':
                self.show_folders([], False)
                messagebox.showwarning('目录扫描失败', data + '\n可点「浏览」手动选择目录。')
            elif action == 'hit':
                self.items.append(data)
                self.insert(len(self.items)-1)
                added = True
                for category in ('全部', data.kind, '关联候选' if not data.score else None):
                    if category:
                        self.totals[category] += 1
            elif action == 'status':
                if not self.restart:
                    self.status.config(text=data)
            elif action in ('done', 'error'):
                self.running = False
                if self.closing:
                    self.close()
                    return
                self.index_choice.config(state='normal')
                self.go.config(text='  搜索  ')
                if self.restart:
                    self.restart = False
                    self.begin()
                    continue
                if action == 'error':
                    self.status.config(text='搜索中断')
                    messagebox.showerror('搜索中断', data)
                    continue
                errors, hidden, skipped, examined = data
                self.issues = [f'检查文件 {examined:,} 个，匹配 {len(self.items):,} 项。', f'跳过 {hidden:,} 个 DAT。勾选“检查 DAT”可尝试识别常规图片和视频，不处理加密内容。',
                               f'{skipped} 个文档没有可提取的正文、格式不支持或超过 32 MB。', f'读取异常 {len(errors)} 项。', *errors[:200]]
                status = '已停止' if self.cancel.is_set() else '搜索完成'
                stats = f'复用 {self.catalog.reused:,} 项  ·  新处理 {self.catalog.recognized:,} 项  ·  省识字 {self.catalog.saved_frames:,} 帧  ·  新查格式 {self.catalog.probed:,} 项'
                self.issues.insert(1, stats)
                self.status.config(text=f'{status}  ·  找到 {len(self.items):,} 项  ·  {stats}  ·  异常 {len(errors)} 项')
                if not self.checked:
                    self.items.sort(key=lambda item: (-item.score, item.why == '时间候选', -(item.time.toordinal() if item.time else 0)))
                self.change_filter(self.filter)
                if not self.items:
                    self.heading.config(text='已停止，结果不完整' if self.cancel.is_set() else '未找到匹配项')
                    self.write('试试更短的关键词、放宽匹配度或取消日期限制。\n\n图片和视频需要勾选识字才能搜索画面文字。\n\n' + '\n'.join(self.issues[:5]))
            elif action in ('saved','save_error'):
                self.saving = False
                self.count()
                if action == 'save_error':
                    messagebox.showerror('导出未完成',data)
                else:
                    directory, count, errors = data
                    self.status.config(text=f'已导出 {count} 项，复制失败 {len(errors)} 项。')
                    if errors:
                        messagebox.showwarning('部分文件复制失败', '详见导出目录中的未能复制.txt')
                    os.startfile(directory)
        if added:
            for name, tab in self.tabs.items():
                tab.config(text=f'{name}  {self.totals[name]}')
        self.root.after(30 if self.running else 65, self.poll)

    def insert(self, index):
        item = self.items[index]
        if self.filter not in ('全部', item.kind) and not (self.filter == '关联候选' and not item.score):
            return
        reason = item.why + (f' {item.score}%' if item.score else '')
        self.tree.insert('', 'end', iid=str(index), values=('☑' if index in self.checked else '☐', item.kind, item.title, reason, show_time(item.time)[2:16]),
                         tags=('candidate' if not item.score else 'stripe' if index%2 else 'plain',))

    def change_filter(self, value):
        self.filter = value
        self.tree.delete(*self.tree.get_children())
        counts = dict.fromkeys(self.tabs,0)
        self.totals = counts
        for index, item in enumerate(self.items):
            self.insert(index)
            counts[item.kind] += 1
            counts['全部'] += 1
            counts['关联候选'] += int(not item.score)
        for name, tab in self.tabs.items():
            active = name == value
            tab.config(bg=NAVY if active else BG, fg='white' if active else GRAY, text=f'{name}  {counts[name]}')
        rows = self.tree.get_children()
        if rows:
            self.tree.selection_set(rows[0])
            self.tree.focus(rows[0])
        else:
            self.intro()

    def toggle(self, event):
        if self.tree.identify_column(event.x) == '#1':
            self.toggle_id(self.tree.identify_row(event.y))

    def toggle_id(self, identity):
        if identity:
            index = int(identity)
            self.checked.symmetric_difference_update({index})
            self.tree.set(identity, 'check', '☑' if index in self.checked else '☐')
            self.count()

    def choose_all(self, yes):
        if not yes:
            self.checked.clear()
        for identity in self.tree.get_children():
            if yes:
                self.checked.add(int(identity))
            self.tree.set(identity, 'check', '☑' if yes else '☐')
        self.count()

    def count(self):
        if not self.saving:
            self.save.config(text=f'导出已选  {len(self.checked)}')

    def present(self, event):
        if not self.tree.selection():
            return
        item = self.items[int(self.tree.selection()[0])]
        self.heading.config(text=item.why + (f'    {item.score}%' if item.score else '    ·    请核对'))
        self.media.pack_forget()
        self.open_btn.pack_forget()
        extra = ''
        if result_path(item):
            self.open_btn.pack(side='bottom', fill='x')
        if item.kind in ('图片','视频'):
            try:
                if item.kind == '视频' and item.frame is not None:
                    import cv2
                    from PIL import Image
                    video = cv2.VideoCapture(str(item.path))
                    try:
                        video.set(cv2.CAP_PROP_POS_FRAMES, item.frame)
                        valid, pixels = video.read()
                        if not valid:
                            raise ValueError('画面不可用')
                        picture = Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB))
                    finally:
                        video.release()
                else:
                    _, picture = next(frames(item.path, item.kind, (.25,)))
                picture.thumbnail((305, max(75,min(195,self.root.winfo_height()-600))))
                self.photo = ImageTk.PhotoImage(picture)
                self.media.config(image=self.photo)
                self.media.pack(before=self.preview.master, pady=5)
            except Exception:
                extra = '\n画面预览不可用。\n'
        self.write(f'{item.title}\n{show_time(item.time)}\n{extra}\n{item.detail}\n\n来源\n{item.path or item.source}')

    def result_context(self, event):
        identity = self.tree.identify_row(event.y)
        if not identity:
            return 'break'
        self.tree.selection_set(identity)
        self.tree.focus(identity)
        path = result_path(self.items[int(identity)])
        self.result_menu.delete(0, 'end')
        if path:
            self.result_menu.add_command(label='打开所在文件夹并选中文件', command=lambda: self.reveal(path))
        else:
            self.result_menu.add_command(label='粘贴的聊天没有源文件', state='disabled')
        try:
            self.result_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.result_menu.grab_release()
        return 'break'

    def reveal(self, path=None):
        if path is None and self.tree.selection():
            path = result_path(self.items[int(self.tree.selection()[0])])
        if path:
            try:
                reveal_file(path)
            except OSError as error:
                messagebox.showwarning('无法打开所在文件夹', str(error))

    def show_log(self):
        box = tk.Toplevel(self.root)
        box.title('扫描详情')
        text = ScrolledText(box, width=82, height=20, wrap='word', padx=15, pady=10)
        text.pack(fill='both', expand=True)
        text.insert('1.0','\n\n'.join(self.issues) or '完成一次搜索后，可查看跳过的文件和读取异常。')
        text.config(state='disabled')

    def save_selected(self):
        if self.saving:
            return
        if not self.checked:
            messagebox.showinfo('选择结果','请在结果左侧勾选想要导出的项目。')
            return
        target = filedialog.askdirectory(title='选择导出位置，将新建独立目录')
        if not target:
            return
        selected = [self.items[index] for index in sorted(self.checked)]
        self.saving = True
        self.save.config(text='正在复制…')

        def run():
            try:
                self.events.put(('saved', export(selected, Path(target))))
            except Exception as error:
                self.events.put(('save_error', str(error)))

        threading.Thread(target=run, daemon=True).start()


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['--self-check']:
        import tempfile
        import traceback
        try:
            from check import verify
            verify(Window)
        except Exception:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', prefix='shiji-self-check-',suffix='.log',delete=False) as log:
                traceback.print_exc(file=log)
            sys.exit(1)
        sys.exit(0)
    ctypes.windll.user32.SetProcessDPIAware()
    main = tk.Tk()
    Window(main)
    main.mainloop()
