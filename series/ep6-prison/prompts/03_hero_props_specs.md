# ep6-prison — Local 3D Asset Studio (`asset_studio.py`) Prompts

## `LavaEscapeLever` — Lint Score: `100/100`

```text
[ROLE & OUTPUT]: Senior Minecraft 3D Voxel Technical Artist generating a validated multi-part JSON prop for Blender 4.5.9 (`asset_studio.py`).
[TARGET ASSET]: "LavaEscapeLever" — Cobblestone floor plinth, dark obsidian gear housing, metallic iron lever arm tilted 35 deg, glowing orange-gold lava crystal handle.
[VISUAL STYLE & PALETTE LOCK]: Premium 3D Minecraft animation still matching Ligabka / Takuto / Marill visual craft (Blender 4.5.9 EEVEE Next): rich saturated cool blue-slate gridded prison tiles #4A668A with crisp ambient occlusion (matte-satin roughness 0.58, ZERO blown-out white floor glare), blazing vivid orange-gold pixelated Minecraft lava columns #FF6A00/#FFB800 behind crisp metallic iron bars #6E7682, high-contrast cool cyan-blue key light (6500K) opposing warm orange lava rim light (2600K), punchy saturation 1.12x, razor-sharp 60fps clarity.
[GEOMETRY & PHYSICS RULES]:
1. Origin (0,0,0) MUST sit exactly at bottom center on floor z=0.0 (every part bottom `loc[2] - size[2]/2 >= 0.0`); front faces -Y.
2. Build 6 to 24 crisp blocky voxel sub-parts (plinth, frame, bevel trim, hero silhouette detail, controlled glowing core); every part touches a neighbor flush (zero floating gaps, zero Z-fighting).
3. Exact Minecraft world scale: 1 block = 1.0m, player height = 1.90m, handheld props 0.35-0.85m, machinery/furniture 0.8-1.8m.
4. Rich saturated RGB floats [0.0..1.0] matching hex palette: matte-satin roughness 0.48-0.75 for stone/wood/wool, metallic 0.70-0.92 + roughness 0.18-0.32 for iron/gold, emission 1.5-2.8 ONLY on small glowing cores (never huge white surfaces).
[STRICT OUTPUT SCHEMA]: Return ONLY valid JSON matching:
{
  "name": "LavaEscapeLever",
  "parts": [
    {
      "name": "BasePlinth",
      "loc": [
        0.0,
        0.0,
        0.2
      ],
      "size": [
        0.8,
        0.8,
        0.4
      ],
      "rot_deg": [
        0.0,
        0.0,
        0.0
      ],
      "color": [
        0.28,
        0.36,
        0.48
      ],
      "roughness": 0.58,
      "metallic": 0.0,
      "emission": 0.0
    }
  ]
}
[LEARNED PROVEN PATTERNS (AUTO-VERIFIED)]:
- Anchor every voxel prop origin cleanly at floor bottom center z=0.0 with flush-touching sub-parts passing validate_asset_spec().
- Enforce rich saturated hex-locked Maizen/Ligabka colors (#D92323 crimson, #23A645 emerald, #2DA8FF sky-blue) matching studio reference vibrancy.
- Render oversized glossy 3D Minecraft eyes with crisp white sclera, rich colored iris, specular catchlight, and dynamic eyebrows (never flat 1-pixel dots).
NEGATIVE CONSTRAINTS: NO photorealistic human skin, NO realistic skin pores or hair strands, NO round organic non-voxel heads, NO pale washed-out desaturated colors, NO tiny dead 1-pixel dot eyes or sunken black eye holes, NO messy AI gibberish text, NO extra fingers or detached floating limbs, NO clipping through walls/bars/furniture, NO blown-out overexposed white floor glare, NO muddy motion blur smear, NO watermarks. LEARNED BANNED PATTERNS (NEVER USE): NO ellipse mask vignette; NO flat pastel wash; NO heavy motion blur; NO camera behind back; NO sinusoidal loop jitter.
```

## `NeonLaserTurret` — Lint Score: `100/100`

```text
[ROLE & OUTPUT]: Senior Minecraft 3D Voxel Technical Artist generating a validated multi-part JSON prop for Blender 4.5.9 (`asset_studio.py`).
[TARGET ASSET]: "NeonLaserTurret" — Obsidian security pedestal with rotating iron housing and emissive neon-pink laser barrel emitter.
[VISUAL STYLE & PALETTE LOCK]: High-security 3D Minecraft Laser Corridor in Blender EEVEE Next: obsidian vertical tech ribs #1C1829 on cool slate walls #455E7D, vivid pink wool carpet runner #E84B9B, crisscrossing emissive neon-pink #FF2E93 and crimson #FF1E38 laser beams with controlled selective bloom, bright crisp white exit doorway in background depth, strong magenta rim light on characters.
[GEOMETRY & PHYSICS RULES]:
1. Origin (0,0,0) MUST sit exactly at bottom center on floor z=0.0 (every part bottom `loc[2] - size[2]/2 >= 0.0`); front faces -Y.
2. Build 6 to 24 crisp blocky voxel sub-parts (plinth, frame, bevel trim, hero silhouette detail, controlled glowing core); every part touches a neighbor flush (zero floating gaps, zero Z-fighting).
3. Exact Minecraft world scale: 1 block = 1.0m, player height = 1.90m, handheld props 0.35-0.85m, machinery/furniture 0.8-1.8m.
4. Rich saturated RGB floats [0.0..1.0] matching hex palette: matte-satin roughness 0.48-0.75 for stone/wood/wool, metallic 0.70-0.92 + roughness 0.18-0.32 for iron/gold, emission 1.5-2.8 ONLY on small glowing cores (never huge white surfaces).
[STRICT OUTPUT SCHEMA]: Return ONLY valid JSON matching:
{
  "name": "NeonLaserTurret",
  "parts": [
    {
      "name": "BasePlinth",
      "loc": [
        0.0,
        0.0,
        0.2
      ],
      "size": [
        0.8,
        0.8,
        0.4
      ],
      "rot_deg": [
        0.0,
        0.0,
        0.0
      ],
      "color": [
        0.28,
        0.36,
        0.48
      ],
      "roughness": 0.58,
      "metallic": 0.0,
      "emission": 0.0
    }
  ]
}
[LEARNED PROVEN PATTERNS (AUTO-VERIFIED)]:
- Anchor every voxel prop origin cleanly at floor bottom center z=0.0 with flush-touching sub-parts passing validate_asset_spec().
- Enforce rich saturated hex-locked Maizen/Ligabka colors (#D92323 crimson, #23A645 emerald, #2DA8FF sky-blue) matching studio reference vibrancy.
- Render oversized glossy 3D Minecraft eyes with crisp white sclera, rich colored iris, specular catchlight, and dynamic eyebrows (never flat 1-pixel dots).
NEGATIVE CONSTRAINTS: NO photorealistic human skin, NO realistic skin pores or hair strands, NO round organic non-voxel heads, NO pale washed-out desaturated colors, NO tiny dead 1-pixel dot eyes or sunken black eye holes, NO messy AI gibberish text, NO extra fingers or detached floating limbs, NO clipping through walls/bars/furniture, NO blown-out overexposed white floor glare, NO muddy motion blur smear, NO watermarks. LEARNED BANNED PATTERNS (NEVER USE): NO ellipse mask vignette; NO flat pastel wash; NO heavy motion blur; NO camera behind back; NO sinusoidal loop jitter.
```
