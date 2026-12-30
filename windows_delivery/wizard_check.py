"""Drive only the visible Windows Setup process, using MSAA names and state."""
import argparse
import ctypes as ct
from ctypes import wintypes as wt
import json
import os
import struct
import subprocess
import time
import uuid
import zlib

import pythoncom
import win32gui
import win32process
import win32ui
from win32com.client import Dispatch

import deferred_checks as t

USER = ct.WinDLL('user32', use_last_error=True)
USER.SetProcessDPIAware()
NAMES = ('Менеджер', 'Клиент', 'Студия')
ROLES = ('Manager', 'Client', 'Studio')
OPEN = ('Открыть Менеджер', 'Открыть Клиент', 'Открыть Студию')
FOLDER = 'Папка установки'
LATER = 'Настроить ядро позже'
PORT = 'Порт HTTPS'
SLOTS = 'Слоты моделей'
ENGINE = 'Папка ядра Colibri'
MODELS = 'Папка моделей'
IID_ACCESSIBLE = uuid.UUID('618736e0-3c3d-11cf-810c-00aa00389b71').bytes_le


def accessible(handle):
    ptr = ct.c_void_p()
    ct.oledll.oleacc.AccessibleObjectFromWindow(wt.HWND(handle), -4, IID_ACCESSIBLE, ct.byref(ptr))
    try:
        obj = Dispatch(pythoncom.ObjectFromAddress(ptr.value, pythoncom.IID_IDispatch))
        return obj.accName, obj.accRole, obj.accState
    finally:
        # Release the reference returned by AccessibleObjectFromWindow.
        table = ct.cast(ptr, ct.POINTER(ct.POINTER(ct.c_void_p))).contents
        ct.WINFUNCTYPE(wt.ULONG, ct.c_void_p)(table[2])(ptr)


def png(path, width, height, bgra):
    def chunk(name, data):
        return struct.pack('>I', len(data))+name+data+struct.pack('>I', zlib.crc32(name+data))
    scan = bytearray()
    for y in range(height):
        row = bgra[4*y*width:4*(y+1)*width]
        rgb = bytearray(3*width)
        rgb[0::3], rgb[1::3], rgb[2::3] = row[2::4], row[1::4], row[0::4]
        scan.extend(b'\0'+rgb)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>2I5B', width, height, 8, 2, 0, 0, 0))
                     +chunk(b'IDAT', zlib.compress(scan, 4))+chunk(b'IEND', b''))


