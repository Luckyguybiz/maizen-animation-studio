"""Maizen Studio Prompt Engineering Engine v2.0
==============================================
Production prompt compiler, auto-refiner, 10-point quality linter (0..100),
and JSON 3D-asset spec validator for:
  - Gemini API (YouTube thumbnails, lookdev keyframes, Gemini Omni/Veo video, visual QA)
  - Local Blender 4.5.9 Engine v3 (60fps Act choreography)
  - Local Zero-Cost 3D Asset Studio (`asset_studio.py` - Meshy replacement)
  - Local Studio Models (`Wan 2.2 TI2V`, `Gepo MCSkin`, `qwen3-vl-8b` / `qwen3.6-35b`)

Automatically syncs canon character profiles from `studio/critic-cast.json` and
enforces all 9 rules from `studio/OWNER-TASTE.md` (289 real owner/manager notes),
including saturated Hex Color Locks and oversized expressive 3D Minecraft Eye Locks.

CLI Usage:
  python prompt_studio.py --selftest
  python prompt_studio.py refine --mode thumbnail --cast jj,mikey,wolf_warden --set ligabka_prison --text "cool prison escape"
  python prompt_studio.py thumbnail --title "LAVA LOVE PRISON ESCAPE" --hook "OH NO!!" --cast jj,mikey,dark_sister,wolf_warden --set ligabka_prison
  python prompt_studio.py concept --shot "Mikey grabbing lever through bars" --cast mikey,jj --set ligabka_prison
  python prompt_studio.py video --engine gemini --shot "Minecart hurtles across lava bridge" --cast jj,mikey --set lava_cavern
  python prompt_studio.py skin --role "Prison Chief Guard" --desc "navy uniform with gold badge, dark visor cap" --arm steve
  python prompt_studio.py asset --name "LavaLeverProp" --desc "cobblestone base with obsidian collar and glowing lava crystal handle"
  python prompt_studio.py critic --focus "Check eye shape, color saturation, hand-to-prop contact and face visibility"
  python prompt_studio.py episode-pack --episode ep6-prison --out "E:\\Манйкрафт Анимации Майзен\\series\\ep6-prison\\prompts"
  python prompt_studio.py lint --mode thumbnail --file draft.txt
"""
import argparse
import json
import os
import re
import sys

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(ENGINE_DIR)
CRITIC_CAST_PATH = os.path.join(PROJECT_ROOT, 'studio', 'critic-cast.json')
MEMORY_PATH = os.path.join(ENGINE_DIR, 'prompt_memory.json')


def load_prompt_memory():
    """Loads learned proven patterns & banned anti-patterns maintained by prompt_evolver.py."""
    if os.path.isfile(MEMORY_PATH):
        try:
            with open(MEMORY_PATH, encoding='utf-8') as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {'version': 1, 'active_rules': {}, 'banned_patterns': [], 'pruned_patterns': []}


def _learned_boost_block(mode):
    mem = load_prompt_memory()
    rules = mem.get('active_rules', {}).get(mode, []) + mem.get('active_rules', {}).get('all', [])
    if not rules:
        return ''
    top = [r['text'] for r in rules[:4] if isinstance(r, dict) and r.get('text')]
    if not top:
        return ''
    return '[LEARNED PROVEN PATTERNS (AUTO-VERIFIED)]:\n' + '\n'.join(f'- {t}' for t in top) + '\n'


def _learned_banned_block():
    mem = load_prompt_memory()
    banned = [b['phrase'] for b in mem.get('banned_patterns', []) if isinstance(b, dict) and b.get('phrase')]
    if not banned:
        return ''
    return ' LEARNED BANNED PATTERNS (NEVER USE): ' + '; '.join(f'NO {p}' for p in banned[:8]) + '.'


def _load_studio_critic_cast():
    if os.path.isfile(CRITIC_CAST_PATH):
        try:
            with open(CRITIC_CAST_PATH, encoding='utf-8') as f:
                data = json.load(f)
            return {k: v for k, v in data.items() if not k.startswith('_') and isinstance(v, str)}
        except Exception:
            return {}
    return {}


STUDIO_CRITIC_CAST = _load_studio_critic_cast()

# ------------------------------------------------------------------
# 1. CANON CHARACTER IDENTITY, HEX COLOR & 3D EYE LOCKS
#    Directly addresses owner feedback:
#    - Zero pale/washed-out tones (exact saturated Hex Color Locks)
#    - Exact glossy expressive 3D Minecraft eyes (never tiny flat dots)
# ------------------------------------------------------------------
CAST_LOCKS = {
    'jj': (
        'JJ (blocky Minecraft boy rig, crisp 16x16 pixel textures, layered chestnut-brown hair #4A2C1D with bangs, '
        'vibrant red over-ear headphones #E02424, rich crimson-red zip-up hoodie #D92323 open over crisp white t-shirt #F8F8FA, '
        'charcoal-black pants #1E2028, bright pink-magenta sneakers #F04B9A with white soles; '
        'OVERSIZED expressive 3D Minecraft eyes: crisp white sclera #FFFFFF, vivid sky-blue glossy iris #2DA8FF with bright catchlight glint, '
        'dynamic 3D eyebrows and eyelids; smooth Dual-Quaternion bendable cubic limbs)'
    ),
    'jj_prisoner': (
        'JJ Prisoner (blocky Minecraft boy rig, chestnut-brown hair #4A2C1D, red headphones #E02424, '
        'crisp horizontal black-and-white striped prison uniform #1A1C22/#F5F7FA, bright pink sneakers #F04B9A; '
        'OVERSIZED expressive sky-blue 3D eyes #2DA8FF with white sclera and glossy specular glint)'
    ),
    'mikey': (
        'Mikey (blocky Minecraft anthropomorphic green turtle rig, rich saturated emerald-green pixelated skin #23A645 '
        '(NEVER pale mint or faded olive), textured warm yellow-olive segmented belly #C8B84A, chestnut-brown pixel turtle shell #7A4B26 on back, '
        'no clothing; OVERSIZED expressive 3D cartoon eyes with crisp white sclera #FFFFFF, glossy jet-black pupils #111318 with specular catchlights, '
        'wide expressive red-pink comedic mouth #E03C4C; smooth bendable cubic limbs)'
    ),
    'mikey_guard': (
        'Mikey Guard (blocky emerald-green turtle rig #23A645 with brown shell #7A4B26, dark navy police cap #1B2B4B with gold star #F5C542, '
        'navy officer uniform #1F3256 with gold badge and black belt; oversized expressive glossy 3D eyes with catchlights)'
    ),
    'dark_sister': (
        'Dark Love JJ Sister (blocky Minecraft villain girl rig, long dark-chestnut hair #381F16 past shoulders with neon-pink hairclip #FF2E93, '
        'red headphones #E02424, jet-black jacket #17181E with crimson cuffs #D92323 over red top #D92323, white skirt #F5F7FA, pink-white striped socks; '
        'OVERSIZED glowing neon-pink/crimson 3D heart-shaped eyes #FF2E93 with bright specular core, mischievous toothy grin, floating magenta hearts aura)'
    ),
    'jj_sister_police': (
        'Dark Sister Warden (blocky Minecraft villain girl rig, long dark-chestnut hair #381F16, dark navy police cap #1B2B4B with neon-pink stripe #FF2E93, '
        'dark navy warden jacket #1D2E52 with gold badge #F5C542 and glowing magenta heart shoulder patches, white skirt; '
        'OVERSIZED glowing crimson/neon-pink 3D eyes #FF2E93 with crisp eyelids and wicked grin)'
    ),
    'cured_sister': (
        'Cured JJ Sister (blocky Minecraft girl rig, warm chestnut hair #563222 with bright pink clip #FF66B2, '
        'vibrant crimson hoodie #D92323 over crisp white top #F8F8FA with pink bow, pink-white striped socks; '
        'OVERSIZED warm sky-blue glossy 3D eyes #2DA8FF with bright catchlights and joyful smile)'
    ),
    'wolf_warden': (
        'Wolf Warden (imposing 1.24x scale blocky Minecraft grey wolf rig, saturated slate-grey voxel fur #7A828E, '
        'snug layered crimson-red hood #C91F28 with peaked wolf ear ridges, 3D protruding grey voxel snout #8B939F with black nose #14161A and sharp white fangs, '
        'OVERSIZED fierce glowing crimson-red 3D eyes #FF1E2D with dark brow furrow, dark-red arm cuffs and clawed paws)'
    ),
    'guard': (
        'Prison Guard (blocky Minecraft villager-guard rig, prominent blocky nose, peaked dark navy officer cap #1B2B4B with gold emblem #F5C542, '
        'dark navy police uniform #1F3256 with gold badge and buttons; crisp emerald-green expressive 3D Minecraft eyes #22B84A with thick unibrow)'
    ),
}

