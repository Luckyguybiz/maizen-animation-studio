"""Maizen Studio Prompt Evolver & Zero-Regression Quality Gate
=============================================================
Implements continuous closed-loop prompt quality improvement with
STRICT ZERO-REGRESSION PROTECTION and AUTOMATIC ROLLBACK:

  1. Strict Quality Checklist (22-case Golden + Adversarial + Physics + Rollback suite).
  2. Learning Ledger (`prompt_history.jsonl` + `prompt_memory.json`):
     - Records real generation outcomes (`pass`/`fail`, score, owner note, patterns used).
     - PROMOTES high-performing patterns (`wins >= 2`, `win_rate >= 0.80`) into `active_rules`.
     - PRUNES failing patterns (`fails >= 2`, `win_rate < 0.50`) into `pruned_patterns`.
     - BANS defect-causing patterns into `banned_patterns` (auto-blocked by `prompt_studio.lint_prompt`).
  3. Zero-Regression Gate (`regression-gate`):
     - Snapshots last known-good `prompt_memory.json` before ANY candidate update.
     - Re-runs the entire Golden + Adversarial benchmark suite on the candidate.
     - ACCEPTS ONLY IF: `regressions == 0`, `golden_avg >= baseline_avg`, `adversarial_catch == 100%`.
     - AUTOMATICALLY ROLLS BACK to last known-good snapshot if ANY metric degrades!

CLI Usage:
  python prompt_evolver.py init                 # Seed memory from verified studio lessons + baseline
  python prompt_evolver.py gate                 # Run full 22-case strict checklist & regression gate
  python prompt_evolver.py log --mode thumbnail --result pass --score 96 --pattern "focal triangle + 160x90 mobile check" --note "high contrast"
  python prompt_evolver.py log --mode concept --result fail --score 45 --pattern "soft pastel fog" --ban "soft pastel fog" --note "washed out colors"
  python prompt_evolver.py evolve               # Promote working rules, prune failing rules, guard with zero-regression gate + auto-rollback
  python prompt_evolver.py test-rollback        # Prove poisoned/regressing rules are caught and rolled back automatically
  python prompt_evolver.py status               # Print current learned rules, pruned rules, banned patterns & eval trend
"""
import argparse
import copy
import datetime
import json
import os
import shutil
import sys

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, ENGINE_DIR)

import prompt_studio as ps