class Wizard:
    def __init__(self, env=None):
        self.window = None
        self.proc = subprocess.Popen([t.RUN/'Setup.exe'], cwd=t.RUN, env=env or t.ENV)

    def __enter__(self):
        def match(hwnd, found):
            if (self.owns(hwnd) and win32gui.IsWindowVisible(hwnd)
                    and win32gui.GetWindowText(hwnd) == 'Установка Нейрополиса x64'):
                found.append(hwnd)

        def locate():
            found = []
            win32gui.EnumWindows(match, found)
            return next(iter(found), None)

        self.window = t.wait(locate, 24)
        self.dpi = USER.GetDpiForWindow(wt.HWND(self.window))
        self.find('Менеджер')
        return self

    def owns(self, hwnd):
        return (self.proc.poll() is None and win32gui.IsWindow(hwnd)
                and win32process.GetWindowThreadProcessId(hwnd)[1] == self.proc.pid)

    def send(self, hwnd, message, n=0, value=0):
        res = ct.c_size_t()
        if not self.owns(hwnd) or not USER.SendMessageTimeoutW(
                wt.HWND(hwnd), message, n, value, 2, 10000, ct.byref(res)):
            raise RuntimeError(('wizard unavailable', message, ct.get_last_error()))
        return res.value

    def text(self, hwnd):
        buf = ct.create_unicode_buffer(8192)
        self.send(hwnd, 13, len(buf), buf)
        return buf.value

    def handles(self):
        items = []

        def visit(hwnd, _):
            if self.owns(hwnd) and win32gui.IsWindowVisible(hwnd):
                items.append(hwnd)
        win32gui.EnumChildWindows(self.window, visit, 0)
        return items

    def controls(self):
        result = {}
        for h in self.handles():
            if win32gui.GetClassName(h).split('.')[1] in ('BUTTON', 'EDIT'):
                name, role, state = accessible(h)
                t.must(name and name not in result, ('ambiguous MSAA name', name))
                result[name] = (h, role, state)
        return result

    def messages(self):
        return [self.text(h) for h in self.handles()]

    def expect(self, part):
        matches = [s for s in self.messages() if part in s]
        t.must(matches, ('missing', part, self.messages()[:12]))
        return matches[0]

    def find(self, name, timeout=8):
        try:
            return t.wait(lambda: self.controls().get(name), timeout)
        except TimeoutError:
            raise AssertionError(('missing control', name, list(self.controls()), self.messages()[:8])) from None

    def click(self, name, mouse=None):
        h, role, state = self.find(name)
        t.must(role in (43, 44) and not state & 1, ('disabled/not a button', name))
        if mouse is not None:
            _, _, width, height = win32gui.GetClientRect(h)
            x, y = int(width*mouse), height//2
            # WinForms verifies the actual window under the mouse-up point.
            # Never click through an overlapping window or retry a toggle.
            def exposed():
                return (self.owns(h) and win32gui.WindowFromPoint(
                    win32gui.ClientToScreen(h, (x, y))) == h)
            covered = not exposed()
            try:
                if covered:
                    # Briefly raise just this setup without activating it.
                    win32gui.SetWindowPos(self.window, -1, 0, 0, 0, 0, 0x13)
                t.wait(exposed, 3)
                print('mouse', name, x, y, 'initially_covered', covered, flush=True)
                point = (y << 16) | x
                self.send(h, 0x201, 1, point)
                self.send(h, 0x202, 0, point)
            finally:
                if covered and self.owns(self.window):
                    win32gui.SetWindowPos(self.window, -2, 0, 0, 0, 0, 0x13)
        else:
            self.send(h, 0xf5)

    def edit(self, name, value):
        h, role, state = self.find(name)
        t.must(role == 42 and not state & 1, name)
        self.send(h, 12, 0, ct.c_wchar_p(str(value)))
        t.must(self.text(h) == str(value), 'edit lost '+name)

    def mask(self):
        items = self.controls()
        t.must(all(items[n][1] == 44 for n in NAMES), 'role not a checkbox')
        return sum(1 << i for i, n in enumerate(NAMES) if items[n][2] & 16)

    def choose(self, wanted, mouse=False):
        actual = self.mask()
        for i, name in enumerate(NAMES):
            if (actual ^ wanted) & (1 << i):
                self.click(name, (.04, .47, .95)[i] if mouse else None)
                actual ^= 1 << i
                t.must(self.mask() == actual, 'incorrect toggle '+name)
        t.must(bool(self.find('Далее')[2] & 1) == (wanted == 0), 'Next state')

    def folder(self, path):
        self.click('Далее')
        self.find('Обзор — '+FOLDER)
        self.edit(FOLDER, path)
        self.click('Далее')

    def review(self, mask, path):
        self.find('Установить')
        self.expect('Проверьте свой выбор')
        self.expect(str(path))
        names = ', '.join(n for i, n in enumerate(NAMES) if mask & (1 << i))
        t.must(names+(' (OFFLINE TEST)' if mask & 4 else '') in self.messages(), 'wrong summary')
        t.must(('Изменить — Менеджер' in self.controls()) == bool(mask & 1), 'manager route')

    def capture(self, name):
        # Only the owned window. No desktop or unrelated windows in evidence.
        t.must(self.owns(self.window), 'not our setup')
        left, top, right, bottom = win32gui.GetWindowRect(self.window)
        w, h = right-left, bottom-top
        dc = win32gui.GetWindowDC(self.window)
        src = win32ui.CreateDCFromHandle(dc)
        buf = src.CreateCompatibleDC()
        bitmap = win32ui.CreateBitmap()
        bitmap.CreateCompatibleBitmap(src, w, h)
        prev = buf.SelectObject(bitmap)
        try:
            t.must(USER.PrintWindow(wt.HWND(self.window), wt.HDC(buf.GetSafeHdc()), 2), 'PrintWindow')
            png(t.REPORT/(name+'.png'), w, h, bitmap.GetBitmapBits(True))
        finally:
            buf.SelectObject(prev)
            win32gui.DeleteObject(bitmap.GetHandle())
            buf.DeleteDC()
            src.DeleteDC()
            win32gui.ReleaseDC(self.window, dc)

    def install(self, double=False):
        button = self.find('Установить')[0]
        self.send(button, 0xf5)
        if double:
            self.send(button, 0xf5)
            self.send(self.window, 16)
            self.expect('Дождитесь окончания записи')
            t.must(self.find('Установка…')[2] & 1, 'repeated install enabled')
            self.capture('writing')
        end = time.monotonic()+420
        while time.monotonic() < end:
            t.must(self.proc.poll() is None, 'wizard exited during install')
            try:
                if 'Готово' in self.messages():
                    self.find('Готово')
                    return
            except (RuntimeError, win32gui.error):
                pass  # The worker may finish while children are being enumerated.
            time.sleep(.25)
        raise TimeoutError('installation did not finish')

    def finish(self, code=0):
        self.click('Готово')
        t.must(self.proc.wait(15) == code, 'unexpected setup exit')

    def __exit__(self, *_):
        if self.proc.poll() is None and self.window and self.owns(self.window):
            win32gui.PostMessage(self.window, 16, 0, 0)
            # Never kill a running install.
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.find('Готово', 420)
                self.finish()