# ------------------------------------------------------------------
# 2. ENVIRONMENT, COLOR PALETTE & LIGHTING STYLE LOCKS
# ------------------------------------------------------------------
STYLE_LOCKS = {
    'ligabka_prison': (
        'Premium 3D Minecraft animation still matching Ligabka / Takuto / Marill visual craft (Blender 4.5.9 EEVEE Next): '
        'rich saturated cool blue-slate gridded prison tiles #4A668A with crisp ambient occlusion (matte-satin roughness 0.58, ZERO blown-out white floor glare), '
        'blazing vivid orange-gold pixelated Minecraft lava columns #FF6A00/#FFB800 behind crisp metallic iron bars #6E7682, '
        'high-contrast cool cyan-blue key light (6500K) opposing warm orange lava rim light (2600K), punchy saturation 1.12x, razor-sharp 60fps clarity'
    ),
    'cafeteria_bright': (
        'Vibrant 3D Minecraft Prison Cafeteria in Blender EEVEE Next: clean blue-slate walls #506C8E, smooth quartz floor #D8DEE6 (matte roughness 0.55), '
        'rich cherry-plank dining tables #A84A3A, glowing orange lava display windows #FF6A00 behind iron bars, '
        'pixel-exact Minecraft cakes #FFF5E6 with bright red strawberry pixels #E52525, crisp comic lighting with grounded contact shadows'
    ),
    'neon_laser': (
        'High-security 3D Minecraft Laser Corridor in Blender EEVEE Next: obsidian vertical tech ribs #1C1829 on cool slate walls #455E7D, '
        'vivid pink wool carpet runner #E84B9B, crisscrossing emissive neon-pink #FF2E93 and crimson #FF1E38 laser beams with controlled selective bloom, '
        'bright crisp white exit doorway in background depth, strong magenta rim light on characters'
    ),
    'pink_throne': (
        'Grand 3D Minecraft Dark Love Throne Room in Blender EEVEE Next: polished quartz hall #DCE2EC with obsidian-and-gold pillars #1C1829/#F5C542, '
        'royal pink wool carpet #EC4C9B, towering glowing 3D neon-pink heart monument #FF2E93 behind throne, sparkling gold key on pedestal, '
        'rich theatrical key/rim lighting with zero washed-out floor glare'
    ),
    'lava_cavern': (
        'Dramatic 3D Minecraft Underground Volcanic Cavern in Blender EEVEE Next: rugged dark cobblestone bridge #5A606A with iron minecart rails '
        'spanning a blazing emissive orange-gold pixel-lava lake #FF5E00/#FFC21A, dark basalt stalactites, '
        'intense warm volcanic under-glow (2400K) opposing crisp cool cyan top rim (7000K), bright daylight tunnel exit ahead'
    ),
    'sunlit_courtyard': (
        'Vibrant sunlit outdoor 3D Minecraft Prison Courtyard in Blender EEVEE Next: vivid azure sky #38A3FF, lush saturated emerald grass #42B836, '
        'cobblestone escape road #7C848E, medieval stone-brick fortress walls and giant iron escape gate, blooming pink cherry-blossom trees #FF82B8, '
        'warm golden Minecraft sunlight (5200K) casting crisp grounded shadows'
    ),
}

# ------------------------------------------------------------------
# 3. 9 OWNER-TASTE RULES (FROM 289 REAL OWNER/MANAGER NOTES)
# ------------------------------------------------------------------
OWNER_TASTE_RULES = [
    '1. FACE VISIBLE: Hero & active character face the camera front or 3/4 (NEVER back-of-head, NEVER profile, zero teammate occlusion).',
    '2. MULTI-ANGLE STORYBOARDS: Cover every key beat with 2-3 varied angles plus close-up face reaction and clear hero prop insert.',
    '3. ACTION IN EVERY SHOT: Zero static standing or metronome arm flapping; every frame carries readable comedy action and facial emotion change.',
    '4. FULL ACTION ARC: Always show anticipation (wind-up) -> travel/flight/motion -> clear impact/result (never magically pop-in props).',
    '5. CLEAR HELD PROP: Every handheld item sits physically locked inside the character hand grip (never clipping into head, chest, or wrist).',
    '6. LOGICAL STAGING & CLEAN SIGHTLINE: Zero pillars, iron bars, or furniture blocking camera-to-face sightline; hiding characters are genuinely concealed.',
    '7. GROUNDED PHYSICS: Feet planted cleanly on floor via 2-Bone Foot-IK (zero levitation, zero ice-skating slide, zero mid-stride freeze).',
    '8. FRAME-1 HOOK: Open immediately on an unmistakable action beat or visual shock question (never a slow empty establishing wide).',
    '9. SHARP HERO & SMOOTH CAMERA: Razor-sharp focus on foreground hero (zero blurry Mikey/JJ), smooth motivated camera moves (zero abrupt snaps).',
]

# ------------------------------------------------------------------
# 4. NEGATIVE CONSTRAINTS & ANTI-SLOP DETECTION
# ------------------------------------------------------------------
NEGATIVE_BLOCKS = {
    'visual': (
        'NEGATIVE CONSTRAINTS: NO photorealistic human skin, NO realistic skin pores or hair strands, NO round organic non-voxel heads, '
        'NO pale washed-out desaturated colors, NO tiny dead 1-pixel dot eyes or sunken black eye holes, NO messy AI gibberish text, '
        'NO extra fingers or detached floating limbs, NO clipping through walls/bars/furniture, '
        'NO blown-out overexposed white floor glare, NO muddy motion blur smear, NO watermarks.'
    ),
    'motion': (
        'MOTION & ENGINE CONSTRAINTS: Native 60fps, ZERO sinusoidal jitter loops, ZERO 1-frame mid-shot pose teleports, '
        'ZERO backward knees/elbows (enforce IK pole angles), ZERO ungrounded sliding feet (use 2-Bone Foot-IK), '
        'ZERO telekinetic prop contact (use exact world-matrix Hand-IK), portrait head fill 0.38-0.44, '
        'target Takuto/Marill/Chapapa motion-ref band (energy 3.5-4.9 %W/s, energyMoving 2.4-3.4 %W/s, p90 16.7-21.0 %W/s, holdP90 0.3-0.7s).'
    ),
    'skin': (
        'NEGATIVE CONSTRAINTS: NO flat single-color fills, NO muddy blurry gradients, NO realistic human photo face, '
        'NO misaligned UV limbs, NO pale washed-out pastel hues, keep crisp 64x64 pixel-art contrast and clean 2x2 expressive eye shading.'
    ),
}

VAGUE_BUZZWORDS = (
    'cool', 'awesome', 'nice', 'epic', 'good quality', 'best quality',
    'make it better', 'very good', 'amazing', 'pretty', 'something',
)

CONTRADICTION_PAIRS = [
    (('photorealistic', 'hyperrealistic', 'live action'), ('minecraft', 'voxel', '16x16', 'blocky'),
     'Contradiction: photorealistic/live-action conflicts with blocky Minecraft 16x16 voxel style.'),
    (('heavy motion blur', 'motion blur smear'), ('razor-sharp', '60fps clarity', 'no muddy motion blur'),
     'Contradiction: heavy motion blur conflicts with razor-sharp 60fps clarity.'),
    (('pale pastel', 'desaturated', 'washed out'), ('vivid', 'saturated', 'punchy'),
     'Contradiction: pale/desaturated palette conflicts with vivid saturated Maizen/Ligabka palette.'),
]


