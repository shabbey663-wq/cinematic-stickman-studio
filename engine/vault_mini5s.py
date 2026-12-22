"""5-second mini story beat on cached clean vault plate (no Blender re-render).
540x960, 24 FPS, 120 frames. Reuses verified diag3s polish rig/choreography,
extended: 0-1.5 enter/step+notice(curious), 1.5-3.0 lean/reach/grip/lift to
chest, 3.0-5.0 shocked reaction, gold closer, nervous look-around, breathing.
New: warm ambient tint (light override + warm glow), contact-shadow darkening
on plant/grip, gentle smooth camera push-in (1.00->1.08) toward character/gold.
"""
import cairo, math, os, subprocess, time, hashlib, json
from engine.character_v2 import draw_character_v2, draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
from engine.composite_v2 import _plate, _glow, _vignette, W, H, GENT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLATE = os.path.join(ROOT, 'cache/phase16/vault_clean_plate.png')
OUTDIR = os.path.join(ROOT, 'renders/mini5s')
FRAMES = os.path.join(OUTDIR, 'frames')
FPS, DUR, N = 24, 5.0, 120
OW, OH = 540, 960
CH = 594.0
GROUND = H * 0.95
GOLD0 = (560.0, 781.0)

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def track(keys, sec):
    if sec <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if sec <= t1:
            u = ss(t0, t1, sec)
            if isinstance(v0, tuple):
                return tuple(v0[i] + (v1[i] - v0[i]) * u for i in range(len(v0)))
            return v0 + (v1 - v0) * u
    return keys[-1][1]

def step_foot(sec, t0, t1, x0, x1, lift=36):
    if sec < t0: return (x0, GROUND)
    if sec < t1:
        u = ss(t0, t1, sec)
        return (x0 + (x1 - x0) * u, GROUND - math.sin(u * math.pi) * lift)
    return (x1, GROUND)