def wizard():
    target = t.BASE/'Мастер отмена'
    with Wizard() as ui:
        t.must(ui.mask() == 7, 'initial selection')
        ui.capture('programs')
        ui.choose(0, mouse=True)
        ui.expect('Выберите хотя бы одну программу')
        ui.capture('empty')
        ui.choose(6)
        ui.folder(target)
        ui.review(6, target)
        ui.capture('review-client-studio')
        ui.click('Назад')
        t.must(ui.text(ui.find(FOLDER)[0]) == str(target), 'back lost path')
        ui.click('Назад')
        ui.choose(1)
        ui.folder(target)
        t.must(ui.find(LATER)[2] & 16 and PORT not in ui.controls(), 'defer default')
        ui.capture('defer')
        ui.click(LATER)
        ui.edit(ENGINE, t.BASE)
        ui.edit(MODELS, t.BASE)
        ui.edit(PORT, '70000')
        ui.click('Далее')
        ui.expect('Введите 0 или порт')
        ui.capture('invalid-port')
        ui.click(LATER)
        ui.click('Далее')
        ui.review(1, target)
        t.must('70000' not in '\n'.join(ui.messages()), 'deferred port exposed')
        ui.click('Изменить — Менеджер')
        ui.click(LATER)
        t.must(ui.text(ui.find(PORT)[0]) == '70000', 'back lost port')
        ui.click('Назад')
        ui.click('Назад')
        ui.choose(2)
        ui.folder(target)
        ui.review(2, target)
        t.must('70000' not in '\n'.join(ui.messages()), 'removed settings exposed')
        ui.click('Отмена')
        t.must(ui.proc.wait(15) == 2 and not target.exists(), 'cancel wrote target')
        return dict(dpi=ui.dpi, cancel=True, conditional_route=True, back=True,
                    active_invalid_port_refused=True, deferred_ignored=True, mouse=True)


def fixture():
    engine = t.BASE/'Движок'
    (engine/'c').mkdir(parents=True)
    for name in ('ULTRA-CONTROL.py', 'c/openai_server.py'):
        (engine/name).touch()
    (engine/'c/version.py').write_text("__version__='2.1.0'", 'utf8')
    args = ('--model','--ram','--ctx','--gpu','--cap','--ngen','--no-tune-profile','--no-think',
            '--host','--port','--model-id','--kv-slots','--max-queue','--queue-timeout')
    cli = "import sys\nprint('colibri 2.1.0' if '--version' in sys.argv else 'serve --ctx --port --model')\nsys.exit(0)\n"
    cli += '\n'.join(f'common.add_argument({f!r})' for f in args)+'\n'
    cli += '\n'.join(f'def {n}(): pass' for n in ('serve_pidfile','serve_stopfile','_watch_stop_file'))
    (engine/'c/coli').write_text(cli, 'utf8')
    models = t.BASE/'Модели'
    models.mkdir()
    return engine, models


def wizard_apply():
    engine, models = fixture()
    target = t.BASE/'Мастер применение'
    slot_port = t.free_port()
    with Wizard() as ui:
        ui.choose(1)
        ui.folder(target)
        ui.click(LATER)
        ui.edit(ENGINE, engine)
        ui.edit(MODELS, models)
        ui.edit(PORT, '0')
        ui.edit(SLOTS, f'slot1 {slot_port} *')
        ui.click('Проверить папки и порты')
        ui.expect('порты доступны')
        ui.capture('settings')
        ui.click('Далее')
        ui.review(1, target)
        ui.expect('автоматически')
        ui.capture('review')
        ui.install(double=True)
        ui.capture('applied')
        message = ui.expect('Настройки сохранены.')
        cfg = json.loads((target/'Manager/Data/manager-core-v1/manager.json').read_text(encoding='utf8'))
        t.must(1024 <= cfg['listen_port'] <= 65535 and cfg['listen_port'] != slot_port
               and str(cfg['listen_port']) in message, 'auto port not shown')
        t.must(cfg['colibri_root'] == str(engine) and cfg['models_root'] == str(models)
               and cfg['bind_host'] == '127.0.0.1', 'configuration not applied')
        t.must(any(s['slot_id']=='slot1' and s['api_port']==slot_port and s['protected']
                   for s in cfg['slots']), 'slots not applied')
        ui.find('Открыть Менеджер')
        ui.expect('Готовность модели и доступ к ней ещё не проверены')
        ui.finish()
        return dict(real_wizard=True, synthetic_engine=True, configured=True,
                    actual_port=cfg['listen_port'], launch_button_present=True, slots=True,
                    no_model_claim=True, repeated_install_and_close_refused=True)


if __name__ == '__main__':
    t.must(not (t.REPORT/'deferred-results.json').exists(), 'fresh W61D_TEST_REPORT_DIR required')
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply-config', action='store_true')
    if parser.parse_args().apply_config:
        t.case('setup wizard installs and saves Manager configuration', 'MIXED', wizard_apply)
    else:
        t.case('setup wizard before installation', 'REAL', wizard)
    raise SystemExit(int(t.ROWS[0]['status'] != 'PASS'))
