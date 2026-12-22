"""Phase 1.5 scene compositing: cached Blender plate + Character V2 + light overlays."""
import cairo, math, os
from engine.character_v2 import draw_character_v2

W,H = 720,1280
GENT = dict(costume='gentleman_suit', hat='top_hat', moustache=True)
BIZ = dict(costume='navy_suit', hat='suit_hair')

def _plate(ctx,path,zoom=1.0):
    img=cairo.ImageSurface.create_from_png(path)
    ctx.save();ctx.translate(W/2,H/2);ctx.scale(zoom*W/img.get_width(),zoom*H/img.get_height())
    ctx.translate(-img.get_width()/2,-img.get_height()/2);ctx.set_source_surface(img,0,0);ctx.paint();ctx.restore()
def _glow(ctx,x,y,r,c,a):
    g=cairo.RadialGradient(x,y,2,x,y,r);g.add_color_stop_rgba(0,c[0],c[1],c[2],a);g.add_color_stop_rgba(1,c[0],c[1],c[2],0)
    ctx.set_source(g);ctx.arc(x,y,r,0,math.tau);ctx.fill()
def _vignette(ctx,a=0.30):
    g=cairo.RadialGradient(W/2,H*0.46,H*0.30,W/2,H*0.5,H*0.80)
    g.add_color_stop_rgba(0,0,0,0,0);g.add_color_stop_rgba(1,0,0,0,a)
    ctx.set_source(g);ctx.rectangle(0,0,W,H);ctx.fill()
def _save(surf,path):
    os.makedirs(os.path.dirname(path),exist_ok=True);surf.write_to_png(path);return path

def interior(plate_path,out):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);ctx=cairo.Context(surf);_plate(ctx,plate_path)
    _glow(ctx,W*0.5,H*0.30,420,(1,0.74,0.40),0.14)
    draw_character_v2(ctx,W*0.38,H*0.945,470,dict(GENT,action='walk',view='three_quarter_right',
                      expression='neutral',look_x=0.7,lighting='lobby_warm'),t=0.42)
    draw_character_v2(ctx,W*0.65,H*0.945,455,dict(BIZ,action='walk',view='three_quarter_left',
                      expression='happy',look_x=-0.6,prop='briefcase',prop_side=1,lighting='lobby_warm'),t=0.18)
    _glow(ctx,W*0.5,H*0.55,520,(1,0.76,0.44),0.08);_vignette(ctx,0.24)
    return _save(surf,out)

def vault(plate_path,out,hand=(0.762,0.598)):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);ctx=cairo.Context(surf);_plate(ctx,plate_path,zoom=1.38)
    _glow(ctx,W*0.5,H*0.16,360,(1,0.72,0.36),0.20)   # soft falloff, no triangular beam
    draw_character_v2(ctx,W*0.40,H*0.95,540,dict(GENT,action='reach',view='three_quarter_right',
                      expression='curious',look_x=1.0,look_y=0.55,lean=0.12,knee_bend=0.4,
                      reach_side=1,hand_target=(W*hand[0],H*hand[1]),lighting='vault_warm'),t=0.3)
    _glow(ctx,W*0.5,H*0.42,560,(1,0.72,0.38),0.09);_vignette(ctx,0.30)
    return _save(surf,out)

def exterior(plate_path,out):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);ctx=cairo.Context(surf);_plate(ctx,plate_path)
    _glow(ctx,W*0.52,H*0.36,430,(1,0.68,0.32),0.15)
    draw_character_v2(ctx,W*0.36,H*0.94,500,dict(GENT,action='idle',view='three_quarter_right',
                      expression='happy',look_x=0.6,prop='lantern',prop_side=-1,lighting='night_cool'),t=0.3)
    draw_character_v2(ctx,W*0.66,H*0.94,485,dict(BIZ,action='idle',view='three_quarter_left',
                      expression='neutral',look_x=-0.6,prop='briefcase',prop_side=1,lighting='night_cool'),t=0.55)
    ctx.set_source_rgba(0.05,0.10,0.30,0.06);ctx.rectangle(0,0,W,H);ctx.fill()  # cool night match
    _vignette(ctx,0.30)
    return _save(surf,out)

