"""3-second diagnostic vault preview (NOT approved final, NOT 5s version).
540x960, 24 FPS, 72 unique frames, fixed camera, cached clean plate only
(no Blender re-render). Fixes vs 2s audit: waist-lean torso + hip weight
transfer, pole-IK bent elbow, world-locked planted foot + anchored shadow,
continuous separate gold to chest height, gradual expression blend,
character ~10% larger (594 vs 540 in 720x1280 stage space).
"""
import cairo, math, os, subprocess, time, hashlib, json
from engine.character_v2 import draw_character_v2, draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
from engine.composite_v2 import _plate, _glow, _vignette, W, H, GENT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLATE = os.path.join(ROOT, 'cache/phase16/vault_clean_plate.png')
OUTDIR = os.path.join(ROOT, 'renders/diag3s_fix')
FRAMES = os.path.join(OUTDIR, 'frames')
FPS, DUR, N = 24, 3.0, 72
OW, OH = 540, 960
CH = 594.0            # +10% vs previous 540
GROUND = H * 0.95     # 1216
GOLD0 = (560.0, 781.0)
FOOT_L = (260.0, GROUND)   # planted for the whole clip (world-locked)
STEP_R0, STEP_R1 = 335.0, 362.0

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def track(keys, sec):
    """Smoothstep interpolation between (time, value) key poses."""
    if sec <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if sec <= t1:
            u = ss(t0, t1, sec)
            if isinstance(v0, tuple):
                return tuple(v0[i] + (v1[i] - v0[i]) * u for i in range(len(v0)))
            return v0 + (v1 - v0) * u
    return keys[-1][1]

def frame_params(sec):
    # body centre: anticipation back, step travel, settle (never eases feet)
    cx = track([(0,252),(0.45,248),(1.20,258),(1.90,262),(2.35,256),(3.0,256)], sec)
    hip_shift = track([(0,0),(0.45,-14),(0.85,-6),(1.20,6),(1.90,8),(2.35,4),(3.0,4)], sec)
    hip_dy = track([(0,6),(0.45,12),(0.85,8),(1.20,14),(1.90,14),(2.18,18),(2.35,8),(2.6,11),(3.0,9)], sec)
    waist_lean = track([(0,0.02),(0.45,-0.02),(1.17,0.14),(1.55,0.30),(1.88,0.34),(2.35,0.16),(3.0,0.10)], sec)
    lean = track([(0,0.02),(0.45,0.0),(1.17,0.06),(1.88,0.15),(2.35,0.07),(3.0,0.05)], sec)
    torso_rot = track([(0,0.02),(1.17,0.07),(1.88,0.16),(2.35,0.08),(3.0,0.07)], sec)
    hip_tilt = track([(0,0.0),(0.45,0.10),(0.85,0.18),(1.20,0.0),(3.0,0.0)], sec)
    # feet: left planted all clip; right planted, one lifted-arc step, planted
    if sec < 0.45:
        foot_r = (STEP_R0, GROUND)
    elif sec < 1.20:
        u = ss(0.45, 1.20, sec)
        foot_r = (STEP_R0 + (STEP_R1 - STEP_R0) * u,
                  GROUND - math.sin(u * math.pi) * 38)   # lifted arc, no drag
    else:
        foot_r = (STEP_R1, GROUND)
    feet = {-1: FOOT_L, 1: foot_r}
    # body shadow anchored to support foot / weighted foot centre, not cx
    if sec < 0.45:
        shadow_x = 280 + (260 - 280) * ss(0, 0.45, sec)
    elif sec < 1.20:
        shadow_x = FOOT_L[0]
    else:
        shadow_x = FOOT_L[0] + (330 - FOOT_L[0]) * ss(1.20, 1.50, sec)
    # hand path: idle -> anticipation -> swing -> reach arc -> grip -> lift -> chest
    hand = track([(0,(352,988)),(0.45,(344,972)),(0.85,(384,982)),(1.17,(428,942)),
                  (1.40,(462,868)),(1.58,(492,812)),(1.88,(518,773)),(2.00,(518,776)),
                  (2.18,(500,762)),(2.35,(478,812)),(2.60,(462,850)),
                  (2.85,(460,856)),(3.0,(460,857))], sec)
    # gold: separate layer, static on table until grip, then locked to hand
    if sec < 1.90:
        gold = (GOLD0[0], GOLD0[1] + 3 * ss(1.82, 1.90, sec))
        gold_angle = -0.03
    else:
        gold = (hand[0] + 42, hand[1] + 10)
        gold_angle = -0.03 + 0.13 * ss(1.90, 2.35, sec)
    grip_f = ss(1.72, 1.95, sec)
    # expression: neutral->curious, then curious->shocked gradual blend
    if sec < 2.05:
        expr_from, expr_to, expr_blend = 'neutral', 'curious', ss(0.0, 0.45, sec)
    else:
        expr_from, expr_to, expr_blend = 'curious', 'shocked', ss(2.05, 2.75, sec)
    spring = 0.0
    for t0 in (1.20, 2.35):
        if sec >= t0:
            spring += math.sin((sec - t0) * math.pi * 3) * math.exp(-(sec - t0) * 3.2)
    cfg = dict(GENT, action='grip', view='three_quarter_right',
               expr_from=expr_from, expr_to=expr_to, expr_blend=expr_blend,
               gaze_target=gold, lean=lean, waist_lean=waist_lean,
               hip_shift=hip_shift, hip_dy=hip_dy, hip_tilt=hip_tilt,
               torso_rotation=torso_rot,
               weight_shift=track([(0,0.0),(0.45,-0.4),(1.20,0.35),(1.90,0.45),(2.35,0.2),(3.0,0.2)], sec),
               knee_bend=0.08, foot_targets=feet, shadow_anchor_x=shadow_x,
               reach_side=1, hand_target=hand, lighting='vault_warm',
               hat_lag=0.04 * spring, hat_dy=2.0 * abs(spring),
               chain_sway=6 * spring + 2 * math.sin(sec * math.tau * 0.9),
               head_tilt=track([(0,0.0),(1.90,0.07),(2.35,-0.02),(3.0,-0.02)], sec),
               blink=(0.60 < sec < 0.70), reach_arm_front=True, auto_reposition=False)
    return cx, cfg, hand, gold, gold_angle, grip_f