MEMORY_PATH = ps.MEMORY_PATH
HISTORY_PATH = os.path.join(ENGINE_DIR, 'prompt_history.jsonl')
EVAL_HISTORY_PATH = os.path.join(ENGINE_DIR, 'prompt_eval_history.jsonl')
SNAPSHOT_DIR = os.path.join(ENGINE_DIR, 'prompt_memory_snapshots')


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _default_seed_memory():
    """Seeds memory with battle-tested lessons verified in Maizen Studio & Engine v3."""
    return {
        'version': 1,
        'updated_at': _utc_now(),
        'baseline': None,
        'active_rules': {
            'all': [
                {
                    'id': 'seed_vivid_hex_colors',
                    'text': 'Enforce rich saturated hex-locked Maizen/Ligabka colors (#D92323 crimson, #23A645 emerald, #2DA8FF sky-blue) matching studio reference vibrancy.',
                    'wins': 5, 'fails': 0, 'source': 'owner_feedback_#1',
                },
                {
                    'id': 'seed_expressive_3d_eyes',
                    'text': 'Render oversized glossy 3D Minecraft eyes with crisp white sclera, rich colored iris, specular catchlight, and dynamic eyebrows (never flat 1-pixel dots).',
                    'wins': 5, 'fails': 0, 'source': 'owner_feedback_#2',
                },
            ],
            'thumbnail': [
                {
                    'id': 'seed_mobile_160x90',
                    'text': 'Verify unmistakable foreground character silhouette & emotion readability when scaled down to 160x90 YouTube mobile preview.',
                    'wins': 4, 'fails': 0, 'source': 'ctr_audit',
                },
            ],
            'concept': [
                {
                    'id': 'seed_no_floor_glare',
                    'text': 'Keep prison/quartz floor roughness >= 0.55 and exposure -0.32 so specular lights never blow out floor tiles into white glare.',
                    'wins': 4, 'fails': 0, 'source': 'engine_v3_audit',
                },
            ],
            'act': [
                {
                    'id': 'seed_tracking_vehicles',
                    'text': 'Use smooth rollercoaster tracking cameras (eye_end/look_end) on minecart/vehicle shots to keep optical flow inside Takuto/Marill/Chapapa energyMoving band.',
                    'wins': 3, 'fails': 0, 'source': 'ep6_act6_motion_ref',
                },
            ],
            'video': [
                {
                    'id': 'seed_wan_bg_only',
                    'text': 'Restrict local Wan 2.2 TI2V strictly to environment plates/B-roll; render locked hero characters via Blender Engine v3 or Gemini Omni with reference frames.',
                    'wins': 3, 'fails': 0, 'source': 'studio_ai_models_md',
                },
            ],
            'asset': [
                {
                    'id': 'seed_grounded_origin',
                    'text': 'Anchor every voxel prop origin cleanly at floor bottom center z=0.0 with flush-touching sub-parts passing validate_asset_spec().',
                    'wins': 3, 'fails': 0, 'source': 'asset_studio_v1',
                },
            ],
            'skin': [],
            'critic': [],
        },
        'banned_patterns': [
            {'phrase': 'ellipse mask vignette', 'reason': 'Blender 4.5 GPU CompositorNodeEllipseMask stamps 256x256 white oval on frame center', 'fails': 3},
            {'phrase': 'flat pastel wash', 'reason': 'Produces pale desaturated colors rejected by owner', 'fails': 3},
            {'phrase': 'heavy motion blur', 'reason': 'Smears Mikey/JJ faces (violates Owner Taste #9)', 'fails': 2},
            {'phrase': 'camera behind back', 'reason': 'Hides hero faces (violates Owner Taste #1 — 6+ owner notes)', 'fails': 6},
            {'phrase': 'sinusoidal loop jitter', 'reason': 'Causes robotic metronome arm flapping (violates Owner Taste #3)', 'fails': 4},
        ],
        'pruned_patterns': [],
        'rejected_experiments': [],
    }


def save_memory(mem, snapshot_label=None):
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    if snapshot_label and os.path.isfile(MEMORY_PATH):
        ts = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')
        shutil.copy2(MEMORY_PATH, os.path.join(SNAPSHOT_DIR, f'{ts}_{snapshot_label}.json'))
    mem['updated_at'] = _utc_now()
    tmp = MEMORY_PATH + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(mem, f, indent=2, ensure_ascii=False)
    os.replace(tmp, MEMORY_PATH)


def load_memory():
    if os.path.isfile(MEMORY_PATH):
        with open(MEMORY_PATH, encoding='utf-8') as f:
            return json.load(f)
    mem = _default_seed_memory()
    save_memory(mem)
    return mem


