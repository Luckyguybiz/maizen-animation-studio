"""The print of what a film shows: the owner approves the draft of this print, the 4K is drawn only for it.

The same print is computed by studio/lib/review.mjs (filmPrint); keep the two the same.
Lines, sorted, joined by "\\n", sha256, the first 12 hex:
    plan <sha256 of the plan's bytes>
    tune <sha256 of render/tune.json bytes, or "-">
    lib <path relative to the library, with /> <size> <mtime in whole seconds>     every file of the library
    ref <path as written in the plan> <size> <mtime in whole seconds>             every existing media file the plan names
"""
import hashlib
import json
import os

MEDIA = ('.wav', '.ogg', '.mp3', '.flac', '.png', '.jpg', '.json')


def _refs(x, out):
    if isinstance(x, dict):
        for v in x.values():
            _refs(v, out)
    elif isinstance(x, list):
        for v in x:
            _refs(v, out)
    elif isinstance(x, str) and len(x) < 400 and x.lower().endswith(MEDIA):
        out.add(x)


def film_print(raw, render_dir, lib):
    """raw: the plan's bytes; render_dir: the folder of the plan (relative names are read from there); lib: the library"""
    lines = ['plan ' + hashlib.sha256(raw).hexdigest()]
    try:
        lines.append('tune ' + hashlib.sha256(open(os.path.join(render_dir, 'tune.json'), 'rb').read()).hexdigest())
    except OSError:
        lines.append('tune -')
    for root, _dirs, files in os.walk(lib):
        for f in files:
            full = os.path.join(root, f)
            try:
                st = os.stat(full)
            except OSError:
                continue
            lines.append(f'lib {os.path.relpath(full, lib).replace(os.sep, "/")} {st.st_size} {int(st.st_mtime)}')
    refs = set()
    _refs(json.loads(raw.decode('utf-8')), refs)
    for r in refs:
        full = r if os.path.isabs(r) else os.path.join(render_dir, r)
        try:
            st = os.stat(full)
        except OSError:
            continue
        if os.path.isfile(full):
            lines.append(f'ref {r} {st.st_size} {int(st.st_mtime)}')
    return hashlib.sha256('\n'.join(sorted(lines)).encode('utf-8')).hexdigest()[:12]