def render_frame(sec, plate_img):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH)
    ctx = cairo.Context(surf)
    ctx.scale(OW / W, OH / H)          # fixed camera: no zoom/pan/shake
    _plate(ctx, PLATE, zoom=1.38)      # cached clean plate, no Blender rerender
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
    if sec >= 1.95: table_fg(1.0)      # held gold passes in FRONT of table
    info = draw_character_v2(ctx, cx, GROUND, CH, cfg, t=sec)
    actual_hand = info['hands'][1]
    lift = ss(1.95, 2.20, sec)
    if lift < 1.0:                     # gold contact shadow fades on lift
        ctx.set_source_rgba(0, 0, 0, 0.35 * (1 - lift))
        ctx.save(); ctx.translate(GOLD0[0], GOLD0[1] + 26); ctx.scale(62, 9)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.restore(); ctx.fill()
    draw_gold_bar(ctx, gold[0], gold[1], 118, LIGHT_PRESETS['vault_warm'], angle=gold_angle)
    if grip_f > 0:                     # fingers in front of gold (grip overlap)
        draw_grip_fingers(ctx, (actual_hand[0] + 16, actual_hand[1] + 4), CH,
                          LIGHT_PRESETS['vault_warm'], angle=0.10,
                          depth=0.55 + 0.45 * grip_f)
    table_fg(1.0 - ss(1.95, 2.20, sec))  # table front occludes gold base on table
    _glow(ctx, W*0.5, H*0.42, 560, (1, 0.72, 0.38), 0.09)
    _vignette(ctx, 0.30)
    return surf, info, gold