# --- Phase 1.6 layered vault: clean plate + separate movable gold + masks ---
from engine.character_v2 import draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
import json

def _mask(path, draw_fn):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);ctx=cairo.Context(surf)
    ctx.set_source_rgba(1,1,1,1);draw_fn(ctx);_save(surf,path);return path

def vault_layered(clean_plate,out,mask_dir=None,gold_center=(0.778,0.610),grip=True):
    """Hand palm behind gold, fingers in front; table foreground occludes base.
    Movable gold is NOT in clean_plate, so it can animate without duplicates."""
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);ctx=cairo.Context(surf)
    _plate(ctx,clean_plate,zoom=1.38)
    _glow(ctx,W*0.5,H*0.16,360,(1,0.72,0.36),0.20)
    gx,gy=W*gold_center[0],H*gold_center[1]
    hand=(gx-42,gy-10)
    info=draw_character_v2(ctx,W*0.455,H*0.95,540,dict(GENT,action='grip',view='three_quarter_right',
        expression='curious',gaze_target=(gx,gy),lean=0.10,knee_bend=0.35,
        torso_rotation=0.12,weight_shift=0.45,reach_side=1,hand_target=hand,
        lighting='vault_warm'),t=0.3)
    actual_hand=info['hands'][1]
    # separate movable gold layer
    draw_gold_bar(ctx,gx,gy,118,LIGHT_PRESETS['vault_warm'],angle=-0.03)
    if grip:
        draw_grip_fingers(ctx,(actual_hand[0]+16,actual_hand[1]+4),540,LIGHT_PRESETS['vault_warm'],angle=0.10)
    # foreground table front extracted from clean plate (occlusion layer)
    img=cairo.ImageSurface.create_from_png(clean_plate)
    ctx.save();ctx.move_to(W*0.63,H*0.625);ctx.line_to(W,H*0.625);ctx.line_to(W,H*0.72);ctx.line_to(W*0.63,H*0.72);ctx.close_path();ctx.clip()
    ctx.translate(W/2,H/2);ctx.scale(1.38*W/img.get_width(),1.38*H/img.get_height());ctx.translate(-img.get_width()/2,-img.get_height()/2)
    ctx.set_source_surface(img,0,0);ctx.paint();ctx.restore()
    _glow(ctx,W*0.5,H*0.42,560,(1,0.72,0.38),0.09);_vignette(ctx,0.30)
    _save(surf,out)
    masks={}
    if mask_dir:
        os.makedirs(mask_dir,exist_ok=True)
        masks['table_fg']=_mask(os.path.join(mask_dir,'mask_table_fg.png'),
            lambda c:(c.rectangle(W*0.63,H*0.625,W*0.37,H*0.095),c.fill()))
        masks['gold_movable']=_mask(os.path.join(mask_dir,'mask_gold_movable.png'),
            lambda c:(c.save(),c.translate(gx,gy),c.rotate(-0.03),c.rectangle(-59,-25,118,50),c.fill(),c.restore()))
        masks['hand_back']=_mask(os.path.join(mask_dir,'mask_hand_back.png'),
            lambda c:(c.arc(actual_hand[0],actual_hand[1],16,0,math.tau),c.fill()))
        def front(c):
            c.set_source_rgba(1,1,1,1)
            for i in range(4): c.rectangle(actual_hand[0]+2+i*8,actual_hand[1]-8,7,24);c.fill()
        masks['hand_front']=_mask(os.path.join(mask_dir,'mask_hand_front.png'),front)
        meta=dict(clean_plate=clean_plate,gold_center=[gx,gy],hand=list(actual_hand),
                  layer_order=['clean_bg','character_hand_back','gold_movable','hand_front_fingers','table_fg','glow_vignette'],
                  masks=masks,reach=info.get('reach'))
        with open(os.path.join(mask_dir,'vault_layers.json'),'w') as f: json.dump(meta,f,indent=2)
    return out
