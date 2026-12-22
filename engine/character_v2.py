"""Cinematic Stickman Studio - Character Engine V2 (Phase 1.5).
Reusable, configurable 2D vector character (pycairo) designed to sit inside
detailed Blender plates: environment lighting response, 6 dedicated views,
12 expressions, detailed clothing, thinner curved limbs, holding hand poses.
Identity preserved from V1: gentleman (top hat, moustache, brown suit) and
businessman (navy suit, red tie). No external assets.
"""
import cairo, math

INK = (0.07, 0.06, 0.08)
COSTUMES = {
    'gentleman_suit': dict(body=(0.40,0.23,0.12), dark=(0.27,0.15,0.08), waistcoat=(0.55,0.36,0.18),
                           shirt=(0.96,0.93,0.86), tie=None, pants=(0.18,0.12,0.09), shoe=(0.10,0.07,0.05)),
    'navy_suit': dict(body=(0.10,0.14,0.30), dark=(0.06,0.09,0.20), waistcoat=(0.13,0.18,0.36),
                      shirt=(0.97,0.97,0.98), tie=(0.72,0.10,0.16), pants=(0.07,0.09,0.19), shoe=(0.05,0.05,0.07)),
    'vintage_vest': dict(body=(0.40,0.23,0.12), dark=(0.27,0.15,0.08), waistcoat=(0.55,0.36,0.18),
                         shirt=(0.96,0.93,0.86), tie=None, pants=(0.18,0.12,0.09), shoe=(0.10,0.07,0.05)),
    'business_suit': dict(body=(0.10,0.14,0.30), dark=(0.06,0.09,0.20), waistcoat=(0.13,0.18,0.36),
                          shirt=(0.97,0.97,0.98), tie=(0.72,0.10,0.16), pants=(0.07,0.09,0.19), shoe=(0.05,0.05,0.07)),
}
# expression: brow_lift, brow_angle(inner down +), eye_scale, lid(0 open..1 closed), mouth, look default
EXPRESSIONS = {
    'neutral':    dict(brow_lift=0.00, brow_angle=0.0,  eye=1.0,  lid=0.05, mouth='relaxed'),
    'happy':      dict(brow_lift=0.05, brow_angle=-0.2, eye=0.9,  lid=0.25, mouth='smile'),
    'suspicious': dict(brow_lift=-0.04,brow_angle=0.5,  eye=0.8,  lid=0.55, mouth='flat'),
    'angry':      dict(brow_lift=-0.08,brow_angle=1.0,  eye=0.85, lid=0.35, mouth='angry'),
    'shocked':    dict(brow_lift=0.16, brow_angle=-0.4, eye=1.55, lid=0.0,  mouth='shock_o'),
    'scared':     dict(brow_lift=0.12, brow_angle=-0.7, eye=1.35, lid=0.0,  mouth='wavy'),
    'sad':        dict(brow_lift=0.06, brow_angle=-0.8, eye=0.9,  lid=0.4,  mouth='sad'),
    'thinking':   dict(brow_lift=0.02, brow_angle=0.35, eye=0.9,  lid=0.3,  mouth='flat'),
    'confused':   dict(brow_lift=0.08, brow_angle=0.2,  eye=1.0,  lid=0.15, mouth='wavy'),
    'laughing':   dict(brow_lift=0.08, brow_angle=-0.3, eye=0.7,  lid=0.85, mouth='laugh'),
    'worried':    dict(brow_lift=0.10, brow_angle=-0.6, eye=1.1,  lid=0.1,  mouth='concerned'),
    'talking':    dict(brow_lift=0.03, brow_angle=-0.1, eye=1.0,  lid=0.05, mouth='talk_open'),
    'curious':    dict(brow_lift=0.09, brow_angle=-0.25,eye=1.12, lid=0.0,  mouth='small_o'),
    'normal':     dict(brow_lift=0.00, brow_angle=0.0,  eye=1.0,  lid=0.05, mouth='relaxed'),
    'shock':      dict(brow_lift=0.16, brow_angle=-0.4, eye=1.55, lid=0.0,  mouth='shock_o'),
}
VIEWS = {'front':0.0,'three_quarter_left':-0.55,'three_quarter_right':0.55,
         'profile_left':-1.0,'profile_right':1.0,'back':2.0}
LIGHT_PRESETS = {
    'vault_warm':   dict(key_dir=0.25, key_color=(1.0,0.72,0.38), ambient=(0.98,0.86,0.70), intensity=0.55, rim=(1.0,0.75,0.42), shadow_alpha=0.5, shadow_dx=0.05, brightness=0.97),
    'lobby_warm':   dict(key_dir=-0.3, key_color=(1.0,0.80,0.52), ambient=(0.99,0.90,0.78), intensity=0.45, rim=(1.0,0.82,0.55), shadow_alpha=0.42, shadow_dx=-0.04, brightness=0.95),
    'night_cool':   dict(key_dir=-0.7, key_color=(1.0,0.70,0.34), ambient=(0.62,0.72,0.95), intensity=0.5,  rim=(0.75,0.85,1.0), shadow_alpha=0.55, shadow_dx=0.08, brightness=0.80),
    'neutral':      dict(key_dir=-0.4, key_color=(1.0,0.95,0.88), ambient=(0.97,0.96,0.94), intensity=0.35, rim=(1.0,0.95,0.85), shadow_alpha=0.4, shadow_dx=0.04, brightness=1.0),
}

def _mix(a,b,t): return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def _c(ctx,col,a=1): ctx.set_source_rgba(col[0],col[1],col[2],a)
def _ell(ctx,x,y,rx,ry):
    ctx.save();ctx.translate(x,y);ctx.scale(rx,ry);ctx.arc(0,0,1,0,math.tau);ctx.restore()
def _rr(ctx,x,y,w,h,r):
    ctx.new_sub_path();ctx.arc(x+r,y+r,r,math.pi,1.5*math.pi);ctx.arc(x+w-r,y+r,r,1.5*math.pi,0)
    ctx.arc(x+w-r,y+h-r,r,0,0.5*math.pi);ctx.arc(x+r,y+h-r,r,0.5*math.pi,math.pi);ctx.close_path()
def _poly(ctx,pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.close_path()
def _limb(ctx,p0,p1,p2,width,col=INK):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND);ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    _c(ctx,col);ctx.set_line_width(width);ctx.move_to(*p0);ctx.curve_to(p1[0],p1[1],p1[0],p1[1],p2[0],p2[1]);ctx.stroke()

def _draw_arm(ctx,H,limb_w,sleeve,light,shoulder,elbow,hand,depth=1.0):
    """Sleeve-to-forearm joint with zero gap at any bend angle.

    The black forearm is one continuous polyline whose pivot is anchored
    INSIDE the sleeve (back along the upper arm from the elbow), drawn
    first; the brown sleeve is then drawn over its proximal part as a
    shoulder->elbow->cuff polyline with round joins, so the forearm
    emerges from inside the cuff cap. No curve corner-cutting, so the
    joint can never detach or leave a notch on the outer bend.
    """
    sx,sy = shoulder; ex,ey = elbow; hx,hy = hand
    uvx,uvy = ex-sx,ey-sy; uvl=max(1e-6,math.hypot(uvx,uvy)); uux,uuy=uvx/uvl,uvy/uvl
    fvx,fvy = hx-ex,hy-ey; fvl=max(1e-6,math.hypot(fvx,fvy)); fux,fuy=fvx/fvl,fvy/fvl
    anchor = (ex-uux*H*0.050, ey-uuy*H*0.050)   # pivot inside the sleeve
    cuff_end = (ex+fux*H*0.034, ey+fuy*H*0.034) # sleeve covers forearm root
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # 1) continuous black forearm, anchored inside sleeve, under it
    _c(ctx,INK); ctx.set_line_width(limb_w*depth)
    ctx.move_to(*anchor); ctx.line_to(ex,ey); ctx.line_to(hx,hy); ctx.stroke()
    # 2) brown sleeve over the forearm root, round join at the elbow
    _c(ctx,sleeve); ctx.set_line_width(limb_w*1.80*depth)
    ctx.move_to(sx,sy); ctx.line_to(ex,ey); ctx.line_to(*cuff_end); ctx.stroke()
    _c(ctx,sleeve); _ell(ctx,sx,sy,limb_w*1.55*depth,limb_w*1.85*depth); ctx.fill()
    _c(ctx,sleeve); _ell(ctx,ex,ey,limb_w*1.02*depth,limb_w*1.02*depth); ctx.fill()
    # cuff band across the sleeve mouth so the forearm reads as exiting it
    cb = (cuff_end[0]-fux*H*0.006, cuff_end[1]-fuy*H*0.006)
    _c(ctx,_mix(sleeve,INK,0.38)); ctx.set_line_width(H*0.010*depth)
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.move_to(cb[0]-fuy*limb_w*0.94*depth,cb[1]+fux*limb_w*0.94*depth)
    ctx.line_to(cb[0]+fuy*limb_w*0.94*depth,cb[1]-fux*limb_w*0.94*depth); ctx.stroke()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # sleeve highlight
    _c(ctx,_mix(sleeve,(1,1,1),0.18),0.55); ctx.set_line_width(H*0.005)
    ctx.move_to(sx+light['key_dir']*H*0.008,sy-H*0.018)
    ctx.line_to(ex+light['key_dir']*H*0.006,ey-H*0.012); ctx.stroke()