def main():
    os.makedirs(FRAMES, exist_ok=True)
    plate_img = cairo.ImageSurface.create_from_png(PLATE)
    t0 = time.time(); checks = []
    for i in range(N):
        sec = i / FPS
        surf, info, gold = render_frame(sec, plate_img)
        path = os.path.join(FRAMES, f'f{i:02d}.png')
        surf.write_to_png(path)
        aj = info['arm_joints'][1]
        def d(p, q): return math.hypot(p[0]-q[0], p[1]-q[1])
        v1 = (aj['shoulder'][0]-aj['elbow'][0], aj['shoulder'][1]-aj['elbow'][1])
        v2 = (aj['hand'][0]-aj['elbow'][0], aj['hand'][1]-aj['elbow'][1])
        cosang = (v1[0]*v2[0]+v1[1]*v2[1]) / max(1e-6, math.hypot(*v1)*math.hypot(*v2))
        checks.append(dict(frame=i, sec=round(sec,3),
            foot_l=list(info['feet'][-1]), foot_r=list(info['feet'][1]),
            upper=round(d(aj['shoulder'], aj['elbow']),2),
            fore=round(d(aj['elbow'], aj['hand']),2),
            elbow_deg=round(math.degrees(math.acos(max(-1,min(1,cosang)))),1),
            gold=[round(gold[0],1), round(gold[1],1)],
            sha=hashlib.sha256(open(path,'rb').read()).hexdigest()[:12]))
    frames_t = time.time() - t0
    out = os.path.join(OUTDIR, 'vault_diag_3s_fix.mp4')
    t1 = time.time()
    subprocess.run(['ffmpeg','-y','-framerate',str(FPS),'-i',os.path.join(FRAMES,'f%02d.png'),
                    '-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-preset','medium',
                    '-movflags','+faststart',out], check=True, capture_output=True)
    enc_t = time.time() - t1
    from PIL import Image, ImageDraw
    idx = [0, 10, 24, 28, 32, 36, 38, 41, 45, 48, 52, 55, 62, 71]
    labels = [f'{i/24:.2f}s' for i in idx]
    labels = ['0.00 look','0.42 antic','1.00 step','1.17 plant','1.33 lean','1.50 reach',
              '1.58 reach','1.71 reach','1.88 grip','2.00 grip','2.17 lift','2.29 lift',
              '2.58 settle','2.96 settle']
    sheet = Image.new('RGB', (270*4, (480+30)*4), 'black')
    dr = ImageDraw.Draw(sheet)
    for k, i in enumerate(idx):
        im = Image.open(os.path.join(FRAMES, f'f{i:02d}.png')).resize((270,480))
        x, y = 270*(k % 4), 510*(k // 4)
        sheet.paste(im, (x, y)); dr.text((x+8, y+488), labels[k], fill='white')
    sheet_path = os.path.join(OUTDIR, 'contact_sheet_diag3s_fix.png')
    sheet.save(sheet_path)
    # numeric verification
    planted_l = sorted(set(tuple(c['foot_l']) for c in checks))
    r_before = sorted(set(tuple(c['foot_r']) for c in checks if c['sec'] < 0.45))
    r_after = sorted(set(tuple(c['foot_r']) for c in checks if c['sec'] >= 1.20))
    gold_deltas = [math.hypot(checks[i+1]['gold'][0]-checks[i]['gold'][0],
                              checks[i+1]['gold'][1]-checks[i]['gold'][1]) for i in range(N-1)]
    report = {
        'spec': f'{OW}x{OH} {FPS}fps {N} frames {DUR}s fixed camera cached plate',
        'frames_time_s': round(frames_t,2), 'encode_time_s': round(enc_t,2),
        'total_time_s': round(frames_t+enc_t,2),
        'unique_frame_hashes': len(set(c['sha'] for c in checks)),
        'planted_left_foot_positions': planted_l,
        'right_foot_before_step': r_before, 'right_foot_after_plant': r_after,
        'upper_arm_len_range': [min(c['upper'] for c in checks), max(c['upper'] for c in checks)],
        'forearm_len_range': [min(c['fore'] for c in checks), max(c['fore'] for c in checks)],
        'elbow_deg_at_grip_f45': checks[45]['elbow_deg'],
        'elbow_deg_range': [min(c['elbow_deg'] for c in checks), max(c['elbow_deg'] for c in checks)],
        'gold_max_frame_delta_px': round(max(gold_deltas),1),
        'gold_final': checks[-1]['gold'],
        'checks': checks,
    }
    with open(os.path.join(OUTDIR,'diag3s_fix_checks.json'),'w') as f:
        json.dump(report, f, indent=1)
    txt = (f"3s diagnostic vault preview (not approved, not 5s, no Ricks Clips claim)\n"
           f"{OW}x{OH}, {FPS}fps, {N} frames, fixed camera, cached clean plate, silent\n"
           f"Composite: {frames_t:.2f}s  Encode: {enc_t:.2f}s  Total: {frames_t+enc_t:.2f}s\n"
           f"Unique frame hashes: {report['unique_frame_hashes']}/{N}\n"
           f"Planted left foot positions: {planted_l}\n"
           f"Right foot before/after step: {r_before} -> {r_after}\n"
           f"Arm lengths upper {report['upper_arm_len_range']} forearm {report['forearm_len_range']} (stage px, fixed)\n"
           f"Elbow angle at grip: {report['elbow_deg_at_grip_f45']} deg (180=straight)\n"
           f"Gold max per-frame move: {report['gold_max_frame_delta_px']}px, final {report['gold_final']}\n")
    open(os.path.join(OUTDIR,'diag3s_fix_report.txt'),'w').write(txt)
    print(txt); print('OUT', out); print('SHEET', sheet_path)

if __name__ == '__main__':
    main()