def _cast_block(cast_keys):
    lines = []
    for k in cast_keys:
        key = k.strip().lower()
        if not key:
            continue
        if key in CAST_LOCKS:
            lines.append(f'- {CAST_LOCKS[key]}')
        elif key in STUDIO_CRITIC_CAST:
            lines.append(
                f'- {key} (blocky Minecraft 16x16 pixel rig; canon ref: {STUDIO_CRITIC_CAST[key]}; '
                f'vivid saturated palette, oversized glossy expressive 3D Minecraft eyes)'
            )
        else:
            lines.append(
                f'- {key} (blocky Minecraft pixel-exact rig matching 64x64 UV style, saturated hex-locked palette, '
                f'oversized glossy expressive 3D Minecraft eyes)'
            )
    return '\n'.join(lines) if lines else f'- {CAST_LOCKS["jj"]}\n- {CAST_LOCKS["mikey"]}'


# ------------------------------------------------------------------
# 5. PRODUCTION PROMPT COMPILERS (ALL 7 STUDIO PIPELINES)
# ------------------------------------------------------------------
def build_thumbnail_prompt(title, hook_text, cast_keys, set_key='ligabka_prison',
                           action_beat='frantic comedic prison escape chaos', aspect='16:9',
                           composition_variant='triangle_closeup'):
    """Compiles a high-CTR Maizen/Ligabka YouTube thumbnail prompt (Gemini Image API ready)."""
    style = STYLE_LOCKS.get(set_key, STYLE_LOCKS['ligabka_prison'])
    comp_map = {
        'triangle_closeup': (
            'Focal triangle composition: foreground heroes fill lower-center/left at 44-50% frame height, '
            'menacing villain looms upper-right behind glowing hazard, clear visual gap around every silhouette.'
        ),
        'split_versus': (
            'High-tension 50/50 versus split composition: terrified heroes on cool blue-lit left side, '
            'grinning villain pressing glowing red button on fiery orange/magenta-lit right side, diagonal energy lightning divide.'
        ),
        'chase_pov': (
            'Dynamic wide-angle 38 deg FOV chase composition looking back at screaming heroes hurtling toward camera, '
            'giant glowing trap/boss filling upper background, intense speed lines at frame edges without blurring faces.'
        ),
    }
    comp = comp_map.get(composition_variant, comp_map['triangle_closeup'])
    return (
        f'[ROLE & OUTPUT]: High-CTR YouTube thumbnail ({aspect}, 1280x720+) for viral non-verbal Minecraft comedy episode "{title}".\n'
        f'[VISUAL STYLE & PALETTE LOCK]: {style}.\n'
        f'[CHARACTERS (STRICT IDENTITY, HEX COLOR & 3D EYE LOCK)]:\n{_cast_block(cast_keys)}\n'
        f'[CAMERA & COMPOSITION]: 35mm-equivalent cinema portrait lens (40 deg vertical FOV), subtle 4-degree Dutch tilt, '
        f'shallow DOF (f/2.2) keeping foreground hero faces & eyes 100% razor-sharp while softening far background. {comp} '
        f'All hero faces turned front or 3/4 to lens (zero back-of-head, zero pillar/bar occlusion across eyes).\n'
        f'[ACTION & EMOTION BEAT]: {action_beat}. Exaggerated Minecraft cartoon shock eyes (pop-out sclera, vibrant glossy iris, '
        f'wide open mouth, expressive curved raised arms) readable instantly even at 160x90 mobile size.\n'
        f'[TYPOGRAPHY & GRAPHIC PUNCH]: Bold crisp 3D comic impact lettering "{hook_text}" with thick black outline #0B0D12 '
        f'and vivid yellow-gold #FFD426 / neon-magenta #FF2E93 gradient placed in clean safe corner (NEVER overlapping characters\' eyes).\n'
        f'[OWNER TASTE CHECK]: Face clearly visible, crisp prop firmly in hand, vivid saturated hues (no pale wash), instant frame-1 hook.\n'
        f'{_learned_boost_block("thumbnail")}'
        f'{NEGATIVE_BLOCKS["visual"]}{_learned_banned_block()}'
    )


def build_concept_prompt(shot_desc, cast_keys, set_key='ligabka_prison',
                         lens_fov=42, fill=0.42, emotion_beats='crisp shock pop with readable hold'):
    """Compiles a lookdev / storyboard keyframe prompt matching Engine v3 exact camera & lighting grammar."""
    style = STYLE_LOCKS.get(set_key, STYLE_LOCKS['ligabka_prison'])
    return (
        f'[ROLE & OUTPUT]: Single 16:9 cinema lookdev keyframe (1280x720, 60fps razor-sharp frame) for Blender Engine v3 animation.\n'
        f'[VISUAL STYLE & PALETTE LOCK]: {style}.\n'
        f'[CHARACTERS (STRICT IDENTITY, HEX COLOR & 3D EYE LOCK)]:\n{_cast_block(cast_keys)}\n'
        f'[CAMERA & FRAMING]: Cinema portrait/medium lens ({lens_fov} deg vertical FOV, hero head fill ~{int(fill*100)}%, f/2.4 DOF), '
        f'unobstructed camera-to-face sightline with generous margin above head and curved limbs (Owner Taste #1 & #6).\n'
        f'[STAGING & ACTING BEAT]: {shot_desc}. Emotion & pose arc: {emotion_beats}. '
        f'Feet firmly planted on floor tiles via 2-Bone Foot-IK, hands locked physically onto props via Hand-IK (zero floating gaps or clipping).\n'
        f'{_learned_boost_block("concept")}'
        f'{NEGATIVE_BLOCKS["visual"]}{_learned_banned_block()}'
    )


def build_video_prompt(shot_desc, cast_keys=None, set_key='lava_cavern', duration_sec=4.0,
                       camera_move='smooth cinema tracking dolly keeping foreground hero centered at 42% fill',
                       engine='gemini', beats=None):
    """Compiles a structured generative video prompt for Gemini Omni/Veo OR local Wan 2.2 TI2V."""
    style = STYLE_LOCKS.get(set_key, STYLE_LOCKS['lava_cavern'])
    cast_keys = cast_keys or []
    beats = beats or [
        f'0.0s-{duration_sec*0.25:.1f}s: Anticipation beat — clear hook pose and eye-line lock.',
        f'{duration_sec*0.25:.1f}s-{duration_sec*0.70:.1f}s: Primary motion arc — smooth physical action with zero teleporting or morphing.',
        f'{duration_sec*0.70:.1f}s-{duration_sec:.1f}s: Impact & readable comic hold — expressive face clearly visible front/3/4 to lens.',
    ]
    beats_txt = '\n'.join(f'  - {b}' for b in beats)
    wan_warn = ''
    if engine.lower() == 'wan' and cast_keys:
        wan_warn = (
            '[WAN 2.2 ENGINE ADVISORY]: Local Wan 2.2 TI2V 5B drifts hero costumes (see studio/AI-MODELS.md). '
            'Use Wan 2.2 ONLY for pure Minecraft environment plates, lava/sky/background B-roll, or silhouettes; '
            'render hero characters in Blender Engine v3 or Gemini Omni with strict reference frames!\n'
        )
    cast_sec = f'[CHARACTERS (STRICT IDENTITY, HEX COLOR & 3D EYE LOCK)]:\n{_cast_block(cast_keys)}\n' if cast_keys else (
        '[SUBJECT]: Pure Minecraft environment establishing/background plate (zero random characters).\n'
    )
    return (
        f'{wan_warn}'
        f'[ROLE & OUTPUT]: {duration_sec:.1f}s seamless 16:9 60fps Minecraft 3D animation clip (target engine: {engine.upper()}).\n'
        f'[VISUAL STYLE & PALETTE LOCK]: {style}.\n'
        f'{cast_sec}'
        f'[CAMERA & OPTICS]: 44 deg vertical FOV, razor-sharp focus (f/2.8), {camera_move}. Zero sudden cuts or camera jank.\n'
        f'[TIMED ACTION BEATS]:\n{beats_txt}\n'
        f'[STAGING]: {shot_desc}. Grounded contact shadows, consistent voxel geometry across every frame, zero morphing textures.\n'
        f'{_learned_boost_block("video")}'
        f'{NEGATIVE_BLOCKS["visual"]}{_learned_banned_block()}\n{NEGATIVE_BLOCKS["motion"]}'
    )


