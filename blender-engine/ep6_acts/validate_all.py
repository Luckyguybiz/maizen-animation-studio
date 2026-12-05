"""Runs full Blender depsgraph Stage.validate() across all 10 ep6-prison acts (0 GPU usage, ~15s total)."""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ACTS = ['act1', 'act2', 'act2b', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9']

ok_all = True
tot = 0.0
shots = 0
for a in ACTS:
    m = importlib.import_module(a)
    _, mj = getattr(m, 'build_' + a)(width=320, height=180, samples=4, render_video=False)
    with open(mj, encoding='utf-8') as f:
        d = json.load(f)
    sv = d['stage_validate']
    tot += d['seconds']
    shots += len(d['shots'])
    ok_all = ok_all and sv['ok']
    print(
        f"SUMMARY {a:5s}: ok={sv['ok']} clips={sv['clips']} ovl={sv['overlaps']} "
        f"cam={sv['cam_issues']} tp={sv['teleports']} | {d['seconds']:.1f}s ({len(d['shots'])} shots)",
        flush=True,
    )

print(
    f"\nALL_10_OK={ok_all} | TOTAL={tot:.1f}s ({int(tot//60)}:{tot%60:04.1f}) | "
    f"SHOTS={shots} ({shots/(tot/60):.1f} cuts/min)",
    flush=True,
)
sys.exit(0 if ok_all else 2)
