"""Phase 1.5 Blender environments: bank interior / vault / exterior.
Cached plates only (never per-frame Cycles). Procedural, no downloads.
Usage: blender -b --python phase15_scenes.py -- <interior|vault|exterior> <out.png> <blend> <w> <h> <samples>
"""
import bpy, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'materials'))
from material_library import get_material as M

argv = sys.argv[sys.argv.index('--')+1:]
SCENE, OUT, BLEND = argv[0], argv[1], argv[2]
W, H, SAMPLES = int(argv[3]), int(argv[4]), int(argv[5])
R = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = -0.30
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']

def assign(ob, mat):
    if ob.data and hasattr(ob.data, 'materials'):
        ob.data.materials.append(mat)
    return ob

def box(name, loc, dim, mat, rot=(0,0,0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = ob.modifiers.new('bev', 'BEVEL'); mod.width = bevel; mod.segments = 2
    return assign(ob, mat)

def cyl(name, loc, radius, depth, mat, rot=(0,0,0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, rotation=rot, radius=radius, depth=depth, vertices=verts)
    ob = bpy.context.object; ob.name = name
    for p in ob.data.polygons: p.use_smooth = True
    return assign(ob, mat)

def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, segments=24, ring_count=16)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in ob.data.polygons: p.use_smooth = True
    return assign(ob, mat)

def torus(name, loc, major, minor, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=major, minor_radius=minor,
                                     major_segments=48, minor_segments=12)
    ob = bpy.context.object; ob.name = name
    for p in ob.data.polygons: p.use_smooth = True
    return assign(ob, mat)

def cone(name, loc, r1, r2, depth, mat, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(location=loc, rotation=rot, radius1=r1, radius2=r2, depth=depth, vertices=32)
    ob = bpy.context.object; ob.name = name
    for p in ob.data.polygons: p.use_smooth = True
    return assign(ob, mat)

def text_ob(body, loc, size, mat, rot=(math.radians(90),0,0), align='CENTER'):
    cu = bpy.data.curves.new(body, 'FONT'); cu.body = body; cu.size = size
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = size*0.06
    ob = bpy.data.objects.new(body, cu); scene.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    cu.materials.append(mat); return ob

def light(name, loc, energy, color, size=1.0, kind='POINT'):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == 'POINT': ld.shadow_soft_size = size
    if kind == 'SUN': ld.angle = 0.6
    ob = bpy.data.objects.new(name, ld); scene.collection.objects.link(ob); ob.location = loc
    return ob

def camera(loc, look, lens=30):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.clip_end = 200
    ob = bpy.data.objects.new('Cam', cd); scene.collection.objects.link(ob); ob.location = loc
    d = Vector(look) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = ob; return ob

def gold_bar(loc, s=1.0, rotz=0.0):
    # trapezoid ingot: beveled box + smaller top, stamped plate
    b = box('gold', loc, (0.52*s, 0.30*s, 0.16*s), M('gold'), rot=(0,0,rotz), bevel=0.035*s)
    box('gold_top', (loc[0], loc[1], loc[2]+0.10*s), (0.38*s, 0.20*s, 0.06*s), M('gold', color=(0.95,0.66,0.16)),
        rot=(0,0,rotz), bevel=0.02*s)
    return b

def cash_stack(loc, s=1.0, rotz=0.0, band=(0.62,0.10,0.10)):
    for i in range(4):
        box('cash', (loc[0]+R.uniform(-0.008,0.008), loc[1]+R.uniform(-0.008,0.008), loc[2]+i*0.045*s),
            (0.46*s, 0.24*s, 0.042*s), M('paper', color=(0.78,0.85,0.72)), rot=(0,0,rotz+R.uniform(-0.03,0.03)), bevel=0.006)
    box('cash_band', (loc[0], loc[1], loc[2]+0.09*s), (0.10*s, 0.25*s, 0.20*s),
        M('paper', color=band), rot=(0,0,rotz))

def plant(loc, s=1.0):
    cyl('pot', (loc[0],loc[1],loc[2]+0.22*s), 0.24*s, 0.44*s, M('painted_metal', color=(0.45,0.22,0.14)))
    cyl('trunk', (loc[0],loc[1],loc[2]+0.65*s), 0.035*s, 0.5*s, M('wood'))
    for dx,dy,dz,r in [(0,0,1.15,0.42),(-0.3,0.1,0.95,0.3),(0.3,-0.08,1.0,0.32),(0.05,0.25,1.35,0.3)]:
        sphere('leaves', (loc[0]+dx*s,loc[1]+dy*s,loc[2]+dz*s), (r*s,r*s,r*0.85*s),
               M('grass', color=(0.13+R.uniform(0,0.06),0.34,0.15)))

def chair(loc, rotz=0.0, mat=None):
    mat = mat or M('leather', color=(0.32,0.18,0.10))
    c, s = math.cos(rotz), math.sin(rotz)
    def L(dx,dy,dz): return (loc[0]+dx*c-dy*s, loc[1]+dx*s+dy*c, loc[2]+dz)
    box('chair_seat', L(0,0,0.46), (0.52,0.5,0.09), mat, rot=(0,0,rotz), bevel=0.03)
    box('chair_back', L(0,-0.26,0.85), (0.52,0.09,0.75), mat, rot=(0,0,rotz), bevel=0.03)
    for dx,dy in [(-0.22,-0.2),(0.22,-0.2),(-0.22,0.2),(0.22,0.2)]:
        cyl('chair_leg', L(dx,dy,0.22), 0.028, 0.45, M('steel'))

def desk_unit(loc, rotz=0.0):
    c, s = math.cos(rotz), math.sin(rotz)
    def L(dx,dy,dz): return (loc[0]+dx*c-dy*s, loc[1]+dx*s+dy*c, loc[2]+dz)
    box('desk_top', L(0,0,0.76), (1.7,0.8,0.07), M('wood', color=(0.42,0.25,0.13)), rot=(0,0,rotz), bevel=0.02)
    for dx in (-0.78,0.78):
        box('desk_side', L(dx,0,0.37), (0.08,0.72,0.74), M('wood', color=(0.34,0.19,0.10)), rot=(0,0,rotz))
    # computer
    box('monitor', L(-0.35,0.18,1.12), (0.62,0.05,0.4), M('painted_metal', color=(0.08,0.09,0.11)), rot=(0,0,rotz), bevel=0.015)
    box('screen', L(-0.35,0.145,1.12), (0.56,0.02,0.34), M('emissive_cool', emission=1.1), rot=(0,0,rotz))
    box('keyboard', L(-0.35,-0.12,0.815), (0.5,0.18,0.03), M('painted_metal', color=(0.16,0.17,0.19)), rot=(0,0,rotz))
    # documents + pen cup
    for i in range(3):
        box('docs', L(0.45+R.uniform(-0.02,0.02),-0.05,0.81+i*0.018), (0.42,0.3,0.016), M('paper'),
            rot=(0,0,rotz+R.uniform(-0.12,0.12)))
    cyl('pencup', L(0.72,0.22,0.86), 0.05, 0.13, M('brass'))
    for a in (0.3,1.4,2.6):
        cyl('pen', L(0.72+math.cos(a)*0.02,0.22+math.sin(a)*0.02,0.97), 0.008, 0.16,
            M('painted_metal', color=(0.7,0.12,0.12)), rot=(math.radians(12),0,a))

# ================= INTERIOR =================
def build_interior():
    bg.inputs[0].default_value = (0.10,0.07,0.05,1); bg.inputs[1].default_value = 0.55
    # shell: floor marble, ceiling, walls
    box('floor', (0,5,-0.06), (15,17,0.12), M('marble', color=(0.74,0.70,0.64), scale=0.9))
    box('ceiling', (0,5,5.6), (15,17,0.25), M('wall_warm', color=(0.70,0.58,0.44)))
    for i in range(5):  # ceiling beams/panels
        box('beam', (0,-1+i*3.2,5.38), (15,0.35,0.22), M('wood', color=(0.30,0.17,0.09)))
    for x in (-4.5,0,4.5):
        box('ceil_panel', (x,5,5.46), (3.4,12,0.06), M('wall_warm', color=(0.78,0.66,0.50)))
    box('back_wall', (0,11.6,2.8), (15,0.4,5.6), M('wall_warm'))
    box('left_wall', (-7.3,5,2.8), (0.4,17,5.6), M('wall_warm', color=(0.72,0.59,0.45)))
    box('right_wall', (7.3,5,2.8), (0.4,17,5.6), M('wall_warm', color=(0.72,0.59,0.45)))
    # wood wall panels + columns
    for side in (-1,1):
        for i in range(5):
            y = -1.5+i*3.1
            box('panel', (side*7.05,y,1.7), (0.12,2.4,3.2), M('wood', color=(0.38,0.22,0.12)))
            box('panel_trim', (side*6.97,y,3.32), (0.08,2.5,0.1), M('brass'))
        for y in (0.5,5.5,10.0):
            cyl('column', (side*5.6,y,2.8), 0.34, 5.6, M('marble', color=(0.80,0.76,0.70)))
            cyl('col_base', (side*5.6,y,0.25), 0.44, 0.5, M('brass'))
            cyl('col_cap', (side*5.6,y,5.25), 0.46, 0.4, M('brass'))
    # windows on side walls (warm daylight glow)
    for side in (-1,1):
        for y in (2.2,7.2):
            box('window', (side*7.08,y,3.6), (0.1,2.2,2.2), M('emissive_warm', emission=1.5))
            box('win_frame_v', (side*7.0,y,3.6), (0.12,0.09,2.3), M('wood', color=(0.28,0.16,0.09)))
            box('win_frame_h', (side*7.0,y,3.6), (0.12,2.3,0.09), M('wood', color=(0.28,0.16,0.09)))
    # hanging lamps
    for y in (0.5,4.5,8.5):
        for x in (-2.6,2.6):
            cyl('lamp_rod', (x,y,5.05), 0.025, 0.9, M('brass'))
            cone('lamp_shade', (x,y,4.55), 0.42, 0.14, 0.35, M('painted_metal', color=(0.14,0.20,0.22)))
            sphere('lamp_bulb', (x,y,4.38), (0.17,0.17,0.17), M('emissive_warm', emission=4))
            light('lamp_pt', (x,y,4.25), 185, (1.0,0.74,0.42), 0.5)
    light('fill', (0,-3,4.5), 120, (1.0,0.85,0.62), 2.0)
    # teller counters both sides with glass + brass
    for side in (-1,1):
        for i,y in enumerate((1.8,5.2,8.6)):
            x = side*4.35
            box('counter', (x,y,0.58), (1.5,2.7,1.16), M('wood', color=(0.40,0.23,0.12)), bevel=0.04)
            box('counter_top', (x,y,1.20), (1.7,2.9,0.09), M('marble', color=(0.86,0.83,0.78)), bevel=0.02)
            box('counter_front_panel', (x-side*0.78,y,0.58), (0.06,2.2,0.85), M('wood', color=(0.30,0.16,0.08)))
            box('brass_rail', (x-side*0.82,y,1.02), (0.05,2.3,0.06), M('brass'))
            box('glass', (x+side*0.25,y,1.85), (0.04,2.5,1.15), M('glass'))
            box('glass_frame', (x+side*0.25,y,2.45), (0.08,2.6,0.08), M('brass'))
            for dy in (-1.25,1.25):
                cyl('glass_post', (x+side*0.25,y+dy,1.85), 0.035, 1.25, M('brass'))
            # documents, bell, small lamp on counter
            box('counter_docs', (x-side*0.35,y-0.6,1.27), (0.45,0.32,0.03), M('paper'), rot=(0,0,R.uniform(-0.2,0.2)))
            sphere('bell', (x-side*0.4,y+0.55,1.30), (0.09,0.09,0.06), M('brass'))
            cyl('desk_lamp_stem', (x+side*0.45,y+0.95,1.45), 0.025, 0.42, M('brass'))
            cone('desk_lamp', (x+side*0.45,y+0.95,1.70), 0.17, 0.07, 0.16, M('painted_metal', color=(0.10,0.30,0.20)))
            sphere('desk_bulb', (x+side*0.45,y+0.95,1.63), (0.07,0.07,0.07), M('emissive_warm', emission=3))
            text_ob(str(i+1), (x-side*0.84,y,2.15), 0.42, M('brass'))
    # desks + chairs mid sides
    desk_unit((-4.6,-1.6,0), rotz=math.radians(90)); chair((-3.7,-1.6,0), rotz=math.radians(-90))
    desk_unit((4.6,-1.2,0), rotz=math.radians(-90)); chair((3.7,-1.2,0), rotz=math.radians(90))
    chair((-2.9,3.4,0), rotz=math.radians(115)); chair((2.9,6.8,0), rotz=math.radians(-65))
    # queue barriers center
    for y in (0.8,3.6,6.4):
        for x in (-1.5,1.5):
            cyl('queue_post', (x,y,0.5), 0.045, 1.0, M('brass'))
            sphere('queue_top', (x,y,1.03), (0.075,0.075,0.075), M('brass'))
            cyl('queue_base', (x,y,0.04), 0.19, 0.07, M('brass'))
    for x in (-1.5,1.5):
        for y0,y1 in [(0.8,3.6),(3.6,6.4)]:
            # sagging rope as 3 segments
            pts=[(x,y0,0.95),(x,(y0+y1)/2,0.78),(x,y1,0.95)]
            for a,b in zip(pts,pts[1:]):
                mid=((a[0]+b[0])/2,(a[1]+b[1])/2,(a[2]+b[2])/2); d=Vector(b)-Vector(a)
                ob=cyl('rope',mid,0.035,d.length,M('fabric',color=(0.55,0.08,0.12)),verts=12)
                ob.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    # plants
    plant((-6.2,-2.2,0),1.15); plant((6.2,-2.0,0),1.0); plant((-6.2,9.8,0),1.05); plant((6.2,10.0,0),1.2)
    # wall clock back-left, security cameras
    cyl('clock', (-4.6,11.35,4.1), 0.55, 0.09, M('paper', color=(0.95,0.93,0.87)), rot=(math.radians(90),0,0))
    torus('clock_rim', (-4.6,11.30,4.1), 0.55, 0.045, M('brass'), rot=(math.radians(90),0,0))
    box('clock_h1', (-4.6,11.28,4.28), (0.045,0.03,0.36), M('painted_metal', color=(0.08,0.08,0.10)))
    box('clock_h2', (-4.42,11.28,4.02), (0.34,0.03,0.045), M('painted_metal', color=(0.08,0.08,0.10)))
    for x,y in [(-6.6,10.6),(6.6,10.6),(-6.6,-1.0)]:
        box('seccam', (x,y,4.9), (0.16,0.42,0.16), M('painted_metal', color=(0.15,0.16,0.18)),
            rot=(math.radians(18),0,math.radians(25 if x<0 else -25)))
        cyl('seccam_lens', (x*0.97,y-0.22,4.82), 0.055, 0.06, M('glass', color=(0.2,0.4,0.7)),
            rot=(math.radians(90),0,0))
        sphere('seccam_led', (x,y-0.1,5.02), (0.025,0.025,0.025), M('emissive_warm', color=(1,0.15,0.1), emission=3))
    # doors + corridor opening right-back, signs
    for x in (-5.8,5.8):
        box('door', (x,11.38,1.25), (1.15,0.12,2.5), M('wood', color=(0.34,0.19,0.10)), bevel=0.03)
        box('door_glass', (x,11.30,1.75), (0.7,0.06,1.0), M('glass'))
        sphere('door_knob', (x+0.42,11.28,1.15), (0.055,0.055,0.055), M('brass'))
    box('corridor_dark', (6.9,9.2,1.5), (0.25,2.4,3.0), M('painted_metal', color=(0.10,0.09,0.09)))
    box('corridor_light', (6.78,9.2,2.75), (0.06,1.8,0.12), M('emissive_warm', emission=2))
    text_ob('CUSTOMER SERVICE', (-4.6,11.32,3.15), 0.30, M('brass'))
    text_ob('VAULT', (0,11.30,4.55), 0.52, M('brass'))
    # detailed vault entrance center-back
    box('vault_frame', (0,11.25,2.1), (4.4,0.5,4.2), M('steel', color=(0.38,0.42,0.48)), bevel=0.06)
    cyl('vault_door', (0,11.05,2.05), 1.62, 0.42, M('steel', color=(0.58,0.60,0.63)), rot=(math.radians(90),0,0), verts=48)
    torus('vault_ring1', (0,10.82,2.05), 1.38, 0.09, M('brass'), rot=(math.radians(90),0,0))
    torus('vault_ring2', (0,10.84,2.05), 1.02, 0.06, M('steel', color=(0.42,0.45,0.50)), rot=(math.radians(90),0,0))
    for a in range(0,360,30):
        x=math.cos(math.radians(a))*1.50; z=2.05+math.sin(math.radians(a))*1.50
        cyl('vault_bolt', (x,10.80,z), 0.085, 0.16, M('brass'), rot=(math.radians(90),0,0), verts=6)
    torus('vault_wheel', (0,10.72,2.05), 0.52, 0.055, M('brass'), rot=(math.radians(90),0,0))
    for a in range(0,360,60):
        box('wheel_spoke', (math.cos(math.radians(a))*0.26,10.72,2.05+math.sin(math.radians(a))*0.26),
            (0.55,0.07,0.07), M('brass'), rot=(0,math.radians(-a),0))
    cyl('wheel_hub', (0,10.70,2.05), 0.14, 0.18, M('brass'), rot=(math.radians(90),0,0))
    for dz in (-1.15,1.15):  # hinges
        box('hinge', (1.95,11.0,2.05+dz), (0.35,0.35,0.55), M('steel', color=(0.35,0.38,0.43)), bevel=0.04)
        cyl('hinge_pin', (1.95,10.95,2.05+dz), 0.09, 0.7, M('brass'))
    light('vault_glow', (0,9.6,3.4), 150, (1.0,0.76,0.45), 0.8)
    camera((3.1,-6.8,3.1), (-0.2,6.5,1.7), lens=27)

# ================= VAULT =================
def shelf_unit(x, y, flip):
    # 3D shelving: uprights, boards with thickness, brackets, contents
    for dy in (-1.35,1.35):
        box('shelf_upright', (x,y+dy,1.75), (0.55,0.09,3.5), M('steel', color=(0.30,0.34,0.40)), bevel=0.02)
    box('shelf_back', (x+flip*0.28,y,1.75), (0.06,2.8,3.5), M('painted_metal', color=(0.16,0.19,0.24)))
    for i,z in enumerate((0.35,1.25,2.15,3.05)):
        box('shelf_board', (x,y,z), (0.62,2.85,0.09), M('wood', color=(0.40,0.24,0.13)), bevel=0.02)
        for dy in (-1.2,0,1.2):
            box('bracket', (x+flip*0.22,y+dy,z-0.16), (0.30,0.06,0.26), M('steel', color=(0.4,0.43,0.48)))
        # contents vary per shelf
        if i % 2 == 0:
            gold_bar((x,y-0.75,z+0.16), 0.95); gold_bar((x,y-0.72,z+0.40), 0.9, rotz=0.06)
            cash_stack((x,y+0.55,z+0.08), 1.0)
            box('metal_box', (x,y+1.12,z+0.28), (0.48,0.5,0.48), M('steel', color=(0.36,0.40,0.46)), bevel=0.03)
            box('box_label', (x-flip*0.26,y+1.12,z+0.30), (0.03,0.26,0.12), M('brass'))
        else:
            cash_stack((x,y-0.85,z+0.08), 1.05, band=(0.10,0.30,0.55))
            cash_stack((x,y-0.15,z+0.08), 0.92)
            gold_bar((x,y+0.75,z+0.16), 1.0, rotz=-0.05); gold_bar((x,y+0.78,z+0.40), 0.92, rotz=0.04)
            gold_bar((x,y+0.74,z+0.63), 0.85)

def build_vault():
    bg.inputs[0].default_value = (0.07,0.06,0.05,1); bg.inputs[1].default_value = 0.4
    box('floor', (0,3.5,-0.06), (14,15,0.12), M('stone_tile', color=(0.46,0.43,0.39), scale=0.85))
    box('ceiling', (0,3.5,5.4), (14,15,0.25), M('concrete', color=(0.36,0.34,0.32)))
    box('back_wall', (0,8.6,2.7), (14,0.4,5.4), M('concrete', color=(0.55,0.48,0.40)))
    box('left_wall', (-6.4,3.5,2.7), (0.4,15,5.4), M('concrete', color=(0.50,0.44,0.37)))
    box('right_wall', (6.4,3.5,2.7), (0.4,15,5.4), M('concrete', color=(0.50,0.44,0.37)))
    for x in (-3.5,3.5):
        box('ceil_beam', (x,3.5,5.15), (0.4,13,0.3), M('steel', color=(0.32,0.35,0.40)))
    # preserved hero vault door
    box('vault_frame', (0,8.25,2.45), (5.6,0.6,4.9), M('steel', color=(0.30,0.36,0.46)), bevel=0.08)
    cyl('vault_door', (0,7.95,2.4), 2.05, 0.5, M('steel', color=(0.60,0.62,0.65)), rot=(math.radians(90),0,0), verts=64)
    torus('ring_outer', (0,7.66,2.4), 1.78, 0.11, M('brass'), rot=(math.radians(90),0,0))
    torus('ring_mid', (0,7.68,2.4), 1.34, 0.07, M('steel', color=(0.44,0.47,0.52)), rot=(math.radians(90),0,0))
    torus('ring_inner', (0,7.66,2.4), 0.92, 0.06, M('brass'), rot=(math.radians(90),0,0))
    for a in range(0,360,24):
        x=math.cos(math.radians(a))*1.92; z=2.4+math.sin(math.radians(a))*1.92
        cyl('bolt', (x,7.62,z), 0.10, 0.18, M('brass'), rot=(math.radians(90),0,0), verts=6)
    torus('wheel', (0,7.55,2.4), 0.58, 0.06, M('brass'), rot=(math.radians(90),0,0))
    for a in range(0,360,60):
        box('spoke', (math.cos(math.radians(a))*0.29,7.55,2.4+math.sin(math.radians(a))*0.29),
            (0.62,0.08,0.08), M('brass'), rot=(0,math.radians(-a),0))
    cyl('hub', (0,7.52,2.4), 0.16, 0.2, M('brass'), rot=(math.radians(90),0,0))
    for dz in (-1.45,1.45):
        box('hinge', (2.45,7.9,2.4+dz), (0.45,0.45,0.7), M('steel', color=(0.33,0.37,0.43)), bevel=0.05)
        cyl('hinge_pin', (2.45,7.82,2.4+dz), 0.11, 0.9, M('brass'))
    # shelves both sides (3D)
    shelf_unit(-4.15, 4.9, -1); shelf_unit(4.15, 4.9, 1)
    shelf_unit(-4.45, 0.9, -1); shelf_unit(4.45, 0.9, 1)
    # table right-foreground with gold + cash (character reaches here)
    tx,ty = 2.05,0.55
    box('table_top', (tx,ty,1.02), (2.3,1.15,0.11), M('wood', color=(0.38,0.22,0.12)), bevel=0.03)
    box('table_edge', (tx,ty-0.55,0.94), (2.3,0.07,0.16), M('wood', color=(0.28,0.15,0.08)))
    for dx,dy in [(-1.02,-0.45),(1.02,-0.45),(-1.02,0.45),(1.02,0.45)]:
        box('table_leg', (tx+dx,ty+dy,0.48), (0.13,0.13,0.96), M('wood', color=(0.26,0.14,0.07)), bevel=0.02)
    box('table_shelf', (tx,ty,0.28), (2.0,0.9,0.06), M('wood', color=(0.30,0.17,0.09)))
    gold_bar((tx-0.55,ty+0.1,1.20),1.15)
    if os.environ.get('MOVABLE_GOLD', '1') != '0':  # movable top bar (hand target); MOVABLE_GOLD=0 = clean plate
        gold_bar((tx-0.52,ty+0.08,1.47),1.05,rotz=0.05)
    gold_bar((tx+0.45,ty-0.15,1.20),1.1,rotz=-0.04); gold_bar((tx+0.48,ty-0.12,1.46),1.0)
    cash_stack((tx+0.15,ty+0.35,1.10),1.1)
    cash_stack((tx-0.4,ty,0.34),1.0,band=(0.10,0.35,0.20))
    # floor gold/cash left foreground
    gold_bar((-3.4,-0.6,0.14),1.2,rotz=0.3); gold_bar((-2.7,-0.9,0.14),1.1,rotz=-0.15)
    cash_stack((-3.9,0.4,0.02),1.15)
    # hanging lamp + soft warm light, subtle dust near lamp only
    cyl('lamp_rod', (0,3.2,4.95), 0.03, 0.9, M('steel', color=(0.25,0.27,0.30)))
    cone('lamp_shade', (0,3.2,4.42), 0.55, 0.16, 0.42, M('painted_metal', color=(0.16,0.17,0.19)))
    sphere('bulb', (0,3.2,4.22), (0.20,0.20,0.20), M('emissive_warm', emission=5))
    light('key', (0,3.0,4.0), 700, (1.0,0.72,0.40), 0.9)
    light('fill', (-3.5,-2.5,3.2), 130, (0.85,0.80,0.75), 1.6)
    light('rim', (3.8,6.5,3.6), 200, (1.0,0.80,0.52), 0.7)
    for i in range(26):
        a=R.uniform(0,math.tau); rr=R.uniform(0.15,0.85)
        sphere('dust', (math.cos(a)*rr, 3.2+math.sin(a)*rr*0.7, R.uniform(3.3,4.15)),
               (0.012,0.012,0.012), M('emissive_warm', emission=1.6))
    camera((0.6,-8.6,3.0), (-0.1,4.0,1.75), lens=25)

# ================= EXTERIOR =================
def car(loc, rotz, color):
    c,s = math.cos(rotz), math.sin(rotz)
    def L(dx,dy,dz): return (loc[0]+dx*c-dy*s, loc[1]+dx*s+dy*c, loc[2]+dz)
    body = M('painted_metal', color=color, roughness=0.32)
    box('car_body', L(0,0,0.52), (3.9,1.75,0.62), body, rot=(0,0,rotz), bevel=0.16)
    box('car_hood', L(1.55,0,0.72), (1.0,1.6,0.30), body, rot=(0,0,rotz), bevel=0.12)
    box('car_cabin', L(-0.25,0,1.08), (2.0,1.58,0.58), body, rot=(0,0,rotz), bevel=0.18)
    box('car_glass', L(-0.25,0,1.10), (1.86,1.62,0.42), M('glass', color=(0.35,0.55,0.75), roughness=0.12), rot=(0,0,rotz), bevel=0.14)
    box('car_pillar', L(-0.25,0,1.10), (0.12,1.64,0.44), body, rot=(0,0,rotz))
    for dx,dy in [(-1.3,-0.82),(1.3,-0.82),(-1.3,0.82),(1.3,0.82)]:
        cyl('wheel', L(dx,dy,0.36), 0.36, 0.24, M('painted_metal', color=(0.05,0.05,0.06)),
            rot=(math.radians(90),0,rotz), verts=24)
        cyl('hubcap', L(dx,dy*1.06,0.36), 0.17, 0.26, M('steel'), rot=(math.radians(90),0,rotz), verts=20)
    for dy in (-0.58,0.58):
        sphere('headlight', L(2.02,dy,0.62), (0.10,0.16,0.13), M('emissive_warm', emission=2.6))
        sphere('taillight', L(-1.98,dy,0.66), (0.07,0.15,0.11), M('emissive_warm', color=(1,0.12,0.08), emission=2.0))
    box('bumper_f', L(2.0,0,0.34), (0.22,1.8,0.22), M('steel', color=(0.45,0.48,0.52)), rot=(0,0,rotz), bevel=0.06)
    box('bumper_r', L(-2.0,0,0.34), (0.22,1.8,0.22), M('steel', color=(0.45,0.48,0.52)), rot=(0,0,rotz), bevel=0.06)
    for dy in (-0.92,0.92):
        box('mirror', L(0.72,dy,1.05), (0.10,0.16,0.20), body, rot=(0,0,rotz), bevel=0.03)

def building(x,y,w,d,h,color,seed,sign=None,shop=False):
    rnd=random.Random(seed)
    box('building', (x,y,h/2), (w,d,h), M('brick' if seed%2 else 'concrete', color=color, scale=2.2), bevel=0.05)
    box('roof', (x,y,h+0.18), (w+0.35,d+0.35,0.36), M('concrete', color=(0.25,0.24,0.26)))
    front_y = y-d/2
    cols=max(2,int(w//1.5)); rows=max(2,int(h//1.7))
    for r in range(rows):
        for ci in range(cols):
            wx=x-w/2+(ci+0.5)*(w/cols); wz=1.1+r*1.7
            if wz>h-0.7: continue
            lit=rnd.random()<0.58
            box('win', (wx,front_y-0.04,wz), (0.82,0.08,1.12),
                M('emissive_warm', emission=1.7) if lit else M('glass', color=(0.16,0.26,0.42)))
            box('win_sill', (wx,front_y-0.08,wz-0.62), (0.98,0.14,0.09), M('concrete', color=(0.6,0.58,0.55)))
    if shop:
        box('shop_glass', (x,front_y-0.10,1.05), (w*0.78,0.12,1.9), M('emissive_warm', emission=1.9))
        for i in range(4):
            box('shop_mullion', (x-w*0.39+i*w*0.26,front_y-0.17,1.05), (0.09,0.06,1.95), M('wood', color=(0.2,0.12,0.07)))
        box('awning', (x,front_y-0.55,2.25), (w*0.86,1.05,0.09), M('fabric', color=(0.55,0.12,0.14)),
            rot=(math.radians(-18),0,0))
    if sign:
        box('sign_board', (x,front_y-0.14,2.72 if shop else h-0.55), (min(w*0.8,3.4),0.10,0.55),
            M('painted_metal', color=(0.10,0.12,0.20)))
        text_ob(sign, (x,front_y-0.22,2.72 if shop else h-0.55), 0.34, M('emissive_warm', emission=1.6))

def street_tree(x,y,s=1.0):
    cyl('trunk', (x,y,0.9*s), 0.11*s, 1.8*s, M('wood', color=(0.28,0.17,0.10)))
    for dx,dy,dz,r in [(0,0,2.5,1.05),(-0.7,0.2,2.1,0.75),(0.7,-0.15,2.2,0.8),(0.1,0.4,3.1,0.7)]:
        sphere('canopy', (x+dx*s,y+dy*s,dz*s), (r*s,r*s,r*0.88*s),
               M('grass', color=(0.05+R.uniform(0,0.04),0.19,0.09)))
    cyl('tree_grate', (x,y,0.03), 0.55*s, 0.05, M('steel', color=(0.3,0.32,0.35)))

def street_lamp(x,y):
    cyl('lamp_pole', (x,y,2.1), 0.07, 4.2, M('painted_metal', color=(0.10,0.12,0.15)))
    cyl('lamp_base', (x,y,0.25), 0.18, 0.5, M('painted_metal', color=(0.12,0.14,0.17)))
    cone('lamp_cap', (x,y,4.45), 0.42, 0.12, 0.34, M('painted_metal', color=(0.10,0.12,0.15)))
    sphere('lamp_globe', (x,y,4.22), (0.24,0.24,0.28), M('emissive_warm', emission=4.5))
    light('street_pt', (x,y,4.1), 320, (1.0,0.72,0.38), 0.6)

def build_exterior():
    bg.inputs[0].default_value = (0.035,0.06,0.13,1); bg.inputs[1].default_value = 0.85
    # moon + stars feel via emissive spheres far
    sphere('moon', (16,42,24), (2.2,2.2,2.2), M('emissive_cool', color=(0.92,0.94,1.0), emission=2.2))
    for i in range(70):
        sphere('star', (R.uniform(-34,34),R.uniform(34,48),R.uniform(13,30)), (0.07,0.07,0.07),
               M('emissive_cool', emission=2.5))
    # ground: road foreground, sidewalk, curb
    box('road', (0,-6.5,-0.06), (44,11,0.12), M('asphalt'))
    box('sidewalk', (0,0.6,0.07), (44,3.4,0.26), M('concrete', color=(0.46,0.45,0.44), scale=3))
    box('curb', (0,-1.18,0.10), (44,0.28,0.32), M('concrete', color=(0.58,0.57,0.55)))
    for i in range(9):  # road dashes
        box('dash', (-14+i*3.5,-5.6,0.015), (1.7,0.24,0.03), M('paper', color=(0.88,0.85,0.72)))
    for x in (-8.5,3.5,10.5):  # drain covers
        cyl('drain', (x,-1.75,0.02), 0.42, 0.04, M('steel', color=(0.28,0.30,0.33)), verts=24)
        for k in range(4):
            box('drain_slot', (x-0.24+k*0.16,-1.75,0.045), (0.07,0.55,0.02), M('painted_metal', color=(0.08,0.09,0.10)))
    # BANK hero building (front + side visible from angled camera)
    bx,by = 1.2,6.4
    box('bank_body', (bx,by,3.4), (10.5,6.5,6.8), M('concrete', color=(0.72,0.64,0.54), scale=2.4), bevel=0.06)
    box('bank_side_trim', (bx+5.28,by,3.4), (0.12,6.5,6.8), M('concrete', color=(0.62,0.54,0.45)))
    for i in range(3):  # stepped pediment
        box('pediment', (bx,by-2.6+i*0.55,7.05+i*0.55), (9.6-i*2.2,1.6,0.55), M('concrete', color=(0.76,0.68,0.57)))
    sphere('bank_orb', (bx,by-1.2,9.15), (0.55,0.55,0.55), M('gold'))
    box('bank_cornice', (bx,by-3.35,6.35), (10.9,0.5,0.42), M('concrete', color=(0.78,0.70,0.59)))
    text_ob('BANK', (bx,by-3.68,5.62), 0.95, M('gold'))
    for dx in (-3.9,-1.95,1.95,3.9):  # columns
        cyl('bank_col', (bx+dx,by-3.75,2.9), 0.42, 5.0, M('marble', color=(0.84,0.80,0.73)))
        cyl('bank_col_base', (bx+dx,by-3.75,0.35), 0.56, 0.7, M('brass'))
        box('bank_col_cap', (bx+dx,by-3.75,5.52), (1.05,1.05,0.32), M('concrete', color=(0.78,0.70,0.59)))
    # entrance + steps
    box('bank_door_frame', (bx,by-3.30,1.75), (2.5,0.35,3.5), M('wood', color=(0.36,0.20,0.11)), bevel=0.04)
    box('bank_door_glass', (bx-0.58,by-3.50,1.85), (1.0,0.10,2.9), M('emissive_warm', emission=1.6))
    box('bank_door_glass2', (bx+0.58,by-3.50,1.85), (1.0,0.10,2.9), M('emissive_warm', emission=1.6))
    for i in range(3):
        box('step', (bx,by-4.15-i*0.42,0.42-i*0.15), (4.6-i*0.3,0.85,0.30-i*0.05), M('concrete', color=(0.62,0.60,0.57)))
    # bank windows front + side
    for dx in (-4.4,4.4):
        box('bank_win', (bx+dx,by-3.30,2.5), (1.7,0.14,2.7), M('emissive_warm', emission=2.0))
        box('bank_win_mull_v', (bx+dx,by-3.40,2.5), (0.09,0.08,2.7), M('wood', color=(0.25,0.15,0.09)))
        box('bank_win_mull_h', (bx+dx,by-3.40,2.5), (1.7,0.08,0.09), M('wood', color=(0.25,0.15,0.09)))
        box('bank_win_sill', (bx+dx,by-3.42,1.08), (1.95,0.22,0.14), M('concrete', color=(0.7,0.66,0.6)))
    for dy in (-1.6,1.2):
        box('bank_side_win', (bx+5.30,by+dy,2.9), (0.14,1.5,2.3), M('emissive_warm', emission=1.7))
        box('bank_side_mull', (bx+5.40,by+dy,2.9), (0.08,0.09,2.3), M('wood', color=(0.25,0.15,0.09)))
    light('bank_glow', (bx,by-5.2,3.2), 650, (1.0,0.70,0.38), 1.4)
    # neighbouring buildings + shops (asymmetric)
    building(-7.6,6.8,5.2,6.0,11.5,(0.30,0.24,0.30),3,sign='CAFE',shop=True)
    building(-12.6,7.6,4.6,6.4,15.0,(0.22,0.24,0.36),5)
    building(9.8,6.6,5.6,6.2,9.0,(0.38,0.28,0.22),8,sign='BOOKS',shop=True)
    building(15.2,8.0,5.0,7.0,13.5,(0.26,0.28,0.40),11)
    building(-17.5,9.0,5.4,7.0,17.0,(0.20,0.22,0.34),13)
    building(20.5,9.5,5.6,7.4,16.0,(0.24,0.25,0.36),17)
    # distant skyline silhouettes
    for i,x in enumerate(range(-26,30,6)):
        h=13+R.uniform(0,11)
        box('skyline', (x+R.uniform(-1,1),24+R.uniform(0,6),h/2), (4.6,5,h),
            M('concrete', color=(0.10,0.13,0.24)))
    # street furniture
    street_lamp(-5.6,-0.7); street_lamp(7.8,-0.7); street_lamp(-13.5,-0.7)
    street_tree(-4.2,1.15,0.95); street_tree(6.4,1.2,1.05); street_tree(12.6,1.1,0.9); street_tree(-10.8,1.15,1.0)
    for x in (-6.8,5.2):
        box('bench_seat', (x,1.55,0.52), (2.1,0.55,0.10), M('wood', color=(0.40,0.24,0.13)), bevel=0.03)
        box('bench_back', (x,1.86,0.92), (2.1,0.09,0.55), M('wood', color=(0.36,0.21,0.11)), bevel=0.03)
        for dx in (-0.9,0.9):
            box('bench_leg', (x+dx,1.55,0.26), (0.10,0.5,0.52), M('steel', color=(0.3,0.32,0.35)))
    # parked cars along curb (detailed 3D, not center)
    car((-8.6,-2.9,0), 0.03, (0.14,0.28,0.55))
    car((10.8,-3.0,0), math.pi-0.04, (0.55,0.13,0.13))
    car((16.8,-2.9,0), 0.02, (0.16,0.42,0.38))
    # cool moonlight + warm practicals already placed
    sun = light('moonlight', (-14,-6,20), 0.55, (0.62,0.74,1.0), kind='SUN')
    sun.rotation_euler = (math.radians(48), math.radians(-18), math.radians(-32))
    light('cool_fill', (-6,-9,5), 160, (0.55,0.68,1.0), 2.5)
    camera((-9.2,-15.5,4.3), (1.9,4.8,2.5), lens=26)

{'interior': build_interior, 'vault': build_vault, 'exterior': build_exterior}[SCENE]()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
os.makedirs(os.path.dirname(BLEND), exist_ok=True)
scene.render.filepath = OUT
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.render.render(write_still=True)
print('RENDERED', SCENE, OUT, W, H, 'samples', SAMPLES, 'objects', len(bpy.data.objects))