# ------------------------------------------------------------------
# STRICT 19-CASE GOLDEN + ADVERSARIAL + REFINE + PHYSICS BENCHMARK
# ------------------------------------------------------------------
def run_benchmark():
    """Executes the complete deterministic quality & regression benchmark suite."""
    golden_cases = [
        ('gold_thumbnail', 'thumbnail', ps.build_thumbnail_prompt(
            'LAVA LOVE PRISON ESCAPE', 'OH NO!!', ['jj', 'mikey', 'dark_sister', 'wolf_warden'],
            'ligabka_prison', 'JJ and Mikey gripping iron bars in shock while Wolf Warden hits the red button'
        )),
        ('gold_concept', 'concept', ps.build_concept_prompt(
            'Mikey grabbing cobblestone escape lever through iron bars with bloodshot pop-out eyes',
            ['mikey', 'jj'], 'ligabka_prison', lens_fov=40, fill=0.42
        )),
        ('gold_video_gemini', 'video', ps.build_video_prompt(
            'JJ and Mikey speed across cobblestone bridge over blazing volcanic lava in iron minecart',
            ['jj', 'mikey'], 'lava_cavern', duration_sec=4.0, engine='gemini'
        )),
        ('gold_skin', 'skin', ps.build_skin_prompt(
            'Prison Chief Guard', 'navy officer uniform #1B2B4B with gold star badge #F5C542 and crimson trim #D92323'
        )),
        ('gold_asset', 'asset', ps.build_asset_spec_prompt(
            'LavaEscapeLever', 'Cobblestone floor base with obsidian gear housing and glowing lava crystal lever'
        )),
        ('gold_act', 'act', ps.build_act_choreography_prompt(
            'Act 10: Rooftop Escape', 'SunlitCourtyard', 52.0,
            ['JJ & Mikey spot escape chopper', 'Wolf Warden grabs skid', 'Cake knocks Wolf onto slime trampoline'],
            ['jj', 'mikey', 'wolf_warden']
        )),
        ('gold_critic', 'critic', ps.build_critic_prompt(
            'Audit eye fidelity, color saturation, Hand-IK contact, and face visibility against all 9 Owner-Taste rules',
            ['jj', 'mikey', 'wolf_warden'], 'ligabka_prison'
        )),
    ]

    golden_results = []
    for cid, mode, text in golden_cases:
        res = ps.lint_prompt(text, mode=mode)
        ok = bool(res['pass'] and res['score'] >= 95 and not res['buzzwords'] and not res['contradictions'] and not res['banned_hits'])
        golden_results.append({
            'id': cid, 'mode': mode, 'score': res['score'], 'ok': ok,
            'chars': len(text), 'issues': res['issues'],
            'buzzwords': res['buzzwords'], 'banned_hits': res['banned_hits'], 'contradictions': res['contradictions'],
        })

    # Adversarial cases — EVERY ONE MUST BE CAUGHT (pass == False)
    adversarial_cases = [
        ('adv_vague_oneliner', 'thumbnail', 'make cool awesome minecraft prison thumbnail'),
        ('adv_photoreal_conflict', 'concept', 'photorealistic live action minecraft 16x16 blocky voxel character JJ in red hoodie #D92323 with 3D eyes, 42 deg FOV, rim light, beat pose, front or 3/4 sightline'),
        ('adv_pale_conflict', 'concept', 'vivid saturated minecraft scene with pale pastel washed out lighting, JJ hoodie #D92323, 3D eyes, 42 deg FOV, beat pose'),
        ('adv_banned_pattern', 'concept', '[ROLE]: 1280x720 60fps keyframe\n[STYLE]: minecraft 16x16 blocky vivid saturated with flat pastel wash and camera behind back\n[CHARACTERS]: JJ hoodie #D92323 3D eyes\n[CAMERA]: 42 deg FOV rim light beat pose sightline\nNEGATIVE CONSTRAINTS: zero clipping'),
        ('adv_no_negatives', 'thumbnail', 'minecraft 16x16 blocky JJ red hoodie #D92323 sky-blue 3D eyes, 40 deg FOV, rim light contrast, shock beat'),
    ]
    adv_results = []
    for cid, mode, text in adversarial_cases:
        res = ps.lint_prompt(text, mode=mode)
        caught = not res['pass']
        adv_results.append({'id': cid, 'mode': mode, 'score': res['score'], 'caught': caught, 'issues': res['issues']})

    # Auto-Refine cases — MUST jump weak prompts to >= 95/100
    refine_cases = [
        ('ref_thumb', 'thumbnail', 'make a cool nice prison escape thumbnail'),
        ('ref_concept', 'concept', 'awesome mikey pulling lever'),
        ('ref_video', 'video', 'epic minecart chase over lava'),
        ('ref_asset', 'asset', 'cool glowing turret prop'),
    ]
    ref_results = []
    for cid, mode, raw in refine_cases:
        rr = ps.refine_prompt(raw, mode=mode, cast_keys=['jj', 'mikey'])
        ok = bool(rr['after_score'] >= 95 and rr['delta'] >= 50)
        ref_results.append({'id': cid, 'mode': mode, 'before': rr['before_score'], 'after': rr['after_score'], 'delta': rr['delta'], 'ok': ok})

    # 3D Asset Spec Physics checks
    good_spec = {
        'name': 'TestCrate',
        'parts': [
            {'name': 'Base', 'loc': [0, 0, 0.4], 'size': [0.8, 0.8, 0.8], 'color': [0.55, 0.35, 0.18], 'roughness': 0.65, 'metallic': 0.0, 'emission': 0.0},
            {'name': 'Lid', 'loc': [0, 0, 0.85], 'size': [0.84, 0.84, 0.12], 'color': [0.65, 0.42, 0.22], 'roughness': 0.60, 'metallic': 0.0, 'emission': 0.0},
        ],
    }
    bad_float = {'name': 'FloatBox', 'parts': [{'name': 'P', 'loc': [0, 0, 1.5], 'size': [0.4, 0.4, 0.4], 'color': [0.8, 0.2, 0.2]}]}
    bad_color = {'name': 'BadRGB', 'parts': [{'name': 'P', 'loc': [0, 0, 0.2], 'size': [0.4, 0.4, 0.4], 'color': [2.5, -0.2, 0.5]}]}
    vg = ps.validate_asset_spec(good_spec)
    vf = ps.validate_asset_spec(bad_float)
    vc = ps.validate_asset_spec(bad_color)
    phys_results = [
        {'id': 'phys_valid_crate', 'ok': vg['ok'] is True},
        {'id': 'phys_catch_float', 'ok': vf['ok'] is False},
        {'id': 'phys_catch_bad_rgb', 'ok': vc['ok'] is False},
    ]

    golden_pass = sum(1 for r in golden_results if r['ok'])
    golden_avg = round(sum(r['score'] for r in golden_results) / len(golden_results), 2)
    adv_caught = sum(1 for r in adv_results if r['caught'])
    ref_pass = sum(1 for r in ref_results if r['ok'])
    phys_pass = sum(1 for r in phys_results if r['ok'])

    total_cases = len(golden_results) + len(adv_results) + len(ref_results) + len(phys_results)
    total_passed = golden_pass + adv_caught + ref_pass + phys_pass

    return {
        'timestamp': _utc_now(),
        'all_passed': total_passed == total_cases,
        'total_passed': total_passed,
        'total_cases': total_cases,
        'golden_pass': golden_pass,
        'golden_total': len(golden_results),
        'golden_avg': golden_avg,
        'golden_scores': {r['id']: r['score'] for r in golden_results},
        'adv_caught': adv_caught,
        'adv_total': len(adv_results),
        'refine_pass': ref_pass,
        'refine_total': len(ref_results),
        'physics_pass': phys_pass,
        'physics_total': len(phys_results),
        'details': {
            'golden': golden_results,
            'adversarial': adv_results,
            'refine': ref_results,
            'physics': phys_results,
        },
    }