# Fixed reusable proportions (fractions of character height). These never
# stretch by pose/view; IK clamps targets instead.
PROPORTIONS = dict(head_r=0.172, torso_w=0.228, torso_h=0.335,
                   upper_arm=0.150, forearm=0.140, thigh=0.172, shin=0.168,
                   hip_h=0.360, shoe_h=0.026)

def two_bone_ik(root, target, len1, len2, bend=1, pole=None):
    """Return (joint, clamped_end). Fixed lengths, reach limit.
    pole: optional point the joint bends toward (elbow down/out, knee
    forward) so a forward reach never bends the elbow upward."""
    dx, dy = target[0]-root[0], target[1]-root[1]
    dist = max(1e-6, math.hypot(dx, dy))
    max_d = (len1+len2)*0.995; min_d = abs(len1-len2)*1.05+1e-4
    d = min(max(dist, min_d), max_d)
    ux, uy = dx/dist, dy/dist
    end = (root[0]+ux*d, root[1]+uy*d)
    a = (len1*len1-len2*len2+d*d)/(2*d)
    h = math.sqrt(max(0.0, len1*len1-a*a))
    if pole is not None:
        # choose the joint side closer to the pole point
        cand = [(root[0]+ux*a-b*uy*h, root[1]+uy*a+b*ux*h) for b in (1,-1)]
        joint = min(cand, key=lambda j: (j[0]-pole[0])**2+(j[1]-pole[1])**2)
    else:
        joint = (root[0]+ux*a-bend*uy*h, root[1]+uy*a+bend*ux*h)
    return joint, end

# parametric mouths for gradual expression blending: open 0..1, curve -1..1
MOUTH_PARAMS = {
    'relaxed':(0.0,0.15),'smile':(0.08,0.85),'flat':(0.0,0.0),'sad':(0.05,-0.8),
    'concerned':(0.05,-0.65),'angry':(0.18,-0.5),'wavy':(0.10,-0.15),
    'small_o':(0.38,0.0),'shock_o':(1.0,0.0),'talk_open':(0.62,0.25),
    'talk_small':(0.32,0.2),'laugh':(0.85,0.8),
}

def blend_expression(name_from, name_to, t):
    """Interpolate brow/eye/lid/mouth params; no abrupt expression switch."""
    t = max(0.0, min(1.0, t)); t = t*t*(3-2*t)
    a = EXPRESSIONS.get(name_from, EXPRESSIONS['neutral'])
    b = EXPRESSIONS.get(name_to, EXPRESSIONS['neutral'])
    out = {k: a[k]+(b[k]-a[k])*t for k in ('brow_lift','brow_angle','eye','lid')}
    ma = MOUTH_PARAMS.get(a['mouth'], (0.0,0.0)); mb = MOUTH_PARAMS.get(b['mouth'], (0.0,0.0))
    out['mouth'] = 'blend'
    out['mouth_open'] = ma[0]+(mb[0]-ma[0])*t
    out['mouth_curve'] = ma[1]+(mb[1]-ma[1])*t
    out['blend_t'] = t
    return out

def solve_reach(root, target, height, facing=1):
    """Natural lean/reposition needed before IK clamps a distant target."""
    max_d = (PROPORTIONS['upper_arm']+PROPORTIONS['forearm'])*height*0.995
    dist = math.hypot(target[0]-root[0], target[1]-root[1])
    excess = max(0.0, dist-max_d)
    lean = min(0.20, excess/(height*1.15)) if excess else 0.0
    shift = min(height*0.16, max(0.0, excess-height*0.10))*facing
    return dict(excess=excess, lean=lean, shift_x=shift, max_reach=max_d)

def draw_grip_fingers(ctx, hand, height, light=None, angle=0.0, depth=1.0):
    """Foreground fingers drawn AFTER a held object (front occlusion layer)."""
    light = light or LIGHT_PRESETS['neutral']; hx, hy = hand; hr = height*0.034*depth
    skin = _lit((0.98,0.93,0.85), light)
    ctx.save(); ctx.translate(hx,hy); ctx.rotate(angle)
    for i in range(4):
        x = -hr*0.72+i*hr*0.48; y = -hr*0.18+abs(i-1.5)*hr*0.10
        _c(ctx,skin); _rr(ctx,x,y,hr*0.42,hr*1.05,hr*0.20); ctx.fill_preserve()
        _c(ctx,INK); ctx.set_line_width(height*0.0055); ctx.stroke()
        _c(ctx,light['rim'],0.45); ctx.set_line_width(height*0.004)
        ctx.move_to(x+hr*0.10,y+hr*0.12); ctx.line_to(x+hr*0.10,y+hr*0.72); ctx.stroke()
    # thumb wraps the near side
    _c(ctx,skin); _ell(ctx,hr*0.82,hr*0.28,hr*0.34,hr*0.62); ctx.fill_preserve()
    _c(ctx,INK); ctx.set_line_width(height*0.0055); ctx.stroke()
    ctx.restore()

def _lit(col, light, warm_side=True):
    """Ambient tint + key warmth; identity colours kept, environment shifts them."""
    amb = light['ambient']; inten = light['intensity']
    out = tuple(min(1.0, col[i]*(0.72+0.28*amb[i]*1.6)*light.get('brightness',1.0)) for i in range(3))
    if warm_side: out = _mix(out, light['key_color'], 0.10*inten*2)
    return out

def _shade_overlay(ctx, light, x, y, w, h):
    """Directional gradient: warm key side -> cool shadow side (light wrap)."""
    kd = light['key_dir']; inten = light['intensity']
    g = cairo.LinearGradient(x+w*(0.5-kd*0.5), y, x+w*(0.5+kd*0.5), y+h*0.25)
    kc = light['key_color']
    g.add_color_stop_rgba(0, kc[0],kc[1],kc[2], 0.30*inten)
    g.add_color_stop_rgba(0.45, kc[0],kc[1],kc[2], 0.0)
    g.add_color_stop_rgba(1, 0.10,0.14,0.30, 0.34*inten)   # cool shadow tone
    ctx.set_source(g); ctx.rectangle(x,y,w,h); ctx.fill()

