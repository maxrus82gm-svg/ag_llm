"""HOME OFFLINE. Extra visible wizard cases, counted separately from H61."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import uuid
from urllib.parse import urlsplit


def browser_request():
    # A test-local webbrowser handler. Never invoke a personal browser or
    # retain a startup URL, fragment, token or response body in diagnostics.
    path = Path(sys.argv[2]).resolve()
    root = Path(__file__).resolve().parents[1]/'_ultra_agent_test/W61D/run/w62gui'
    parsed = urlsplit(sys.argv[3])
    if (not path.is_relative_to(root.resolve()) or parsed.scheme != 'http'
            or parsed.hostname != '127.0.0.1' or not parsed.port):
        raise ValueError('not a test loopback request')
    with path.open('x', encoding='ascii') as fp:
        json.dump({'port': parsed.port, 'pid': os.getppid()}, fp)


if __name__ == '__main__' and sys.argv[1:2] == ['--browser-request']:
    browser_request()
    sys.exit(0)

import win32api
import win32con
import win32file
import win32job
from delivery import Delivery, ManagedApp, sha
from wizard_check import (Wizard, NAMES, OPEN, ROLES, LATER, FOLDER, ENGINE, MODELS,
                          PORT, SLOTS, fixture, t)


@contextmanager
def owned(handle):
    try:
        yield handle
    finally:
        handle.Close()


def open_manager(ui, root):
    d = Delivery(root/'Manager')
    app = ManagedApp(d)
    t.must(d.state()['active'] == 'A' and not app.session.exists(), 'auto launch or wrong release')
    ui.click(OPEN[0])
    try:
        t.wait(lambda: app.ready('A'), 75)
        t.must(json.loads(app.session.read_bytes())['gui'], 'wrong Manager launcher')
        return 'open-gui ready'
    finally:
        if app.session.exists():
            t.wait(lambda: app.ready('A'), 20)
            app.stop()
            t.must(not app.session.exists(), 'owned Manager did not stop')


def studio_enter(pid, job):
    # Write Enter only to a private console whose entire process list belongs
    # to this test job. Do not send desktop keyboard events.
    import ctypes as c
    from ctypes import wintypes as w
    kernel = c.WinDLL('kernel32', use_last_error=True)
    kernel.GetConsoleProcessList.argtypes = [c.POINTER(w.DWORD), w.DWORD]
    kernel.CreateFileW.restype = w.HANDLE
    kernel.WriteConsoleInputW.argtypes = [w.HANDLE, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    kernel.FreeConsole()
    t.must(kernel.AttachConsole(pid), 'Studio console unavailable')
    try:
        ids = (w.DWORD*16)()
        count = kernel.GetConsoleProcessList(ids, 16)
        t.must(1 < count <= 16 and pid in ids[:count], 'unexpected console')
        for other in ids[:count]:
            if other != os.getpid():
                with owned(win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION, False, other)) as proc:
                    t.must(win32job.IsProcessInJob(proc, job), 'unowned console')
        handle = kernel.CreateFileW('CONIN$', 0xc0000000, 3, None, 3, 0, None)
        try:
            import struct
            events = b''.join(struct.pack('<HxxIHHHHI', 1, down, 1, 13, 28, 13, 0) for down in (1, 0))
            sent = w.DWORD()
            t.must(kernel.WriteConsoleInputW(handle, events, 2, c.byref(sent)) and sent.value == 2,
                   'console write failed')
        finally:
            kernel.CloseHandle(handle)
    finally:
        kernel.FreeConsole()


def open_web(ui, root, index, env, job):
    marker = root/f'open-{index}.json'
    role = root/ROLES[index]
    program = role/'Program'
    runtime = program/'runtime/python.exe'
    script = (program/'Open.cmd').read_text('ascii')
    t.must(('--require-test' if index == 2 else 'web_client.py') in script, 'wrong launcher')
    # Both embedded runtimes must resolve the test handler before the click.
    preflight = ("import webbrowser,sys,os; b=webbrowser.get();"
                 "assert os.path.samefile(b.name,sys.argv[1]) and '--browser-request' in b.args")
    subprocess.run([runtime, '-I', '-B', '-c', preflight, env['REQUEST_PYTHON']],
                   env=env, check=True, timeout=15, cwd=program)
    request = root/'request.json'
    t.must(not request.exists(), 'unexpected automatic startup')
    ui.click(OPEN[index])
    event = t.wait(lambda: json.loads(request.read_bytes()) if request.is_file() else None, 45)
    request.rename(marker)
    pid = event['pid']
    t.must(ManagedApp(Delivery(root/'Manager'))._live(pid, runtime) is True, 'wrong application')
    url = 'http://127.0.0.1:'+str(event['port'])
    with owned(win32api.OpenProcess(win32con.PROCESS_QUERY_INFORMATION, False, pid)) as proc:
        t.must(win32job.IsProcessInJob(proc, job), 'process outside own job')
    if index == 1:
        status, session = t.http(url, '/api/session')
        t.must(status == 200 and session['csrf'], 'Client HTTP')
        t.http(url, '/api/shutdown', {}, session['csrf'])
    else:
        with t.OPENER.open(url+'/', timeout=8) as response:
            t.must(response.status == 200, 'Studio HTTP')
        studio_enter(pid, job)
    t.wait(lambda: ManagedApp(Delivery(root/'Manager'))._live(pid, runtime) is False, 20)
    return 'Open.cmd HTTP 200 / stopped'


def visible(mask):
    roles = [role for i, role in enumerate(ROLES) if mask & (1 << i)]
    root = t.BASE/('Выбор '+str(mask))
    if mask == 2:
        root = root/('проверка длинного пути ' * 2).strip()/'Рабочее место'
    t.must(not root.exists(), 'fresh destination required')
    env = t.ENV.copy()
    # The Studio guard allows only its own Python executable for child calls.
    # No shell expansion, browser profile or system association changes.
    runtime = root/('Studio' if mask & 4 else 'Client')/'Program/runtime/python.exe'
    env['REQUEST_PYTHON'] = str(runtime)
    env['BROWSER'] = ('"'+runtime.as_posix()+'" -I -B "'+Path(__file__).resolve().as_posix()
                      +'" --browser-request "'+(root/'request.json').as_posix()+'" "%s"')
    details = {}
    with Wizard(env) as ui:
        ui.choose(mask)
        ui.capture('choice-'+str(mask))
        ui.folder(root)
        if mask & 1:
            t.must(ui.find(LATER)[2] & 16, 'not deferred')
            ui.click('Далее')
        ui.review(mask, root)
        t.must(not root.exists(), 'wrote before confirmation')
        ui.install()
        ui.capture('result-'+str(mask))
        ui.expect('Установка завершена')
        t.must({p.name for p in root.iterdir() if p.is_dir()} == set(roles), 'disk inventory')
        controls = ui.controls()
        t.must({OPEN[i] for i in range(3) if mask & (1<<i)} == set(OPEN).intersection(controls),
               'unexpected launch buttons')
        for role in roles:
            t.must((root/role/'Data').is_dir(), role)
        if mask & 1:
            ui.expect('Настройка ядра отложена')
            details['Manager'] = open_manager(ui, root)
        job = win32job.CreateJobObject(None, 'Neuropolis-UX-'+uuid.uuid4().hex)
        try:
            if mask & 6:
                # The job begins after installation and Manager shutdown.
                with owned(win32api.OpenProcess(win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE,
                                                False, ui.proc.pid)) as process:
                    win32job.AssignProcessToJobObject(job, process)
                for i in (1, 2):
                    if mask & (1<<i):
                        details[ROLES[i]] = open_web(ui, root, i, env, job)
            ui.finish()
        finally:
            # Close the owned wizard normally before containment cleanup.
            if ui.proc.poll() is None:
                ui.finish()
            if win32job.QueryInformationJobObject(job, win32job.JobObjectBasicAccountingInformation)['ActiveProcesses']:
                win32job.TerminateJobObject(job, 1)
            job.Close()
    return dict(roles=roles, root=str(root), launches=details, dpi=ui.dpi, disk=True, buttons=True)


def validation():
    folder = t.BASE/'Чужая папка'
    folder.mkdir()
    original = folder/'document.txt'
    original.write_text('remain')
    wrong = t.BASE/'Чужой маркер'
    wrong.mkdir()
    (wrong/'neuropolis-components.json').write_text('{"product":"Other"}')
    target = t.BASE/'Пустая'
    target.mkdir()
    with Wizard() as ui, socket.socket() as sock:
        ui.choose(1)
        ui.folder(folder)
        ui.expect('Папка занята')
        ui.capture('foreign-folder')
        ui.edit(FOLDER, wrong)
        ui.click('Далее')
        ui.expect('Папка не распознана')
        ui.edit(FOLDER, target)
        ui.capture('folder')
        ui.click('Далее')
        ui.click(LATER)
        ui.edit(ENGINE, t.BASE/'missing')
        ui.click('Далее')
        ui.expect('Папка не найдена')
        ui.edit(ENGINE, t.BASE)
        ui.edit(MODELS, t.BASE)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(('127.0.0.1', 0))
        sock.listen()
        busy = sock.getsockname()[1]
        ui.edit(PORT, busy)
        ui.click('Далее')
        ui.expect('Порт занят')
        ui.capture('busy')
        t.must(sock.getsockname()[1] == busy, 'lost listener')
        ui.edit(PORT, 0)
        for value, msg in [('', 'Добавьте слот'), ('слот 8080', 'Укажите ID'),
                           ('id 70000', 'Укажите ID'), (f'id {busy}', 'Порт занят')]:
            ui.edit(SLOTS, value)
            ui.click('Далее')
            ui.expect(msg)
        port = t.free_port()
        for value in (f'id {port}\r\nid 2000', f'id {port}\r\nanother {port}'):
            ui.edit(SLOTS, value)
            ui.click('Далее')
            ui.expect('разные ID')
        ui.capture('slots')
        ui.click('Отмена')
        t.must(ui.proc.wait(10)==2 and not list(target.iterdir()) and original.read_text()=='remain',
               'validation mutated destination')
    return dict(foreign=True, marker=True, empty=True, missing=True, busy=True, invalid_slots=6)


def recover():
    # Lock only a test-owned version file during a real install. The existing
    # signed installer rolls back the Program swap; no application fault hook.
    root = t.BASE/'Повтор'
    engine, models = fixture()
    with Wizard() as ui:
        ui.choose(3)
        ui.folder(root)
        ui.click(LATER)
        ui.edit(ENGINE, engine)
        ui.edit(MODELS, models)
        ui.edit(SLOTS, 'safe '+str(t.free_port())+' *')
        ui.click('Далее')
        ui.review(3, root)
        ui.install()
        ui.expect('Настройки сохранены.')
        ui.finish()
    cfg = root/'Manager/Data/manager-core-v1/manager.json'
    saved = json.loads(cfg.read_bytes())
    t.must(saved['manager_id'] and saved['clients'], 'missing persisted viewer grant')
    sentinels = [root/role/'Data/retain.txt' for role in ROLES[:2]]
    for file in sentinels:
        file.write_text('preserve', encoding='ascii')
    prior = {file: sha(file) for file in [cfg]+sentinels}
    version = root/'Client/version.json'
    with owned(win32file.CreateFile(str(version), win32con.GENERIC_READ, win32con.FILE_SHARE_READ,
                                    None, win32con.OPEN_EXISTING, 0, None)):
        with Wizard() as ui:
            ui.choose(3)
            ui.folder(root)
            ui.click('Далее')
            ui.install()
            ui.capture('partial')
            ui.expect('Установка не подтверждена')
            t.must(set(OPEN).intersection(ui.controls()) == {OPEN[0]}, 'partial confirmation')
            ui.finish(1)
    t.must(all(sha(f)==h for f,h in prior.items()), 'data changed on failure')
    with Wizard() as ui:
        ui.choose(3)
        ui.folder(root)
        ui.click('Далее')
        ui.install()
        ui.expect('Установка завершена')
        ui.capture('recovered')
        t.must(set(OPEN).intersection(ui.controls()) == set(OPEN[:2]), 'repair')
        ui.finish()
    after = json.loads(cfg.read_bytes())
    t.must(all(sha(f)==h for f,h in prior.items()) and after['manager_id']==saved['manager_id']
           and after['clients']==saved['clients'], 'lost ID, permissions or data')
    return dict(version_lock=True, recovery=True, profiles=len(sentinels), id_retained=True,
                grants_retained=len(after['clients']), unchanged_configuration=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('scenarios', nargs='*', default=['validation','recover']+[str(i) for i in range(1,8)])
    cases = parser.parse_args().scenarios
    t.must(t.RUN.parent == t.RUN_BASE and not (t.REPORT/'deferred-results.json').exists(), 'fresh run required')
    for scenario in cases:
        if scenario in ('validation','recover'):
            t.case('ux-'+scenario, 'REAL' if scenario=='validation' else 'MIXED',
                   validation if scenario=='validation' else recover)
        else:
            mask = int(scenario)
            t.must(1 <= mask <= 7, 'mask')
            t.case('ux-visible-'+scenario, 'MIXED' if mask & 6 else 'REAL', lambda: visible(mask))
    sys.exit(int(any(row['status']!='PASS' for row in t.ROWS)))
