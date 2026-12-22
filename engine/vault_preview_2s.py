"""2s low-cost vault preview: 540x960, 12fps, fixed camera, no effects.
Reuses Phase 2 rig choreography time-compressed; body parts/joints animated
separately, planted feet world-locked, gold separate from clean plate.
"""
import cairo, math, os, subprocess, time
from engine.character_v2 import draw_character_v2, draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
from engine.composite_v2 import _plate, W, H
from engine.vault_animation import frame_params, PLATE, GOLD0, GROUND, CH, ss

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(ROOT, 'renders/preview2s')
FRAMES = os.path.join(OUTDIR, 'frames')
FPS, DUR, N = 12, 2.0, 24
OW, OH = 540, 960

def render_frame(sec, plate_img):
    # map 2s preview onto full 5s choreography beats
    s = sec * 2.5
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, OW, OH)
    ctx = cairo.Context(surf)
    ctx.scale(OW / W, OH / H)  # fixed camera: no zoom/pan
    _plate(ctx, PLATE, zoom=1.38)
    cx, cfg, t_rig, hand, gold, gold_angle, grip_f = frame_params(s)
    def table_fg(alpha):
        if alpha <= 0: return
        ctx.save()
        ctx.move_to(W*0.63, H*0.625); ctx.line_to(W, H*0.625)
        ctx.line_to(W, H*0.72); ctx.line_to(W*0.63, H*0.72); ctx.close_path(); ctx.clip()
        ctx.translate(W/2, H/2); ctx.scale(1.38*W/plate_img.get_width(), 1.38*H/plate_img.get_height())
        ctx.translate(-plate_img.get_width()/2, -plate_img.get_height()/2)
        ctx.set_source_surface(plate_img, 0, 0); ctx.paint_with_alpha(alpha); ctx.restore()
    if s >= 3.12: table_fg(1.0)
    info = draw_character_v2(ctx, cx, GROUND, CH, cfg, t=t_rig)
    actual_hand = info['hands'][1]
    lift = ss(3.12, 3.6, s)
    if lift < 1.0:
        ctx.set_source_rgba(0, 0, 0, 0.35*(1-lift))
        ctx.save(); ctx.translate(GOLD0[0], GOLD0[1]+26); ctx.scale(62, 9)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.restore(); ctx.fill()
    draw_gold_bar(ctx, gold[0], gold[1], 118, LIGHT_PRESETS['vault_warm'], angle=gold_angle)
    if grip_f > 0:
        draw_grip_fingers(ctx, (actual_hand[0]+16, actual_hand[1]+4), CH,
                          LIGHT_PRESETS['vault_warm'], angle=0.10, depth=0.55+0.45*grip_f)
    table_fg(1.0 - ss(3.12, 3.45, s))
    return surf

def main():
    os.makedirs(FRAMES, exist_ok=True)
    plate_img = cairo.ImageSurface.create_from_png(PLATE)
    t0 = time.time()
    for i in range(N):
        render_frame(i / FPS, plate_img).write_to_png(os.path.join(FRAMES, f'f{i:02d}.png'))
    frames_t = time.time() - t0
    out = os.path.join(OUTDIR, 'vault_preview_2s.mp4')
    t1 = time.time()
    subprocess.run(['ffmpeg', '-y', '-framerate', str(FPS), '-i', os.path.join(FRAMES, 'f%02d.png'),
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium',
                    '-movflags', '+faststart', out], check=True, capture_output=True)
    enc_t = time.time() - t1
    from PIL import Image, ImageDraw
    idx = [0, 6, 14, 18, 23]
    labels = ['0.0s start', '0.5s step', '1.2s grip', '1.5s lift', '1.9s end']
    sheet = Image.new('RGB', (270*5, 480+28), 'black')
    d = ImageDraw.Draw(sheet)
    for k, i in enumerate(idx):
        im = Image.open(os.path.join(FRAMES, f'f{i:02d}.png')).resize((270, 480))
        sheet.paste(im, (270*k, 0)); d.text((270*k+8, 486), labels[k], fill='white')
    sheet.save(os.path.join(OUTDIR, 'contact_sheet.png'))
    report = (f'2s vault preview benchmark\n540x960, {FPS}fps, {N} frames, fixed camera, no effects/audio\n'
              f'Composite frames: {frames_t:.2f}s ({frames_t/N*1000:.0f}ms/frame)\n'
              f'FFmpeg encode: {enc_t:.2f}s\nBackground: cached clean plate, zero Cycles re-render\n')
    open(os.path.join(OUTDIR, 'benchmark_report.txt'), 'w').write(report)
    print(report); print('OUT', out)

if __name__ == '__main__':
    main()