def draw_character_v2(ctx, cx, ground_y, height, cfg=None, t=0.0):
    cfg = cfg or {}
    H = float(height)
    costume = COSTUMES.get(cfg.get('costume','gentleman_suit'), COSTUMES['gentleman_suit'])
    if cfg.get('expr_from') and cfg.get('expr_to'):
        expr = blend_expression(cfg['expr_from'], cfg['expr_to'], cfg.get('expr_blend',0.0))
    else:
        expr = EXPRESSIONS.get(cfg.get('expression','neutral'), EXPRESSIONS['neutral'])
    mouth_kind = cfg.get('mouth') or expr['mouth']
    if mouth_kind == 'closed': mouth_kind = 'relaxed'
    if mouth_kind == 'toothy_grin': mouth_kind = 'smile'
    view = cfg.get('view','front'); yaw = VIEWS.get(view, 0.0)
    back = (view == 'back'); profile = abs(yaw) >= 1.0 and not back
    facing = 1 if yaw >= 0 else -1
    if cfg.get('flip') and view == 'front': facing = -1
    light = dict(LIGHT_PRESETS.get(cfg.get('lighting','neutral'), LIGHT_PRESETS['neutral']))
    light.update(cfg.get('light') or {})
    action = cfg.get('action','idle')
    limb_w = H*0.019*cfg.get('limb_thickness',1.0)      # ~27% thinner than V1 (0.027)
    head_scale = cfg.get('head_scale',1.0)
    head_r = H*PROPORTIONS['head_r']*head_scale
    torso_w = H*PROPORTIONS['torso_w']*(0.72 if profile else 0.88 if abs(yaw)>0.3 and not back else 1.0)
    torso_h = H*PROPORTIONS['torso_h']
    lean = cfg.get('lean', 0.10 if action=='reach' else 0.05 if action=='walk' else 0.0)*facing
    # Distant interaction: move/lean the whole body, never stretch the arm.
    reach_info = None
    if cfg.get('hand_target') and action in ('reach','grip'):
        approx_root = (cx+facing*torso_w*0.46, ground_y-H*0.66)
        reach_info = solve_reach(approx_root, cfg['hand_target'], H, facing)
        if cfg.get('auto_reposition', True):
            cx += reach_info['shift_x']
            lean += reach_info['lean']*facing
    weight_shift = cfg.get('weight_shift', 0.35 if action in ('reach','grip') else 0.0)*facing
    torso_rotation = cfg.get('torso_rotation', 0.10 if action in ('reach','grip') else 0.0)*facing
    bob = math.sin(t*math.tau*1.6)*H*0.006 if action in ('idle','talk_gesture') else \
          abs(math.sin(t*math.tau*2.2))*H*0.016 if action=='walk' else 0
    breathe = math.sin(t*math.tau*0.9)*H*0.004
    knee_bend = cfg.get('knee_bend', 0.35 if action in ('reach','grip') else 0.0)
    hip_y = ground_y - H*PROPORTIONS['hip_h'] + bob + knee_bend*H*0.012 + cfg.get('body_dip',0.0) + cfg.get('hip_dy',0.0)
    hip_cx = cx + cfg.get('hip_shift',0.0)          # hips move with weight transfer
    waist_lean = cfg.get('waist_lean', lean*0.55)   # chest leans from the waist, hips stay
    chest_cx = hip_cx + waist_lean*H*0.42 + weight_shift*H*0.014
    shoulder_y = hip_y - torso_h*0.90 + breathe
    head_cx = chest_cx + lean*H*0.16 + yaw*head_r*0.10
    head_cy = shoulder_y - head_r*0.94
    tilt = cfg.get('head_tilt', 0.10 if action=='reach' else 0.0)*facing

    # --- contact + directional cast shadow: sole sits ON ground_y ---
    _c(ctx,(0.02,0.02,0.05), light['shadow_alpha']*0.55)
    shadow_x = cfg.get('shadow_anchor_x', cx)  # anchor to planted foot: no shadow slide
    _ell(ctx, shadow_x+light['shadow_dx']*H*1.8, ground_y+H*0.006, torso_w*1.38, H*0.018); ctx.fill()
    _c(ctx,(0.02,0.02,0.05), light['shadow_alpha']*0.85)
    _ell(ctx, shadow_x, ground_y+H*0.002, torso_w*0.98, H*0.014); ctx.fill()

    # --- legs: fixed-length two-bone IK, ankle locked into shoe, sole contact ---
    swing = math.sin(t*math.tau*2.2)*H*0.075 if action=='walk' else 0
    leg_spread = H*(0.055 if profile else 0.072)
    feet = {}; leg_joints = {}
    for i,side in enumerate((-1,1)):
        depth = 0.82 if (profile and side!=facing) else 1.0
        # weight-bearing foot plants under shifted hips; other foot braces
        foot_x = cx + side*leg_spread + weight_shift*H*0.020 + (swing*side if action=='walk' else facing*knee_bend*H*0.025*(1 if side>0 else -0.4))
        if profile: foot_x = cx + facing*(H*0.10 if side==facing else -H*0.085) + (swing if action=='walk' else 0)
        hip_x = hip_cx + side*torso_w*0.20
        hip_y_side = hip_y + side*cfg.get('hip_tilt',0.0)*H*0.035
        ankle = (foot_x, ground_y-H*PROPORTIONS['shoe_h'])
        ft = (cfg.get('foot_targets') or {}).get(side)
        if ft: foot_x, ankle = ft[0], (ft[0], ft[1]-H*PROPORTIONS['shoe_h'])  # world-locked plant / arc lift
        knee, ankle = two_bone_ik((hip_x,hip_y_side), ankle,
                                  H*PROPORTIONS['thigh'], H*PROPORTIONS['shin'],
                                  pole=(hip_x+facing*H*0.30, hip_y_side+H*0.22))
        leg_joints[side] = dict(hip=(hip_x,hip_y_side), knee=knee, ankle=ankle)
        leg_col = _lit(costume['pants'],light) if depth==1 else _mix(_lit(costume['pants'],light),INK,0.45)
        _limb(ctx,(hip_x,hip_y_side),knee,knee, limb_w*1.10*depth, leg_col)
        _limb(ctx,knee,ankle,ankle, limb_w*0.96*depth, leg_col)
        # trouser cuff band (not a joint circle) + sock/ankle bridge into shoe
        _c(ctx,_mix(leg_col,INK,0.25)); ctx.set_line_width(limb_w*1.18*depth); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.move_to(ankle[0]-H*0.012,ankle[1]-H*0.010); ctx.line_to(ankle[0]+H*0.012,ankle[1]-H*0.010); ctx.stroke()
        toe = facing if (profile or abs(yaw)>0.3) else (1 if side>0 else -1)*0.45+0.55*facing
        if toe == 0: toe = facing
        sx, sy = ankle[0], ankle[1]+H*PROPORTIONS['shoe_h']
        # shoe sole exactly at ground_y; heel cup wraps ankle
        pts=[(sx-H*0.024,sy-H*0.006),(sx-H*0.020,sy-H*0.030),(sx+H*0.010,sy-H*0.034),
             (sx+toe*H*0.052,sy-H*0.018),(sx+toe*H*0.066,sy-H*0.006),(sx+toe*H*0.062,sy),
             (sx-H*0.026,sy)]
        _poly(ctx,pts); _c(ctx,_lit(costume['shoe'],light)); ctx.fill_preserve()
        _c(ctx,INK); ctx.set_line_width(H*0.007); ctx.stroke()
        _c(ctx,light['rim'],0.35); ctx.set_line_width(H*0.005)
        ctx.move_to(sx-H*0.010,sy-H*0.027); ctx.line_to(sx+toe*H*0.040,sy-H*0.014); ctx.stroke()
        lift_h=max(0.0,ground_y-sy)
        _c(ctx,(0,0,0),light['shadow_alpha']*0.9*max(0.35,1-lift_h/(H*0.09)))
        _ell(ctx,sx+toe*H*0.018,ground_y+H*0.001,H*0.052*(1-lift_h/(H*0.35)),H*0.007); ctx.fill()
        feet[side]=(foot_x,sy)

    # --- torso: tapered jacket; shear pivots at the waist (hip line) so the
    # chest leans while hips/feet stay planted ---
    ctx.save()
    shear_k = (chest_cx-hip_cx)/max(1.0,(hip_y-shoulder_y))
    ctx.transform(cairo.Matrix(1,0,-shear_k,1,shear_k*hip_y,0))
    tx = hip_cx - torso_w/2 + torso_rotation*H*0.035; ty = shoulder_y - torso_h*0.12
    # organic tapered torso path
    ctx.move_to(tx+torso_w*0.10,ty)
    ctx.curve_to(tx-torso_w*0.04,ty+torso_h*0.35, tx+torso_w*0.02,ty+torso_h*0.78, tx+torso_w*0.16,ty+torso_h*0.97)
    ctx.curve_to(tx+torso_w*0.38,ty+torso_h*1.04, tx+torso_w*0.62,ty+torso_h*1.04, tx+torso_w*0.84,ty+torso_h*0.97)
    ctx.curve_to(tx+torso_w*0.98,ty+torso_h*0.78, tx+torso_w*1.04,ty+torso_h*0.35, tx+torso_w*0.90,ty)
    ctx.curve_to(tx+torso_w*0.66,ty-torso_h*0.05, tx+torso_w*0.34,ty-torso_h*0.05, tx+torso_w*0.10,ty)
    ctx.close_path()
    body_col = _lit(costume['body'],light)
    g=cairo.LinearGradient(tx,ty,tx+torso_w,ty+torso_h)
    g.add_color_stop_rgb(0,*_mix(body_col,(1,1,1),0.14)); g.add_color_stop_rgb(0.55,*body_col)
    g.add_color_stop_rgb(1,*_mix(body_col,INK,0.30))
    ctx.set_source(g); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.010); ctx.stroke()
    ctx.save(); ctx.clip()
    _shade_overlay(ctx, light, tx, ty, torso_w, torso_h*1.05)
    # fabric wrinkles / seams
    _c(ctx,INK,0.20); ctx.set_line_width(H*0.005)
    for fx,fy in [(0.18,0.55),(0.82,0.5),(0.25,0.8)]:
        ctx.move_to(tx+torso_w*fx,ty+torso_h*fy)
        ctx.curve_to(tx+torso_w*(fx+0.05),ty+torso_h*(fy+0.1),tx+torso_w*(fx-0.03),ty+torso_h*(fy+0.18),tx+torso_w*fx,ty+torso_h*(fy+0.26)); ctx.stroke()
    ctx.restore()

    cx_t = tx+torso_w/2 + yaw*torso_w*0.10  # sheared space: chest lands at chest_cx
    if not back and not profile:
        # waistcoat panel
        _poly(ctx,[(cx_t-torso_w*0.30,ty+torso_h*0.06),(cx_t+torso_w*0.30,ty+torso_h*0.06),
                   (cx_t+torso_w*0.20,ty+torso_h*0.92),(cx_t-torso_w*0.20,ty+torso_h*0.92)])
        _c(ctx,_lit(costume['waistcoat'],light)); ctx.fill()
        # white shirt + collar
        _poly(ctx,[(cx_t-torso_w*0.20,ty+torso_h*0.02),(cx_t+torso_w*0.20,ty+torso_h*0.02),(cx_t,ty+torso_h*0.44)])
        _c(ctx,_lit(costume['shirt'],light)); ctx.fill_preserve(); _c(ctx,INK,0.55); ctx.set_line_width(H*0.005); ctx.stroke()
        for s in (-1,1):  # collar wings
            _poly(ctx,[(cx_t+s*torso_w*0.02,ty+torso_h*0.015),(cx_t+s*torso_w*0.24,ty-torso_h*0.015),(cx_t+s*torso_w*0.17,ty+torso_h*0.13)])
            _c(ctx,_lit(costume['shirt'],light)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.006); ctx.stroke()
        # lapels
        for s in (-1,1):
            _poly(ctx,[(cx_t+s*torso_w*0.20,ty+torso_h*0.03),(cx_t+s*torso_w*0.44,ty+torso_h*0.16),
                       (cx_t+s*torso_w*0.30,ty+torso_h*0.52),(cx_t+s*torso_w*0.10,ty+torso_h*0.30)])
            _c(ctx,_lit(costume['dark'],light)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.006); ctx.stroke()
            _c(ctx,(1,1,1),0.16); ctx.set_line_width(H*0.006)
            ctx.move_to(cx_t+s*torso_w*0.38,ty+torso_h*0.18); ctx.line_to(cx_t+s*torso_w*0.27,ty+torso_h*0.46); ctx.stroke()
        if costume.get('tie'):
            _poly(ctx,[(cx_t-H*0.016,ty+torso_h*0.05),(cx_t+H*0.016,ty+torso_h*0.05),(cx_t+H*0.011,ty+torso_h*0.40),
                       (cx_t,ty+torso_h*0.50),(cx_t-H*0.011,ty+torso_h*0.40)])
            _c(ctx,_lit(costume['tie'],light)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.005); ctx.stroke()
            _c(ctx,(1,1,1),0.25); ctx.set_line_width(H*0.005)
            ctx.move_to(cx_t-H*0.006,ty+torso_h*0.10); ctx.line_to(cx_t-H*0.004,ty+torso_h*0.36); ctx.stroke()
            _rr(ctx,cx_t-H*0.018,ty+torso_h*0.025,H*0.036,H*0.030,H*0.008)
            _c(ctx,_lit(costume['tie'],light)); ctx.fill_preserve(); _c(ctx,INK); ctx.stroke()
        # metallic waistcoat buttons
        for i in range(3):
            by=ty+torso_h*(0.52+i*0.15)
            _c(ctx,(0.92,0.74,0.32)); ctx.arc(cx_t,by,H*0.010,0,math.tau); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.004); ctx.stroke()
            _c(ctx,(1,1,1),0.8); ctx.arc(cx_t-H*0.003,by-H*0.003,H*0.0035,0,math.tau); ctx.fill()
        # breast pocket + handkerchief, lower pockets, seams
        _rr(ctx,cx_t+torso_w*0.30,ty+torso_h*0.34,torso_w*0.20,torso_h*0.055,H*0.006)
        _c(ctx,_lit(costume['dark'],light)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.005); ctx.stroke()
        _poly(ctx,[(cx_t+torso_w*0.34,ty+torso_h*0.34),(cx_t+torso_w*0.40,ty+torso_h*0.285),(cx_t+torso_w*0.46,ty+torso_h*0.34)])
        _c(ctx,(0.96,0.94,0.88)); ctx.fill()
        for s in (-1,1):
            _rr(ctx,cx_t+s*torso_w*0.34-torso_w*0.11,ty+torso_h*0.74,torso_w*0.22,torso_h*0.10,H*0.008)
            _c(ctx,INK,0.35); ctx.set_line_width(H*0.005); ctx.stroke()
        if cfg.get('costume') in ('gentleman_suit','vintage_vest'):
            # pocket-watch chain (gold arc + watch)
            _c(ctx,(0.92,0.74,0.32)); ctx.set_line_width(H*0.007); ctx.set_dash([H*0.008,H*0.006])
            ctx.move_to(cx_t-torso_w*0.05,ty+torso_h*0.60)
            sw=cfg.get('chain_sway',0.0); ctx.curve_to(cx_t+torso_w*0.14+sw,ty+torso_h*0.76+abs(sw)*0.3,cx_t+torso_w*0.30+sw*1.4,ty+torso_h*0.78,cx_t+torso_w*0.36+sw*1.6,ty+torso_h*0.74+abs(sw)*0.2); ctx.stroke(); ctx.set_dash([])
            _c(ctx,(0.92,0.74,0.32)); ctx.arc(cx_t+torso_w*0.37+cfg.get('chain_sway',0.0)*1.6,ty+torso_h*0.77+abs(cfg.get('chain_sway',0.0))*0.2,H*0.020,0,math.tau); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.005); ctx.stroke()
            _c(ctx,(0.97,0.95,0.88)); ctx.arc(cx_t+torso_w*0.37+cfg.get('chain_sway',0.0)*1.6,ty+torso_h*0.77+abs(cfg.get('chain_sway',0.0))*0.2,H*0.013,0,math.tau); ctx.fill()
    elif back:
        _c(ctx,INK,0.30); ctx.set_line_width(H*0.006)
        ctx.move_to(cx_t,ty+torso_h*0.08); ctx.line_to(cx_t,ty+torso_h*0.95); ctx.stroke()  # back seam
        _poly(ctx,[(cx_t-torso_w*0.22,ty),(cx_t+torso_w*0.22,ty),(cx_t+torso_w*0.16,ty+torso_h*0.10),(cx_t-torso_w*0.16,ty+torso_h*0.10)])
        _c(ctx,_lit(costume['dark'],light)); ctx.fill()  # back collar
    else:  # profile: shirt edge + lapel sliver
        _poly(ctx,[(cx_t+facing*torso_w*0.30,ty+torso_h*0.04),(cx_t+facing*torso_w*0.46,ty+torso_h*0.20),(cx_t+facing*torso_w*0.34,ty+torso_h*0.55)])
        _c(ctx,_lit(costume['dark'],light)); ctx.fill()

    ctx.restore()  # end waist shear
    # --- arms: fixed-length two-bone IK, blended shoulder/elbow, no joint circles ---
    gesture = math.sin(t*math.tau*1.8)*H*0.03
    hands = {}; arm_joints = {}
    order = (-facing, facing) if profile else (-1,1)
    for side in order:
        depth = 0.8 if (profile and side!=facing) else 1.0
        sx = chest_cx + side*torso_w*0.44
        sy = shoulder_y + H*0.030 - side*torso_rotation*H*0.055  # rotated shoulder line
        if profile: sx = cx_t + (H*0.01 if side==facing else -H*0.03)
        reach_side = cfg.get('reach_side', facing)
        if action in ('reach','grip') and side==reach_side:
            hx,hy = cfg.get('hand_target',(head_cx+side*H*0.30, hip_y-H*0.05))
        elif action=='point' and side==facing:
            hx,hy = head_cx+side*H*0.285, shoulder_y-H*0.02
        elif action=='walk':
            hx,hy = cx+side*H*0.175, hip_y+H*0.015-side*swing*0.45
        elif action=='talk_gesture' and side==facing:
            hx,hy = head_cx+side*H*0.235, shoulder_y+H*0.13+gesture
        elif cfg.get('hand_on_chin') and side==facing:
            hx,hy = head_cx+facing*head_r*0.55, head_cy+head_r*1.10
        else:
            hx,hy = cx+side*H*0.170, hip_y+H*0.015+gesture*0.25
        if profile and side!=facing: hx,hy = cx-facing*H*0.055, hip_y+H*0.01
        if profile and side==facing and action=='idle': hx = cx+facing*H*0.145
        # elbow bends down/out naturally; IK enforces fixed segment lengths
        bend = -side if side!=0 else 1
        (ex,ey),(hx,hy) = two_bone_ik((sx,sy),(hx,hy),H*PROPORTIONS['upper_arm'],
                                      H*PROPORTIONS['forearm'],
                                      pole=(sx+side*H*0.10, sy+H*0.34))
        hands[side]=(hx,hy); arm_joints[side]=dict(shoulder=(sx,sy),elbow=(ex,ey),hand=(hx,hy))
        sleeve = _lit(costume['body'],light) if depth==1 else _mix(_lit(costume['body'],light),INK,0.4)
        # zero-gap joint: forearm pivot anchored inside sleeve cuff (see _draw_arm)
        _draw_arm(ctx,H,limb_w,sleeve,light,(sx,sy),(ex,ey),(hx,hy),depth)
        vx,vy = hx-ex,hy-ey; vl=max(1e-6,math.hypot(vx,vy)); ux,uy=vx/vl,vy/vl
        cuff=(hx-ux*H*0.030,hy-uy*H*0.030)
        _c(ctx,_lit(costume['shirt'],light)); ctx.set_line_width(H*0.011*depth); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.move_to(cuff[0]-uy*limb_w*0.72,cuff[1]+ux*limb_w*0.72)
        ctx.line_to(cuff[0]+uy*limb_w*0.72,cuff[1]-ux*limb_w*0.72); ctx.stroke()
        holding = bool(cfg.get('prop')) and side==cfg.get('prop_side',facing) or (action in ('reach','grip') and side==reach_side)
        hr = H*0.027*depth
        skin=_lit((0.98,0.93,0.85),light)
        if holding:
            # palm behind object; foreground fingers are a separate layer (draw_grip_fingers)
            _c(ctx,_mix(skin,INK,0.16)); _ell(ctx,hx,hy,hr*1.02,hr*0.88); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.006); ctx.stroke()
            _c(ctx,light['rim'],0.5); ctx.set_line_width(H*0.004)
            ctx.arc(hx,hy,hr*0.82,-2.5,-1.2); ctx.stroke()
        else:
            _c(ctx,skin); _ell(ctx,hx,hy,hr,hr*0.94); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.007); ctx.stroke()
            _c(ctx,light['rim'],0.45); ctx.set_line_width(H*0.004)
            ctx.arc(hx,hy,hr*0.80,-2.6,-1.3); ctx.stroke()
            _c(ctx,INK,0.55); ctx.set_line_width(H*0.004)
            for k in (-0.35,0.0,0.35):
                ctx.move_to(hx+k*hr,hy+hr*0.25); ctx.line_to(hx+k*hr,hy+hr*0.72); ctx.stroke()

    def _redraw_reach_arm_front():
        # Reusable front layer: reaching arm drawn again over torso/head edge
        # with identical IK joints so the reach stays readable, never buried
        # in the jacket. Geometry/lengths unchanged.
        side = cfg.get('reach_side', facing)
        if side not in arm_joints: return
        aj = arm_joints[side]; (sx,sy),(ex,ey),(hx,hy) = aj['shoulder'],aj['elbow'],aj['hand']
        sleeve = _lit(costume['body'],light)
        fvx,fvy = hx-ex,hy-ey; fvl=max(1e-6,math.hypot(fvx,fvy)); fux,fuy=fvx/fvl,fvy/fvl
        _draw_arm(ctx,H,limb_w,sleeve,light,(sx,sy),(ex,ey),(hx,hy),1.0)
        cuff=(hx-fux*H*0.030,hy-fuy*H*0.030)
        _c(ctx,_lit(costume['shirt'],light)); ctx.set_line_width(H*0.011); ctx.set_line_cap(cairo.LINE_CAP_BUTT)
        ctx.move_to(cuff[0]-fuy*limb_w*0.72,cuff[1]+fux*limb_w*0.72)
        ctx.line_to(cuff[0]+fuy*limb_w*0.72,cuff[1]-fux*limb_w*0.72); ctx.stroke()
        hr=H*0.027; skin=_lit((0.98,0.93,0.85),light)
        _c(ctx,_mix(skin,INK,0.16)); _ell(ctx,hx,hy,hr*1.02,hr*0.88); ctx.fill_preserve()
        _c(ctx,INK); ctx.set_line_width(H*0.006); ctx.stroke()

    # --- props ---
    prop = cfg.get('prop'); prop_side = cfg.get('prop_side', facing)
    if prop and prop_side in hands:
        hx,hy = hands[prop_side]
        if prop=='lantern':
            _c(ctx,INK); ctx.set_line_width(H*0.009)
            ctx.move_to(hx,hy); ctx.line_to(hx,hy+H*0.040); ctx.stroke()
            ctx.arc(hx,hy+H*0.040,H*0.020,math.pi,0); ctx.stroke()
            _rr(ctx,hx-H*0.042,hy+H*0.055,H*0.084,H*0.115,H*0.014)
            g=cairo.LinearGradient(hx-H*0.042,hy,hx+H*0.042,hy)
            g.add_color_stop_rgb(0,0.85,0.48,0.10);g.add_color_stop_rgb(0.5,1.0,0.78,0.30);g.add_color_stop_rgb(1,0.70,0.36,0.06)
            ctx.set_source(g); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
            _c(ctx,(1,0.93,0.55)); _ell(ctx,hx,hy+H*0.112,H*0.024,H*0.034); ctx.fill()
            _c(ctx,INK,0.7); ctx.set_line_width(H*0.005)
            for dx in (-0.028,0.028): ctx.move_to(hx+dx*H,hy+H*0.058); ctx.line_to(hx+dx*H,hy+H*0.167); ctx.stroke()
            # lantern light pool on ground + glow
            gg=cairo.RadialGradient(hx,hy+H*0.11,2,hx,hy+H*0.11,H*0.34)
            gg.add_color_stop_rgba(0,1,0.72,0.28,0.40); gg.add_color_stop_rgba(1,1,0.72,0.28,0)
            ctx.set_source(gg); ctx.arc(hx,hy+H*0.11,H*0.34,0,math.tau); ctx.fill()
            _c(ctx,(1,0.72,0.30),0.12); _ell(ctx,hx,ground_y+H*0.012,H*0.15,H*0.022); ctx.fill()
        elif prop=='briefcase':
            bx,by = hx-H*0.105, hy+H*0.052
            _c(ctx,(0,0,0),0.35); _ell(ctx,hx,by+H*0.165,H*0.11,H*0.016); ctx.fill()
            _rr(ctx,bx,by,H*0.21,H*0.145,H*0.018)
            g=cairo.LinearGradient(bx,by,bx,by+H*0.145)
            g.add_color_stop_rgb(0,*_lit((0.42,0.24,0.11),light)); g.add_color_stop_rgb(1,*_lit((0.24,0.13,0.06),light))
            ctx.set_source(g); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
            _c(ctx,INK,0.45); ctx.set_line_width(H*0.006); ctx.move_to(bx,by+H*0.052); ctx.line_to(bx+H*0.21,by+H*0.052); ctx.stroke()
            _c(ctx,(1,1,1),0.15); ctx.move_to(bx+H*0.012,by+H*0.014); ctx.line_to(bx+H*0.198,by+H*0.014); ctx.stroke()
            _c(ctx,INK); ctx.set_line_width(H*0.011); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(hx-H*0.050,by); ctx.line_to(hx-H*0.050,hy+H*0.008); ctx.line_to(hx+H*0.050,hy+H*0.008); ctx.line_to(hx+H*0.050,by); ctx.stroke()
            for dx in (-0.062,0.062):
                _rr(ctx,hx+dx*H-H*0.016,by+H*0.040,H*0.032,H*0.026,H*0.006)
                _c(ctx,(0.92,0.74,0.32)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.005); ctx.stroke()
        if prop in ('briefcase','lantern'):
            draw_grip_fingers(ctx,(hx,hy-H*0.004),H,light,angle=0.0)
        elif prop=='gold_bar':
            draw_gold_bar(ctx, hx+facing*H*0.035, hy+H*0.030, H*0.17, light, angle=facing*0.08)

    # --- head: organic shape, ivory/gray shading, chin shadow ---
    ctx.save(); ctx.translate(head_cx,head_cy); ctx.rotate(tilt); ctx.translate(-head_cx,-head_cy)
    hrx = head_r*(0.86 if profile else 0.97); hry = head_r*1.02
    # organic path (slight chin taper, not perfect circle)
    ctx.move_to(head_cx, head_cy-hry)
    ctx.curve_to(head_cx+hrx*0.92,head_cy-hry*0.96, head_cx+hrx*1.02,head_cy-hry*0.25, head_cx+hrx*0.94,head_cy+hry*0.34)
    ctx.curve_to(head_cx+hrx*0.82,head_cy+hry*0.82, head_cx+hrx*0.40,head_cy+hry*1.02, head_cx,head_cy+hry*1.03)
    ctx.curve_to(head_cx-hrx*0.40,head_cy+hry*1.02, head_cx-hrx*0.82,head_cy+hry*0.82, head_cx-hrx*0.94,head_cy+hry*0.34)
    ctx.curve_to(head_cx-hrx*1.02,head_cy-hry*0.25, head_cx-hrx*0.92,head_cy-hry*0.96, head_cx,head_cy-hry)
    ctx.close_path()
    skin_hi=_lit((1.0,0.985,0.94),light); skin_mid=_lit((0.97,0.93,0.86),light); skin_lo=_lit((0.80,0.77,0.73),light)
    g=cairo.RadialGradient(head_cx-hrx*0.35+light['key_dir']*hrx*0.4,head_cy-hry*0.42,hrx*0.12,head_cx,head_cy,hrx*1.3)
    g.add_color_stop_rgb(0,*skin_hi); g.add_color_stop_rgb(0.6,*skin_mid); g.add_color_stop_rgb(1,*skin_lo)
    ctx.set_source(g); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.011); ctx.stroke()
    ctx.save(); ctx.clip()
    _shade_overlay(ctx, light, head_cx-hrx, head_cy-hry, hrx*2, hry*2)
    # chin shadow + rim light
    _c(ctx,(0.45,0.38,0.32),0.30); _ell(ctx,head_cx,head_cy+hry*0.98,hrx*0.55,hry*0.20); ctx.fill()
    rim=light['rim']; _c(ctx,rim,0.55); ctx.set_line_width(H*0.014); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    a0 = math.pi*0.72 if light['key_dir']<0 else -math.pi*0.28
    ctx.arc(head_cx,head_cy,hrx*0.96,a0,a0+math.pi*0.55); ctx.stroke()
    ctx.restore()

    # ear(s) by view
    if not back:
        ear_sides = [facing] if profile else ([-1,1] if view=='front' else [-facing])
        for s in ear_sides:
            exx = head_cx + (s*hrx*0.96 + yaw*hrx*0.08 if not profile else -facing*hrx*0.40)
            _c(ctx,skin_lo); _ell(ctx,exx,head_cy+hry*0.08,hrx*(0.09 if profile else 0.13),hry*(0.13 if profile else 0.17)); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.007); ctx.stroke()
            _c(ctx,INK,0.4); ctx.set_line_width(H*0.005)
            ctx.arc(exx,head_cy+hry*0.08,hrx*0.06,-1.1,1.1); ctx.stroke()

    # hair / hat
    hat = cfg.get('hat','suit_hair')
    hair_col = cfg.get('hair_color',(0.09,0.08,0.10))
    if back:
        # back of head: hair covers most, hat from behind
        ctx.save(); ctx.arc(head_cx,head_cy,hrx*0.98,0,math.tau); ctx.clip()
        _c(ctx,_lit(hair_col,light)); ctx.move_to(head_cx-hrx,head_cy-hry); ctx.line_to(head_cx+hrx,head_cy-hry)
        ctx.line_to(head_cx+hrx,head_cy+hry*0.42); ctx.curve_to(head_cx+hrx*0.5,head_cy+hry*0.68,head_cx-hrx*0.5,head_cy+hry*0.68,head_cx-hrx,head_cy+hry*0.42); ctx.close_path(); ctx.fill()
        _c(ctx,(1,1,1),0.14); ctx.set_line_width(H*0.008)
        for k in range(4):
            ctx.move_to(head_cx-hrx*0.6+k*hrx*0.4,head_cy-hry*0.75)
            ctx.curve_to(head_cx-hrx*0.5+k*hrx*0.4,head_cy-hry*0.2,head_cx-hrx*0.62+k*hrx*0.4,head_cy+hry*0.3,head_cx-hrx*0.55+k*hrx*0.4,head_cy+hry*0.55); ctx.stroke()
        ctx.restore()
    if hat=='top_hat':
        ctx.save(); ctx.translate(head_cx,head_cy-hry*0.70); ctx.rotate(cfg.get('hat_lag',0.0))
        ctx.translate(cfg.get('hat_dx',0.0),cfg.get('hat_dy',0.0)); ctx.translate(-head_cx,-(head_cy-hry*0.70))
        hdx = max(-1,min(1,yaw))*head_r*0.22 if not back else 0
        _ell(ctx,head_cx+hdx,head_cy-hry*0.70,head_r*1.16,head_r*0.21)
        _c(ctx,_lit((0.09,0.09,0.13),light)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
        _rr(ctx,head_cx+hdx-head_r*0.70,head_cy-hry*1.72,head_r*1.40,head_r*1.06,H*0.018)
        g=cairo.LinearGradient(head_cx-head_r*0.7,0,head_cx+head_r*0.7,0)
        g.add_color_stop_rgb(0,*_lit((0.16,0.16,0.21),light));g.add_color_stop_rgb(0.5,*_lit((0.09,0.09,0.13),light));g.add_color_stop_rgb(1,*_lit((0.05,0.05,0.08),light))
        ctx.set_source(g); ctx.fill_preserve(); _c(ctx,INK); ctx.stroke()
        _c(ctx,_lit((0.72,0.10,0.16),light)); ctx.rectangle(head_cx+hdx-head_r*0.70,head_cy-hry*0.94,head_r*1.40,head_r*0.23); ctx.fill()
        _c(ctx,(1,1,1),0.20); ctx.rectangle(head_cx+hdx-head_r*0.52,head_cy-hry*1.66,head_r*0.16,head_r*0.66); ctx.fill()
        # sideburns
        if not back:
            for s in ([facing] if profile else [-1,1]):
                _poly(ctx,[(head_cx+s*hrx*0.88,head_cy-hry*0.55),(head_cx+s*hrx*0.99,head_cy-hry*0.5),
                           (head_cx+s*hrx*0.95,head_cy+hry*0.18),(head_cx+s*hrx*0.82,head_cy+hry*0.05)])
                _c(ctx,_lit(hair_col,light)); ctx.fill()
        ctx.restore()
    elif hat in ('suit_hair','hair') and not back:
        # layered hair sections with highlights + side part
        shift = yaw*hrx*0.22
        for layer,(tone,dy) in enumerate([(0.16,0.0),(0.10,0.10),(0.05,0.20)]):
            ctx.move_to(head_cx-hrx*0.99,head_cy-hry*(0.18-dy*0.4))
            ctx.curve_to(head_cx-hrx*0.95,head_cy-hry*0.95,head_cx-hrx*0.2+shift,head_cy-hry*1.06,head_cx+hrx*0.45+shift,head_cy-hry*0.92)
            ctx.curve_to(head_cx+hrx*0.95,head_cy-hry*0.80,head_cx+hrx*1.0,head_cy-hry*0.35,head_cx+hrx*0.97,head_cy-hry*(0.05-dy*0.3))
            ctx.curve_to(head_cx+hrx*0.55+shift,head_cy-hry*(0.52-dy),head_cx-hrx*0.05+shift,head_cy-hry*(0.40-dy),head_cx-hrx*0.55,head_cy-hry*(0.48-dy))
            ctx.curve_to(head_cx-hrx*0.85,head_cy-hry*(0.42-dy),head_cx-hrx*0.97,head_cy-hry*(0.30-dy*0.5),head_cx-hrx*0.99,head_cy-hry*(0.18-dy*0.4))
            ctx.close_path(); _c(ctx,_lit(tuple(min(1,c+tone) for c in hair_col),light)); ctx.fill()
        _c(ctx,(1,1,1),0.16); ctx.set_line_width(H*0.005); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(3):
            ctx.move_to(head_cx-hrx*0.55+k*hrx*0.30+shift,head_cy-hry*0.82)
            ctx.curve_to(head_cx-hrx*0.25+k*hrx*0.30+shift,head_cy-hry*0.95,head_cx+hrx*0.05+k*hrx*0.28+shift,head_cy-hry*0.88,head_cx+hrx*0.30+k*hrx*0.26+shift,head_cy-hry*0.72); ctx.stroke()
        # layered scalloped fringe + strand highlights (second character hair)
        for k in range(5):
            fx0=head_cx-hrx*0.72+k*hrx*0.36+shift*0.55
            _c(ctx,_lit(tuple(min(1,c+0.045+(k%2)*0.035) for c in hair_col),light))
            _ell(ctx,fx0,head_cy-hry*0.48,hrx*0.24,hry*0.20); ctx.fill()
        _c(ctx,light['rim'],0.20); ctx.set_line_width(H*0.004); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(4):
            ctx.move_to(head_cx-hrx*0.62+k*hrx*0.38+shift,head_cy-hry*0.88)
            ctx.curve_to(head_cx-hrx*0.42+k*hrx*0.38+shift,head_cy-hry*0.70,head_cx-hrx*0.30+k*hrx*0.36+shift,head_cy-hry*0.58,head_cx-hrx*0.18+k*hrx*0.34+shift,head_cy-hry*0.50); ctx.stroke()
        for s in ([facing] if profile else [-1,1]):  # sideburns
            _poly(ctx,[(head_cx+s*hrx*0.90,head_cy-hry*0.30),(head_cx+s*hrx*0.99,head_cy-hry*0.25),
                       (head_cx+s*hrx*0.94,head_cy+hry*0.16),(head_cx+s*hrx*0.84,head_cy+hry*0.02)])
            _c(ctx,_lit(hair_col,light)); ctx.fill()

    if back:
        ctx.restore()
        return dict(head=(head_cx,head_cy,head_r),hands=hands,feet=feet,arm_joints=arm_joints,leg_joints=leg_joints,reach=reach_info,proportions=dict(PROPORTIONS))

    # face feature placement by view (real offsets, not squeeze)
    fx = head_cx + yaw*hrx*0.46
    eye_gap = hrx*(0.30 if not profile else 0.0)
    look_x = cfg.get('look_x',0.0); look_y = cfg.get('look_y',0.0)
    if cfg.get('gaze_target'):
        gx,gy = cfg['gaze_target']
        look_x = max(-1.15,min(1.15,(gx-head_cx)/(H*0.30)))
        look_y = max(-1.0,min(1.0,(gy-head_cy)/(H*0.30)))
    blink = cfg.get('blink', (t % 2.7) > 2.58)
    lid = 1.0 if blink else expr['lid']
    eye_sides = [facing] if profile else [-1,1]
    brow_y = head_cy - hry*0.26 - expr['brow_lift']*hry
    for s in eye_sides:
        ex = fx + s*eye_gap*(0.82 if (abs(yaw)>0.3 and s!=facing) else 1.0)
        if profile: ex = head_cx + facing*hrx*0.42
        ey = head_cy - hry*0.02
        # eyebrow: thinner, curved/angled, independent
        ang = expr['brow_angle']*(0.35 if cfg.get('expression')=='confused' and s<0 else 1.0)
        inner_y = brow_y + ang*hry*0.13; outer_y = brow_y - ang*hry*0.03
        _c(ctx,INK); ctx.set_line_width(H*0.0135); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(ex-s*hrx*0.05, inner_y)
        ctx.curve_to(ex+s*hrx*0.10, brow_y-hry*0.07, ex+s*hrx*0.24, brow_y-hry*0.05, ex+s*hrx*0.34, outer_y)
        ctx.stroke()
        # eye: smaller than V1
        erx = hrx*0.082*expr['eye']; ery = hry*0.125*expr['eye']
        if lid > 0.8:
            _c(ctx,INK); ctx.set_line_width(H*0.009)
            ctx.move_to(ex-erx*1.5,ey); ctx.curve_to(ex-erx*0.5,ey+ery*0.55,ex+erx*0.5,ey+ery*0.55,ex+erx*1.5,ey); ctx.stroke()
        else:
            if expr['eye'] > 1.25:  # wide white
                _ell(ctx,ex,ey,erx*1.55,ery*1.25); _c(ctx,(1,1,1)); ctx.fill_preserve()
                _c(ctx,INK); ctx.set_line_width(H*0.007); ctx.stroke()
            px = ex + look_x*hrx*0.09; py = ey + look_y*hry*0.07
            _c(ctx,INK); _ell(ctx,px,py,erx,ery*(1-lid*0.55)); ctx.fill()
            _c(ctx,(1,1,1)); ctx.arc(px-erx*0.35,py-ery*0.4,erx*0.34,0,math.tau); ctx.fill()
            if lid > 0.15:  # eyelid line
                _c(ctx,INK,0.8); ctx.set_line_width(H*0.007)
                ctx.move_to(ex-erx*1.5,ey-ery*(1-lid)); ctx.curve_to(ex,ey-ery*(1.25-lid),ex+erx*1.5,ey-ery*(1-lid),ex+erx*1.5,ey-ery*(1-lid)); ctx.stroke()
    # nose (minimal; profile nose protrudes)
    _c(ctx,(0.52,0.40,0.33),0.9); ctx.set_line_width(H*0.007); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if profile:
        nx = head_cx+facing*hrx*0.94
        ctx.move_to(nx-facing*hrx*0.06,head_cy+hry*0.02)
        ctx.curve_to(nx+facing*hrx*0.16,head_cy+hry*0.20,nx+facing*hrx*0.13,head_cy+hry*0.30,nx-facing*hrx*0.04,head_cy+hry*0.31); ctx.stroke()
    elif cfg.get('nose',True):
        nx = fx + yaw*hrx*0.10
        ctx.move_to(nx+hrx*0.02,head_cy+hry*0.08)
        ctx.curve_to(nx+hrx*0.10,head_cy+hry*0.20,nx+hrx*0.01,head_cy+hry*0.27,nx-hrx*0.05,head_cy+hry*0.26); ctx.stroke()
    if cfg.get('blush'):
        for s in eye_sides:
            _c(ctx,(0.95,0.48,0.42),0.26); _ell(ctx,fx+s*hrx*0.52,head_cy+hry*0.32,hrx*0.16,hry*0.09); ctx.fill()
    # moustache (detailed, layered)
    if cfg.get('moustache'):
        my0 = head_cy+hry*0.40; mx = fx + (facing*hrx*0.30 if profile else 0)
        for s in ([facing] if profile else [-1,1]):
            ctx.move_to(mx,my0)
            ctx.curve_to(mx+s*hrx*0.26,my0-hry*0.09,mx+s*hrx*0.46,my0+hry*0.01,mx+s*hrx*0.40,my0+hry*0.13)
            ctx.curve_to(mx+s*hrx*0.22,my0+hry*0.12,mx+s*hrx*0.07,my0+hry*0.10,mx,my0+hry*0.06)
            ctx.close_path(); _c(ctx,_lit((0.11,0.09,0.08),light)); ctx.fill()
            _c(ctx,(1,1,1),0.22); ctx.set_line_width(H*0.005)
            ctx.move_to(mx+s*hrx*0.08,my0+hry*0.015); ctx.curve_to(mx+s*hrx*0.22,my0-hry*0.03,mx+s*hrx*0.34,my0+hry*0.02,mx+s*hrx*0.37,my0+hry*0.08); ctx.stroke()
    # mouth shapes (no permanent grin)
    my = head_cy + hry*0.56; mx = fx + (facing*hrx*0.34 if profile else yaw*hrx*0.06)
    mw = hrx*(0.20 if profile else 0.30)
    _c(ctx,INK); ctx.set_line_width(H*0.010); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if mouth_kind=='blend':
        mo = expr.get('mouth_open',0.0); mc = expr.get('mouth_curve',0.0)
        if mo > 0.16:  # opening mouth grows gradually (small_o -> shock_o)
            _ell(ctx,mx,my+hry*0.05,hrx*(0.07+0.10*mo),hry*(0.05+0.13*mo))
            _c(ctx,(0.30,0.07,0.09)); ctx.fill_preserve()
            _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
            if mo > 0.45:
                _ell(ctx,mx,my+hry*(0.05+0.07*mo),hrx*0.10*mo,hry*0.06*mo)
                _c(ctx,(0.90,0.40,0.44)); ctx.fill()
        else:
            ctx.move_to(mx-mw*0.8,my-mc*hry*0.05)
            ctx.curve_to(mx-mw*0.3,my+mc*hry*0.13,mx+mw*0.3,my+mc*hry*0.13,mx+mw*0.8,my-mc*hry*0.05)
            ctx.stroke()
    elif mouth_kind=='relaxed':
        ctx.move_to(mx-mw*0.75,my); ctx.curve_to(mx-mw*0.25,my+hry*0.045,mx+mw*0.25,my+hry*0.045,mx+mw*0.75,my-hry*0.01); ctx.stroke()
    elif mouth_kind=='smile':
        ctx.move_to(mx-mw,my-hry*0.03); ctx.curve_to(mx-mw*0.4,my+hry*0.16,mx+mw*0.4,my+hry*0.16,mx+mw,my-hry*0.03); ctx.stroke()
    elif mouth_kind=='flat':
        ctx.move_to(mx-mw*0.7,my+hry*0.02); ctx.line_to(mx+mw*0.7,my+hry*0.005); ctx.stroke()
    elif mouth_kind=='sad' or mouth_kind=='concerned':
        ctx.move_to(mx-mw*0.8,my+hry*0.10); ctx.curve_to(mx-mw*0.3,my-hry*0.04,mx+mw*0.3,my-hry*0.04,mx+mw*0.8,my+hry*0.10); ctx.stroke()
    elif mouth_kind=='angry':
        ctx.move_to(mx-mw*0.8,my+hry*0.08); ctx.curve_to(mx,my-hry*0.06,mx+mw*0.5,my-hry*0.02,mx+mw*0.85,my+hry*0.05); ctx.stroke()
        _c(ctx,(1,1,1)); ctx.rectangle(mx-mw*0.55,my-hry*0.015,mw*1.1,hry*0.055); ctx.fill()
    elif mouth_kind=='wavy':
        ctx.move_to(mx-mw*0.85,my)
        for k in range(3):
            ctx.curve_to(mx-mw*0.85+mw*0.28*(2*k+1),my-hry*0.07,mx-mw*0.85+mw*0.28*(2*k+2),my+hry*0.07,
                         mx-mw*0.85+mw*0.57*(k+1),my)
        ctx.stroke()
    elif mouth_kind in ('shock_o','small_o'):
        r = 0.16 if mouth_kind=='shock_o' else 0.10
        _ell(ctx,mx,my+hry*0.05,hrx*r,hry*r*1.3); _c(ctx,(0.30,0.07,0.09)); ctx.fill_preserve()
        _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
        _ell(ctx,mx,my+hry*0.13,hrx*r*0.6,hry*r*0.5); _c(ctx,(0.90,0.40,0.44)); ctx.fill()
    elif mouth_kind in ('talk_open','talk_small','laugh'):
        oh = hry*(0.20 if mouth_kind=='laugh' else 0.16 if mouth_kind=='talk_open' else 0.09)
        ow = mw*(1.15 if mouth_kind=='laugh' else 0.95)
        ctx.move_to(mx-ow,my-hry*0.04)
        ctx.curve_to(mx-ow*0.5,my+oh,mx+ow*0.5,my+oh,mx+ow,my-hry*0.04)
        ctx.curve_to(mx+ow*0.4,my+hry*0.03,mx-ow*0.4,my+hry*0.03,mx-ow,my-hry*0.04); ctx.close_path()
        _c(ctx,(0.32,0.07,0.09)); ctx.fill_preserve(); _c(ctx,INK); ctx.set_line_width(H*0.008); ctx.stroke()
        ctx.save(); ctx.clip()
        _c(ctx,(1,1,1)); ctx.rectangle(mx-ow,my-hry*0.05,ow*2,hry*0.075); ctx.fill()  # teeth only when open/laughing
        _ell(ctx,mx,my+oh*0.85,ow*0.55,oh*0.45); _c(ctx,(0.92,0.42,0.46)); ctx.fill()
        ctx.restore()
    ctx.restore()  # head tilt
    if cfg.get('reach_arm_front') and action in ('reach','grip'):
        _redraw_reach_arm_front()
    return dict(head=(head_cx,head_cy,head_r),hands=hands,feet=feet,arm_joints=arm_joints,leg_joints=leg_joints,reach=reach_info,proportions=dict(PROPORTIONS))

def draw_gold_bar(ctx, cx, cy, w, light=None, angle=0.0):
    """Reusable detailed ingot: bevel, metallic gradient, stamped marks, contact shadow."""
    light = light or LIGHT_PRESETS['neutral']; h = w*0.42
    _c(ctx,(0,0,0),0.35); _ell(ctx,cx,cy+h*0.55,w*0.55,h*0.16); ctx.fill()
    ctx.save(); ctx.translate(cx,cy); ctx.rotate(angle)
    # side face
    _poly(ctx,[(-w*0.5,h*0.28),(-w*0.34,-h*0.30),(w*0.34,-h*0.30),(w*0.5,h*0.28)])
    g=cairo.LinearGradient(-w*0.5,0,w*0.5,0)
    g.add_color_stop_rgb(0,0.72,0.46,0.08);g.add_color_stop_rgb(0.45,0.98,0.72,0.18);g.add_color_stop_rgb(1,0.60,0.36,0.05)
    ctx.set_source(g); ctx.fill_preserve(); _c(ctx,(0.35,0.22,0.04)); ctx.set_line_width(w*0.022); ctx.stroke()
    # top face bevel
    _poly(ctx,[(-w*0.34,-h*0.30),(-w*0.24,-h*0.52),(w*0.24,-h*0.52),(w*0.34,-h*0.30)])
    g=cairo.LinearGradient(-w*0.34,-h*0.5,w*0.34,-h*0.3)
    g.add_color_stop_rgb(0,1.0,0.88,0.42);g.add_color_stop_rgb(0.6,1.0,0.78,0.28);g.add_color_stop_rgb(1,0.88,0.58,0.12)
    ctx.set_source(g); ctx.fill_preserve(); _c(ctx,(0.35,0.22,0.04)); ctx.stroke()
    _c(ctx,(1,1,1),0.75); ctx.set_line_width(w*0.03); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-w*0.20,-h*0.46); ctx.line_to(w*0.10,-h*0.46); ctx.stroke()
    # stamped markings
    _c(ctx,(0.45,0.28,0.05),0.85); ctx.set_line_width(w*0.018)
    _rr(ctx,-w*0.16,-h*0.12,w*0.32,h*0.30,w*0.03); ctx.stroke()
    ctx.select_font_face('Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(w*0.11)
    ext=ctx.text_extents('999'); ctx.move_to(-ext.width/2,h*0.10); ctx.show_text('999')
    ctx.restore()
