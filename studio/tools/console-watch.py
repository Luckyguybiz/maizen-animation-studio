"""Ловушка окон консоли (заметка владельца 26.11.2026: «на главном экране всплывают чёрные окна»).

    python studio/tools/console-watch.py [минут=10] [файл журнала]

Каждые 50 мс смотрит окна верхнего уровня. Новое видимое окно консоли (conhost: ConsoleWindowClass, Windows Terminal:
CASCADIA_HOSTING_WINDOW_CLASS) пишется в журнал: время, заголовок (у окна консоли это путь программы), процесс-хозяин и
его родители с командными строками. Так виден настоящий виновник, а не догадка. Сама окон не открывает (свои запуски
с CREATE_NO_WINDOW). Журнал по умолчанию: studio/data/logs/console-watch.log. Только Windows.
"""
import ctypes
import ctypes.wintypes as wt
import io
import json
import os
import subprocess
import sys
import time

if sys.platform != 'win32':
    print('ловушка окон консоли нужна только на Windows')
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('STUDIO_DATA_DIR') or os.path.join(os.path.dirname(HERE), 'data')
minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 10
LOG = sys.argv[2] if len(sys.argv) > 2 else os.path.join(DATA, 'logs', 'console-watch.log')
os.makedirs(os.path.dirname(LOG), exist_ok=True)

u = ctypes.windll.user32
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
u.GetClassNameW.argtypes = [wt.HWND, ctypes.c_wchar_p, ctypes.c_int]
u.GetWindowTextW.argtypes = [wt.HWND, ctypes.c_wchar_p, ctypes.c_int]
u.IsWindowVisible.argtypes = [wt.HWND]
u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
u.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
CLASSES = ('ConsoleWindowClass', 'CASCADIA_HOSTING_WINDOW_CLASS')


def windows():
    out = {}

    def cb(h, _):
        if not u.IsWindowVisible(h):
            return True
        b = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(h, b, 64)
        if b.value in CLASSES:
            r = wt.RECT()
            u.GetWindowRect(h, ctypes.byref(r))
            if r.right - r.left > 60 and r.bottom - r.top > 40:   # (a minimised terminal is a strip 160x28)
                t = ctypes.create_unicode_buffer(300)
                u.GetWindowTextW(h, t, 300)
                pid = wt.DWORD()
                u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                out[int(h)] = {'cls': b.value, 'title': t.value, 'pid': pid.value, 'size': f'{r.right - r.left}x{r.bottom - r.top}'}
        return True
    u.EnumWindows(EnumProc(cb), 0)
    return out


def chain(pid):
    """the owner of a window and its parents (one PowerShell call, hidden)"""
    try:
        ps = subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, Name, CommandLine | ConvertTo-Json -Compress'],
                            capture_output=True, creationflags=0x08000000, timeout=30)
        procs = {p['ProcessId']: p for p in json.loads(ps.stdout.decode('utf-8', 'replace'))}
    except Exception as e:
        return [f'процессы не прочитаны: {e}']
    out = []
    # (a console window belongs to its host; the programs in it are the host's siblings and children: name them too)
    for p in procs.values():
        if p['ParentProcessId'] == pid:
            out.append(f"  в окне: {p['Name']}[{p['ProcessId']}] {(p.get('CommandLine') or '')[:220]}")
    depth = 6
    while pid in procs and depth:
        p = procs[pid]
        out.append(f"  {p['Name']}[{pid}] {(p.get('CommandLine') or '')[:220]}")
        pid = p['ParentProcessId']
        depth -= 1
    return out


def say(text):
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write(text + '\n')


seen = set(windows())
say(f"{time.strftime('%Y-%m-%d %H:%M:%S')} ловушка запущена на {minutes:g} мин; окон консоли на экране уже {len(seen)}")
end, found = time.time() + minutes * 60, 0
while time.time() < end:
    now = windows()
    for h, w in now.items():
        if h in seen:
            continue
        seen.add(h)
        found += 1
        say(f"{time.strftime('%H:%M:%S')} ОКНО {w['cls']} {w['size']} «{w['title'][:160]}» хозяин {w['pid']}")
        for line in chain(w['pid']):
            say(line)
    time.sleep(0.05)
say(f"{time.strftime('%H:%M:%S')} ловушка закончила: новых окон консоли {found}")
print(f'новых окон консоли за {minutes:g} мин: {found}; журнал {LOG}')
