import json
import os
import tempfile
import threading
import tkinter as tk
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from engine import FrameCache, export, match, messages, recognize, search, when
from fast_index import Catalog
from folders import discover_folders, result_path, reveal_file


def verify(window):
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    def require(condition, label):
        if not condition:
            raise RuntimeError(label)

    with tempfile.TemporaryDirectory(prefix='shiji-check-') as directory:
        folder = Path(directory) / '资料'
        folder.mkdir()
        index_file = Path(directory) / 'index.sqlite'
        catalog = Catalog(index_file)
        catalog.set_choice(folder, True)
        require(catalog.saved_choice(folder) and not catalog.saved_choice(folder.parent), '加密设置按目录隔离')
        catalog.set_choice(folder, False)
        require(not catalog.saved_choice(folder), '关闭加密设置')
        image = Image.new('RGB', (720, 360), 'white')
        font = ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/'msyh.ttc'), 66)
        ImageDraw.Draw(image).text((78, 112), '杭州春日露营', font=font, fill='black')
        image.save(folder/'a.png')
        movie = cv2.VideoWriter(str(folder/'b.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 10, image.size)
        for index in range(20):
            movie.write(np.asarray(image)[:,:,::-1].copy())
        movie.release()
        with zipfile.ZipFile(folder/'安排.docx','w') as archive:
            archive.writestr('word/document.xml', '<doc><p>杭州春日露营</p></doc>')
        (folder/'c.dat').write_bytes(b'not a picture')
        (folder/'预算.txt').write_text('仅检查附件线索', encoding='utf8')
        image.save(folder/'d.png')
        stamp = when('2026-09-02 10:22:45').timestamp()
        os.utime(folder/'d.png', (stamp,stamp))
        conversation = folder/'测试.csv'
        conversation.write_text('会话,发送人,内容,时间,附件\n同学,小林,杭州春日露营,2026-09-02 10:22:00,\n同学,小李,附件,2026-09-02 10:23:00,预算.txt\n另一个群,小吴,无关信息,2026-09-02 10:22:00,不相关.txt', encoding='utf-8-sig')
        config = dict(folder=folder, query='杭州 春日露营', chats=[conversation], minutes=2, start=None, end=None, threshold=75, docs=True, ocr=[], catalog=catalog)
        results, issues, hidden, _, _ = search(config, threading.Event(), lambda *args: None)
        require(not issues and hidden == 1 and {item.why for item in results} == {'时间候选','同名候选','文档正文','聊天文字'}, str(issues) + str([item.why for item in results]))
        require('无关信息' not in results[0].detail and '预算.txt' in results[0].detail, '会话隔离')
        require(match(['杭州春天露营'], '相约杭州春日露营', 75) and not match(['杭州春天露营'], '相约杭州春日露营', 100), '模糊检索')
        require(list(messages('小明 2026-09-02 10:22\n春日露营', '.txt', '组'))[0].body=='春日露营', '粘贴聊天')
        for suffix in ['.json','.jsonl']:
            sample = {'content':'露营','sender':'小张','time':1788315720}
            require(list(messages(json.dumps([sample] if suffix=='.json' else sample), suffix,'组'))[0].stamp is not None, suffix)
        exported, count, errors = export([item for item in results if item.score],folder)
        require(count==2 and not errors and len(list(exported.rglob('*.docx')))==1 and not list(exported.rglob('*.png')), '选择导出')
        require('预算.txt' not in (exported/'聊天记录.txt').read_text(encoding='utf-8-sig'), '不导出上下文')
        image.save(folder/'e.dat', format='PNG')
        config.update(ocr=['图片','视频'], query='春日露营', dat=True, persist=True)
        results, issues, *_ = search(config, threading.Event(), lambda *args: None)
        require(not issues and {'图片','视频'} <= {item.kind for item in results if item.score}, '识字 ' + str(issues) + str([item.why for item in results]))
        require(catalog.saved_frames >= 2, '普通图片与 DAT 画面未复用')
        root = tk.Tk()
        root.withdraw()
        base = Path(directory) / '微信资料'
        accounts = [base/'xwechat_files'/'账号一'/'msg', base/'xwechat_files'/'账号二'/'msg', base/'WeChat Files'/'旧账号'/'FileStorage']
        for account in accounts:
            account.mkdir(parents=True)
        (base/'xwechat_files'/'无附件').mkdir()
        candidates = discover_folders([base, base/'xwechat_files', base/'不存在'])
        require(candidates == sorted(accounts), '多账号路径发现与去重')
        with patch.object(window, 'scan_folders'):
            gui = window(root)
        gui.show_folders(candidates, True)
        require(not gui.folder.get(), '多账号不应自动选择')
        gui.show_folders([accounts[0]], True)
        require(gui.folder.get()==str(accounts[0]), '单账号未自动填入')
        gui.show_folders(candidates, False)
        gui.folder_menu.invoke(1)
        chosen = gui.folder.get()
        gui.show_folders([], False)
        require(chosen == str(candidates[1]) and gui.folder.get()==chosen, '重扫覆盖所选路径')
        gui.folder_menu.invoke('end')
        require(not gui.folder.get(), '清空附件目录失败')
        gui.items = results
        gui.change_filter('图片')
        gui.choose_all(True)
        require(len(gui.checked)==3, '图片勾选')
        before = gui.checked.copy()
        first, second = gui.tree.get_children()[:2]
        selected_path = results[int(second)].path
        event = SimpleNamespace(y=40, x_root=10, y_root=10)
        with patch.object(gui.tree, 'identify_row', return_value=second), patch.object(gui.result_menu, 'tk_popup'), patch.object(gui, 'reveal') as jump:
            gui.result_context(event)
            require(gui.tree.selection()==(second,) and gui.checked==before, '右键选行或勾选状态错误')
            gui.tree.selection_set(first)
            gui.result_menu.invoke(0)
            jump.assert_called_once_with(selected_path)
        require(result_path(next(item for item in results if item.kind=='聊天'))==conversation, '导入聊天源文件定位')
        require(result_path(SimpleNamespace(path=None, kind='聊天', source='粘贴的聊天')) is None, '粘贴聊天没有路径')
        with patch('folders.subprocess.Popen') as select_file, patch('folders.os.startfile') as open_dir:
            reveal_file(selected_path)
            require(select_file.call_args.args[0][1:]==['/select,', selected_path], '资源管理器定位参数错误')
            reveal_file(folder/'已移走.png')
            open_dir.assert_called_once_with(folder)
        for kind in ('图片', '视频'):
            gui.change_filter(kind)
            for identity in gui.tree.get_children():
                gui.tree.selection_set(identity)
                gui.present(None)
                require(gui.media.winfo_manager() == 'pack', f'{kind}预览失败 {gui.items[int(identity)].title}')
        gui.close()
        require(index_file.exists() and '春日露营'.encode() not in index_file.read_bytes(), '内容索引不得以明文保存')
        catalog.reset()
        with patch('engine.recognize', side_effect=RuntimeError('重复识字')), patch('engine.document', side_effect=RuntimeError('重复读文档')), patch('engine.detect', side_effect=RuntimeError('重复检查文件头')):
            again, issues, hidden, *_ = search(config, threading.Event(), lambda *args: None)
            require(not issues and hidden==1 and len(again)==len(results) and catalog.saved_frames==0, f'索引重载失败 {issues}')
            config.update(query='杭州', dat=False)
            filtered, issues, *_ = search(config, threading.Event(), lambda *args: None)
            require(not issues and len(filtered)==len(results)-1 and not any(item.title=='e.dat' for item in filtered), '切换 DAT 和搜索词')
        (folder/'预算.txt').write_text('杭州新报价', encoding='utf8')
        (folder/'d.png').unlink()
        (folder/'杭州新增.txt').write_text('新增', encoding='utf8')
        changed, issues, *_ = search(config, threading.Event(), lambda *args: None)
        require(not issues and any(item.title=='预算.txt' and item.why=='文档正文' for item in changed) and any(item.title=='杭州新增.txt' for item in changed) and not any(item.title=='d.png' for item in changed), '新增、修改和删除刷新')
        catalog.erase()
        require(not index_file.exists(), '清除索引失败')
        config.update(persist=False, dat=True)
        with patch('engine.recognize', return_value=[(0, '杭州')]) as identify:
            search(config, threading.Event(), lambda *args: None)
            initial_calls = identify.call_count
            require(initial_calls >= 3, '媒体识别未执行')
            (folder/'新增文件.txt').write_text('杭州', encoding='utf8')
            search(config, threading.Event(), lambda *args: None)
            require(identify.call_count == initial_calls, '目录新增文件导致重复识字')
            image.save(folder/'更新.png')
            search(config, threading.Event(), lambda *args: None)
            require(identify.call_count == initial_calls+1, '增量识字失败')
            config.update(persist=True)
            search(config, threading.Event(), lambda *args: None)
            catalog.reset()
            search(config, threading.Event(), lambda *args: None)
            require(identify.call_count == initial_calls+1, '启用持久化未复用已有识别')
        catalog.erase()

        copies = Path(directory) / '重复媒体'
        copies.mkdir()
        for name in ('first.png', 'second.png', 'third.dat'):
            (copies/name).write_bytes((folder/'a.png').read_bytes())
        for name in ('first.mp4', 'second.mp4'):
            (copies/name).write_bytes((folder/'b.mp4').read_bytes())
        config.update(folder=copies, chats=[], persist=False)
        from engine import frames
        unique_frames = {picture.tobytes() for _, picture in frames(folder/'b.mp4', '视频', (.05,.27,.5,.73,.95))}
        unique_frames.add(image.tobytes())
        with patch('engine.recognizer') as factory:
            model = factory.return_value
            model.return_value = ([(None, '杭州')], None)
            hits, issues, *_ = search(config, threading.Event(), lambda *args: None)
            require(not issues and {item.path for item in hits} == set(copies.iterdir()), '重复媒体路径被丢弃')
            require(model.call_count==len(unique_frames) and catalog.saved_frames==13-len(unique_frames), '跨文件并行去重失败')
            require(all(item.frame==0 for item in hits), '首个命中画面定位错误')
            catalog.erase()
            stop = threading.Event()
            cache = FrameCache()
            alternate = image.copy()
            alternate.putpixel((1, 1), (254, 255, 255))
            model.reset_mock()
            model.side_effect = [RuntimeError('模拟中断'), ([(None, '杭州')], None), ([(None, '新字幕')], None)]
            try:
                cache.read(np.asarray(image), model, stop)
            except RuntimeError as error:
                require(str(error)=='模拟中断', '识字错误未传递')
            stop.set()
            require(cache.read(np.asarray(image), model, stop) is None, '停止后继续识别')
            stop.clear()
            with patch('engine.frames', return_value=[(2,image),(18,alternate),(39,image)]):
                actual = recognize(folder/'b.mp4', '视频', stop, cache)
            require(actual==[(2,'杭州'),(18,'新字幕'),(39,'杭州')] and model.call_count==3, '画面差异或帧号丢失')
