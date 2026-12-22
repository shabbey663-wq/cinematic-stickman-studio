"""Phase 2: 5s vault animation prototype.
Cached clean plate (no Cycles re-render) + Character V2 rig + movable gold.
720x1280, 24fps, 120 frames, H.264 yuv420p + subtle synthesized SFX.
"""
import cairo, math, os, time, resource, subprocess, wave, struct, random
from engine.character_v2 import draw_character_v2, draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
from engine.composite_v2 import _plate, _glow, _vignette, W, H, GENT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLATE = os.path.join(ROOT, 'cache/phase16/vault_clean_plate.png')
OUTDIR = os.path.join(ROOT, 'renders/phase2')
FRAMES = os.path.join(OUTDIR, 'frames')
FPS, DUR, N = 24, 5.0, 120
GOLD0 = (W*0.778, H*0.610)          # on table (560, 781)
GRIP0 = (GOLD0[0]-42, GOLD0[1]-10)  # hand palm behind gold
CH = 540.0
GROUND = H*0.95

def ss(a, b, x):
    t = max(0.0, min(1.0, (x-a)/(b-a)))
    return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def lerp2(p, q, t): return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))

def ease_io(t): return 4*t*t*t if t<0.5 else 1-((-2*t+2)**3)/2
def ease_out(t): return 1-(1-t)**3
def seg(a,b,x): return max(0.0,min(1.0,(x-a)/(b-a)))

def frame_params(sec_raw):
    """Exact 5s choreography, stepped on 2s (12fps pose holds), eased moves."""
    sec = math.floor(sec_raw*12)/12.0  # stepped timing; camera stays smooth 24fps
    # --- walk: anticipation crouch, 2 world-locked steps, settle ---
    antic = ss(0.82,1.0,sec)*(1-ss(1.0,1.18,sec))
    cx = lerp(260, 328, ease_io(seg(1.0,2.0,sec))) - 7*antic
    cx += 3*ss(2.0,2.14,sec)*(1-ss(2.14,2.35,sec))  # stop overshoot settle
    spread = 39.0
    def step(a,b,x0,x1):
        t=ease_io(seg(a,b,sec)); lift=math.sin(seg(a,b,sec)*math.pi)*20 if a<sec<b else 0
        return (lerp(x0,x1,t), GROUND-lift)
    if sec < 1.0:
        feet={-1:(260-spread,GROUND), 1:(260+spread,GROUND)}
    elif sec < 2.0:
        feet={-1:step(1.52,1.96,260-spread,328-spread),   # left plants, then steps
              1:step(1.06,1.50,260+spread,328+spread)}    # right steps first, then plants
    else:
        feet={-1:(328-spread,GROUND), 1:(328+spread,GROUND)}
    walk_bounce = (3+5*abs(math.sin(seg(1.0,2.0,sec)*math.pi*2))) if 1.0<=sec<2.0 else 0  # audit fix: was 10+11, knees over-bent
    # --- hand path with anticipation + IK arc + weight dip ---
    idle_hand = (cx + CH*0.170, GROUND - CH*0.360 + 8)
    chest_hand = (452, 830)  # audit fix: was 892, gold stopped at waist not chest
    if sec < 2.0:
        hand, action = idle_hand, ('walk' if sec >= 1.0 else 'idle')
    elif sec < 3.05:
        pull = ss(2.0,2.16,sec)*(1-ss(2.16,2.4,sec))       # anticipation pull-back
        t = ease_io(seg(2.16,2.88,sec))
        hand = lerp2((328+CH*0.170, GROUND-CH*0.360+8), GRIP0, t)
        hand = (hand[0]-16*pull, hand[1]-math.sin(t*math.pi)*34-10*pull)  # high IK arc
        hand = (hand[0], hand[1] + 5*ss(2.88,3.05,sec))    # grip weight test dip
        action = 'grip'
    elif sec < 4.0:
        t = ease_io(seg(3.12,3.95,sec))
        hand = lerp2((GRIP0[0],GRIP0[1]+5), chest_hand, t)
        hand = (hand[0], hand[1]-math.sin(t*math.pi)*14)   # lift arc
        action = 'grip'
    else:
        settle = math.sin((sec-4.0)*math.pi*3)*4*math.exp(-(sec-4.0)*3)
        hand, action = (chest_hand[0], chest_hand[1]+settle), 'grip'
    if sec < 3.12:
        gold, gold_angle = GOLD0, -0.03
        if sec >= 2.88: gold = (GOLD0[0], GOLD0[1]+3*ss(2.88,3.05,sec))  # weight press
    else:
        gold = (hand[0]+42, hand[1]+10)
        gold_angle = lerp(-0.03,0.10,ease_out(seg(3.12,4.0,sec))) + \
            (math.sin((sec-4.0)*math.pi*3.2)*0.05*math.exp(-(sec-4.0)*3) if sec>=4.0 else 0)
    # waist bend: anticipation back, deep bend to reach, straighten w/ overshoot
    lean = (-0.05*antic + 0.17*ease_io(seg(2.16,2.88,sec))
            - 0.19*ease_io(seg(3.12,3.95,sec)) + 0.03*ss(3.95,4.3,sec))
    knee = 0.05 + 0.38*ease_io(seg(2.16,2.88,sec)) - 0.33*ease_io(seg(3.12,3.95,sec))
    dip = (9*antic + walk_bounce + 13*ss(2.88,3.12,sec)*(1-ss(3.12,3.6,sec))  # lift weight dip
           - 5*ss(3.6,3.95,sec)*(1-ss(3.95,4.35,sec)))                        # rise overshoot
    notice = ss(0.4,1.0,sec); finish = ss(4.0,4.5,sec)
    look_x = lerp(0.15,1.0,notice)*(1-finish)+0.05*finish
    look_y = lerp(0.0,0.55,notice)*(1-finish)
    if 3.12 <= sec < 4.0: look_x, look_y = 0.75, 0.35
    expr = 'neutral'
    if sec >= 0.7: expr = 'curious'
    if sec >= 4.25: expr = 'shocked'
    if sec >= 4.65: expr = 'happy'
    # secondary: hat lag + chain sway (spring after stops/lift), blink beats
    spring = (math.sin((sec-2.0)*math.pi*3)*math.exp(-(sec-2.0)*3.5) if sec>=2.0 else 0) + \
             (math.sin((sec-3.95)*math.pi*3)*math.exp(-(sec-3.95)*3) if sec>=3.95 else 0)
    hat_lag = -0.05*ss(1.0,1.3,sec)*(1-ss(1.8,2.1,sec)) + 0.045*spring
    chain_sway = (7*math.sin(seg(1.0,2.0,sec)*math.pi*2) if 1.0<=sec<2.0 else 0) + 6*spring
    cfg = dict(GENT, action=action, view='three_quarter_right', expression=expr,
               look_x=look_x, look_y=look_y, lean=lean, knee_bend=knee, body_dip=dip,
               foot_targets=feet, hat_lag=hat_lag, hat_dy=2.5*abs(spring),
               chain_sway=chain_sway, head_tilt=0.08*ss(2.16,2.88,sec)-0.08*ss(4.0,4.5,sec),
               torso_rotation=0.12*ss(2.16,2.88,sec)-0.06*ss(3.12,3.95,sec),
               weight_shift=0.45*ss(2.16,2.88,sec)-0.25*ss(3.12,3.95,sec),
               reach_side=1, hand_target=hand, lighting='vault_warm',
               blink=(0.62<sec<0.74) or (2.58<sec<2.70) or (4.52<sec<4.64))
    t_rig = sec if sec < 1.0 else 1.0+(sec-1.0)*0.92 if sec < 2.0 else 1.92+(sec-2.0)*0.25
    grip_fingers = ss(2.75,3.0,sec)
    return cx, cfg, t_rig, hand, gold, gold_angle, grip_fingers