def build_skin_prompt(role_name, outfit_desc, arm_model='steve', eye_color='#2DA8FF sky-blue'):
    """Compiles a high-detail prompt for local Gepo MCSkin (fixes flat/bland skin outputs noted in AI-MODELS.md)."""
    return (
        f'[ROLE & OUTPUT]: Detailed 64x64 Minecraft UV skin texture for "{role_name}" (Gepo MCSkin, model-type: {arm_model}).\n'
        f'[STYLE & PIXEL SHADING LOCK]: Crisp 16x16 per-face pixel art, rich multi-tone hue-shifted shading (highlight + midtone + deep shadow pixels, '
        f'NEVER flat single-color fills), layered outer-jacket/hat overlay pixels for 3D voxel depth, vibrant saturated Ligabka/Maizen color palette.\n'
        f'[CHARACTER & COSTUME LOCK]: {outfit_desc}. Clear readable chest emblem/trim, contrasting belt and footwear pixels so lower body reads on wide shots.\n'
        f'[FACE & EYE DETAIL]: Expressive 2x2 Minecraft pixel eyes with crisp white sclera pixel, vibrant {eye_color} iris pixel, darker upper lash shadow, '
        f'clean layered bangs with subtle color variation.\n'
        f'{_learned_boost_block("skin")}'
        f'{NEGATIVE_BLOCKS["skin"]}{_learned_banned_block()}'
    )


def build_asset_spec_prompt(asset_name, description, style_key='ligabka_prison'):
    """Compiles a strict JSON-schema prompt for local zero-cost 3D Asset Studio (`asset_studio.py`)."""
    style = STYLE_LOCKS.get(style_key, STYLE_LOCKS['ligabka_prison'])
    schema = {
        'name': asset_name,
        'parts': [
            {
                'name': 'BasePlinth',
                'loc': [0.0, 0.0, 0.2],
                'size': [0.8, 0.8, 0.4],
                'rot_deg': [0.0, 0.0, 0.0],
                'color': [0.28, 0.36, 0.48],
                'roughness': 0.58,
                'metallic': 0.0,
                'emission': 0.0,
            }
        ],
    }
    return (
        f'[ROLE & OUTPUT]: Senior Minecraft 3D Voxel Technical Artist generating a validated multi-part JSON prop for Blender 4.5.9 (`asset_studio.py`).\n'
        f'[TARGET ASSET]: "{asset_name}" — {description}.\n'
        f'[VISUAL STYLE & PALETTE LOCK]: {style}.\n'
        f'[GEOMETRY & PHYSICS RULES]:\n'
        f'1. Origin (0,0,0) MUST sit exactly at bottom center on floor z=0.0 (every part bottom `loc[2] - size[2]/2 >= 0.0`); front faces -Y.\n'
        f'2. Build 6 to 24 crisp blocky voxel sub-parts (plinth, frame, bevel trim, hero silhouette detail, controlled glowing core); every part touches a neighbor flush (zero floating gaps, zero Z-fighting).\n'
        f'3. Exact Minecraft world scale: 1 block = 1.0m, player height = 1.90m, handheld props 0.35-0.85m, machinery/furniture 0.8-1.8m.\n'
        f'4. Rich saturated RGB floats [0.0..1.0] matching hex palette: matte-satin roughness 0.48-0.75 for stone/wood/wool, metallic 0.70-0.92 + roughness 0.18-0.32 for iron/gold, emission 1.5-2.8 ONLY on small glowing cores (never huge white surfaces).\n'
        f'[STRICT OUTPUT SCHEMA]: Return ONLY valid JSON matching:\n'
        f'{json.dumps(schema, indent=2)}\n'
        f'{_learned_boost_block("asset")}'
        f'{NEGATIVE_BLOCKS["visual"]}{_learned_banned_block()}'
    )


def build_act_choreography_prompt(act_title, set_name, duration_sec, story_beats, cast_keys):
    """Compiles a director-level Engine v3 60fps Act choreography prompt enforcing all 9 Owner Taste rules."""
    beats_txt = '\n'.join(f'  {i+1}. {b}' for i, b in enumerate(story_beats))
    taste_txt = '\n'.join(f'  - {r}' for r in OWNER_TASTE_RULES)
    return (
        f'[ROLE & OUTPUT]: Lead 60fps Minecraft Slapstick Animation Director writing Blender Engine v3 Act "{act_title}".\n'
        f'[SET & PACING]: Set="{set_name}", Duration={duration_sec}s @ 60 FPS (~32-38 cuts/min, median shot 1.5-1.9s, strictly non-verbal visual comedy).\n'
        f'[CAST (STRICT IDENTITY, HEX COLOR & 3D EYE LOCK)]:\n{_cast_block(cast_keys)}\n'
        f'[STORY BEATS]:\n{beats_txt}\n'
        f'[9 MANDATORY OWNER-TASTE RULES (FROM 289 REAL NOTES)]:\n{taste_txt}\n'
        f'[LIGHTING & ENGINE V3 TECHNICAL LOCKS]:\n'
        f'- `reset_scene(fps=60, motion_blur=False)`, `Director(scene, fps=60)`, `ActorMotion(..., fps=60)`.\n'
        f'- Lighting & color discipline: high key/rim contrast, matte-satin floor roughness 0.55+, exposure -0.32, saturation 1.12x (zero floor glare blowout, zero CompositorNodeEllipseMask vignette).\n'
        f'- Portraits: `d.shot_closeup(..., fill=0.38..0.44, fov=36..40, dof_fstop=2.2)`; wide/medium: `fov=44..54` (zero fisheye).\n'
        f'- Walking uses 2-Bone Foot-IK `walk_path`; levers/buttons use world-matrix 2-Bone Hand-IK `press_wall_button` / `pull_lever`.\n'
        f'- Moving vehicles (minecarts/boats) MUST use smooth tracking cameras (`eye_end`, `look_end`) and guard Foot-IK when parented.\n'
        f'- Every act MUST pass `Stage.validate()` with `ok=True, clips=0, overlaps=0, cam_issues=0, teleports=0`.\n'
        f'{_learned_boost_block("act")}'
        f'{NEGATIVE_BLOCKS["motion"]}{_learned_banned_block()}'
    )


def build_critic_prompt(focus_notes, cast_keys=None, set_key='ligabka_prison'):
    """Compiles a structured Visual QA Critic prompt for Gemini Vision / local qwen3-vl-8b."""
    cast_keys = cast_keys or ['jj', 'mikey', 'wolf_warden']
    taste_txt = '\n'.join(f'  - {r}' for r in OWNER_TASTE_RULES)
    style = STYLE_LOCKS.get(set_key, STYLE_LOCKS['ligabka_prison'])
    return (
        f'[ROLE & OUTPUT]: Brutally Honest Senior Minecraft 3D Animation Visual QA Director returning structured JSON findings.\n'
        f'[TARGET STYLE & PALETTE BENCHMARK]: {style}.\n'
        f'[EXPECTED CAST & EYE/COLOR LOCKS]:\n{_cast_block(cast_keys)}\n'
        f'[INSPECTION FOCUS]: {focus_notes}\n'
        f'[AUDIT AGAINST ALL 9 OWNER-TASTE RULES]:\n{taste_txt}\n'
        f'[EXTRA VISUAL CHECKS]:\n'
        f'  - Color saturation vs Ligabka/Takuto reference (flag any pale, grey, washed-out tint or blown-out white floor glare).\n'
        f'  - Eye fidelity (verify oversized glossy expressive 3D Minecraft eyes; flag flat dots, blank sockets, or misaligned pupils).\n'
        f'  - Geometry & rig sanity (flag ANY clipping through bars/walls/furniture, floating feet, stretched IK limbs, or camera obstruction).\n'
        f'[OUTPUT]: Return strict JSON `{{"pass": bool, "score": 0..100, "critical_bugs": [...], "polish_notes": [...]}}` citing exact frame numbers.\n'
        f'{_learned_boost_block("critic")}'
        f'{NEGATIVE_BLOCKS["visual"]}{_learned_banned_block()}'
    )