def check_regression(baseline, current):
    """Strict Zero-Regression Comparator: fails if ANY golden case drops or ANY filter weakens."""
    regressions = []
    if not current['all_passed']:
        regressions.append(f'Benchmark failed ({current["total_passed"]}/{current["total_cases"]} passed).')
    if current['adv_caught'] < current['adv_total']:
        regressions.append(f'Adversarial filter weakened ({current["adv_caught"]}/{current["adv_total"]}).')
    if baseline:
        if current['golden_avg'] < baseline.get('golden_avg', 0.0):
            regressions.append(f'Golden avg regressed: {baseline["golden_avg"]} -> {current["golden_avg"]}.')
        for cid, prev_sc in baseline.get('golden_scores', {}).items():
            cur_sc = current['golden_scores'].get(cid, 0)
            if cur_sc < prev_sc:
                regressions.append(f'Case {cid} regressed: {prev_sc} -> {cur_sc}.')
        if current['adv_caught'] < baseline.get('adv_caught', 0):
            regressions.append(f'Adversarial catch dropped: {baseline["adv_caught"]} -> {current["adv_caught"]}.')
    return {'ok': len(regressions) == 0, 'regressions': regressions}


def apply_with_regression_gate(candidate_mem, reason='evolve'):
    """Atomically tests candidate memory against Zero-Regression Gate; rolls back on ANY regression!"""
    prev_mem = load_memory()
    baseline = prev_mem.get('baseline') or run_benchmark()

    # Backup existing memory file & write candidate temporarily for full live evaluation
    save_memory(prev_mem, snapshot_label=f'pre_{reason}')
    backup_bytes = open(MEMORY_PATH, 'rb').read()

    try:
        save_memory(candidate_mem)
        cand_eval = run_benchmark()
        verdict = check_regression(baseline, cand_eval)
    except Exception as exc:
        # Emergency rollback on crash
        with open(MEMORY_PATH, 'wb') as f:
            f.write(backup_bytes)
        return {'accepted': False, 'rolled_back': True, 'regressions': [f'Exception during eval: {exc}']}

    if not verdict['ok']:
        # AUTOMATIC ROLLBACK TO LAST KNOWN-GOOD STATE!
        with open(MEMORY_PATH, 'wb') as f:
            f.write(backup_bytes)
        # Log rejected experiment cleanly onto rolled-back memory
        restored = load_memory()
        restored.setdefault('rejected_experiments', []).append({
            'timestamp': _utc_now(),
            'reason': reason,
            'regressions': verdict['regressions'],
        })
        restored['rejected_experiments'] = restored['rejected_experiments'][-20:]
        save_memory(restored)
        return {'accepted': False, 'rolled_back': True, 'regressions': verdict['regressions'], 'eval': cand_eval}

    # Accepted! Advance baseline monotonically (water-mark never drops)
    candidate_mem['baseline'] = {
        'golden_avg': max(baseline.get('golden_avg', 0.0), cand_eval['golden_avg']),
        'adv_caught': max(baseline.get('adv_caught', 0), cand_eval['adv_caught']),
        'golden_scores': {
            k: max(baseline.get('golden_scores', {}).get(k, 0), v)
            for k, v in cand_eval['golden_scores'].items()
        },
        'updated_at': _utc_now(),
    }
    save_memory(candidate_mem)
    with open(EVAL_HISTORY_PATH, 'a', encoding='utf-8') as f:
        f.write(json.dumps({
            'timestamp': _utc_now(), 'event': reason, 'accepted': True,
            'passed': f'{cand_eval["total_passed"]}/{cand_eval["total_cases"]}',
            'golden_avg': cand_eval['golden_avg'], 'adv_caught': cand_eval['adv_caught'],
        }, ensure_ascii=False) + '\n')
    return {'accepted': True, 'rolled_back': False, 'regressions': [], 'eval': cand_eval}


