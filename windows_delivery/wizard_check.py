"""Interactive Windows: target only an isolated Setup.exe and cancel before install."""
import ctypes as ct
from ctypes import wintypes as wt
import subprocess
import time
import deferred_checks as t


def wizard():
    user=ct.WinDLL('user32',use_last_error=True)
    callback=ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    process=subprocess.Popen([t.RUN/'Setup.exe'],cwd=t.RUN,env=t.ENV)
    target=t.BASE/'Мастер отмена'
    def owns(h):
        pid=wt.DWORD()
        user.GetWindowThreadProcessId(wt.HWND(h),ct.byref(pid))
        return pid.value==process.pid and process.poll() is None
    def send(h,message,n=0,value=0):
        result=ct.c_size_t()
        if not owns(h) or not user.SendMessageTimeoutW(wt.HWND(h),message,n,value,2,10000,ct.byref(result)):
            raise RuntimeError(('wizard unavailable',h,message,ct.get_last_error()))
        return result.value
    def widgets(parent=None):
        result={}
        @callback
        def visit(h,_):
            if owns(h) and user.IsWindowVisible(wt.HWND(h)):
                title=ct.create_unicode_buffer(4096)
                try:send(h,13,len(title),title)
                except RuntimeError:return True
                cls=ct.create_unicode_buffer(100)
                user.GetClassNameW(wt.HWND(h),cls,100)
                if title.value or 'EDIT' in cls.value.upper():
                    result[title.value]=h
            return True
        user.EnumChildWindows(wt.HWND(parent),visit,0)
        return result
    def post(h,message,key=0):
        if not owns(h) or not user.PostMessageW(wt.HWND(h),message,key,0):
            raise RuntimeError('wizard PID no longer owned')
    def page(text):
        try:return t.wait(lambda:widgets(window).get(text),8)
        except TimeoutError:raise AssertionError('missing '+text+' on '+str(list(widgets(window))[:5])) from None
    window=None
    try:
        window=t.wait(lambda:widgets().get('Установка Нейрополиса x64'),15)
        dpi=user.GetDpiForWindow(wt.HWND(window))
        page('Для вычислений')
        time.sleep(.5)
        for option,expected in [('Рабочее место','Client,Studio'),('Всё на одном ПК','Manager,Client,Studio'),('Для вычислений','Manager')]:
            print(option,flush=True)
            send(page(option),0xf5)
            send(page('Далее'),0xf5)
            page('Каталог установки')
            if option=='Рабочее место':
                send(page(''),12,0,ct.c_wchar_p(str(target)))
            send(page('Далее'),0xf5)
            if option=='Рабочее место':page('Подключение менеджеров можно настроить позже в Клиенте.')
            else:page('0')
            if option=='Для вычислений':
                port=page('0')
                send(port,12,0,ct.c_wchar_p('70000'))
                send(page('Далее'),0xf5)
                page('Введите порт от 1024 до 65535 или 0 для автоматического выбора.')
                send(port,12,0,ct.c_wchar_p('0'))
            send(page('Далее'),0xf5)
            page('Будет установлено или восстановлено: '+expected)
            page('Каталог: '+str(target))
            send(page('Назад'),0xf5)
            if option!='Для вычислений':
                send(page('Назад'),0xf5)
                page('Каталог установки')
                send(page('Назад'),0xf5)
        post(page('Отмена'),0xf5)
        t.must(process.wait(timeout=12)==2 and not target.exists(),'cancel wrote target')
        return dict(dpi=dpi,presets=3,cancel=True,back=True,invalid_port_refused=True,
                    target_absent=True)
    finally:
        if process.poll() is None:
            if window and owns(window):post(window,0x10)
            try:process.wait(timeout=8)
            except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)