def render_frame(sec, plate_img):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    zoom = 1.0 + 0.05*(sec/DUR)  # gentle cinematic push-in
    ctx.translate(W/2, H/2); ctx.scale(zoom, zoom); ctx.translate(-W/2, -H/2)
    _plate(ctx, PLATE, zoom=1.38)
    _glow(ctx, W*0.5, H*0.16, 360, (1, 0.72, 0.36), 0.20)
    cx, cfg, t_rig, hand, gold, gold_angle, grip_f = frame_params(sec)
    def table_fg(alpha):
        if alpha <= 0: return
        ctx.save()
        ctx.move_to(W*0.63, H*0.625); ctx.line_to(W, H*0.625)
        ctx.line_to(W, H*0.72); ctx.line_to(W*0.63, H*0.72); ctx.close_path(); ctx.clip()
        ctx.translate(W/2, H/2); ctx.scale(1.38*W/plate_img.get_width(), 1.38*H/plate_img.get_height())
        ctx.translate(-plate_img.get_width()/2, -plate_img.get_height()/2)
        ctx.set_source_surface(plate_img, 0, 0); ctx.paint_with_alpha(alpha); ctx.restore()
    # once lifted, gold is held IN FRONT of table: table layer goes behind character
    if sec >= 3.12: table_fg(1.0)
    info = draw_character_v2(ctx, cx, GROUND, CH, cfg, t=t_rig)
    actual_hand = info['hands'][1]
    # gold contact shadow on table fades as it lifts
    lift = ss(3.12, 3.6, sec)
    if lift < 1.0:
        ctx.set_source_rgba(0, 0, 0, 0.35*(1-lift))
        ctx.save(); ctx.translate(GOLD0[0], GOLD0[1]+26); ctx.scale(62, 9)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.restore(); ctx.fill()
    draw_gold_bar(ctx, gold[0], gold[1], 118, LIGHT_PRESETS['vault_warm'], angle=gold_angle)
    if grip_f > 0:
        draw_grip_fingers(ctx, (actual_hand[0]+16, actual_hand[1]+4), CH,
                          LIGHT_PRESETS['vault_warm'], angle=0.10, depth=0.55+0.45*grip_f)
    # foreground table front occludes gold base while on table; crossfades out on lift
    table_fg(1.0 - ss(3.12, 3.45, sec))
    _glow(ctx, W*0.5, H*0.42, 560, (1, 0.72, 0.38), 0.09)
    _vignette(ctx, 0.30)
    return surf