def frame_params(sec):
    # enter: two planted steps toward table, then settle; body follows feet
    foot_r = step_foot(sec, 0.25, 0.80, 298.0, 335.0)
    foot_r = step_foot(sec, 1.05, 1.45, foot_r[0], 362.0, lift=30) if sec >= 1.05 else foot_r
    foot_l = step_foot(sec, 0.65, 1.15, 218.0, 260.0)
    feet = {-1: foot_l, 1: foot_r}
    cx = track([(0,214),(0.25,218),(0.80,232),(1.15,246),(1.50,254),(2.55,262),
                (3.0,256),(3.6,252),(5.0,252)], sec)
    hip_shift = track([(0,-6),(0.8,-10),(1.15,4),(1.5,2),(2.55,8),(3.0,4),(5.0,2)], sec)
    breathe = 2.2 * math.sin(sec * math.tau * 0.55) * ss(3.0, 3.6, sec)
    hip_dy = track([(0,4),(0.5,10),(0.8,13),(1.15,12),(1.45,14),(1.75,16),
                    (2.55,15),(2.75,19),(3.0,9),(3.5,11),(5.0,10)], sec) + breathe
    waist_lean = track([(0,0.0),(1.5,0.04),(1.75,-0.02),(2.2,0.22),(2.55,0.34),
                        (3.0,0.14),(3.6,0.06),(5.0,0.05)], sec)
    lean = track([(0,0.0),(1.5,0.02),(2.55,0.15),(3.0,0.06),(5.0,0.04)], sec)
    torso_rot = track([(0,0.0),(1.5,0.03),(2.55,0.16),(3.0,0.07),(4.2,0.02),(5.0,0.05)], sec)
    hip_tilt = track([(0,0.0),(0.5,0.14),(0.8,0.0),(0.95,-0.12),(1.15,0.0),
                      (1.25,0.10),(1.45,0.0),(5.0,0.0)], sec)
    # shadow anchored to weighted/planted foot centre; darkens on plant + grip
    shadow_x = track([(0,250),(0.8,262),(1.15,285),(1.45,305),(2.0,312),(5.0,308)], sec)
    plant_pulse = max(math.exp(-((sec-0.82)**2)/0.012), math.exp(-((sec-1.17)**2)/0.012),
                      math.exp(-((sec-1.47)**2)/0.012), math.exp(-((sec-2.58)**2)/0.02))
    shadow_alpha = 0.50 + 0.20 * plant_pulse
    # hand: idle swing -> anticipation -> reach arc -> grip 2.55 -> lift chest -> closer
    hand = track([(0,(318,985)),(0.5,(340,975)),(0.9,(330,988)),(1.3,(352,980)),
                  (1.5,(352,978)),(1.75,(342,962)),(2.05,(420,905)),(2.30,(478,838)),
                  (2.55,(518,773)),(2.65,(516,778)),(2.85,(486,800)),(3.0,(448,826)),
                  (3.5,(432,814)),(4.2,(428,818)),(5.0,(430,816))], sec)
    if sec < 2.58:
        gold = (GOLD0[0], GOLD0[1] + 3 * ss(2.48, 2.58, sec))
        gold_angle = -0.03
    else:
        gold = (hand[0] + 42, hand[1] + 10)
        gold_angle = -0.03 + 0.13 * ss(2.58, 3.0, sec)
    grip_f = ss(2.42, 2.58, sec)
    # expression: neutral->curious (notice), curious->shocked (reaction)
    if sec < 3.0:
        expr_from, expr_to, expr_blend = 'neutral', 'curious', ss(0.9, 1.5, sec)
    else:
        expr_from, expr_to, expr_blend = 'curious', 'shocked', ss(3.0, 3.7, sec)
    # gaze: gold while reaching; nervous look-around in reaction
    if sec < 3.7:
        gaze = gold
    else:
        gaze = track([(3.7,gold),(4.05,(150.0,700.0)),(4.35,(150.0,700.0)),
                      (4.6,(630.0,640.0)),(4.85,gold),(5.0,gold)], sec)
    spring = 0.0
    for t0 in (1.45, 3.0, 3.7):
        if sec >= t0:
            spring += math.sin((sec - t0) * math.pi * 3) * math.exp(-(sec - t0) * 3.2)
    cfg = dict(GENT, action='grip', view='three_quarter_right',
               expr_from=expr_from, expr_to=expr_to, expr_blend=expr_blend,
               gaze_target=gaze, lean=lean, waist_lean=waist_lean,
               hip_shift=hip_shift, hip_dy=hip_dy, hip_tilt=hip_tilt,
               torso_rotation=torso_rot,
               weight_shift=track([(0,-0.2),(0.8,-0.4),(1.45,0.3),(2.55,0.45),(3.0,0.2),(5.0,0.15)], sec),
               knee_bend=0.08, foot_targets=feet, shadow_anchor_x=shadow_x,
               reach_side=1, hand_target=hand, lighting='vault_warm',
               light=dict(ambient=(1.0,0.82,0.58), intensity=0.65,
                          brightness=0.96, shadow_alpha=shadow_alpha),
               hat_lag=0.04 * spring, hat_dy=2.0 * abs(spring),
               chain_sway=6 * spring + 2 * math.sin(sec * math.tau * 0.9),
               head_tilt=track([(0,0.0),(1.5,0.04),(2.55,0.07),(3.0,-0.03),
                                (4.05,-0.14),(4.6,0.12),(5.0,0.0)], sec),
               blink=(1.55 < sec < 1.65) or (3.62 < sec < 3.72) or (4.55 < sec < 4.65),
               reach_arm_front=True, auto_reposition=False)
    return cx, cfg, hand, gold, gold_angle, grip_f

