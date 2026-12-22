import cairo, math

INK=(0.07,0.06,0.08)
COSTUMES={
 'business_suit':dict(body=(0.10,0.13,0.28),shirt=(0.95,0.95,0.97),tie=(0.75,0.10,0.16),pants=(0.08,0.09,0.18)),
 'vintage_vest':dict(body=(0.42,0.24,0.12),shirt=(0.92,0.84,0.66),tie=None,pants=(0.20,0.14,0.10)),
 'winter_worker':dict(body=(0.85,0.42,0.08),shirt=(0.95,0.75,0.15),tie=None,pants=(0.12,0.16,0.24)),
 'police_uniform':dict(body=(0.08,0.16,0.38),shirt=(0.55,0.72,0.95),tie=(0.05,0.05,0.12),pants=(0.06,0.10,0.26)),
 'security_guard':dict(body=(0.16,0.18,0.20),shirt=(0.75,0.78,0.80),tie=None,pants=(0.10,0.11,0.13)),
 'casual_jacket':dict(body=(0.05,0.48,0.48),shirt=(0.96,0.62,0.18),tie=None,pants=(0.16,0.22,0.42)),
}

def _c(ctx,col,a=1): ctx.set_source_rgba(col[0],col[1],col[2],a)
def _ellipse(ctx,x,y,rx,ry):
    ctx.save(); ctx.translate(x,y); ctx.scale(rx,ry); ctx.arc(0,0,1,0,math.tau); ctx.restore()
def _round_rect(ctx,x,y,w,h,r):
    ctx.new_sub_path(); ctx.arc(x+r,y+r,r,math.pi,1.5*math.pi); ctx.arc(x+w-r,y+r,r,1.5*math.pi,0); ctx.arc(x+w-r,y+h-r,r,0,0.5*math.pi); ctx.arc(x+r,y+h-r,r,0.5*math.pi,math.pi); ctx.close_path()
def _limb(ctx,x1,y1,x2,y2,x3,y3,width):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    _c(ctx,INK); ctx.set_line_width(width); ctx.move_to(x1,y1); ctx.curve_to(x2,y2,x2,y2,x3,y3); ctx.stroke()

