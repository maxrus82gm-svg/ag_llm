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


if __name__=='__main__':
    t.must(not (t.REPORT/'deferred-results.json').exists(),'fresh W61D_TEST_REPORT_DIR required')
    t.case('setup wizard before installation','REAL',wizard)
    raise SystemExit(int(t.ROWS[0]['status']!='PASS'))
