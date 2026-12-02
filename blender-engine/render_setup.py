"""Blender 4.5.9 EEVEE Next 60fps Ligabka/Takuto Cinema Render Setup (zero glare blowout, crisp shadows, fast GPU)."""
import os
import bpy

from . import TEX_PACKS_DIR, DEFAULT_TEX_PACK, FPS


def reset_scene(fps=FPS, width=1280, height=720, samples=16, motion_blur=False):
    """Clean factory scene tuned for glass-smooth 60fps Ligabka/Takuto Minecraft animation in EEVEE Next (zero dot/grain!)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.fps = fps
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100

    # Razor-sharp 100% zero-dither EEVEE Next (NO polka-dot/горошек stochastic shadow or screen-space dither!)
    ee = scene.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = False
    if hasattr(scene.render, 'dither_intensity'):
        scene.render.dither_intensity = 0.0
    if hasattr(ee, 'use_shadows'):
        ee.use_shadows = True
    if hasattr(ee, 'shadow_ray_count'):
        ee.shadow_ray_count = 1
    if hasattr(ee, 'shadow_step_count'):
        ee.shadow_step_count = 1
    if hasattr(ee, 'use_shadow_jitter_viewport'):
        ee.use_shadow_jitter_viewport = False
    if hasattr(ee, 'use_gtao'):
        ee.use_gtao = False

    # Razor-sharp 60fps frames matching Takuto/Ligabka/Mine-imator (NO 3.5x slower smear!)
    scene.render.use_motion_blur = motion_blur
    if motion_blur:
        scene.render.motion_blur_shutter = 0.30
        if hasattr(scene.render, 'motion_blur_position'):
            scene.render.motion_blur_position = 'START'
        if hasattr(ee, 'motion_blur_steps'):
            ee.motion_blur_steps = 2

    # Ligabka reference palette: bright, saturated, NOT muddy/pale (old -0.32 exposure + strong look crushed reds to maroon)
    scene.view_settings.view_transform = 'Standard'
    look = os.environ.get('PAL_LOOK', 'Medium Contrast')
    try:
        scene.view_settings.look = look
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = float(os.environ.get('PAL_EXPOSURE', '0.10'))
    scene.view_settings.gamma = 1.0

    # Lossless-grade 60fps H.264 intermediate output (zero double-compression macroblock grain!)
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
    scene.render.ffmpeg.ffmpeg_preset = 'GOOD'

    setup_compositor(scene)
    setup_world_lighting(scene, mode='interior')
    return scene


def setup_compositor(scene, glare_mix=-0.82, glare_thresh=1.70, vignette_strength=0.18):
    """Ligabka-style GPU compositor: selective lava/glow bloom + rich saturation + subtle cinematic corner vignette."""
    scene.use_nodes = True
    if hasattr(scene.render, 'compositor_device'):
        try:
            scene.render.compositor_device = 'GPU'
        except Exception:
            pass
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new('CompositorNodeRLayers')
    rl.location = (-700, 0)

    # Selective bloom ONLY on blazing lava / glowing eyes / neon beams (never milky white tiles!)
    glare = nt.nodes.new('CompositorNodeGlare')
    glare.location = (-440, 0)
    if hasattr(glare, 'glare_type'):
        glare.glare_type = 'FOG_GLOW'
    if hasattr(glare, 'quality'):
        glare.quality = 'MEDIUM'
    if 'Threshold' in glare.inputs:
        glare.inputs['Threshold'].default_value = glare_thresh
    elif hasattr(glare, 'threshold'):
        glare.threshold = glare_thresh
    if 'Size' in glare.inputs:
        glare.inputs['Size'].default_value = 6
    elif hasattr(glare, 'size'):
        glare.size = 6
    if 'Mix' in glare.inputs:
        glare.inputs['Mix'].default_value = glare_mix
    elif hasattr(glare, 'mix'):
        glare.mix = glare_mix

    # Crisp vivid Minecraft color saturation (100% spotless full-frame output, zero mask halo!)
    hsv = nt.nodes.new('CompositorNodeHueSat')
    hsv.location = (-180, 0)
    if 'Saturation' in hsv.inputs:
        hsv.inputs['Saturation'].default_value = float(os.environ.get('PAL_SAT', '1.04'))
    if 'Value' in hsv.inputs:
        hsv.inputs['Value'].default_value = 1.00

    comp = nt.nodes.new('CompositorNodeComposite')
    comp.location = (120, 0)

    nt.links.new(rl.outputs['Image'], glare.inputs['Image'])
    nt.links.new(glare.outputs['Image'], hsv.inputs['Image'])
    nt.links.new(hsv.outputs['Image'], comp.inputs['Image'])


def setup_world_lighting(scene, mode='interior'):
    """Sets balanced atmospheric world lighting for indoor prison, lava cavern, and sunlit courtyard."""
    world = bpy.data.worlds.get('World') or bpy.data.worlds.new('World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    if mode == 'outdoor':
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.72, 0.88, 1.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.55
        ramp.color_ramp.elements[1].color = (0.24, 0.56, 0.98, 1.0)
        bg.inputs['Strength'].default_value = 1.20
        nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
        nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    elif mode == 'cavern':
        bg.inputs['Color'].default_value = (0.30, 0.18, 0.14, 1.0)
        bg.inputs['Strength'].default_value = 0.95
    else:
        # Clean neutral-lavender Ligabka prison ambient fill matching _ref_closeup_6.jpg (no cold blue wash!)
        bg.inputs['Color'].default_value = (0.68, 0.72, 0.84, 1.0)
        bg.inputs['Strength'].default_value = 0.56

    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


def add_light(name, ltype, loc, energy, color=(1, 1, 1), size=2.0, rot=(0, 0, 0), shadow=True):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    # Ambient POINT glow fills (LavaGlow, etc.) must NOT cast grainy overlapping point shadows!
    ld.use_shadow = False if ltype == 'POINT' else shadow
    if hasattr(ld, 'use_shadow_jitter'):
        ld.use_shadow_jitter = False
    if hasattr(ld, 'shadow_filter_radius'):
        ld.shadow_filter_radius = 0.0
    if ltype == 'AREA':
        ld.size = min(size, 0.25)
    elif ltype == 'POINT':
        ld.shadow_soft_size = 0.0
    elif ltype == 'SUN':
        ld.angle = 0.0
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.context.scene.collection.objects.link(obj)
    return obj


class MaterialLibrary:
    """Caches crisp Minecraft 16x16 pixel-art PBR materials calibrated to Ligabka/Takuto (zero white glare!)."""

    def __init__(self, pack=DEFAULT_TEX_PACK):
        self.pack = pack
        self.pack_dir = os.path.join(TEX_PACKS_DIR, pack, 'block')
        self.fallback_dir = os.path.join(TEX_PACKS_DIR, 'vanilla-16', 'block')
        self._mats = {}
        self._imgs = {}

    def _load_image(self, tex_name):
        if tex_name in self._imgs:
            return self._imgs[tex_name]
        for d in (self.pack_dir, self.fallback_dir):
            p = os.path.join(d, f'{tex_name}.png')
            if os.path.exists(p):
                img = bpy.data.images.load(p, check_existing=True)
                w, h = img.size[0], img.size[1]
                if h > w and w >= 8:
                    import numpy as np
                    from . import ENGINE_DIR
                    cdir = os.path.join(ENGINE_DIR, '_skin_cache')
                    os.makedirs(cdir, exist_ok=True)
                    crop_p = os.path.join(cdir, f'tile_{self.pack}_{tex_name}.png')
                    if not os.path.exists(crop_p):
                        arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
                        tile = arr[h - w:h, :, :].copy()
                        timg = bpy.data.images.new(f'tile_{tex_name}', width=w, height=w, alpha=True)
                        timg.pixels.foreach_set(tile.ravel())
                        timg.filepath_raw = crop_p
                        timg.file_format = 'PNG'
                        timg.save()
                        bpy.data.images.remove(timg)
                    img = bpy.data.images.load(crop_p, check_existing=True)
                self._imgs[tex_name] = img
                return img
        return None

    def solid(self, name, color, roughness=0.48, metallic=0.0, emission=0.0, alpha=1.0):
        key = f'solid:{name}'
        if key in self._mats:
            return self._mats[key]
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (*color[:3], 1.0)
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
        if 'Specular IOR Level' in bsdf.inputs:
            bsdf.inputs['Specular IOR Level'].default_value = 0.30
        if emission > 0.0:
            bsdf.inputs['Emission Color'].default_value = (*color[:3], 1.0)
            bsdf.inputs['Emission Strength'].default_value = emission
        if alpha < 0.999:
            bsdf.inputs['Alpha'].default_value = alpha
            mat.surface_render_method = 'BLENDED'
        self._mats[key] = mat
        return mat

    def block(self, tex_name, roughness=0.56, metallic=0.0, emission=0.0,
              tint=None, alpha_clip=False, bump=0.05, specular=0.36):
        key = f'blk:{tex_name}:{roughness:.2f}:{metallic:.2f}:{emission:.2f}:{tint}:{alpha_clip}'
        if key in self._mats:
            return self._mats[key]
        mat = bpy.data.materials.new(f'Mat_{tex_name}')
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
        if 'Specular IOR Level' in bsdf.inputs:
            bsdf.inputs['Specular IOR Level'].default_value = specular

        img = self._load_image(tex_name)
        if img is not None:
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            tex.interpolation = 'Closest'
            tex.location = (-480, 120)

            color_out = tex.outputs['Color']
            if tint is not None:
                mix = nt.nodes.new('ShaderNodeMix')
                mix.data_type = 'RGBA'
                mix.blend_type = 'MULTIPLY'
                mix.inputs['Factor'].default_value = 1.0
                mix.inputs['B'].default_value = (*tint[:3], 1.0)
                mix.location = (-240, 120)
                nt.links.new(color_out, mix.inputs['A'])
                color_out = mix.outputs['Result']

            nt.links.new(color_out, bsdf.inputs['Base Color'])

            if emission > 0.0:
                nt.links.new(color_out, bsdf.inputs['Emission Color'])
                bsdf.inputs['Emission Strength'].default_value = emission

            if alpha_clip:
                nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
                if hasattr(mat, 'blend_method'):
                    mat.blend_method = 'CLIP'

            if bump > 0.0 and emission <= 0.0:
                bnode = nt.nodes.new('ShaderNodeBump')
                bnode.inputs['Strength'].default_value = bump
                bnode.inputs['Distance'].default_value = 0.02
                bnode.location = (-200, -140)
                nt.links.new(tex.outputs['Color'], bnode.inputs['Height'])
                nt.links.new(bnode.outputs['Normal'], bsdf.inputs['Normal'])
        else:
            bsdf.inputs['Base Color'].default_value = (0.76, 0.80, 0.86, 1.0)

        self._mats[key] = mat
        return mat

    # Crisp Ligabka prison & world presets (clean bright neutral-silver tiles & warm golden lava, zero blowout!)
    def prison_tile(self):
        return self.block('iron_block', roughness=0.48, metallic=0.03, bump=0.05, specular=0.26, tint=(0.86, 0.88, 0.94))

    def prison_floor(self):
        return self.block('iron_block', roughness=0.38, metallic=0.05, bump=0.03, specular=0.34, tint=(0.80, 0.83, 0.90))

    def lava(self):
        return self.block('lava_still', roughness=0.22, emission=1.95, tint=(1.0, 0.88, 0.34), bump=0.0)

    def bright_door_glow(self):
        return self.solid('BrightDoorGlow', (1.0, 0.97, 0.92), roughness=0.25, emission=2.1)

    def neon_pink_laser(self):
        return self.solid('NeonPinkLaser', (1.0, 0.02, 0.42), roughness=0.1, emission=2.5)

    def neon_red_laser(self):
        return self.solid('NeonRedLaser', (1.0, 0.01, 0.02), roughness=0.1, emission=2.5)

    def love_crystal(self):
        return self.solid('LoveCrystal', (1.0, 0.03, 0.45), roughness=0.08, metallic=0.1, emission=1.9)

    def iron_metal(self):
        return self.solid('IronBarMetal', (0.58, 0.63, 0.70), roughness=0.30, metallic=0.68)

    def dark_iron(self):
        return self.solid('DarkIron', (0.24, 0.27, 0.33), roughness=0.36, metallic=0.62)