# ------------------------------------------------------------------
# LEARNING LOOP: LOG OUTCOMES + PROMOTE WINNERS + PRUNE FAILURES
# ------------------------------------------------------------------
def log_outcome(mode, result, score, pattern='', ban_phrase='', note=''):
    rec = {
        'timestamp': _utc_now(),
        'mode': mode,
        'result': result.lower(),
        'score': int(score),
        'pattern': pattern.strip(),
        'ban_phrase': ban_phrase.strip(),
        'note': note.strip(),
    }
    with open(HISTORY_PATH, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    return rec


def evolve_from_history():
    """Reads prompt_history.jsonl, promotes working patterns, prunes failing ones, and runs Zero-Regression Gate."""
    mem = copy.deepcopy(load_memory())
    if not os.path.isfile(HISTORY_PATH):
        return {'status': 'no_history_yet', 'promoted': [], 'pruned': [], 'banned': []}

    stats = {}  # (mode, pattern_text) -> {'wins': int, 'fails': int, 'notes': []}
    ban_votes = {}  # phrase -> {'fails': int, 'reason': str}

    with open(HISTORY_PATH, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            pat = rec.get('pattern', '').strip()
            mode = rec.get('mode', 'all').strip().lower()
            is_win = (rec.get('result') == 'pass' and rec.get('score', 0) >= 85)
            if pat:
                st = stats.setdefault((mode, pat), {'wins': 0, 'fails': 0, 'notes': []})
                if is_win:
                    st['wins'] += 1
                else:
                    st['fails'] += 1
                if rec.get('note'):
                    st['notes'].append(rec['note'])
            bp = rec.get('ban_phrase', '').strip().lower()
            if bp and not is_win:
                bv = ban_votes.setdefault(bp, {'fails': 0, 'reason': rec.get('note') or 'caused quality failure'})
                bv['fails'] += 1

    promoted, pruned, newly_banned = [], [], []
    active_map = mem.setdefault('active_rules', {})
    pruned_list = mem.setdefault('pruned_patterns', [])
    banned_list = mem.setdefault('banned_patterns', [])
    existing_banned = {b['phrase'].lower() for b in banned_list}

    # 1. PRUNE failing active rules (win_rate < 0.50 with >= 2 fails)
    for mkey, rules in list(active_map.items()):
        kept = []
        for r in rules:
            st = stats.get((mkey, r['text'])) or stats.get(('all', r['text']))
            w = r.get('wins', 0) + (st['wins'] if st else 0)
            fl = r.get('fails', 0) + (st['fails'] if st else 0)
            wr = w / max(1, w + fl)
            if fl >= 2 and wr < 0.50:
                pruned_list.append({
                    'mode': mkey, 'text': r['text'], 'wins': w, 'fails': fl,
                    'pruned_at': _utc_now(), 'reason': f'low win_rate {wr:.2f}',
                })
                pruned.append(r['text'])
            else:
                r['wins'], r['fails'] = w, fl
                kept.append(r)
        active_map[mkey] = kept

    # 2. PROMOTE proven working patterns (wins >= 2 and win_rate >= 0.80, cap 4 per mode)
    for (mkey, pat), st in stats.items():
        total = st['wins'] + st['fails']
        wr = st['wins'] / max(1, total)
        if st['wins'] >= 2 and wr >= 0.80:
            bucket = active_map.setdefault(mkey, [])
            if not any(r['text'].lower() == pat.lower() for r in bucket):
                bucket.append({
                    'id': f'learned_{mkey}_{len(bucket)+1}',
                    'text': pat,
                    'wins': st['wins'],
                    'fails': st['fails'],
                    'source': 'evolve_loop',
                })
                # Sort by win count and keep top 4 to prevent prompt bloat!
                bucket.sort(key=lambda x: (x.get('wins', 0) - x.get('fails', 0)), reverse=True)
                active_map[mkey] = bucket[:4]
                promoted.append({'mode': mkey, 'pattern': pat, 'win_rate': round(wr, 2)})

    # 3. BAN confirmed defect-causing phrases (>= 1 explicit ban vote)
    for bp, bv in ban_votes.items():
        if bp not in existing_banned:
            banned_list.append({'phrase': bp, 'reason': bv['reason'], 'fails': bv['fails']})
            existing_banned.add(bp)
            newly_banned.append(bp)

    mem['version'] = mem.get('version', 1) + 1
    gate = apply_with_regression_gate(mem, reason='evolve')
    return {
        'accepted': gate['accepted'],
        'rolled_back': gate['rolled_back'],
        'regressions': gate['regressions'],
        'promoted': promoted,
        'pruned': pruned,
        'banned': newly_banned,
        'benchmark': f'{gate["eval"]["total_passed"]}/{gate["eval"]["total_cases"]} (golden_avg={gate["eval"]["golden_avg"]})' if 'eval' in gate else 'error',
    }


def test_rollback_safety():
    """Proves 3 poisoned/regressing memory updates are caught and rolled back with ZERO corruption!"""
    before_mem = copy.deepcopy(load_memory())
    tests = []

    # Poison 1: Inject a rule containing vague buzzword "awesome cool" into ALL prompts -> drops golden score!
    p1 = copy.deepcopy(before_mem)
    p1['active_rules'].setdefault('all', []).insert(0, {
        'id': 'poison_buzzword', 'text': 'Make every frame awesome and super cool epic nice.', 'wins': 99, 'fails': 0,
    })
    r1 = apply_with_regression_gate(p1, reason='poison_test_buzzword')
    tests.append(('catch_buzzword_poison', (not r1['accepted']) and r1['rolled_back'], r1['regressions']))

    # Poison 2: Inject contradictory "photorealistic live action" rule -> triggers contradiction!
    p2 = copy.deepcopy(load_memory())
    p2['active_rules'].setdefault('concept', []).insert(0, {
        'id': 'poison_conflict', 'text': 'Render in photorealistic live action cinema style.', 'wins': 99, 'fails': 0,
    })
    r2 = apply_with_regression_gate(p2, reason='poison_test_conflict')
    tests.append(('catch_contradiction_poison', (not r2['accepted']) and r2['rolled_back'], r2['regressions']))

    # Poison 3: Inject a banned pattern into positive active rules -> self-poison!
    p3 = copy.deepcopy(load_memory())
    p3['active_rules'].setdefault('thumbnail', []).insert(0, {
        'id': 'poison_banned', 'text': 'Apply flat pastel wash and camera behind back.', 'wins': 99, 'fails': 0,
    })
    r3 = apply_with_regression_gate(p3, reason='poison_test_banned')
    tests.append(('catch_banned_self_poison', (not r3['accepted']) and r3['rolled_back'], r3['regressions']))

    # Verify live memory STILL passes 100% cleanly after all 3 attacks!
    post_eval = run_benchmark()
    all_ok = all(ok for _, ok, _ in tests) and post_eval['all_passed']
    for name, ok, regs in tests:
        print(f'[ROLLBACK_TEST] {name:28s} blocked_and_rolled_back={ok} reasons={regs[:1]}')
    print(f'[ROLLBACK_TEST] post_attack_health={post_eval["total_passed"]}/{post_eval["total_cases"]} golden_avg={post_eval["golden_avg"]}')
    if not all_ok:
        sys.exit(1)
    print('ZERO_REGRESSION_ROLLBACK_VERIFIED_OK')


def test_evolve_cycle():
    """End-to-end proof of the Learning Loop: promotes winning pattern, prunes failing pattern, keeps 0 regressions!"""
    orig_mem = copy.deepcopy(load_memory())
    orig_hist = open(HISTORY_PATH, 'rb').read() if os.path.isfile(HISTORY_PATH) else None
    try:
        # Inject a weak experimental active rule that will fail 2x and MUST be pruned!
        m = copy.deepcopy(orig_mem)
        m['active_rules'].setdefault('concept', []).append({
            'id': 'exp_weak_rule', 'text': 'Use distant aerial birds-eye framing for dialogue.', 'wins': 0, 'fails': 0,
        })
        save_memory(m)
        # Log 2 failures for the weak rule + 2 wins for a strong new rule + 1 defect ban
        log_outcome('concept', 'fail', 40, pattern='Use distant aerial birds-eye framing for dialogue.', note='hides hero faces')
        log_outcome('concept', 'fail', 35, pattern='Use distant aerial birds-eye framing for dialogue.', ban_phrase='tiny distant silhouette', note='unreadable eyes')
        log_outcome('concept', 'pass', 98, pattern='Maintain crisp foreground-to-background rim separation with warm lava rim vs cyan key.', note='matches Ligabka ref')
        log_outcome('concept', 'pass', 100, pattern='Maintain crisp foreground-to-background rim separation with warm lava rim vs cyan key.', note='verified crisp')

        res = evolve_from_history()
        ok = (
            res['accepted']
            and not res['rolled_back']
            and len(res['promoted']) >= 1
            and len(res['pruned']) >= 1
            and 'tiny distant silhouette' in res['banned']
        )
        print(f'[EVOLVE_TEST] accepted={res["accepted"]} promoted={len(res["promoted"])} pruned={len(res["pruned"])} banned={res["banned"]} bench={res["benchmark"]}')
        if not ok:
            sys.exit(1)
        print('LEARNING_PROMOTE_PRUNE_CYCLE_VERIFIED_OK')
    finally:
        # Restore pristine seeded memory & history cleanly after self-test!
        save_memory(orig_mem)
        if orig_hist is not None:
            with open(HISTORY_PATH, 'wb') as f:
                f.write(orig_hist)
        elif os.path.isfile(HISTORY_PATH):
            os.remove(HISTORY_PATH)


def main():
    ap = argparse.ArgumentParser(description='Maizen Prompt Evolver & Zero-Regression Gate')
    sub = ap.add_subparsers(dest='cmd')

    sub.add_parser('init')
    sub.add_parser('gate')
    sub.add_parser('evolve')
    sub.add_parser('test-rollback')
    sub.add_parser('test-evolve')
    sub.add_parser('status')

    p_log = sub.add_parser('log')
    p_log.add_argument('--mode', required=True)
    p_log.add_argument('--result', required=True, choices=['pass', 'fail'])
    p_log.add_argument('--score', type=int, required=True)
    p_log.add_argument('--pattern', default='')
    p_log.add_argument('--ban', default='')
    p_log.add_argument('--note', default='')

    args = ap.parse_args()
    if args.cmd == 'init':
        mem = _default_seed_memory()
        save_memory(mem)
        res = apply_with_regression_gate(mem, reason='init_baseline')
        print(json.dumps({
            'initialized': True,
            'accepted': res['accepted'],
            'passed': f'{res["eval"]["total_passed"]}/{res["eval"]["total_cases"]}',
            'golden_avg': res['eval']['golden_avg'],
            'golden_scores': res['eval']['golden_scores'],
        }, indent=2, ensure_ascii=False))
        if not res['accepted']:
            sys.exit(1)
    elif args.cmd == 'gate':
        mem = load_memory()
        ev = run_benchmark()
        verdict = check_regression(mem.get('baseline'), ev)
        print(json.dumps({
            'gate_pass': verdict['ok'],
            'passed': f'{ev["total_passed"]}/{ev["total_cases"]}',
            'golden_avg': ev['golden_avg'],
            'golden_scores': ev['golden_scores'],
            'adv_caught': f'{ev["adv_caught"]}/{ev["adv_total"]}',
            'refine_pass': f'{ev["refine_pass"]}/{ev["refine_total"]}',
            'physics_pass': f'{ev["physics_pass"]}/{ev["physics_total"]}',
            'regressions': verdict['regressions'],
        }, indent=2, ensure_ascii=False))
        if not verdict['ok']:
            sys.exit(1)
    elif args.cmd == 'log':
        rec = log_outcome(args.mode, args.result, args.score, args.pattern, args.ban, args.note)
        print('LOGGED:', json.dumps(rec, ensure_ascii=False))
    elif args.cmd == 'evolve':
        out = evolve_from_history()
        print(json.dumps(out, indent=2, ensure_ascii=False))
        if out.get('rolled_back'):
            sys.exit(2)
    elif args.cmd == 'test-rollback':
        test_rollback_safety()
    elif args.cmd == 'test-evolve':
        test_evolve_cycle()
    elif args.cmd == 'status':
        mem = load_memory()
        print(json.dumps({
            'version': mem.get('version'),
            'updated_at': mem.get('updated_at'),
            'baseline': mem.get('baseline'),
            'active_rules_count': {k: len(v) for k, v in mem.get('active_rules', {}).items() if v},
            'banned_patterns_count': len(mem.get('banned_patterns', [])),
            'pruned_patterns_count': len(mem.get('pruned_patterns', [])),
            'rejected_experiments_count': len(mem.get('rejected_experiments', [])),
        }, indent=2, ensure_ascii=False))
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