def render_frame(sec, plate_img):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH)
    ctx = cairo.Context(surf)
    ctx.scale(OW / W, OH / H)
    # gentle smooth push-in toward character/gold, no jitter (smoothstep zoom)
    zoom = 1.0 + 0.08 * ss(1.2, 4.5, sec)
    fx, fy = 400.0, 820.0
    ctx.translate(fx, fy); ctx.scale(zoom, zoom); ctx.translate(-fx, -fy)
    _plate(ctx, PLATE, zoom=1.38)
    _glow(ctx, W*0.5, H*0.16, 360, (1, 0.72, 0.36), 0.20)
    cx, cfg, hand, gold, gold_angle, grip_f = frame_params(sec)
    def table_fg(alpha):
        if alpha <= 0: return
        ctx.save()
        ctx.move_to(W*0.68, H*0.635); ctx.line_to(W, H*0.635)
        ctx.line_to(W, H*0.71); ctx.line_to(W*0.68, H*0.71); ctx.close_path(); ctx.clip()
        ctx.translate(W/2, H/2); ctx.scale(1.38*W/plate_img.get_width(), 1.38*H/plate_img.get_height())
        ctx.translate(-plate_img.get_width()/2, -plate_img.get_height()/2)
        ctx.set_source_surface(plate_img, 0, 0); ctx.paint_with_alpha(alpha); ctx.restore()
    if sec >= 2.62: table_fg(1.0)
    info = draw_character_v2(ctx, cx, GROUND, CH, cfg, t=sec)
    # warm ambient tint wash over character zone (2D-to-3D light integration)
    _glow(ctx, cx + 60, 860, 340, (1, 0.70, 0.34), 0.10)
    actual_hand = info['hands'][1]
    lift = ss(2.62, 2.88, sec)
    if lift < 1.0:
        ctx.set_source_rgba(0, 0, 0, 0.35 * (1 - lift))
        ctx.save(); ctx.translate(GOLD0[0], GOLD0[1] + 26); ctx.scale(62, 9)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.restore(); ctx.fill()
    draw_gold_bar(ctx, gold[0], gold[1], 138, LIGHT_PRESETS['vault_warm'], angle=gold_angle)
    if grip_f > 0:
        draw_grip_fingers(ctx, (actual_hand[0] + 9, actual_hand[1] + 7), CH,
                          LIGHT_PRESETS['vault_warm'], angle=0.10,
                          depth=0.72 + 0.28 * grip_f)
    table_fg(1.0 - ss(2.62, 2.88, sec))
    _glow(ctx, W*0.5, H*0.42, 560, (1, 0.72, 0.38), 0.09)
    _vignette(ctx, 0.30)
    return surf, info, gold, zoom

