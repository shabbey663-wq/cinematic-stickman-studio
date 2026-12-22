"""Reusable Blender material presets (Phase 1.5). Procedural only, no downloads.
Configurable color / roughness / scale per call: get_material('wood', color=..., roughness=..., scale=...)
Presets: gold brass steel painted_metal glass concrete brick wood marble fabric leather paper asphalt grass
"""
import bpy

PRESETS = {
    'gold':          dict(color=(0.83,0.55,0.12,1), roughness=0.28, metallic=1.0, tex='noise', scale=6),
    'brass':         dict(color=(0.62,0.42,0.16,1), roughness=0.35, metallic=1.0, tex='noise', scale=8),
    'steel':         dict(color=(0.55,0.58,0.62,1), roughness=0.32, metallic=0.95, tex='noise', scale=10),
    'painted_metal': dict(color=(0.20,0.28,0.40,1), roughness=0.45, metallic=0.35, tex='noise', scale=12),
    'glass':         dict(color=(0.65,0.80,0.90,1), roughness=0.08, metallic=0.0, tex=None, scale=1, alpha=0.35),
    'concrete':      dict(color=(0.52,0.50,0.47,1), roughness=0.9, metallic=0.0, tex='noise', scale=5),
    'brick':         dict(color=(0.48,0.24,0.16,1), roughness=0.85, metallic=0.0, tex='brick', scale=3),
    'wood':          dict(color=(0.36,0.20,0.10,1), roughness=0.62, metallic=0.0, tex='wave', scale=4),
    'marble':        dict(color=(0.82,0.80,0.75,1), roughness=0.25, metallic=0.0, tex='marble', scale=2.2),
    'fabric':        dict(color=(0.30,0.32,0.45,1), roughness=0.95, metallic=0.0, tex='noise', scale=40),
    'leather':       dict(color=(0.30,0.16,0.08,1), roughness=0.55, metallic=0.0, tex='noise', scale=25),
    'paper':         dict(color=(0.93,0.90,0.82,1), roughness=0.9, metallic=0.0, tex='noise', scale=30),
    'asphalt':       dict(color=(0.13,0.13,0.15,1), roughness=0.95, metallic=0.0, tex='noise', scale=18),
    'grass':         dict(color=(0.16,0.38,0.16,1), roughness=0.95, metallic=0.0, tex='noise', scale=22),
    'stone_tile':    dict(color=(0.45,0.42,0.38,1), roughness=0.6, metallic=0.05, tex='checker', scale=1.6),
    'wall_warm':     dict(color=(0.76,0.64,0.50,1), roughness=0.85, metallic=0.0, tex='noise', scale=6),
    'emissive_warm': dict(color=(1.0,0.72,0.36,1), roughness=0.4, metallic=0.0, tex=None, scale=1, emission=3.2),
    'emissive_cool': dict(color=(0.75,0.85,1.0,1), roughness=0.4, metallic=0.0, tex=None, scale=1, emission=2.0),
}

def get_material(name, color=None, roughness=None, scale=None, metallic=None, emission=None):
    p = dict(PRESETS.get(name, PRESETS['concrete']))
    if color is not None: p['color'] = (*color[:3], 1.0) if len(color) == 3 else color
    if roughness is not None: p['roughness'] = roughness
    if scale is not None: p['scale'] = scale
    if metallic is not None: p['metallic'] = metallic
    if emission is not None: p['emission'] = emission
    key = f"CSS_{name}_{p['color']}_{p['roughness']}_{p['scale']}_{p.get('emission',0)}"
    mat = bpy.data.materials.get(key)
    if mat: return mat
    mat = bpy.data.materials.new(key); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = p['color']
    bsdf.inputs['Roughness'].default_value = p['roughness']
    bsdf.inputs['Metallic'].default_value = p['metallic']
    if p.get('alpha') is not None:
        bsdf.inputs['Alpha'].default_value = p['alpha']
        try: mat.surface_render_method = 'DITHERED'
        except Exception: pass
    if p.get('emission'):
        try:
            bsdf.inputs['Emission Color'].default_value = p['color']
            bsdf.inputs['Emission Strength'].default_value = p['emission']
        except KeyError:
            bsdf.inputs['Emission'].default_value = p['color']
    tex = p.get('tex')
    if tex:
        tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-900, 0)
        mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-720, 0)
        mp.inputs['Scale'].default_value = (p['scale'], p['scale'], p['scale'])
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
        if tex == 'brick':
            node = nt.nodes.new('ShaderNodeTexBrick'); node.location = (-520, 0)
            node.inputs['Color1'].default_value = p['color']
            node.inputs['Color2'].default_value = tuple(c*0.72 for c in p['color'][:3]) + (1,)
            node.inputs['Mortar'].default_value = (0.62,0.58,0.52,1)
            node.inputs['Scale'].default_value = p['scale']; node.inputs['Mortar Size'].default_value = 0.012
            nt.links.new(mp.outputs['Vector'], node.inputs['Vector'])
            nt.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
            bump_src = node.outputs['Fac']
        elif tex == 'checker':
            node = nt.nodes.new('ShaderNodeTexChecker'); node.location = (-520, 0)
            node.inputs['Color1'].default_value = p['color']
            node.inputs['Color2'].default_value = tuple(min(1,c*1.07) for c in p['color'][:3]) + (1,)
            node.inputs['Scale'].default_value = p['scale']
            nt.links.new(mp.outputs['Vector'], node.inputs['Vector'])
            nt.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
            bump_src = node.outputs['Fac']
        else:
            if tex == 'wave':
                node = nt.nodes.new('ShaderNodeTexWave'); node.wave_type = 'BANDS'
                node.inputs['Distortion'].default_value = 2.5; node.inputs['Detail'].default_value = 4
            elif tex == 'marble':
                node = nt.nodes.new('ShaderNodeTexNoise'); node.inputs['Detail'].default_value = 6
                node.inputs['Roughness'].default_value = 0.85
            else:
                node = nt.nodes.new('ShaderNodeTexNoise'); node.inputs['Detail'].default_value = 5
            node.location = (-520, 0); node.inputs['Scale'].default_value = p['scale']
            nt.links.new(mp.outputs['Vector'], node.inputs['Vector'])
            ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-320, 120)
            dark = tuple(c*0.68 for c in p['color'][:3]) + (1,)
            lite = tuple(min(1, c*1.22) for c in p['color'][:3]) + (1,)
            ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = lite
            if tex == 'marble':
                ramp.color_ramp.elements[0].position = 0.42; ramp.color_ramp.elements[1].position = 0.55
                ramp.color_ramp.elements[0].color = tuple(c*0.80 for c in p['color'][:3]) + (1,)
            nt.links.new(node.outputs['Fac'], ramp.inputs['Fac'])
            nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
            bump_src = node.outputs['Fac']
        bump = nt.nodes.new('ShaderNodeBump'); bump.location = (-320, -220)
        bump.inputs['Strength'].default_value = 0.22; bump.inputs['Distance'].default_value = 0.04
        nt.links.new(bump_src, bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat
