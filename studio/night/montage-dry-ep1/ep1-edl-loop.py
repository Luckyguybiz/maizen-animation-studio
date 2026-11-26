# the tightened list of the rehearsal: a clip cut.py calls empty loses its tighten, until the check passes; who lost it is told
import io, json, re, subprocess, sys
T = sys.argv[1]; f = T + '/edl-draft.json'; lost = []
for _ in range(20):
    r = subprocess.run([sys.executable, 'series/tools/cut.py', f, '--check', '--plan-out', T + '/edl-draft.plan.json'], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'})
    out = (r.stdout + r.stderr).strip()
    m = re.search(r"'_edl_n': (\d+)\}: пустой \(([\d.]+)-([\d.]+) с\)", out)
    if not m:
        print(out.splitlines()[-3:] if out else r.returncode); break
    e = json.load(io.open(f, encoding='utf-8')); c = e['clips'][int(m.group(1)) - 1]
    lost.append(f"{c['note']} (пустой кусок {m.group(2)}-{m.group(3)} с)"); c.pop('tighten', None)
    json.dump(e, io.open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('сжатие пауз снято у клипов:', lost)