def main():
    os.makedirs(FRAMES, exist_ok=True)
    plate_img = cairo.ImageSurface.create_from_png(PLATE)
    t0 = time.time(); checks = []
    for i in range(N):
        sec = i / FPS
        surf, info, gold, zoom = render_frame(sec, plate_img)
        path = os.path.join(FRAMES, f'f{i:03d}.png')
        surf.write_to_png(path)
        aj = info['arm_joints'][1]
        def d(p, q): return math.hypot(p[0]-q[0], p[1]-q[1])
        v1 = (aj['shoulder'][0]-aj['elbow'][0], aj['shoulder'][1]-aj['elbow'][1])
        v2 = (aj['hand'][0]-aj['elbow'][0], aj['hand'][1]-aj['elbow'][1])
        cosang = (v1[0]*v2[0]+v1[1]*v2[1]) / max(1e-6, math.hypot(*v1)*math.hypot(*v2))
        checks.append(dict(frame=i, sec=round(sec,3), zoom=round(zoom,4),
            foot_l=[round(v,1) for v in info['feet'][-1]],
            foot_r=[round(v,1) for v in info['feet'][1]],
            upper=round(d(aj['shoulder'], aj['elbow']),2),
            fore=round(d(aj['elbow'], aj['hand']),2),
            elbow_deg=round(math.degrees(math.acos(max(-1,min(1,cosang)))),1),
            gold=[round(gold[0],1), round(gold[1],1)],
            sha=hashlib.sha256(open(path,'rb').read()).hexdigest()[:12]))
    frames_t = time.time() - t0
    out = os.path.join(OUTDIR, 'vault_mini_5s.mp4')
    t1 = time.time()
    subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-i',os.path.join(FRAMES,'f%03d.png'),
                    '-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-preset','medium',
                    '-movflags','+faststart',out], check=True, capture_output=True)
    enc_t = time.time() - t1
    from PIL import Image, ImageDraw
    idx = [0, 12, 24, 36, 48, 55, 61, 66, 72, 84, 96, 108, 114, 119]
    labels = ['0.00 enter','0.50 step','1.00 step','1.50 notice','2.00 reach',
              '2.29 reach','2.54 grip','2.75 lift','3.00 chest','3.50 shock',
              '4.00 look-L','4.50 look-R','4.75 settle','4.96 end']
    cols, rows = 4, 4
    sheet = Image.new('RGB', (270*cols, (480+30)*rows), 'black')
    dr = ImageDraw.Draw(sheet)
    for k, i in enumerate(idx):
        im = Image.open(os.path.join(FRAMES, f'f{i:03d}.png')).resize((270,480))
        x, y = 270*(k % cols), 510*(k // cols)
        sheet.paste(im, (x, y)); dr.text((x+8, y+488), labels[k], fill='white')
    sheet_path = os.path.join(OUTDIR, 'contact_sheet_mini5s.png')
    sheet.save(sheet_path)
    gold_deltas = [math.hypot(checks[i+1]['gold'][0]-checks[i]['gold'][0],
                              checks[i+1]['gold'][1]-checks[i]['gold'][1]) for i in range(N-1)]
    zoom_deltas = [abs(checks[i+1]['zoom']-checks[i]['zoom']) for i in range(N-1)]
    report = {
        'spec': f'{OW}x{OH} {FPS}fps {N} frames {DUR}s cached plate push-in 1.00-1.08',
        'frames_time_s': round(frames_t,2), 'encode_time_s': round(enc_t,2),
        'total_time_s': round(frames_t+enc_t,2),
        'per_frame_ms': round(frames_t/N*1000,1),
        'unique_frame_hashes': len(set(c['sha'] for c in checks)),
        'upper_arm_len_range': [min(c['upper'] for c in checks), max(c['upper'] for c in checks)],
        'forearm_len_range': [min(c['fore'] for c in checks), max(c['fore'] for c in checks)],
        'elbow_deg_at_grip_f61': checks[61]['elbow_deg'],
        'gold_max_frame_delta_px': round(max(gold_deltas),1),
        'gold_final': checks[-1]['gold'],
        'zoom_range': [checks[0]['zoom'], checks[-1]['zoom']],
        'zoom_max_step': round(max(zoom_deltas),5),
        'checks': checks,
    }
    with open(os.path.join(OUTDIR,'mini5s_checks.json'),'w') as f:
        json.dump(report, f, indent=1)
    txt = (f"5s mini story vault beat (cached plate, no Blender re-render, silent)\n"
           f"{OW}x{OH}, {FPS}fps, {N} frames, push-in zoom {report['zoom_range']}, max zoom step {report['zoom_max_step']}\n"
           f"Composite: {frames_t:.2f}s ({report['per_frame_ms']}ms/frame)  Encode: {enc_t:.2f}s  Total: {frames_t+enc_t:.2f}s\n"
           f"Unique frame hashes: {report['unique_frame_hashes']}/{N}\n"
           f"Arm lengths upper {report['upper_arm_len_range']} forearm {report['forearm_len_range']} (fixed)\n"
           f"Elbow angle at grip: {report['elbow_deg_at_grip_f61']} deg (180=straight)\n"
           f"Gold max per-frame move: {report['gold_max_frame_delta_px']}px, final {report['gold_final']}\n")
    open(os.path.join(OUTDIR,'mini5s_report.txt'),'w').write(txt)
    print(txt); print('OUT', out); print('SHEET', sheet_path)

if __name__ == '__main__':
    main()
