"""Character sheets: comparison / turnaround / expression (Phase 1.5)."""
import cairo, math, os
from engine.character import draw_character as draw_v1
from engine.character_v2 import draw_character_v2

GENT = dict(costume='gentleman_suit', hat='top_hat', moustache=True, lighting='neutral')
GENT_V1 = dict(costume='vintage_vest', hat='top_hat', moustache=True, mouth='toothy_grin')
BIZ = dict(costume='navy_suit', hat='suit_hair', lighting='neutral')

def _bg(ctx,w,h,top=(0.93,0.91,0.87),bot=(0.78,0.76,0.72)):
    g=cairo.LinearGradient(0,0,0,h);g.add_color_stop_rgb(0,*top);g.add_color_stop_rgb(1,*bot)
    ctx.set_source(g);ctx.rectangle(0,0,w,h);ctx.fill()
    ctx.set_source_rgba(0,0,0,0.16);ctx.rectangle(0,h*0.86,w,h*0.14);ctx.fill()
def _label(ctx,text,x,y,size=34,col=(0.12,0.11,0.12)):
    ctx.select_font_face('Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD);ctx.set_font_size(size)
    ctx.set_source_rgb(*col);ext=ctx.text_extents(text);ctx.move_to(x-ext.width/2,y);ctx.show_text(text)
def _save(surf,path):
    os.makedirs(os.path.dirname(path),exist_ok=True);surf.write_to_png(path);return path

def comparison(path):
    w,h=1440,1080;surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(surf);_bg(ctx,w,h)
    ctx.set_source_rgba(0,0,0,0.25);ctx.set_line_width(3);ctx.move_to(w/2,40);ctx.line_to(w/2,h-40);ctx.stroke()
    draw_v1(ctx,w*0.25,h*0.88,760,dict(GENT_V1),t=0.3)
    draw_character_v2(ctx,w*0.75,h*0.88,760,dict(GENT,expression='neutral'),t=0.3)
    _label(ctx,'V1  (previous)',w*0.25,70);_label(ctx,'V2  (Phase 1.5)',w*0.75,70)
    return _save(surf,path)

def turnaround(path):
    views=[('front','Front'),('three_quarter_left','3/4 Left'),('three_quarter_right','3/4 Right'),
           ('profile_left','Profile Left'),('profile_right','Profile Right'),('back','Back')]
    w,h=2160,1080;surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(surf);_bg(ctx,w,h)
    for i,(view,label) in enumerate(views):
        x=w*(i+0.5)/6
        draw_character_v2(ctx,x,h*0.88,700,dict(GENT,view=view,expression='neutral',
                          look_x=(-0.6 if 'left' in view else 0.6 if 'right' in view else 0)),t=0.3)
        _label(ctx,label,x,h-36,32)
    _label(ctx,'Gentleman - Turnaround V2',w/2,64,40)
    return _save(surf,path)

def expression_sheet(path):
    exprs=['neutral','happy','suspicious','angry','shocked','scared','sad','thinking','confused','laughing','worried','talking']
    cols,rows=4,3;cw,ch=540,620;w,h=cols*cw,rows*ch+90
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(surf);_bg(ctx,w,h)
    _label(ctx,'Gentleman - Expressions V2',w/2,60,42)
    for i,e in enumerate(exprs):
        x=cw*((i%cols)+0.5);y0=90+ch*(i//cols)
        cfg=dict(GENT,expression=e,look_x=0.7 if e=='suspicious' else -0.6 if e=='thinking' else 0,
                 look_y=-0.5 if e=='thinking' else 0.3 if e=='sad' else 0,
                 hand_on_chin=(e=='thinking'))
        draw_character_v2(ctx,x,y0+ch*0.86,470,cfg,t=0.3)
        _label(ctx,e.capitalize(),x,y0+ch-18,34)
    return _save(surf,path)

def turnaround_biz(path):
    views=[('front','Front'),('three_quarter_left','3/4 Left'),('three_quarter_right','3/4 Right'),
           ('profile_left','Profile Left'),('profile_right','Profile Right'),('back','Back')]
    w,h=2160,1080;surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(surf);_bg(ctx,w,h)
    for i,(view,label) in enumerate(views):
        x=w*(i+0.5)/6
        draw_character_v2(ctx,x,h*0.88,700,dict(BIZ,view=view,expression='neutral',
                          look_x=(-0.6 if 'left' in view else 0.6 if 'right' in view else 0)),t=0.3)
        _label(ctx,label,x,h-36,32)
    _label(ctx,'Businessman - Turnaround V3 Rig',w/2,64,40)
    return _save(surf,path)

def expression_sheet_biz(path):
    exprs=['neutral','happy','suspicious','angry','shocked','scared','sad','thinking','confused','laughing','worried','talking']
    cols,rows=4,3;cw,ch=540,620;w,h=cols*cw,rows*ch+90
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);ctx=cairo.Context(surf);_bg(ctx,w,h)
    _label(ctx,'Businessman - Expressions V3 Rig',w/2,60,42)
    for i,e in enumerate(exprs):
        x=cw*((i%cols)+0.5);y0=90+ch*(i//cols)
        cfg=dict(BIZ,expression=e,look_x=0.7 if e=='suspicious' else -0.6 if e=='thinking' else 0,
                 look_y=-0.5 if e=='thinking' else 0.3 if e=='sad' else 0,hand_on_chin=(e=='thinking'))
        draw_character_v2(ctx,x,y0+ch*0.86,470,cfg,t=0.3)
        _label(ctx,e.capitalize(),x,y0+ch-18,34)
    return _save(surf,path)