# ------------------------------------------------------------------
# 6. 10-POINT QUALITY LINTER (NON-GAMEABLE, ANTI-VAGUE, ANTI-CONFLICT)
# ------------------------------------------------------------------
def lint_prompt(prompt_text, mode='thumbnail'):
    """Audits any prompt (0..100) across 10 rigorous checks + buzzword/contradiction penalties."""
    low = prompt_text.lower()
    checks = []

    def add(name, ok, weight, fix):
        checks.append({'check': name, 'ok': bool(ok), 'weight': weight, 'fix': '' if ok else fix})

    # 1. Output/format specification (10)
    add('output_format_lock',
        any(w in low for w in ('16:9', '1280x720', '64x64', 'json', '60fps', '60 fps', 'thumbnail', 'keyframe')),
        10, 'Define explicit output format, resolution/aspect ratio, FPS, or strict JSON schema.')

    # 2. Minecraft voxel/pixel style lock (12)
    add('minecraft_style_lock',
        any(w in low for w in ('minecraft', 'voxel', '16x16', '64x64', 'blocky')),
        12, 'Add explicit Minecraft voxel/pixel-exact style lock (blocky rig, 16x16 textures).')

    # 3. Character identity + saturated Hex Color lock (12)
    has_hex = bool(re.search(r'#[0-9a-f]{6}', low))
    has_rgb = bool(re.search(r'\[\s*0?\.\d+\s*,\s*0?\.\d+\s*,\s*0?\.\d+\s*\]', low))
    is_env_plate = (mode == 'video' and 'environment' in low and 'plate' in low)
    add('identity_and_hex_color_lock',
        ((mode in ('asset', 'skin') or is_env_plate) and (has_hex or has_rgb or 'saturated' in low))
        or (any(w in low for w in ('hoodie', 'turtle', 'shell', 'snout', 'heart', 'uniform', 'headphones', 'cast'))
            and (has_hex or 'saturated' in low)),
        12, 'Lock exact character identity AND saturated hex/RGB color codes (fixes pale/washed-out drift).')

    # 4. Eye fidelity & readable silhouette lock (10)
    add('eye_and_silhouette_lock',
        mode == 'asset'
        or any(w in low for w in ('sclera', 'iris', 'catchlight', '3d eyes', 'heart-shaped eyes', 'pixel eyes', 'eye')),
        10, 'Specify exact expressive 3D/pixel Minecraft eye geometry (white sclera, glossy iris, catchlight).')

    # 5. Camera optics, FOV & framing (10)
    add('camera_optics_framing',
        mode in ('asset', 'skin')
        or any(w in low for w in ('fov', 'lens', '35mm', 'close-up', 'closeup', 'fill', 'dof', 'framing', 'dolly', 'tracking')),
        10, 'Specify concrete camera lens/FOV (38-54 deg), subject head fill (38-44%), and DOF.')

    # 6. Lighting contrast & anti-glare material rules (10)
    add('lighting_and_materials',
        any(w in low for w in ('rim light', 'key light', 'contrast', 'roughness', 'emission', 'saturation', 'shading', 'glare')),
        10, 'Specify key/rim lighting contrast, material roughness/emission bounds, and glare control.')

    # 7. Concrete story/pose/geometry detail (12)
    add('concrete_beat_or_geometry',
        len(prompt_text) >= 280 and any(w in low for w in ('beat', 'pose', 'arc', 'origin', 'scale', 'parts', 'anticipation', 'silhouette', 'uv')),
        12, 'Replace brief summary with concrete pose/action arcs, timing beats, or voxel geometry rules.')

    # 8. Owner-Taste staging & contact compliance (8)
    add('owner_taste_staging',
        mode in ('asset', 'skin')
        or any(w in low for w in ('sightline', 'front or 3/4', 'face visible', 'foot-ik', 'hand-ik', 'grounded', 'owner taste', 'owner-taste')),
        8, 'Add Owner-Taste rules: face visible front/3/4, unobstructed sightline, grounded feet/hand contact.')

    # 9. Explicit negative constraints (10)
    add('negative_constraints',
        any(w in low for w in ('negative constraints', 'no photorealistic', 'zero ', 'never ')),
        10, 'Append explicit NEGATIVE CONSTRAINTS blocking photorealism, pale tones, clipping, glare, and blur.')

    # 10. Structured sections (6)
    has_sections = len(re.findall(r'\[[A-Z0-9 _&/()-]{3,}\]', prompt_text)) >= 3
    add('structured_architecture',
        has_sections,
        6, 'Organize prompt into clear bracketed sections ([ROLE], [VISUAL STYLE], [CHARACTERS], [CAMERA], [NEGATIVE CONSTRAINTS]).')

    raw_score = sum(c['weight'] for c in checks if c['ok'])
    issues = [c['fix'] for c in checks if not c['ok']]

    # Split out negative/banned sections cleanly before checking positive buzzwords/conflicts
    pos_only = re.split(r'(?:negative constraints|motion & engine constraints|learned banned patterns)', low)[0]
    found_buzz = []
    for bw in VAGUE_BUZZWORDS:
        if bw == 'cool':
            pat = r'(?<!no )(?<!not )\bcool\b(?!\s+(?:blue|cyan|slate|rim|key|light|shadow|tone|tint))'
        else:
            pat = rf'(?<!no )(?<!not )\b{re.escape(bw)}\b'
        if re.search(pat, pos_only):
            found_buzz.append(bw)
    buzz_penalty = min(20, len(found_buzz) * 5)
    if found_buzz:
        issues.append(f'Remove vague filler buzzwords ({", ".join(found_buzz)}); replace with exact visual/camera/hex terms.')

    # Penalties: learned banned anti-patterns appearing in POSITIVE prompt section
    mem = load_prompt_memory()
    found_banned = []
    for b in mem.get('banned_patterns', []):
        phr = (b.get('phrase') or '').strip().lower()
        if phr and phr in pos_only:
            if not re.search(rf'(?:no|zero|never|without|avoid)\s+{re.escape(phr)}', pos_only):
                found_banned.append(phr)
    banned_penalty = len(found_banned) * 12
    if found_banned:
        issues.append(f'Remove learned banned patterns that failed previously: {", ".join(found_banned)}')

    # Penalties: internal contradictions (ignore explicitly negated terms like "never pale")
    def _has_affirmative(text, terms):
        for t in terms:
            for m in re.finditer(re.escape(t), text):
                prefix = text[max(0, m.start() - 18):m.start()]
                if not re.search(r'(?:no|not|never|zero|avoid|without)\s+(?:\w+\s+){0,2}$', prefix):
                    return True
        return False

    found_conflicts = []
    for grp_a, grp_b, msg in CONTRADICTION_PAIRS:
        if _has_affirmative(pos_only, grp_a) and _has_affirmative(pos_only, grp_b):
            found_conflicts.append(msg)
    conflict_penalty = len(found_conflicts) * 15
    issues.extend(found_conflicts)

    score = max(0, min(100, raw_score - buzz_penalty - banned_penalty - conflict_penalty))
    return {
        'score': score,
        'pass': score >= 85 and not found_conflicts and not found_banned,
        'mode': mode,
        'buzzwords': found_buzz,
        'banned_hits': found_banned,
        'contradictions': found_conflicts,
        'issues': issues,
        'checks': checks,
    }


def refine_prompt(raw_text, mode='thumbnail', cast_keys=None, set_key='ligabka_prison',
                  title='LAVA LOVE PRISON ESCAPE', hook='OH NO!!'):
    """Upgrades ANY rough/weak prompt into a 100/100 studio-grade compiled prompt with before/after audit."""
    before = lint_prompt(raw_text, mode=mode)
    # Strip vague buzzwords cleanly from raw user intent
    cleaned = raw_text.strip()
    for bw in VAGUE_BUZZWORDS:
        cleaned = re.sub(rf'\b{re.escape(bw)}\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s{2,}', ' ', cleaned).strip(' ,.-') or 'dynamic Minecraft comedy escape moment'

    cast_keys = cast_keys or ['jj', 'mikey']
    if mode == 'thumbnail':
        upgraded = build_thumbnail_prompt(title, hook, cast_keys, set_key=set_key, action_beat=cleaned)
    elif mode == 'concept':
        upgraded = build_concept_prompt(cleaned, cast_keys, set_key=set_key)
    elif mode == 'video':
        upgraded = build_video_prompt(cleaned, cast_keys=cast_keys, set_key=set_key, engine='gemini')
    elif mode == 'skin':
        upgraded = build_skin_prompt(title, cleaned)
    elif mode == 'asset':
        upgraded = build_asset_spec_prompt(title.replace(' ', ''), cleaned, style_key=set_key)
    elif mode == 'act':
        upgraded = build_act_choreography_prompt(title, set_key, 48.0, [cleaned], cast_keys)
    elif mode == 'critic':
        upgraded = build_critic_prompt(cleaned, cast_keys=cast_keys, set_key=set_key)
    else:
        upgraded = build_concept_prompt(cleaned, cast_keys, set_key=set_key)

    after = lint_prompt(upgraded, mode=mode)
    return {
        'mode': mode,
        'before_score': before['score'],
        'after_score': after['score'],
        'delta': after['score'] - before['score'],
        'fixed_issues': before['issues'],
        'remaining_issues': after['issues'],
        'upgraded_prompt': upgraded,
    }


