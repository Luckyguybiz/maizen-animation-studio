"""Blender 4.5.9 LTS Ligabka-grade Minecraft Animation Engine for Maizen series."""
import os

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(ENGINE_DIR)
SERIES_DIR = os.path.join(ROOT_DIR, 'series')
EP6_DIR = os.path.join(SERIES_DIR, 'ep6-prison')
SKINS_DIR = os.path.join(EP6_DIR, 'skins')
BASE_SKINS_DIR = os.path.join(SERIES_DIR, 'skins')
TEX_PACKS_DIR = os.path.join(SERIES_DIR, 'texture-packs')
SOUNDS_DIR = os.path.join(SERIES_DIR, 'sounds')
MUSIC_DIR = os.path.join(SOUNDS_DIR, 'music-km')
SFX_CUSTOM_DIR = os.path.join(ENGINE_DIR, 'sfx_custom')
BLENDER_EXE = r'D:\Codex-Video-Production\tools\blender-4.5.9-windows-x64\blender.exe'

FPS = 60
DEFAULT_TEX_PACK = 'ligabka-clean'
