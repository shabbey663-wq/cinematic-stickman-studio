import bpy, math, os, sys, time, json
from mathutils import Vector

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try: bpy.ops.preferences.addon_enable(module='cycles')
    except Exception: pass

def mat(name,color,rough=0.75,metal=0.0,emit=None,emit_strength=0,texture=None):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; bsdf=nt.nodes['Principled BSDF']
    keys=list(bsdf.inputs.keys())
    def setin(k,v):
        if k in keys: bsdf.inputs[k].default_value=v
    setin('Base Color',(*color,1)); setin('Roughness',rough); setin('Metallic',metal)
    if emit: setin('Emission Color',(*emit,1)); setin('Emission Strength',emit_strength)
    # procedural detail: noise bump + slight color variation; brick/checker where asked
    texcoord=nt.nodes.new('ShaderNodeTexCoord')
    if texture=='brick':
        tex=nt.nodes.new('ShaderNodeTexBrick'); tex.inputs['Color1'].default_value=(*color,1)
        c2=tuple(min(1,c*1.35+0.04) for c in color); tex.inputs['Color2'].default_value=(*c2,1)
        tex.inputs['Mortar'].default_value=(0.12,0.11,0.10,1); tex.inputs['Scale'].default_value=3.2
        tex.inputs['Mortar Size'].default_value=0.018; tex.inputs['Brick Width'].default_value=0.55; tex.inputs['Row Height'].default_value=0.22
        nt.links.new(texcoord.outputs['UV'],tex.inputs['Vector']); nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.35; bump.inputs['Distance'].default_value=0.05
        nt.links.new(tex.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    elif texture in ('checker','planks','stone','asphalt'):
        if texture=='checker':
            tex=nt.nodes.new('ShaderNodeTexChecker'); tex.inputs['Color1'].default_value=(*color,1)
            tex.inputs['Color2'].default_value=(*(min(1,c*1.8+0.08) for c in color),1); tex.inputs['Scale'].default_value=6
        elif texture=='planks':
            tex=nt.nodes.new('ShaderNodeTexWave'); tex.wave_type='BANDS'; tex.inputs['Scale'].default_value=4; tex.inputs['Distortion'].default_value=2; tex.inputs['Detail'].default_value=4
            ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(*tuple(c*0.55 for c in color),1); ramp.color_ramp.elements[1].color=(*color,1)
            nt.links.new(tex.outputs['Fac'],ramp.inputs['Fac']); tex=ramp
        else:
            tex=nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value=7 if texture=='asphalt' else 3.5; tex.inputs['Detail'].default_value=6; tex.inputs['Roughness'].default_value=0.85
            ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(*tuple(c*0.45 for c in color),1); ramp.color_ramp.elements[1].color=(*tuple(min(1,c*1.45+0.05) for c in color),1)
            nt.links.new(tex.outputs['Fac'],ramp.inputs['Fac']); tex=ramp
        nt.links.new(texcoord.outputs['Object'],tex.inputs['Vector'] if 'Vector' in tex.inputs else tex.inputs[0]) if hasattr(tex,'inputs') and len(tex.inputs) else None
        out=tex.outputs['Color'] if 'Color' in tex.outputs else tex.outputs[0]
        nt.links.new(out,bsdf.inputs['Base Color'])
        noise=nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=18; noise.inputs['Detail'].default_value=5
        bump=nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.28; bump.inputs['Distance'].default_value=0.035
        nt.links.new(texcoord.outputs['Object'],noise.inputs['Vector']); nt.links.new(noise.outputs['Fac'],bump.inputs['Height']); nt.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return m

M={}
def mats():
    M.clear()
    M['stone']=mat('stone',(0.34,0.30,0.26),0.9,0,texture='brick')
    M['stone_dark']=mat('stone_dark',(0.16,0.16,0.18),0.92,0,texture='brick')
    M['trim']=mat('trim',(0.55,0.48,0.38),0.72,0,texture='stone')
    M['gold']=mat('gold',(0.95,0.62,0.12),0.32,1.0)
    M['brass']=mat('brass',(0.72,0.45,0.16),0.38,1.0)
    M['steel']=mat('steel',(0.32,0.36,0.42),0.38,0.95,texture='stone')
    M['steel_dark']=mat('steel_dark',(0.13,0.15,0.19),0.45,0.9)
    M['glass_warm']=mat('glass_warm',(1.0,0.58,0.16),0.25,0,emit=(1,0.5,0.12),emit_strength=3.2)
    M['glass_cool']=mat('glass_cool',(0.25,0.45,0.65),0.18,0.1,emit=(0.2,0.4,0.7),emit_strength=0.7)
    M['road']=mat('road',(0.055,0.06,0.075),0.95,0,texture='asphalt')
    M['sidewalk']=mat('sidewalk',(0.28,0.28,0.30),0.92,0,texture='checker')
    M['wood']=mat('wood',(0.32,0.18,0.08),0.8,0,texture='planks')
    M['red']=mat('red',(0.48,0.08,0.06),0.65)
    M['green_cash']=mat('cash',(0.35,0.62,0.34),0.85,0,texture='stone')
    M['paper']=mat('paper',(0.82,0.78,0.62),0.9)
    M['black']=mat('black',(0.03,0.03,0.04),0.6,0.3)
    M['lamp']=mat('lamp',(1,0.72,0.3),0.3,0,emit=(1,0.62,0.2),emit_strength=6)
    M['building']=mat('building',(0.13,0.15,0.22),0.9,0,texture='brick')
    M['building2']=mat('building2',(0.22,0.16,0.14),0.9,0,texture='brick')

def link(o,coll):
    for c in list(o.users_collection): c.objects.unlink(o)
    coll.objects.link(o); return o

def box(coll,name,loc,dims,material,bevel=0.03,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel>0:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=min(bevel,min(dims)*0.45); mod.segments=2
    o.data.materials.append(material); return link(o,coll)

def cyl(coll,name,loc,radius,depth,material,rot=(0,0,0),vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc,rotation=rot); o=bpy.context.object; o.name=name
    bev=o.modifiers.new('bev','BEVEL'); bev.width=0.02; bev.segments=2
    o.data.materials.append(material); return link(o,coll)

def sphere(coll,name,loc,radius,material,scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius,location=loc); o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.shade_smooth(); o.data.materials.append(material); return link(o,coll)

def torus(coll,name,loc,major,minor,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=64,minor_segments=16,location=loc,rotation=rot); o=bpy.context.object; o.name=name
    bpy.ops.object.shade_smooth(); o.data.materials.append(material); return link(o,coll)

def cone(coll,name,loc,r1,r2,depth,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r1,radius2=r2,depth=depth,location=loc,rotation=rot); o=bpy.context.object; o.name=name
    o.data.materials.append(material); return link(o,coll)

def text_obj(coll,body,loc,size,material):
    bpy.ops.object.text_add(location=loc,rotation=(math.radians(90),0,0)); o=bpy.context.object; o.data.body=body; o.data.align_x='CENTER'; o.data.align_y='CENTER'; o.data.size=size; o.data.extrude=0.06; o.data.bevel_depth=0.015
    o.data.materials.append(material); return link(o,coll)

def light(coll,name,typ,loc,energy,color,rot=(0,0,0),size=1):
    bpy.ops.object.light_add(type=typ,location=loc,rotation=rot); o=bpy.context.object; o.name=name; o.data.energy=energy; o.data.color=color
    if typ=='AREA': o.data.size=size
    if typ=='SPOT': o.data.spot_size=math.radians(55); o.data.spot_blend=0.45
    return link(o,coll)

def camera_setup(loc=(0,-12,3.6),lens=30,look=(0,2,2.6)):
    bpy.ops.object.camera_add(location=loc); cam=bpy.context.object; cam.data.lens=lens
    direction=Vector(look)-Vector(loc); cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
    bpy.context.scene.camera=cam; return cam

def world(color,strength=0.55):
    w=bpy.data.worlds.new('World'); bpy.context.scene.world=w; w.use_nodes=True
    bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(*color,1); bg.inputs[1].default_value=strength

def window(coll,x,y,z,w=1.15,h=1.7,warm=True):
    box(coll,'win_frame',(x,y,z),(w+0.18,0.16,h+0.18),M['trim'],0.03)
    box(coll,'win_glass',(x,y-0.10,z),(w,0.08,h),M['glass_warm'] if warm else M['glass_cool'],0.01)
    box(coll,'win_mull_v',(x,y-0.16,z),(0.07,0.06,h),M['steel_dark'],0.01)
    box(coll,'win_mull_h',(x,y-0.16,z),(w,0.06,0.07),M['steel_dark'],0.01)
    box(coll,'win_sill',(x,y-0.18,z-h/2-0.12),(w+0.35,0.28,0.14),M['trim'],0.03)

def build_bank():
    clear(); mats(); sc=bpy.context.scene
    bg=bpy.data.collections.new('BG'); sc.collection.children.link(bg)
    fg=bpy.data.collections.new('FG'); sc.collection.children.link(fg)
    world((0.015,0.03,0.09),0.7)
    # ground road/sidewalk
    box(bg,'road',(0,-4.5,-0.12),(22,10,0.24),M['road'],0.01)
    box(bg,'sidewalk',(0,1.2,0.08),(22,4.6,0.32),M['sidewalk'],0.02)
    for x in range(-8,9,4): box(bg,'lane',(x,-5.6,0.03),(1.8,0.16,0.03),M['paper'],0.01)
    box(bg,'curb',(0,-1.15,0.18),(22,0.28,0.38),M['trim'],0.03)
    # side buildings
    for sx,mm in [(-8.2,M['building']),(8.2,M['building2'])]:
        box(bg,'side_building',(sx,5.2,4.2),(5.2,2.2,8.4),mm,0.06)
        for zz in (2.2,4.2,6.2):
            for xx in (-1.4,0,1.4): window(bg,sx+xx,4.0,zz,0.72,1.05,warm=(xx!=0))
    # bank facade
    box(bg,'bank',(0,5.6,4.0),(11.5,1.8,8.0),M['stone'],0.07)
    box(bg,'bank_base',(0,4.55,0.55),(12.1,0.7,1.1),M['stone_dark'],0.04)
    box(bg,'cornice',(0,4.65,7.65),(12.3,0.8,0.55),M['trim'],0.05)
    box(bg,'frieze',(0,4.62,6.95),(11.9,0.65,0.85),M['trim'],0.04)
    # pediment stepped
    for i,w in enumerate([9.5,7.5,5.5,3.5]): box(bg,'pediment',(0,4.75,8.15+i*0.42),(w,0.75,0.42),M['trim'],0.04)
    sphere(bg,'pediment_orb',(0,4.55,10.05),0.42,M['gold'])
    text_obj(bg,'BANK',(0,4.22,6.95),0.78,M['gold'])
    # pillars
    for x in (-4.6,-2.3,2.3,4.6):
        cyl(bg,'pillar',(x,4.05,3.55),0.34,6.1,M['trim'])
        box(bg,'pillar_base',(x,4.05,0.62),(0.95,0.95,0.55),M['stone_dark'],0.04)
        box(bg,'pillar_cap',(x,4.05,6.62),(0.98,0.98,0.42),M['trim'],0.04)
        torus(bg,'pillar_ring',(x,4.05,1.15),0.38,0.055,M['gold'],rot=(0,0,0))
    # windows and door
    for x in (-3.45,3.45): window(bg,x,4.62,4.55,1.35,2.3,True)
    for x in (-5.0,5.0): window(bg,x,4.62,4.9,0.85,1.5,False)
    box(bg,'door_frame',(0,4.58,2.25),(2.25,0.35,4.5),M['trim'],0.05)
    box(bg,'door_l',(-0.52,4.36,2.18),(0.92,0.16,4.15),M['wood'],0.03)
    box(bg,'door_r',(0.52,4.36,2.18),(0.92,0.16,4.15),M['wood'],0.03)
    for x in (-0.52,0.52):
        box(bg,'door_glass',(x,4.24,3.25),(0.58,0.06,1.25),M['glass_warm'],0.01)
        sphere(bg,'knob',(x*0.25,4.18,2.0),0.09,M['gold'])
    # steps
    for i in range(4): box(bg,'step',(0,3.75-i*0.42,0.48-i*0.13),(4.6+i*0.35,0.55,0.24),M['trim'],0.03)
    # street lamps
    for x in (-4.85,4.85):
        cyl(bg,'lamp_pole',(x,0.4,2.0),0.09,4.0,M['steel_dark'])
        cyl(bg,'lamp_base',(x,0.4,0.28),0.28,0.55,M['steel_dark'])
        sphere(bg,'lamp_globe',(x,0.4,4.25),0.34,M['lamp'])
        cone(bg,'lamp_cap',(x,0.4,4.68),0.48,0.08,0.35,M['steel_dark'])
        light(bg,'lamp_light','POINT',(x,0.1,4.2),650,(1,0.58,0.2))
    # moon + stars-ish small emissive spheres high
    sphere(bg,'moon',(5.4,9,11.2),0.75,mat('moon',(0.9,0.92,1),0.6,0,emit=(0.8,0.85,1),emit_strength=1.6))
    # foreground railing/bollards (transparent plate)
    for x in (-2.9,-1.95,1.95,2.9):
        cyl(fg,'bollard',(x,-7.6,0.85),0.27,1.7,M['steel_dark'])
        cyl(fg,'bollard_band',(x,-7.6,1.42),0.29,0.20,M['gold'])
        sphere(fg,'bollard_top',(x,-7.6,1.72),0.29,M['steel'])
    for x in (-3.6,3.6):
        cyl(fg,'rail_post',(x,-6.2,0.9),0.09,1.8,M['steel_dark'])
    box(fg,'rail_l',(-2.9,-7.0,1.85),(1.7,0.13,0.13),M['steel'],0.03)
    box(fg,'rail_r',(2.9,-7.0,1.85),(1.7,0.13,0.13),M['steel'],0.03)
    # lights
    light(bg,'cool_moon','SUN',(5,-4,9),1.1,(0.45,0.62,1),rot=(0.9,0.25,0.4))
    light(bg,'warm_door','POINT',(0,2.8,4.2),900,(1,0.55,0.18))
    light(bg,'cool_fill','AREA',(-6,-7,6),450,(0.35,0.5,0.9),rot=(1.1,0,-0.5),size=6)
    camera_setup((0,-12.5,3.7),30,(0,3,3.1))
    return bg,fg

def gold_bar(coll,x,y,z,rot_z=0,s=1):
    # trapezoid-ish: box + smaller top box
    box(coll,'gold_bar',(x,y,z),(0.85*s,0.42*s,0.24*s),M['gold'],0.04,rot=(0,0,rot_z))
    box(coll,'gold_top',(x,y,z+0.13*s),(0.62*s,0.30*s,0.08*s),M['gold'],0.03,rot=(0,0,rot_z))

def cash_stack(coll,x,y,z,rot_z=0,s=1):
    for i in range(5):
        box(coll,'cash',(x,y,z+i*0.09*s),(1.05*s,0.55*s,0.085*s),M['green_cash'] if i%2 else M['paper'],0.015,rot=(0,0,rot_z+(i-2)*0.025))
    box(coll,'cash_band',(x,y,z+0.22*s),(0.22*s,0.58*s,0.5*s),M['red'],0.01,rot=(0,0,rot_z))

def build_vault():
    clear(); mats(); sc=bpy.context.scene
    bg=bpy.data.collections.new('BG'); sc.collection.children.link(bg)
    fg=bpy.data.collections.new('FG'); sc.collection.children.link(fg)
    world((0.01,0.015,0.03),0.35)
    box(bg,'floor',(0,-2,-0.12),(20,16,0.24),mat('vault_floor',(0.16,0.15,0.14),0.55,0.25,texture='checker'),0.01)
    box(bg,'back_wall',(0,5.8,4.4),(17,1.2,9.2),M['stone_dark'],0.05)
    box(bg,'left_wall',(-7.6,1.5,4.2),(1.0,10,8.8),M['stone_dark'],0.05)
    box(bg,'right_wall',(7.6,1.5,4.2),(1.0,10,8.8),M['stone_dark'],0.05)
    box(bg,'ceiling',(0,1.5,8.9),(17,11,0.7),M['steel_dark'],0.03)
    for x in (-5.5,0,5.5): box(bg,'beam',(x,1.2,8.35),(0.55,10,0.55),M['steel_dark'],0.04)
    # wall panels / rivets
    for x in (-6.2,6.2):
        box(bg,'panel',(x,5.05,4.4),(2.2,0.22,6.8),M['steel'],0.05)
        for zz in (1.6,3.2,4.8,6.4): sphere(bg,'rivet',(x,4.88,zz),0.09,M['brass'])
    # circular vault door
    cyl(bg,'vault_frame',(0,5.0,4.35),3.45,0.75,M['steel_dark'],rot=(math.radians(90),0,0),vertices=64)
    cyl(bg,'vault_door',(0,4.62,4.35),3.05,0.55,M['steel'],rot=(math.radians(90),0,0),vertices=64)
    torus(bg,'vault_ring1',(0,4.28,4.35),2.72,0.14,M['brass'],rot=(math.radians(90),0,0))
    torus(bg,'vault_ring2',(0,4.24,4.35),2.05,0.10,M['steel_dark'],rot=(math.radians(90),0,0))
    torus(bg,'vault_ring3',(0,4.20,4.35),1.28,0.09,M['brass'],rot=(math.radians(90),0,0))
    for i in range(16):
        a=i/16*math.tau; x=math.cos(a)*3.18; z=4.35+math.sin(a)*3.18
        cyl(bg,'bolt',(x,4.18,z),0.14,0.28,M['brass'],rot=(math.radians(90),0,0),vertices=6)
    for i in range(8):
        a=i/8*math.tau+0.2; x=math.cos(a)*2.38; z=4.35+math.sin(a)*2.38
        sphere(bg,'door_rivet',(x,4.18,z),0.11,M['gold'])
    # wheel
    torus(bg,'wheel',(0,3.95,4.35),0.82,0.09,M['gold'],rot=(math.radians(90),0,0))
    cyl(bg,'wheel_hub',(0,3.92,4.35),0.24,0.35,M['brass'],rot=(math.radians(90),0,0))
    for i in range(4):
        a=i*math.pi/4
        box(bg,'spoke',(0,3.96,4.35),(1.55,0.10,0.13),M['gold'],0.03,rot=(0,a,0))
    # hinges
    for z in (2.4,6.3):
        box(bg,'hinge',(3.35,4.55,z),(0.85,0.55,0.65),M['steel_dark'],0.05)
        cyl(bg,'hinge_pin',(3.72,4.55,z),0.16,0.85,M['brass'])
    text_obj(bg,'VAULT',(0,4.95,8.15),0.55,M['gold'])
    # shelves with gold/cash sides
    for sx in (-5.9,5.9):
        for zz in (1.15,2.35,3.55):
            box(bg,'shelf',(sx,3.9,zz),(2.5,1.0,0.16),M['wood'],0.03)
            for j,xx in enumerate((-0.75,0,0.75)):
                if (j+int(zz))%2: gold_bar(bg,sx+xx,3.75,zz+0.22,rot_z=0.08*j,s=0.8)
                else: cash_stack(bg,sx+xx,3.75,zz+0.18,rot_z=-0.06*j,s=0.75)
        for xx in (-1.15,1.15): box(bg,'shelf_post',(sx+xx,3.9,2.35),(0.16,0.9,4.7),M['steel_dark'],0.02)
    # floor gold piles
    for x,y in [(-4.4,1.8),(4.5,1.6),(-3.4,0.4),(3.5,0.2)]:
        gold_bar(bg,x,y,0.18,0.2); gold_bar(bg,x+0.25,y,0.42,-0.15); cash_stack(bg,x-0.75,y+0.1,0.12,0.25,0.9)
    # overhead lamp fixture
    cyl(bg,'lamp_stem',(0,0.8,8.0),0.06,1.2,M['steel_dark'])
    cone(bg,'lamp_shade',(0,0.8,7.35),0.85,0.25,0.65,M['steel_dark'])
    sphere(bg,'lamp_bulb',(0,0.8,7.05),0.30,M['lamp'])
    light(bg,'spot','SPOT',(0,0.8,7.1),1800,(1,0.62,0.25),rot=(0,0,0))
    light(bg,'warm_point','POINT',(0,1.5,6.6),900,(1,0.58,0.2))
    light(bg,'cool_rim','AREA',(-7,-4,6),650,(0.3,0.5,1),rot=(1.0,0,-0.7),size=7)
    light(bg,'cool_rim2','POINT',(6,-3,3),350,(0.35,0.55,1))
    # foreground cash/gold occluding lower corners
    for sx in (-4.9,4.9):
        box(fg,'crate',(sx,-6.4,0.55),(3.0,1.7,1.1),M['wood'],0.05)
        for i in range(3): cash_stack(fg,sx-0.85+i*0.85,-6.35,1.18,rot_z=(i-1)*0.14,s=1.15)
        gold_bar(fg,sx,-6.15,1.78,0.18,1.25); gold_bar(fg,sx+0.35,-6.3,2.05,-0.12,1.15)
    camera_setup((0,-12.5,3.9),31,(0,3.5,3.9))
    return bg,fg

def setup_render(samples=14):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.06
    sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=2; sc.cycles.volume_bounces=0
    sc.cycles.use_denoising=True
    try: sc.cycles.denoiser='OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_x=1350; sc.render.resolution_y=2400; sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
    sc.view_settings.view_transform='AgX'
    try: sc.view_settings.look='AgX - Medium High Contrast'
    except Exception: pass
    sc.view_settings.exposure=0.15

def render_scene(kind,outdir,samples=14):
    os.makedirs(outdir,exist_ok=True)
    bg,fg=build_bank() if kind=='bank' else build_vault()
    setup_render(samples); sc=bpy.context.scene; times={}
    # BG plate
    fg.hide_render=True; bg.hide_render=False; sc.render.film_transparent=False
    sc.render.filepath=os.path.join(outdir,'bg_mid.png'); t=time.time(); bpy.ops.render.render(write_still=True); times['bg_mid']=round(time.time()-t,2)
    # FG plate: keep lights/camera (in BG) visible for lighting but hide BG meshes via hide_render on objects except lights/camera
    fg.hide_render=False
    for o in bg.objects:
        if o.type not in ('LIGHT','CAMERA'): o.hide_render=True
    sc.render.film_transparent=True; sc.render.filepath=os.path.join(outdir,'fg_overlay.png'); t=time.time(); bpy.ops.render.render(write_still=True); times['fg_overlay']=round(time.time()-t,2)
    print('PLATE_TIMES',kind,json.dumps(times)); return times

if __name__=='__main__':
    argv=sys.argv[sys.argv.index('--')+1:]
    kind=argv[0]; outdir=argv[1]; samples=int(argv[2]) if len(argv)>2 else 14
    render_scene(kind,outdir,samples)