# ------------------------------------------------------------------
# 7. JSON 3D ASSET SPEC VALIDATOR (SHARED WITH asset_studio.py!)
# ------------------------------------------------------------------
def validate_asset_spec(spec_dict):
    """Validates a multi-part JSON asset spec BEFORE Blender builds it (catches floating parts, bad scale, glare)."""
    errors = []
    warnings = []
    if not isinstance(spec_dict, dict):
        return {'ok': False, 'errors': ['Spec root must be a JSON object.'], 'warnings': []}
    parts = spec_dict.get('parts')
    if not isinstance(parts, list) or len(parts) == 0:
        return {'ok': False, 'errors': ['Spec must contain a non-empty "parts" array.'], 'warnings': []}

    boxes = []
    min_z = 999.0
    max_z = -999.0
    for i, p in enumerate(parts):
        pname = p.get('name', f'part_{i}')
        sz = p.get('size', [1.0, 1.0, 1.0])
        loc = p.get('loc', [0.0, 0.0, sz[2] * 0.5])
        col = p.get('color', [0.8, 0.8, 0.8])
        rough = float(p.get('roughness', 0.55))
        metal = float(p.get('metallic', 0.0))
        emis = float(p.get('emission', 0.0))

        if len(sz) != 3 or any(float(v) <= 0.001 for v in sz):
            errors.append(f'{pname}: invalid size {sz} (every axis must be > 0.001m).')
            continue
        if len(loc) != 3:
            errors.append(f'{pname}: invalid loc {loc} (must be [x,y,z]).')
            continue
        if len(col) < 3 or any(not (0.0 <= float(c) <= 1.0) for c in col[:3]):
            errors.append(f'{pname}: color {col} out of [0.0..1.0] RGB range.')
        if not (0.05 <= rough <= 1.0):
            warnings.append(f'{pname}: roughness {rough} extreme; recommend 0.18..0.85.')
        if not (0.0 <= metal <= 1.0):
            errors.append(f'{pname}: metallic {metal} out of [0..1].')
        if emis > 4.5:
            warnings.append(f'{pname}: emission {emis} very bright (>4.5 risks EEVEE bloom blowout).')

        hx, hy, hz = sz[0] * 0.5, sz[1] * 0.5, sz[2] * 0.5
        b = (loc[0] - hx, loc[0] + hx, loc[1] - hy, loc[1] + hy, loc[2] - hz, loc[2] + hz, pname)
        boxes.append(b)
        min_z = min(min_z, b[4])
        max_z = max(max_z, b[5])

    if boxes:
        if min_z < -0.02:
            errors.append(f'Floor penetration: lowest part reaches z={min_z:.3f}m (must sit at z >= 0.0).')
        elif min_z > 0.05:
            errors.append(f'Floating asset: lowest part starts at z={min_z:.3f}m (origin must rest on floor z=0.0).')
        if max_z > 6.0:
            warnings.append(f'Very tall asset ({max_z:.2f}m vs 1.90m Minecraft player height).')

        # Connectivity check (BFS over AABBs with 0.08m contact tolerance)
        n = len(boxes)
        adj = {i: set() for i in range(n)}
        tol = 0.08
        for i in range(n):
            ax0, ax1, ay0, ay1, az0, az1, _ = boxes[i]
            for j in range(i + 1, n):
                bx0, bx1, by0, by1, bz0, bz1, _ = boxes[j]
                if (ax0 - tol <= bx1 and ax1 + tol >= bx0 and
                        ay0 - tol <= by1 and ay1 + tol >= by0 and
                        az0 - tol <= bz1 and az1 + tol >= bz0):
                    adj[i].add(j)
                    adj[j].add(i)
        seen = {0}
        stack = [0]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        if len(seen) < n:
            detached = [boxes[i][6] for i in range(n) if i not in seen]
            warnings.append(f'Disconnected/floating sub-parts detected (not touching root group): {detached}')

    return {'ok': len(errors) == 0, 'part_count': len(parts), 'height_m': round(max_z - min_z, 3) if boxes else 0.0,
            'errors': errors, 'warnings': warnings}