def draw_character(ctx,cx,ground_y,height,cfg,t=0.0):
    """Draw original rigged stickman. height in px, ground_y = feet baseline."""
    costume=COSTUMES.get(cfg.get('costume','casual_jacket'),COSTUMES['casual_jacket'])
    action=cfg.get('action','idle'); expr=cfg.get('expression','normal'); mouth=cfg.get('mouth','closed')
    flip=-1 if cfg.get('flip') else 1
    bob=math.sin(t*math.tau*1.6)*height*0.008 if action in ('idle','talk_gesture') else abs(math.sin(t*math.tau*2.2))*height*0.018 if action=='walk' else 0
    lean=0.06 if action=='shock_back' else math.sin(t*math.tau*2.2)*0.035 if action=='walk' else 0
    head_r=height*0.185
    torso_w=height*0.205; torso_h=height*0.34
    hip_y=ground_y-height*0.36+bob
    shoulder_y=hip_y-torso_h*0.88
    head_cy=shoulder_y-head_r*0.92
    head_cx=cx+lean*height*0.25
    # ground shadow
    _c(ctx,(0,0,0),0.42); _ellipse(ctx,cx+cfg.get('shadow_dx',0.03)*height,ground_y+height*0.012,torso_w*1.15,height*0.028); ctx.fill()
    # legs (long thin, animated)
    swing=math.sin(t*math.tau*2.2)*height*0.075 if action=='walk' else height*0.045
    for side in (-1,1):
        foot_x=cx+side*height*0.075+(swing*side if action=='walk' else 0)
        knee_x=cx+side*height*0.055; knee_y=(hip_y+ground_y)/2
        _limb(ctx,cx+side*torso_w*0.22,hip_y,knee_x,knee_y,foot_x,ground_y-height*0.018,height*0.030)
        _c(ctx,INK); _ellipse(ctx,foot_x+flip*height*0.018,ground_y-height*0.012,height*0.045,height*0.020); ctx.fill()
    # torso pill/bean with shading
    tx=head_cx-torso_w/2; ty=shoulder_y-torso_h*0.10
    _round_rect(ctx,tx,ty,torso_w,torso_h,torso_w*0.46); _c(ctx,costume['body']); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.012); ctx.stroke()
    # shaded side + rim
    ctx.save(); _round_rect(ctx,tx,ty,torso_w,torso_h,torso_w*0.46); ctx.clip()
    _c(ctx,(0,0,0),0.22); ctx.rectangle(tx+torso_w*0.62,ty,torso_w*0.38,torso_h); ctx.fill()
    _c(ctx,(1,0.75,0.4),0.20); ctx.rectangle(tx,ty,torso_w*0.16,torso_h); ctx.fill(); ctx.restore()
    # shirt V, lapels, tie, buttons, pocket
    ctx.move_to(head_cx-torso_w*0.24,ty+height*0.015); ctx.line_to(head_cx+torso_w*0.24,ty+height*0.015); ctx.line_to(head_cx,ty+torso_h*0.52); ctx.close_path(); _c(ctx,costume['shirt']); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.008); ctx.stroke()
    if costume.get('tie'):
        ctx.move_to(head_cx-height*0.020,ty+height*0.025); ctx.line_to(head_cx+height*0.020,ty+height*0.025); ctx.line_to(head_cx+height*0.013,ty+torso_h*0.46); ctx.line_to(head_cx,ty+torso_h*0.55); ctx.line_to(head_cx-height*0.013,ty+torso_h*0.46); ctx.close_path(); _c(ctx,costume['tie']); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.006); ctx.stroke()
    for i in range(3):
        _c(ctx,(0.95,0.78,0.25)); ctx.arc(head_cx-torso_w*0.30,ty+torso_h*(0.42+i*0.18),height*0.011,0,math.tau); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.004); ctx.stroke()
    _round_rect(ctx,head_cx+torso_w*0.16,ty+torso_h*0.55,torso_w*0.24,torso_h*0.18,height*0.012); _c(ctx,tuple(c*0.75 for c in costume['body'])); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.006); ctx.stroke()
    if cfg.get('costume')=='police_uniform':
        _c(ctx,(1,0.8,0.2)); ctx.arc(head_cx-torso_w*0.30,ty+torso_h*0.30,height*0.026,0,math.tau); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.005); ctx.stroke()
    # arms by action
    gesture=math.sin(t*math.tau*1.8)*height*0.035
    hands={}
    for side in (-1,1):
        sx=head_cx+side*torso_w*0.48; sy=shoulder_y+height*0.035
        if action=='point' and side==flip: hx,hy=head_cx+side*height*0.34,shoulder_y-height*0.02; ex,ey=head_cx+side*height*0.20,shoulder_y+height*0.07
        elif action=='shock_back': hx,hy=head_cx+side*height*0.30,shoulder_y-height*0.20; ex,ey=head_cx+side*height*0.24,shoulder_y+height*0.02
        elif action=='talk_gesture' and side==flip: hx,hy=head_cx+side*height*0.27,shoulder_y+height*0.10+gesture; ex,ey=head_cx+side*height*0.19,shoulder_y+height*0.20
        elif action=='reach' and side==flip: hx,hy=head_cx+side*height*0.36,hip_y-height*0.06; ex,ey=head_cx+side*height*0.22,shoulder_y+height*0.16
        elif action=='walk': hx,hy=cx+side*height*0.20,hip_y+height*0.02-side*swing*0.5; ex,ey=cx+side*height*0.17,(sy+hy)/2
        else: hx,hy=cx+side*height*0.205,hip_y+height*0.015+gesture*0.3; ex,ey=cx+side*height*0.185,(sy+hy)/2
        hands[side]=(hx,hy); _limb(ctx,sx,sy,ex,ey,hx,hy,height*0.027)
        _c(ctx,(0.98,0.93,0.86)); ctx.arc(hx,hy,height*0.033,0,math.tau); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.008); ctx.stroke()
    # prop in flip hand
    prop=cfg.get('prop')
    if prop:
        hx,hy=hands[flip]
        if prop=='lantern':
            _c(ctx,INK); ctx.set_line_width(height*0.010); ctx.move_to(hx,hy); ctx.line_to(hx,hy+height*0.045); ctx.stroke()
            _round_rect(ctx,hx-height*0.045,hy+height*0.045,height*0.09,height*0.12,height*0.015); _c(ctx,(1,0.68,0.18)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
            _c(ctx,(1,0.9,0.45)); ctx.arc(hx,hy+height*0.105,height*0.026,0,math.tau); ctx.fill()
            g=cairo.RadialGradient(hx,hy+height*0.105,2,hx,hy+height*0.105,height*0.30); g.add_color_stop_rgba(0,1,0.72,0.25,0.34); g.add_color_stop_rgba(1,1,0.72,0.25,0); ctx.set_source(g); ctx.arc(hx,hy+height*0.105,height*0.30,0,math.tau); ctx.fill()
        elif prop=='briefcase':
            _round_rect(ctx,hx-height*0.11,hy+height*0.055,height*0.22,height*0.15,height*0.02); _c(ctx,(0.30,0.16,0.07)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
            _c(ctx,INK); ctx.set_line_width(height*0.012); ctx.move_to(hx-height*0.055,hy+height*0.058); ctx.line_to(hx-height*0.055,hy+height*0.012); ctx.line_to(hx+height*0.055,hy+height*0.012); ctx.line_to(hx+height*0.055,hy+height*0.058); ctx.stroke()
            _c(ctx,(0.95,0.75,0.25)); ctx.rectangle(hx-height*0.025,hy+height*0.12,height*0.05,height*0.035); ctx.fill()
            _c(ctx,(0,0,0),0.25); ctx.rectangle(hx-height*0.11,hy+height*0.115,height*0.22,height*0.012); ctx.fill()
        elif prop=='gold_bar':
            ctx.save(); ctx.translate(hx+flip*height*0.03,hy+height*0.035); ctx.rotate(flip*0.10)
            ctx.move_to(-height*0.085,height*0.035); ctx.line_to(-height*0.060,-height*0.035); ctx.line_to(height*0.060,-height*0.035); ctx.line_to(height*0.085,height*0.035); ctx.close_path(); _c(ctx,(0.98,0.72,0.16)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.008); ctx.stroke()
            _c(ctx,(1,0.92,0.45),0.85); ctx.rectangle(-height*0.055,-height*0.032,height*0.11,height*0.018); ctx.fill(); ctx.restore()
        elif prop=='flashlight':
            ctx.save(); ctx.translate(hx,hy); ctx.rotate(0.5*flip); _round_rect(ctx,-height*0.025,-height*0.02,height*0.13,height*0.05,height*0.012); _c(ctx,(0.15,0.16,0.20)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.007); ctx.stroke(); ctx.restore()
        elif prop=='shovel':
            _c(ctx,(0.42,0.24,0.10)); ctx.set_line_width(height*0.016); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.move_to(hx,hy-height*0.08); ctx.line_to(hx+flip*height*0.05,hy+height*0.22); ctx.stroke()
            _ellipse(ctx,hx+flip*height*0.055,hy+height*0.26,height*0.045,height*0.065); _c(ctx,(0.55,0.60,0.66)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.007); ctx.stroke()
    # head with radial shading + rim light
    grad=cairo.RadialGradient(head_cx-head_r*0.35,head_cy-head_r*0.4,head_r*0.15,head_cx,head_cy,head_r*1.25)
    grad.add_color_stop_rgb(0,1.0,0.99,0.96); grad.add_color_stop_rgb(0.62,0.97,0.93,0.86); grad.add_color_stop_rgb(1,0.78,0.74,0.70)
    ctx.arc(head_cx,head_cy,head_r,0,math.tau); ctx.set_source(grad); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.014); ctx.stroke()
    ctx.save(); ctx.arc(head_cx,head_cy,head_r,0,math.tau); ctx.clip()
    _c(ctx,(1,0.66,0.28),0.28); ctx.set_line_width(height*0.020); ctx.arc(head_cx,head_cy,head_r*0.94,math.pi*0.75,math.pi*1.35); ctx.stroke()
    _c(ctx,(0.35,0.55,1),0.20); ctx.arc(head_cx,head_cy,head_r*0.94,-0.5,0.45); ctx.stroke(); ctx.restore()
    # hair / hats
    hat=cfg.get('hat','suit_hair')
    if hat=='suit_hair':
        ctx.arc(head_cx,head_cy-head_r*0.10,head_r*0.98,math.pi*1.02,math.pi*1.98); ctx.curve_to(head_cx+head_r*0.55,head_cy-head_r*0.72,head_cx-head_r*0.1,head_cy-head_r*0.58,head_cx-head_r*0.98,head_cy-head_r*0.10); ctx.close_path(); _c(ctx,(0.08,0.07,0.09)); ctx.fill()
        _c(ctx,(1,1,1),0.35); ctx.set_line_width(height*0.008); ctx.move_to(head_cx-head_r*0.55,head_cy-head_r*0.78); ctx.curve_to(head_cx-head_r*0.1,head_cy-head_r*0.95,head_cx+head_r*0.35,head_cy-head_r*0.88,head_cx+head_r*0.62,head_cy-head_r*0.70); ctx.stroke()
    elif hat=='top_hat':
        _ellipse(ctx,head_cx,head_cy-head_r*0.72,head_r*1.18,head_r*0.22); _c(ctx,(0.08,0.08,0.12)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
        _round_rect(ctx,head_cx-head_r*0.72,head_cy-head_r*1.75,head_r*1.44,head_r*1.08,height*0.02); _c(ctx,(0.10,0.10,0.15)); ctx.fill_preserve(); _c(ctx,INK); ctx.stroke()
        _c(ctx,(0.75,0.10,0.16)); ctx.rectangle(head_cx-head_r*0.72,head_cy-head_r*0.95,head_r*1.44,head_r*0.24); ctx.fill()
    elif hat=='police_cap':
        ctx.arc(head_cx,head_cy-head_r*0.28,head_r*0.98,math.pi,0); ctx.close_path(); _c(ctx,(0.07,0.14,0.36)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
        _ellipse(ctx,head_cx,head_cy-head_r*0.28,head_r*1.12,head_r*0.20); _c(ctx,(0.04,0.05,0.10)); ctx.fill()
        _c(ctx,(1,0.8,0.2)); ctx.arc(head_cx,head_cy-head_r*0.62,height*0.024,0,math.tau); ctx.fill()
    elif hat=='beanie':
        ctx.arc(head_cx,head_cy-head_r*0.22,head_r*1.0,math.pi,0); ctx.close_path(); _c(ctx,(0.75,0.16,0.14)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
        _round_rect(ctx,head_cx-head_r,head_cy-head_r*0.38,head_r*2,head_r*0.30,height*0.02); _c(ctx,(0.55,0.08,0.10)); ctx.fill_preserve(); _c(ctx,INK); ctx.stroke()
        _c(ctx,(0.97,0.94,0.88)); ctx.arc(head_cx,head_cy-head_r*1.24,height*0.038,0,math.tau); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.006); ctx.stroke()
    elif hat=='cowboy_hat':
        _ellipse(ctx,head_cx,head_cy-head_r*0.62,head_r*1.42,head_r*0.30); _c(ctx,(0.42,0.24,0.10)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
        ctx.arc(head_cx,head_cy-head_r*0.62,head_r*0.78,math.pi,0); ctx.close_path(); _c(ctx,(0.52,0.31,0.14)); ctx.fill_preserve(); _c(ctx,INK); ctx.stroke()
    # eyebrows
    brow_y=head_cy-head_r*0.28; angry=expr=='angry'; shocked=expr in ('shock','shock_o')
    for side in (-1,1):
        lift=-head_r*0.13 if shocked else head_r*0.05 if angry else 0
        _c(ctx,INK); ctx.set_line_width(height*0.020); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(head_cx+side*head_r*0.58,brow_y+lift+(head_r*0.13 if angry and side<0 else 0))
        ctx.curve_to(head_cx+side*head_r*0.38,brow_y+lift-head_r*0.08,head_cx+side*head_r*0.22,brow_y+lift-(head_r*0.10 if angry else 0),head_cx+side*head_r*0.10,brow_y+lift+(head_r*0.12 if angry else 0)); ctx.stroke()
    # eyes + blink
    blink=(t%2.7)>2.58
    for side in (-1,1):
        ex=head_cx+side*head_r*0.34+cfg.get('look_x',0)*head_r*0.10; ey=head_cy-head_r*0.02+cfg.get('look_y',0)*head_r*0.08
        if blink or expr=='squint':
            _c(ctx,INK); ctx.set_line_width(height*0.013); ctx.move_to(ex-head_r*0.15,ey); ctx.curve_to(ex-head_r*0.05,ey+head_r*0.07,ex+head_r*0.05,ey+head_r*0.07,ex+head_r*0.15,ey); ctx.stroke()
        elif shocked:
            _ellipse(ctx,ex,ey,head_r*0.20,head_r*0.26); _c(ctx,(1,1,1)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
            _c(ctx,INK); ctx.arc(ex,ey+head_r*0.03,head_r*0.075,0,math.tau); ctx.fill()
            _c(ctx,(1,1,1)); ctx.arc(ex-head_r*0.025,ey-head_r*0.01,head_r*0.028,0,math.tau); ctx.fill()
        else:
            _c(ctx,INK); _ellipse(ctx,ex,ey,head_r*0.105,head_r*0.16); ctx.fill()
            _c(ctx,(1,1,1)); ctx.arc(ex-head_r*0.035,ey-head_r*0.055,head_r*0.035,0,math.tau); ctx.fill()
    # nose + moustache/stubble
    _c(ctx,(0.55,0.42,0.34)); ctx.set_line_width(height*0.008); ctx.move_to(head_cx+head_r*0.03,head_cy+head_r*0.10); ctx.curve_to(head_cx+head_r*0.12,head_cy+head_r*0.24,head_cx+head_r*0.02,head_cy+head_r*0.30,head_cx-head_r*0.05,head_cy+head_r*0.29); ctx.stroke()
    if cfg.get('blush'):
        for side in (-1,1): _c(ctx,(0.95,0.45,0.40),0.30); _ellipse(ctx,head_cx+side*head_r*0.58,head_cy+head_r*0.34,head_r*0.18,head_r*0.10); ctx.fill()
    if cfg.get('moustache'):
        for side in (-1,1):
            ctx.move_to(head_cx,head_cy+head_r*0.40); ctx.curve_to(head_cx+side*head_r*0.28,head_cy+head_r*0.30,head_cx+side*head_r*0.48,head_cy+head_r*0.42,head_cx+side*head_r*0.40,head_cy+head_r*0.54); ctx.curve_to(head_cx+side*head_r*0.20,head_cy+head_r*0.52,head_cx+side*head_r*0.08,head_cy+head_r*0.50,head_cx,head_cy+head_r*0.46); ctx.close_path(); _c(ctx,(0.10,0.08,0.07)); ctx.fill()
    # mouth visemes
    my=head_cy+head_r*0.52
    if mouth=='shock_o' or expr=='shock_o':
        _ellipse(ctx,head_cx,my+head_r*0.08,head_r*0.19,head_r*0.27); _c(ctx,(0.28,0.05,0.07)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.010); ctx.stroke()
        _ellipse(ctx,head_cx,my+head_r*0.22,head_r*0.11,head_r*0.09); _c(ctx,(0.92,0.38,0.42)); ctx.fill()
    elif mouth=='talk_open':
        _ellipse(ctx,head_cx,my+head_r*0.05,head_r*0.30,head_r*0.22); _c(ctx,(0.30,0.06,0.08)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.009); ctx.stroke()
        _ellipse(ctx,head_cx,my+head_r*0.16,head_r*0.18,head_r*0.09); _c(ctx,(0.92,0.38,0.42)); ctx.fill()
        _c(ctx,(1,1,1)); ctx.rectangle(head_cx-head_r*0.24,my-head_r*0.15,head_r*0.48,head_r*0.11); ctx.fill()
    elif mouth=='talk_small':
        _ellipse(ctx,head_cx,my,head_r*0.20,head_r*0.10); _c(ctx,(0.30,0.06,0.08)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.008); ctx.stroke()
    elif mouth=='toothy_grin':
        ctx.move_to(head_cx-head_r*0.42,my-head_r*0.08); ctx.curve_to(head_cx-head_r*0.2,my+head_r*0.34,head_cx+head_r*0.2,my+head_r*0.34,head_cx+head_r*0.42,my-head_r*0.08); ctx.curve_to(head_cx+head_r*0.15,my+head_r*0.10,head_cx-head_r*0.15,my+head_r*0.10,head_cx-head_r*0.42,my-head_r*0.08); ctx.close_path(); _c(ctx,(1,1,1)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(height*0.010); ctx.stroke()
        _c(ctx,INK); ctx.set_line_width(height*0.005)
        for dx in (-0.21,0,0.21): ctx.move_to(head_cx+head_r*dx,my); ctx.line_to(head_cx+head_r*dx,my+head_r*0.20); ctx.stroke()
    else:
        _c(ctx,INK); ctx.set_line_width(height*0.012); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(head_cx-head_r*0.24,my); ctx.curve_to(head_cx-head_r*0.08,my+head_r*0.13,head_cx+head_r*0.08,my+head_r*0.13,head_cx+head_r*0.24,my); ctx.stroke()
    return dict(head=(head_cx,head_cy,head_r),hands=hands)