def make_audio(path):
    sr = 44100; dur = DUR; n = int(sr*dur)
    buf = [0.0]*n; rnd = random.Random(7)
    def add(start, fn, length, gain):
        s0 = int(start*sr)
        for i in range(int(length*sr)):
            if 0 <= s0+i < n: buf[s0+i] += gain*fn(i/sr)
    for st in (1.28, 1.78):  # footsteps: soft thump + noise scuff
        add(st, lambda t: math.sin(2*math.pi*72*t)*math.exp(-t*28), 0.16, 0.55)
        add(st, lambda t: (rnd.random()*2-1)*math.exp(-t*45), 0.07, 0.10)
    for f, g in [(2093, .20), (2637, .14), (3520, .10), (5233, .06)]:  # gold clink
        add(3.08, lambda t, f=f: math.sin(2*math.pi*f*t)*math.exp(-t*16), 0.45, g)
    add(4.30, lambda t: math.sin(2*math.pi*880*t)*math.exp(-t*10), 0.25, 0.05)  # soft sparkle
    peak = max(0.001, max(abs(x) for x in buf)); scale = 0.82/peak
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, x*scale))*32767)) for x in buf))

def main():
    os.makedirs(FRAMES, exist_ok=True)
    plate_img = cairo.ImageSurface.create_from_png(PLATE)
    t0 = time.time()
    for i in range(N):
        surf = render_frame(i/FPS, plate_img)
        surf.write_to_png(os.path.join(FRAMES, f'f{i:03d}.png'))
        if i % 30 == 0: print(f'frame {i}/{N}', flush=True)
    frames_t = time.time()-t0
    audio = os.path.join(OUTDIR, 'sfx.wav'); make_audio(audio)
    out = os.path.join(OUTDIR, 'vault_animation_test.mp4')
    t1 = time.time()
    subprocess.run(['ffmpeg', '-y', '-framerate', str(FPS), '-i', os.path.join(FRAMES, 'f%03d.png'),
                    '-i', audio, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
                    '-preset', 'medium', '-c:a', 'aac', '-b:a', '128k', '-shortest',
                    '-movflags', '+faststart', out], check=True, capture_output=True)
    enc_t = time.time()-t1
    # 5-frame sample strip + GIF preview
    from PIL import Image
    idx = [6, 36, 66, 90, 114]
    strip = Image.new('RGB', (216*5, 384), 'black')
    for k, i in enumerate(idx):
        im = Image.open(os.path.join(FRAMES, f'f{i:03d}.png')).resize((216, 384))
        strip.paste(im, (216*k, 0))
    strip.save(os.path.join(OUTDIR, 'sample_strip.png'))
    gif_frames = [Image.open(os.path.join(FRAMES, f'f{i:03d}.png')).resize((270, 480)).convert('P', palette=Image.ADAPTIVE)
                  for i in range(0, N, 4)]
    gif_frames[0].save(os.path.join(OUTDIR, 'preview.gif'), save_all=True,
                       append_images=gif_frames[1:], duration=int(1000/(FPS/4)), loop=0)
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    report = (f'Phase 2 vault animation benchmark\n'
              f'Resolution 720x1280, {FPS}fps, {N} frames, {DUR}s, H.264 yuv420p\n'
              f'Composite frames time: {frames_t:.2f}s ({frames_t/N*1000:.0f}ms/frame)\n'
              f'FFmpeg encode time: {enc_t:.2f}s\nTotal build: {frames_t+enc_t:.2f}s\n'
              f'Peak RAM (python process): {peak_mb:.0f} MB\n'
              f'Background: cached clean plate, zero Cycles re-render\n')
    open(os.path.join(OUTDIR, 'benchmark_report.txt'), 'w').write(report)
    print(report); print('OUT', out)

if __name__ == '__main__':
    main()