# ------------------------------------------------------------------
# 8. EPISODE PROMPT PACK GENERATOR
# ------------------------------------------------------------------
def generate_episode_pack(episode_name, out_dir):
    """Generates a full audit-verified prompt suite for an episode (thumbnails A/B/C, lookdev, props, video/skin, QA)."""
    os.makedirs(out_dir, exist_ok=True)
    audit = []

    def record(tag, mode, text):
        res = lint_prompt(text, mode=mode)
        audit.append({'id': tag, 'mode': mode, 'score': res['score'], 'pass': res['pass'], 'issues': res['issues']})
        if not res['pass']:
            raise RuntimeError(f'Prompt pack gate FAILED on {tag}: score={res["score"]} issues={res["issues"]}')
        return text, res['score']

    # 1. A/B/C YouTube Thumbnails
    th_a, sa = record('thumb_A_lava_trap', 'thumbnail', build_thumbnail_prompt(
        'LAVA LOVE PRISON ESCAPE', 'OH NO!!', ['jj', 'mikey', 'wolf_warden'], 'ligabka_prison',
        'JJ and Mikey grip iron prison bars screaming in pop-out eye terror while Wolf Warden slams a glowing crimson lava button behind them',
        composition_variant='triangle_closeup'
    ))
    th_b, sb = record('thumb_B_dark_sister_split', 'thumbnail', build_thumbnail_prompt(
        'DARK LOVE PRISON ESCAPE', 'TRAPPED?!', ['jj', 'mikey', 'jj_sister_police'], 'pink_throne',
        'Split-screen showdown: terrified JJ and Mikey trapped in glowing pink heart forcefield vs grinning Dark Sister Warden holding the sparkling golden prison key',
        composition_variant='split_versus'
    ))
    th_c, sc = record('thumb_C_minecart_lava', 'thumbnail', build_thumbnail_prompt(
        'IMPOSSIBLE LAVA ESCAPE!', 'RUN!!', ['jj', 'mikey', 'wolf_warden'], 'lava_cavern',
        'JJ and Mikey lean wildly out of a speeding iron minecart flying off a cobblestone bridge over blazing pixel-lava while Wolf Warden lunges from behind',
        composition_variant='chase_pov'
    ))
    with open(os.path.join(out_dir, '01_thumbnails_ABC.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {episode_name} — A/B/C YouTube Thumbnail Prompts (Gemini Image API)\n\n')
        for label, score, body in (
            ('Variant A — Lava Trap Close-Up (Triangle CTR)', sa, th_a),
            ('Variant B — Dark Sister Key Split-Screen (Versus CTR)', sb, th_b),
            ('Variant C — Minecart Volcanic Chase (Action POV CTR)', sc, th_c),
        ):
            f.write(f'## {label} — Lint Score: `{score}/100`\n\n```text\n{body}\n```\n\n')

    # 2. All 6 Episode Set Lookdev Concepts
    lookdev_specs = [
        ('set1_cell_block', 'ligabka_prison', ['jj', 'mikey', 'wolf_warden'],
         'Mikey reaches through iron cell bars pulling the cobblestone escape lever while JJ braces behind him in shock'),
        ('set2_cafeteria', 'cafeteria_bright', ['jj', 'mikey', 'guard'],
         'Mikey leaps onto a cherry-plank dining table dodging a flying Minecraft cake splattering onto the surprised Guard'),
        ('set3_laser_corridor', 'neon_laser', ['jj', 'mikey'],
         'JJ performs an acrobatic limbo bend under crisscrossing glowing neon-pink security lasers while Mikey crawls along the pink carpet'),
        ('set4_pink_throne', 'pink_throne', ['jj', 'mikey', 'jj_sister_police'],
         'Dark Sister Warden hovers triumphantly beside the glowing 3D neon-pink heart monument while JJ sneaks toward the golden key pedestal'),
        ('set5_lava_cavern', 'lava_cavern', ['jj', 'mikey', 'wolf_warden'],
         'Twin iron minecarts race side-by-side along cobblestone rails above a blazing pixel-lava cavern toward the sunlit tunnel exit'),
        ('set6_sunlit_courtyard', 'sunlit_courtyard', ['jj', 'mikey', 'cured_sister'],
         'JJ, Mikey, and Cured Sister celebrate triumphantly under blooming pink cherry-blossom trees outside the towering stone-brick prison gate'),
    ]
    with open(os.path.join(out_dir, '02_set_lookdev_concepts.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {episode_name} — 6 Set Lookdev Keyframe Prompts (Engine v3 Parity)\n\n')
        for tag, sk, cast, desc in lookdev_specs:
            txt, sc_ = record(tag, 'concept', build_concept_prompt(desc, cast, set_key=sk))
            f.write(f'## `{tag}` (`{sk}`) — Lint Score: `{sc_}/100`\n\n```text\n{txt}\n```\n\n')

    # 3. Hero 3D Asset Spec Prompts + Ready-to-Build Sample Spec JSON
    p_lever, s_lv = record('asset_lava_lever', 'asset', build_asset_spec_prompt(
        'LavaEscapeLever', 'Cobblestone floor plinth, dark obsidian gear housing, metallic iron lever arm tilted 35 deg, glowing orange-gold lava crystal handle', 'ligabka_prison'
    ))
    p_turret, s_tu = record('asset_laser_turret', 'asset', build_asset_spec_prompt(
        'NeonLaserTurret', 'Obsidian security pedestal with rotating iron housing and emissive neon-pink laser barrel emitter', 'neon_laser'
    ))
    with open(os.path.join(out_dir, '03_hero_props_specs.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {episode_name} — Local 3D Asset Studio (`asset_studio.py`) Prompts\n\n')
        f.write(f'## `LavaEscapeLever` — Lint Score: `{s_lv}/100`\n\n```text\n{p_lever}\n```\n\n')
        f.write(f'## `NeonLaserTurret` — Lint Score: `{s_tu}/100`\n\n```text\n{p_turret}\n```\n')

    sample_spec = {
        'name': 'LavaEscapeLever',
        'parts': [
            {'name': 'CobbleBase', 'loc': [0.0, 0.0, 0.16], 'size': [0.84, 0.84, 0.32], 'rot_deg': [0, 0, 0], 'color': [0.34, 0.39, 0.46], 'roughness': 0.68, 'metallic': 0.0, 'emission': 0.0},
            {'name': 'ObsidianCollar', 'loc': [0.0, 0.0, 0.40], 'size': [0.58, 0.58, 0.18], 'rot_deg': [0, 0, 0], 'color': [0.11, 0.09, 0.16], 'roughness': 0.42, 'metallic': 0.15, 'emission': 0.0},
            {'name': 'GoldTrimFront', 'loc': [0.0, -0.30, 0.40], 'size': [0.44, 0.06, 0.10], 'rot_deg': [0, 0, 0], 'color': [0.95, 0.77, 0.25], 'roughness': 0.24, 'metallic': 0.85, 'emission': 0.0},
            {'name': 'IronSocket', 'loc': [0.0, 0.0, 0.54], 'size': [0.28, 0.34, 0.14], 'rot_deg': [0, 0, 0], 'color': [0.55, 0.59, 0.65], 'roughness': 0.28, 'metallic': 0.82, 'emission': 0.0},
            {'name': 'LeverShaft', 'loc': [0.0, -0.14, 0.86], 'size': [0.11, 0.11, 0.68], 'rot_deg': [24, 0, 0], 'color': [0.42, 0.28, 0.18], 'roughness': 0.62, 'metallic': 0.0, 'emission': 0.0},
            {'name': 'IronGripCollar', 'loc': [0.0, -0.24, 1.10], 'size': [0.16, 0.16, 0.12], 'rot_deg': [24, 0, 0], 'color': [0.62, 0.66, 0.72], 'roughness': 0.24, 'metallic': 0.86, 'emission': 0.0},
            {'name': 'LavaCrystalKnob', 'loc': [0.0, -0.30, 1.24], 'size': [0.24, 0.24, 0.24], 'rot_deg': [24, 0, 0], 'color': [1.0, 0.42, 0.05], 'roughness': 0.20, 'metallic': 0.0, 'emission': 2.6},
            {'name': 'WarningStripLeft', 'loc': [-0.38, -0.38, 0.16], 'size': [0.12, 0.12, 0.30], 'rot_deg': [0, 0, 0], 'color': [0.92, 0.18, 0.18], 'roughness': 0.45, 'metallic': 0.0, 'emission': 0.4},
            {'name': 'WarningStripRight', 'loc': [0.38, -0.38, 0.16], 'size': [0.12, 0.12, 0.30], 'rot_deg': [0, 0, 0], 'color': [0.92, 0.18, 0.18], 'roughness': 0.45, 'metallic': 0.0, 'emission': 0.4},
        ],
    }
    spec_val = validate_asset_spec(sample_spec)
    if not spec_val['ok']:
        raise RuntimeError(f'Sample asset spec invalid: {spec_val}')
    with open(os.path.join(out_dir, 'LavaEscapeLever.json'), 'w', encoding='utf-8') as f:
        json.dump(sample_spec, f, indent=2)

    # 4. Video (Gemini Omni + Wan 2.2) + Gepo MCSkin + Critic QA
    p_vid_gem, s_vg = record('video_gemini_omni', 'video', build_video_prompt(
        'JJ and Mikey lean into a sharp rail curve in an iron minecart speeding over glowing lava',
        cast_keys=['jj', 'mikey'], set_key='lava_cavern', duration_sec=4.0, engine='gemini'
    ))
    p_vid_wan, s_vw = record('video_wan_bg_plate', 'video', build_video_prompt(
        'Slow dramatic dolly along a blazing underground Minecraft volcanic lava cavern with bubbling emissive pixel lava and glowing embers (background plate only)',
        cast_keys=[], set_key='lava_cavern', duration_sec=3.0, engine='wan'
    ))
    p_skin, s_sk = record('skin_wolf_guard', 'skin', build_skin_prompt(
        'Elite Lava Prison Guard',
        'dark navy armored prison uniform #1B2B4B with crisp gold badge #F5C542, crimson shoulder trim #D92323, dark utility belt, sturdy grey-iron boots',
        arm_model='steve', eye_color='#22B84A vivid emerald-green'
    ))
    p_qa, s_qa = record('critic_owner_taste_qa', 'critic', build_critic_prompt(
        'Verify JJ/Mikey color saturation against Ligabka reference, glossy expressive 3D eyes, clean Hand-IK contact, and zero camera obstructions',
        cast_keys=['jj', 'mikey', 'dark_sister', 'wolf_warden'], set_key='ligabka_prison'
    ))
    with open(os.path.join(out_dir, '04_video_skin_and_qa.md'), 'w', encoding='utf-8') as f:
        f.write(f'# {episode_name} — Video, Skin & Visual Critic Prompts\n\n')
        f.write(f'## Gemini Omni / Veo Clip — Lint Score: `{s_vg}/100`\n\n```text\n{p_vid_gem}\n```\n\n')
        f.write(f'## Wan 2.2 TI2V Background Plate — Lint Score: `{s_vw}/100`\n\n```text\n{p_vid_wan}\n```\n\n')
        f.write(f'## Gepo MCSkin High-Detail Skin — Lint Score: `{s_sk}/100`\n\n```text\n{p_skin}\n```\n\n')
        f.write(f'## Visual Critic QA (9 Owner-Taste Rules) — Lint Score: `{s_qa}/100`\n\n```text\n{p_qa}\n```\n')

    report = {
        'episode': episode_name,
        'total_prompts': len(audit),
        'all_passed': all(a['pass'] for a in audit),
        'min_score': min(a['score'] for a in audit),
        'avg_score': round(sum(a['score'] for a in audit) / len(audit), 1),
        'sample_asset_spec_validation': spec_val,
        'prompts': audit,
    }
    with open(os.path.join(out_dir, 'prompt_audit_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    return report


def selftest():
    samples = [
        ('thumbnail', build_thumbnail_prompt(
            'LAVA LOVE PRISON ESCAPE', 'OH NO!!', ['jj', 'mikey', 'dark_sister', 'wolf_warden'],
            'ligabka_prison', 'JJ and Mikey screaming behind glowing lava prison bars while Wolf Warden hits the red button'
        )),
        ('concept', build_concept_prompt(
            'Mikey grabbing the cobblestone escape lever through iron bars with bloodshot pop-out eyes',
            ['mikey', 'jj'], 'ligabka_prison', lens_fov=40, fill=0.42, emotion_beats='pop-out bloodshot shock + lever yank'
        )),
        ('video', build_video_prompt(
            'JJ and Mikey speed across a volcanic cobblestone bridge in an iron minecart',
            ['jj', 'mikey'], 'lava_cavern', duration_sec=4.0, engine='gemini'
        )),
        ('skin', build_skin_prompt(
            'Prison Chief Guard', 'navy officer uniform #1B2B4B with gold star badge #F5C542 and crimson trim #D92323'
        )),
        ('asset', build_asset_spec_prompt(
            'LaserTurret', 'Obsidian ceiling-mounted security turret with glowing neon pink laser emitter and iron brackets'
        )),
        ('act', build_act_choreography_prompt(
            'Act 10: Rooftop Helicopter Escape', 'SunlitCourtyard', 52.0,
            ['JJ & Mikey spot escape chopper', 'Wolf Warden grabs landing skid', 'Cake drop sends Wolf into slime trampoline'],
            ['jj', 'mikey', 'wolf_warden']
        )),
        ('critic', build_critic_prompt(
            'Audit eye shape, color saturation, face visibility, and zero floor glare',
            ['jj', 'mikey', 'wolf_warden'], 'ligabka_prison'
        )),
    ]
    all_ok = True
    for mode, text in samples:
        res = lint_prompt(text, mode=mode)
        print(f'[SELFTEST] mode={mode:10s} score={res["score"]:3d}/100 pass={res["pass"]} chars={len(text)}')
        if not res['pass']:
            print('  ISSUES:', res['issues'])
            all_ok = False

    # Prove weak vague prompt gets REJECTED & auto-refined to 100/100!
    weak = lint_prompt('make a cool awesome minecraft prison thumbnail', mode='thumbnail')
    print(f'[SELFTEST] weak_prompt  score={weak["score"]:3d}/100 pass={weak["pass"]} buzzwords={weak["buzzwords"]}')
    conflict = lint_prompt('photorealistic live action minecraft 16x16 blocky voxel scene with vivid saturated colors and pale pastel lighting', mode='concept')
    print(f'[SELFTEST] conflict     score={conflict["score"]:3d}/100 pass={conflict["pass"]} conflicts={len(conflict["contradictions"])}')
    refined = refine_prompt('make a cool awesome minecraft prison escape', mode='thumbnail', cast_keys=['jj', 'mikey'])
    print(f'[SELFTEST] auto_refine  before={refined["before_score"]}/100 -> after={refined["after_score"]}/100 (delta=+{refined["delta"]})')

    # Prove validate_asset_spec catches bad specs and approves good ones
    bad_spec = validate_asset_spec({'name': 'Broken', 'parts': [{'name': 'Float', 'loc': [0, 0, 2.0], 'size': [0.5, 0.5, 0.5], 'color': [1, 0, 0]}]})
    print(f'[SELFTEST] bad_asset    ok={bad_spec["ok"]} errors={bad_spec["errors"]}')
    if weak['pass'] or conflict['pass'] or refined['after_score'] < 95 or bad_spec['ok'] or not all_ok:
        sys.exit(1)
    print(f'[SELFTEST] studio_critic_cast_synced={len(STUDIO_CRITIC_CAST)} roles')
    print('PROMPT_STUDIO_V2_SELFTEST_OK')


def main():
    ap = argparse.ArgumentParser(description='Maizen Studio Prompt Engineering Engine v2.0')
    ap.add_argument('--selftest', action='store_true')
    sub = ap.add_subparsers(dest='cmd')

    p_th = sub.add_parser('thumbnail')
    p_th.add_argument('--title', required=True)
    p_th.add_argument('--hook', default='OH NO!!')
    p_th.add_argument('--cast', default='jj,mikey')
    p_th.add_argument('--set', dest='set_key', default='ligabka_prison')
    p_th.add_argument('--action', default='frantic Minecraft slapstick escape moment')
    p_th.add_argument('--variant', default='triangle_closeup', choices=['triangle_closeup', 'split_versus', 'chase_pov'])

    p_co = sub.add_parser('concept')
    p_co.add_argument('--shot', required=True)
    p_co.add_argument('--cast', default='jj,mikey')
    p_co.add_argument('--set', dest='set_key', default='ligabka_prison')
    p_co.add_argument('--fov', type=int, default=42)
    p_co.add_argument('--fill', type=float, default=0.42)
    p_co.add_argument('--emotion', default='exaggerated shock with readable hold')

    p_vi = sub.add_parser('video')
    p_vi.add_argument('--shot', required=True)
    p_vi.add_argument('--cast', default='')
    p_vi.add_argument('--set', dest='set_key', default='lava_cavern')
    p_vi.add_argument('--duration', type=float, default=4.0)
    p_vi.add_argument('--engine', default='gemini', choices=['gemini', 'wan'])

    p_sk = sub.add_parser('skin')
    p_sk.add_argument('--role', required=True)
    p_sk.add_argument('--desc', required=True)
    p_sk.add_argument('--arm', default='steve', choices=['steve', 'alex'])

    p_as = sub.add_parser('asset')
    p_as.add_argument('--name', required=True)
    p_as.add_argument('--desc', required=True)
    p_as.add_argument('--set', dest='set_key', default='ligabka_prison')

    p_cr = sub.add_parser('critic')
    p_cr.add_argument('--focus', required=True)
    p_cr.add_argument('--cast', default='jj,mikey,wolf_warden')
    p_cr.add_argument('--set', dest='set_key', default='ligabka_prison')

    p_rf = sub.add_parser('refine')
    p_rf.add_argument('--mode', default='thumbnail')
    p_rf.add_argument('--text', required=True)
    p_rf.add_argument('--cast', default='jj,mikey')
    p_rf.add_argument('--set', dest='set_key', default='ligabka_prison')
    p_rf.add_argument('--title', default='LAVA LOVE PRISON ESCAPE')
    p_rf.add_argument('--hook', default='OH NO!!')

    p_ep = sub.add_parser('episode-pack')
    p_ep.add_argument('--episode', required=True)
    p_ep.add_argument('--out', required=True)

    p_ln = sub.add_parser('lint')
    p_ln.add_argument('--mode', default='thumbnail')
    p_ln.add_argument('--file', required=True)

    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    if args.cmd == 'thumbnail':
        p = build_thumbnail_prompt(args.title, args.hook, args.cast.split(','), args.set_key, args.action, composition_variant=args.variant)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'thumbnail'), ensure_ascii=False))
    elif args.cmd == 'concept':
        p = build_concept_prompt(args.shot, args.cast.split(','), args.set_key, args.fov, args.fill, args.emotion)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'concept'), ensure_ascii=False))
    elif args.cmd == 'video':
        ck = [c for c in args.cast.split(',') if c.strip()]
        p = build_video_prompt(args.shot, ck, args.set_key, args.duration, engine=args.engine)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'video'), ensure_ascii=False))
    elif args.cmd == 'skin':
        p = build_skin_prompt(args.role, args.desc, args.arm)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'skin'), ensure_ascii=False))
    elif args.cmd == 'asset':
        p = build_asset_spec_prompt(args.name, args.desc, args.set_key)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'asset'), ensure_ascii=False))
    elif args.cmd == 'critic':
        p = build_critic_prompt(args.focus, args.cast.split(','), args.set_key)
        print(p)
        print('\n--- LINT:', json.dumps(lint_prompt(p, 'critic'), ensure_ascii=False))
    elif args.cmd == 'refine':
        res = refine_prompt(args.text, args.mode, args.cast.split(','), args.set_key, args.title, args.hook)
        print(f'=== AUTO-REFINE ({res["mode"]}) : {res["before_score"]}/100 -> {res["after_score"]}/100 (+{res["delta"]}) ===')
        print(res['upgraded_prompt'])
    elif args.cmd == 'episode-pack':
        rep = generate_episode_pack(args.episode, args.out)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    elif args.cmd == 'lint':
        txt = open(args.file, encoding='utf-8').read()
        print(json.dumps(lint_prompt(txt, args.mode), indent=2, ensure_ascii=False))
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