def wizard_apply():
    """Real Windows wizard: select Manager, configure a new isolated profile,
    install and read back the settings saved by the bundled worker."""
    import json
    engine=t.BASE/'wizard-engine';(engine/'c').mkdir(parents=True)
    for name in ('ULTRA-CONTROL.py','c/openai_server.py'):(engine/name).touch()
    (engine/'c/version.py').write_text("__version__='2.1.0'",'utf8')
    cli="import sys\nprint('colibri 2.1.0' if '--version' in sys.argv else 'serve --ctx --port --model')\nsys.exit(0)\n"
    cli+='\n'.join(f'common.add_argument({f!r})' for f in ('--model','--ram','--ctx','--gpu','--cap','--ngen','--no-tune-profile','--no-think','--host','--port','--model-id','--kv-slots','--max-queue','--queue-timeout'))+'\n'+'\n'.join(f'def {n}(): pass' for n in ('serve_pidfile','serve_stopfile','_watch_stop_file'))
    (engine/'c/coli').write_text(cli,'utf8');models=t.BASE/'wizard-models';models.mkdir()
    target=t.BASE/'Мастер применение';slot_port=t.free_port()
    user=ct.WinDLL('user32',use_last_error=True);callback=ct.WINFUNCTYPE(wt.BOOL,wt.HWND,wt.LPARAM)
    process=subprocess.Popen([t.RUN/'Setup.exe'],cwd=t.RUN,env=t.ENV)
    window=None
    def owns(h):
        pid=wt.DWORD();user.GetWindowThreadProcessId(wt.HWND(h),ct.byref(pid));return pid.value==process.pid and process.poll() is None
    def send(h,msg,n=0,value=0):
        result=ct.c_size_t()
        if not owns(h) or not user.SendMessageTimeoutW(wt.HWND(h),msg,n,value,2,10000,ct.byref(result)):
            raise RuntimeError(('wizard command unavailable',msg,ct.get_last_error()))
        return result.value
    def widgets(parent=None):
        rows=[]
        @callback
        def visit(h,_):
            if owns(h) and user.IsWindowVisible(wt.HWND(h)):
                title=ct.create_unicode_buffer(4096);cls=ct.create_unicode_buffer(128);rect=wt.RECT()
                try:send(h,13,len(title),title)
                except RuntimeError:return True
                user.GetClassNameW(wt.HWND(h),cls,128);user.GetWindowRect(wt.HWND(h),ct.byref(rect))
                rows.append((title.value,cls.value,h,rect.top))
            return True
        user.EnumChildWindows(wt.HWND(parent),visit,0);return rows
    def find(text,timeout=12):
        return t.wait(lambda:next((h for title,cls,h,y in widgets(window) if title==text),None),timeout)
    def click(text,timeout=12):send(find(text,timeout),0xf5)
    try:
        window=t.wait(lambda:next((h for title,cls,h,y in widgets() if title=='Установка Нейрополиса x64'),None),20)
        click('Для вычислений');click('Далее');find('Каталог установки')
        edit=t.wait(lambda:next((h for title,cls,h,y in widgets(window) if 'EDIT' in cls.upper()),None),10)
        send(edit,12,0,ct.c_wchar_p(str(target)));click('Далее');find('0')
        rows=sorted((r for r in widgets(window) if 'EDIT' in r[1].upper()),key=lambda r:r[3]);t.must(len(rows)==4,[(x[0],x[1]) for x in rows])
        for row,value in zip(rows,(str(engine),str(models),'0','slot1 '+str(slot_port))):send(row[2],12,0,ct.c_wchar_p(value))
        click('Далее');find('Будет установлено или восстановлено: Manager');click('Установить')
        find('Готово',220)
        messages=[title for title,cls,h,y in widgets(window)]
        actual=next((msg for msg in messages if msg.startswith('Настройки сохранены. Порт HTTPS: ')),None)
        t.must(actual is not None,[msg for msg in messages if 'настройки' in msg.lower()])
        cfg=json.loads((target/'Manager'/'Data'/'manager-core-v1'/'manager.json').read_text(encoding='utf8'))
        t.must(cfg['listen_port']>=1024 and cfg['listen_port']!=slot_port and str(cfg['listen_port']) in actual,'auto port not shown')
        t.must(cfg['colibri_root']==str(engine) and cfg['models_root']==str(models) and cfg['bind_host']=='127.0.0.1','configuration not applied')
        find('Открыть Менеджер');click('Готово');t.must(process.wait(timeout=15)==0,'wizard did not finish')
        return {'real_wizard':True,'configured':True,'actual_port':cfg['listen_port'],'launch_button_present':True,'core_not_claimed_running':'Ядро не подтверждено' in actual}
    finally:
        if process.poll() is None:
            if window and owns(window):user.PostMessageW(wt.HWND(window),0x10,0,0)
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)

if __name__=='__main__':
    t.must(not (t.REPORT/'deferred-results.json').exists(),'fresh W61D_TEST_REPORT_DIR required')
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--apply-config',action='store_true');a=p.parse_args()
    if a.apply_config:t.case('setup wizard installs and saves Manager configuration','REAL',wizard_apply)
    else:t.case('setup wizard before installation','REAL',wizard)
    raise SystemExit(int(t.ROWS[0]['status']!='PASS'))
