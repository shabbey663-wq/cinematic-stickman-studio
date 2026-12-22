"""25s original vault story on cached plates. 540x960 native, 24fps, 600 frames.
Scenes: exterior bank -> interior -> vault. Voice/SFX mixed in make_audio()."""
import cairo, math, os, subprocess, time, hashlib, json, random
import numpy as np
from engine.character_v2 import draw_character_v2, draw_gold_bar, draw_grip_fingers, LIGHT_PRESETS
from engine.composite_v2 import _glow, _vignette, W, H, GENT, BIZ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'renders/story25'); FRAMES = os.path.join(OUT, 'frames')
FPS, DUR, N = 24, 25.0, 600
OW, OH = 540, 960
PLATES = {
 'ext': os.path.join(ROOT,'cache/phase15/exterior_plate.png'),
 'int': os.path.join(ROOT,'cache/phase15/interior_plate.png'),
 'vault': os.path.join(ROOT,'cache/phase16/vault_clean_plate.png')}
IMG = {k: cairo.ImageSurface.create_from_png(v) for k,v in PLATES.items()}
GROUND = H*0.95; CH = 580.0; GOLD0 = (560.0, 781.0)
random.seed(7)
COINS = [(random.uniform(60,660), random.uniform(0,700), random.uniform(9,17),
          random.uniform(55,110), random.uniform(0,6.28)) for _ in range(42)]
DUST = [(random.uniform(0,W), random.uniform(0,H), random.uniform(1.5,3.5),
         random.uniform(4,14)) for _ in range(50)]

def ss(a,b,x):
    t=max(0.0,min(1.0,(x-a)/(b-a))); return t*t*(3-2*t)
def track(keys,sec):
    if sec<=keys[0][0]: return keys[0][1]
    for (t0,v0),(t1,v1) in zip(keys,keys[1:]):
        if sec<=t1:
            u=ss(t0,t1,sec)
            return tuple(v0[i]+(v1[i]-v0[i])*u for i in range(len(v0))) if isinstance(v0,tuple) else v0+(v1-v0)*u
    return keys[-1][1]
def plate(ctx,name,zoom=1.0,panx=0.0):
    img=IMG[name]; ctx.save(); ctx.translate(W/2+panx,H/2)
    ctx.scale(zoom*W/img.get_width(),zoom*H/img.get_height())
    ctx.translate(-img.get_width()/2,-img.get_height()/2)
    ctx.set_source_surface(img,0,0); ctx.paint(); ctx.restore()
def walk_feet(sec,cx_fn,t0,t1,spread=42,step=0.55,lift=34):
    """World-locked planted feet; swinging foot arcs to next plant."""
    feet={}
    for side,off in ((-1,0.0),(1,step)):
        # plant times for this foot
        plants=[]; t=t0+off
        while t<t1+step:
            plants.append((t,cx_fn(min(t,t1))+side*spread)); t+=2*step
        if sec<=plants[0][0]: feet[side]=(plants[0][1],GROUND); continue
        done=False
        for (ta,xa),(tb,xb) in zip(plants,plants[1:]):
            if ta<=sec<tb:
                swing_start=tb-step*0.82
                if sec<swing_start: feet[side]=(xa,GROUND)
                else:
                    u=ss(swing_start,tb,sec)
                    feet[side]=(xa+(xb-xa)*u,GROUND-math.sin(u*math.pi)*lift)
                done=True; break
        if not done: feet[side]=(plants[-1][1],GROUND)
    return feet
def still_feet(cx,spread=42): return {-1:(cx-spread,GROUND),1:(cx+spread,GROUND)}
def blink(sec): return any(a<sec<a+0.1 for a in (1.6,3.4,6.2,8.8,11.4,14.2,17.6,20.4,23.2))
def hero_cfg(sec,expr_from,expr_to,blend,gaze,hand=None,feet=None,lean=0.03,waist=0.05,
             action='idle',lighting='vault_warm',head_tilt=0.0,shadow_x=None):
    spring=sum(math.sin((sec-t)*math.pi*3)*math.exp(-(sec-t)*3.0) for t in (4.9,9.9,16.8,20.0) if sec>=t)
    cfg=dict(GENT,action=action,view='three_quarter_right',expr_from=expr_from,expr_to=expr_to,
        expr_blend=blend,gaze_target=gaze,lean=lean,waist_lean=waist,hip_dy=8+2*math.sin(sec*3.4),
        hip_tilt=0.05*math.sin(sec*math.tau*0.9) if action=='walk' else 0.0,
        torso_rotation=0.05+waist*0.3,weight_shift=0.25,knee_bend=0.08,
        foot_targets=feet,shadow_anchor_x=shadow_x,reach_side=1,hand_target=hand,
        lighting=lighting,light=dict(ambient=(1.0,0.82,0.58),intensity=0.65,brightness=0.96,shadow_alpha=0.55),
        hat_lag=0.05*spring,hat_dy=2.5*abs(spring),chain_sway=7*spring+2*math.sin(sec*5.6),
        head_tilt=head_tilt,blink=blink(sec),reach_arm_front=True,auto_reposition=False)
    return cfg
def biz_cfg(sec,expr_from,expr_to,blend,gaze,feet,action='idle'):
    return dict(BIZ,action=action,view='three_quarter_left',expr_from=expr_from,expr_to=expr_to,
        expr_blend=blend,gaze_target=gaze,lean=-0.03,waist_lean=-0.04,hip_dy=8,
        torso_rotation=-0.04,weight_shift=-0.2,knee_bend=0.08,foot_targets=feet,
        lighting='vault_warm',light=dict(ambient=(1.0,0.82,0.58),intensity=0.65,brightness=0.96,shadow_alpha=0.55),
        head_tilt=0.05*math.sin(sec*2.2),blink=blink(sec+0.37),auto_reposition=False)
def rings(ctx,x,y,sec,t0,col=(1,0.85,0.3)):
    for k in range(3):
        u=((sec-t0)*0.9+k/3)%1.0
        if sec<t0: continue
        ctx.set_source_rgba(*col,0.75*(1-u)); ctx.set_line_width(5)
        ctx.arc(x,y,18+u*95,-0.9,0.9); ctx.stroke()
        ctx.arc(x,y,18+u*95,math.pi-0.9,math.pi+0.9); ctx.stroke()
def sparkles(ctx,sec,n=14):
    for i in range(n):
        x=80+(i*97+int(sec*40))%560; y=300+(i*131)%520
        a=0.35+0.65*abs(math.sin(sec*6+i))
        ctx.set_source_rgba(1,0.86,0.25,a); ctx.set_line_width(4)
        r=7+5*math.sin(sec*8+i*2)
        ctx.move_to(x-r,y); ctx.line_to(x+r,y); ctx.move_to(x,y-r); ctx.line_to(x,y+r); ctx.stroke()
def coins(ctx,sec):
    u=ss(19.6,20.4,sec)
    if u<=0: return
    for x,y0,r,sp,ph in COINS:
        y=((y0+max(0,sec-19.6)*sp)%760)+180
        wob=math.sin(sec*7+ph)*10
        ctx.save(); ctx.translate(x+wob,y); ctx.scale(abs(math.cos(sec*6+ph))*0.85+0.15,1)
        ctx.set_source_rgba(0.98,0.78,0.22,0.95*u); ctx.arc(0,0,r,0,math.tau); ctx.fill_preserve()
        ctx.set_source_rgba(0.25,0.16,0.02,u); ctx.set_line_width(3); ctx.stroke()
        ctx.set_source_rgba(1,0.95,0.6,0.8*u); ctx.arc(-r*0.3,-r*0.3,r*0.28,0,math.tau); ctx.fill(); ctx.restore()
CAPTIONS=[(0.4,1.2,'AT MIDNIGHT'),(1.2,2.2,'A TINY BELL'),(2.2,3.4,'INSIDE THE BANK!'),
 (5.2,6.4,'HE FOLLOWED'),(6.4,7.6,'THE SOUND'),(7.6,8.6,'KNOCK... KNOCK...'),(8.6,9.8,'THE VAULT!'),
 (10.2,11.4,'ONE GOLD BAR'),(11.4,12.6,'SAT ALONE'),(12.6,14.2,'IT RANG ITSELF!'),
 (15.0,16.4,'HE PICKED IT UP'),(16.4,17.8,'IT GIGGLED!'),(17.8,19.6,'COINS DANCED!'),
 (20.2,21.6,'THE DOOR OPENED'),(21.6,23.4,'FINALLY...'),(23.4,25.0,'SOMEONE LISTENED!')]
def caption(ctx,sec):
    for a,b,txt in CAPTIONS:
        if a<=sec<b:
            pop=1+0.18*math.exp(-(sec-a)*7)
            ctx.save(); ctx.translate(W/2,H*0.735); ctx.scale(pop,pop)
            ctx.select_font_face('DejaVu Sans',cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(54 if len(txt)<14 else 44)
            ext=ctx.text_extents(txt); ctx.move_to(-ext.width/2-ext.x_bearing,0)
            ctx.text_path(txt); ctx.set_source_rgb(0,0,0); ctx.set_line_width(11)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
            ctx.set_source_rgb(1,0.85,0.1); ctx.fill(); ctx.restore(); return
def dust(ctx,sec):
    for x,y,r,sp in DUST:
        yy=(y+sec*sp)%H
        ctx.set_source_rgba(1,0.9,0.7,0.16); ctx.arc(x+math.sin(sec+yy*0.01)*8,yy,r,0,math.tau); ctx.fill()

def render(sec):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,OW,OH); ctx=cairo.Context(surf)
    ctx.scale(OW/W,OH/H)
    gold=None; grip=0.0; hand=None
    if sec<5:  # exterior night, hero walks in, bell rings from bank
        zoom=1.02+0.07*ss(0,5,sec)
        ctx.translate(360,760); ctx.scale(zoom,zoom); ctx.translate(-360,-760)
        plate(ctx,'ext',1.0,panx=-14*ss(0,5,sec))
        _glow(ctx,W*0.62,H*0.30,330,(1,0.72,0.36),0.16)
        cx_fn=lambda s: track([(0,150),(1,190),(3,255),(4.4,300),(5,305)],s)
        cx=cx_fn(sec); feet=walk_feet(sec,cx_fn,0,4.4) if sec<4.6 else still_feet(cx)
        expr=('neutral','curious',ss(1.2,2.4,sec)) if sec<3.6 else ('curious','shocked',ss(3.6,4.4,sec))
        draw_character_v2(ctx,cx,GROUND,CH,hero_cfg(sec,*expr,(560,520),feet=feet,
            action='walk' if sec<4.6 else 'idle',lighting='night_cool',shadow_x=cx),t=sec)
        if sec>1.0: rings(ctx,575,500,sec,1.0)
        sparkles(ctx,sec,6)
    elif sec<10:  # interior, follow knock to vault side
        s=sec-5; zoom=1.0+0.09*ss(0,5,s)
        ctx.translate(400,780); ctx.scale(zoom,zoom); ctx.translate(-400,-780)
        plate(ctx,'int',1.0,panx=-20*ss(0,5,s))
        _glow(ctx,W*0.5,H*0.28,360,(1,0.74,0.4),0.15)
        cx_fn=lambda x: track([(0,190),(2,245),(4,315),(5,330)],x)
        cx=cx_fn(s); feet=walk_feet(s,cx_fn,0,4.2) if s<4.4 else still_feet(cx)
        expr=('curious','shocked',ss(2.4,3.2,s)) if s<3.8 else ('shocked','curious',ss(3.8,4.8,s))
        draw_character_v2(ctx,cx,GROUND,CH,hero_cfg(sec,*expr,(640,620),feet=feet,
            action='walk' if s<4.4 else 'point',lighting='lobby_warm',shadow_x=cx),t=sec)
        if s>2.2: rings(ctx,625,610,sec,7.2,(1,0.75,0.35))
        dust(ctx,sec)
    else:  # vault 10-25 escalation
        s=sec-10
        zoom=1.0+0.10*ss(0,9,s)-0.04*ss(11,15,s)
        ctx.translate(400,820); ctx.scale(zoom,zoom); ctx.translate(-400,-820)
        plate(ctx,'vault',1.38)
        _glow(ctx,W*0.5,H*0.16,360,(1,0.72,0.36),0.20+0.06*math.sin(sec*5)*ss(19,20,sec))
        cx=track([(0,205),(1.5,248),(4,258),(6.8,262),(8,252),(15,238)],s)
        if s<1.6:
            cx_fn=lambda x: track([(0,205),(1.5,248)],x)
            feet=walk_feet(s,cx_fn,0,1.4)
        else: feet=still_feet(cx)
        hand=track([(0,(315,985)),(2,(345,978)),(4.2,(350,975)),(4.7,(338,958)),
                    (5.4,(430,895)),(6.1,(492,825)),(6.8,(518,773)),(7.0,(516,780)),
                    (7.6,(478,812)),(8.2,(442,832)),(9.5,(430,820)),(11,(425,812)),
                    (13,(432,820)),(15,(430,814))],s)
        bounce=abs(math.sin(max(0,s-9.6)*math.pi*1.6))*16*ss(9.6,10.4,s)*(1-ss(13.8,14.6,s))
        hand=(hand[0],hand[1]-bounce)
        if s<6.9: gold=(GOLD0[0],GOLD0[1]+3*ss(6.7,6.9,s)); ga=-0.03
        else: gold=(hand[0]+42,hand[1]+10); ga=-0.03+0.16*ss(6.9,8.2,s)+0.08*math.sin(s*7)*ss(9.6,10.4,s)
        grip=ss(6.55,6.9,s)
        if s<4: expr=('curious','shocked',ss(2.4,3.4,s))
        elif s<8.2: expr=('shocked','curious',ss(4.2,5.4,s))
        elif s<10.5: expr=('curious','shocked',ss(8.4,9.4,s))
        else: expr=('shocked','happy',ss(11.5,13.0,s))
        gaze=gold if s<11 else track([(11,gold),(12,(150.,680.)),(12.8,(630.,640.)),(13.8,gold),(15,gold)],s)
        waist=track([(0,0.04),(4.2,0.05),(4.7,-0.02),(6.1,0.24),(6.8,0.34),(8.2,0.13),(15,0.05)],s)
        lean=track([(0,0.02),(6.8,0.15),(8.2,0.06),(15,0.04)],s)
        action='walk' if s<1.6 else 'grip'
        # second character enters behind at 19s
        if sec>=18.8:
            bs=sec-18.8
            bcx_fn=lambda x: track([(0,112),(1.6,124),(3,132),(6.2,132)],x)
            bcx=bcx_fn(bs); bfeet=walk_feet(bs,bcx_fn,0,2.8,spread=38) if bs<3 else still_feet(bcx,38)
            bexpr=('neutral','shocked',ss(0.6,1.4,bs)) if bs<3 else ('shocked','happy',ss(3.2,4.6,bs))
            draw_character_v2(ctx,bcx,GROUND,CH*0.94,biz_cfg(sec,*bexpr,gold,bfeet,
                action='walk' if bs<3 else 'point'),t=sec)
        info=draw_character_v2(ctx,cx,GROUND,CH,hero_cfg(sec,*expr,gaze,hand=hand,feet=feet,
            lean=lean,waist=waist,action=action,shadow_x=cx+45,
            head_tilt=track([(0,0),(6.8,0.07),(9,-0.05),(12,-0.13),(13,0.11),(15,0)],s)),t=sec)
        _glow(ctx,cx+60,860,340,(1,0.70,0.34),0.10)
        lift=ss(6.95,7.3,s)
        if lift<1:
            ctx.set_source_rgba(0,0,0,0.35*(1-lift)); ctx.save()
            ctx.translate(GOLD0[0],GOLD0[1]+26); ctx.scale(62,9); ctx.arc(0,0,1,0,math.tau); ctx.restore(); ctx.fill()
        draw_gold_bar(ctx,gold[0],gold[1],138,LIGHT_PRESETS['vault_warm'],angle=ga)
        if grip>0:
            ah=info['hands'][1]
            draw_grip_fingers(ctx,(ah[0]+9,ah[1]+7),CH,LIGHT_PRESETS['vault_warm'],angle=0.10,depth=0.72+0.28*grip)
        if 2.6<s<6.8 or s>8.2: rings(ctx,gold[0],gold[1]-10,sec,12.6 if s<7 else 18.2)
        if s>8.2: sparkles(ctx,sec,16)
        coins(ctx,sec); dust(ctx,sec)
    _vignette(ctx,0.28); caption(ctx,sec)
    # quick fade at scene cuts
    for cut in (5,10):
        a=max(0,1-abs(sec-cut)/0.14)*0.85
        if a>0: ctx.set_source_rgba(0,0,0,a); ctx.rectangle(0,0,W,H); ctx.fill()
    return surf,gold

def make_audio():
    sr=44100; dur=25.0; n=int(sr*dur); mix=np.zeros((n,2),dtype=np.float64)
    def add(sig,t0,vol=1.0,pan=0.0):
        i=int(t0*sr); j=min(n,i+len(sig))
        if j>i:
            mix[i:j,0]+=sig[:j-i]*vol*(1-pan*0.4); mix[i:j,1]+=sig[:j-i]*vol*(1+pan*0.4)
    def tone(f0,f1,length,vol=0.3,decay=6):
        t=np.arange(int(sr*length))/sr; f=np.linspace(f0,f1,len(t))
        ph=np.cumsum(f)/sr*2*np.pi
        return np.sin(ph)*np.exp(-decay*t)*vol
    def noise(length,vol=0.2,decay=18,lp=0.25):
        x=np.random.default_rng(3).normal(0,1,int(sr*length))
        y=np.zeros_like(x); a=lp
        for i in range(1,len(x)): y[i]=y[i-1]+a*(x[i]-y[i-1])
        t=np.arange(len(x))/sr; return y*np.exp(-decay*t)*vol
    # footsteps
    for t in [0.4,0.95,1.5,2.05,2.6,3.15,3.7,5.4,5.95,6.5,7.05,7.6,10.4,10.95,19.2,19.75,20.3]:
        add(noise(0.12,0.55,26,0.16),t,0.5)
    # bell dings
    for t,f in [(1.2,1568),(2.2,1760),(3.4,1568),(12.7,1568),(13.6,2093),(16.9,1760),(20.4,2093),(23.6,1568),(24.3,2093)]:
        add(tone(f,f,0.7,0.20,5),t,0.8); add(tone(f*2.76,f*2.76,0.4,0.07,8),t,0.8)
    # knocks
    for t in (7.6,8.15,8.7): add(noise(0.16,0.9,20,0.10),t,0.9); add(tone(140,90,0.18,0.35,16),t,0.9)
    # funny: boing reach, pop grip, slide whistle lift, giggle blips, coin jingles
    add(tone(180,520,0.45,0.22,3),15.2,0.8)
    add(tone(700,180,0.14,0.30,20),16.85,0.9)
    add(tone(500,1500,0.8,0.13,2),17.1,0.7)
    for i,t in enumerate([17.9,18.15,18.4,18.7]): add(tone(900+i*160,1300+i*160,0.13,0.13,10),t,0.7)
    rng=np.random.default_rng(9)
    for t in np.arange(19.7,24.6,0.16):
        add(tone(rng.uniform(2400,4200),rng.uniform(2400,4200),0.16,0.055,22),float(t),0.8,pan=rng.uniform(-0.7,0.7))
    add(tone(300,900,0.5,0.16,3),20.2,0.8)  # door boing-open
    add(noise(0.8,0.25,4,0.08),20.2,0.5)
    # soft music pad under voice
    for i,chord in enumerate([(220,261.6,329.6),(174.6,220,261.6),(196,246.9,293.7),(164.8,196,246.9)]*2):
        t0=i*3.125; tt=np.arange(int(sr*3.125))/sr
        sig=sum(np.sin(2*np.pi*f*tt) for f in chord)/3*0.035*np.minimum(1,tt*2)*np.minimum(1,(3.125-tt)*2)
        add(sig,t0,1.0)
    sfx=os.path.join(OUT,'audio','sfx.wav')
    raw=(np.clip(mix,-1,1)*32767).astype('<i2').tobytes()
    subprocess.run(['ffmpeg','-y','-v','error','-f','s16le','-ar',str(sr),'-ac','2','-i','-','-c:a','pcm_s16le',sfx],input=raw,check=True)
    return sfx

def main():
    os.makedirs(FRAMES,exist_ok=True); os.makedirs(os.path.join(OUT,'audio'),exist_ok=True)
    t0=time.time(); hashes=[]
    reuse=os.environ.get('REUSE_FRAMES')=='1'
    for i in range(N):
        if reuse:
            p=os.path.join(FRAMES,f'f{i:03d}.png')
            hashes.append(hashlib.sha256(open(p,'rb').read()).hexdigest()[:12]); continue
        surf,gold=render(i/FPS); p=os.path.join(FRAMES,f'f{i:03d}.png'); surf.write_to_png(p)
        hashes.append(hashlib.sha256(open(p,'rb').read()).hexdigest()[:12])
        if i%120==0: print('frame',i,'/',N,round(time.time()-t0,1),'s',flush=True)
    frames_t=time.time()-t0
    sfx=make_audio(); voice=os.path.join(OUT,'audio','voice3.mp3')
    silent=os.path.join(OUT,'vault_story25_silent.mp4')
    t1=time.time()
    subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(FPS),'-i',os.path.join(FRAMES,'f%03d.png'),
        '-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','18',
        '-preset','medium','-movflags','+faststart',silent],check=True)
    final=os.path.join(OUT,'vault_story25_final.mp4')
    subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-i',voice,'-i',sfx,
        '-filter_complex','[1:a]adelay=400|400,volume=1.0[v];[2:a]volume=0.85[s];[v][s]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
        '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-t','25','-movflags','+faststart',final],check=True)
    enc_t=time.time()-t1
    from PIL import Image,ImageDraw
    idx=[0,48,96,132,168,216,252,300,360,408,456,504,552,599]
    labels=['0.0 ext','2.0 bell','4.0 shock','5.0 int','7.0 follow','9.0 knock','10.0 vault',
            '12.5 gold','15.0 reach','17.0 grip','19.0 giggle','21.0 coins','23.0 happy','24.96 end']
    cols=4; rows=4; sheet=Image.new('RGB',(270*cols,510*rows),'black'); dr=ImageDraw.Draw(sheet)
    for k,i in enumerate(idx):
        im=Image.open(os.path.join(FRAMES,f'f{i:03d}.png')).resize((270,480))
        x,y=270*(k%cols),510*(k//cols); sheet.paste(im,(x,y)); dr.text((x+8,y+488),labels[k],fill='white')
    sheet_path=os.path.join(OUT,'contact_sheet_story25.png'); sheet.save(sheet_path)
    report=dict(frames=N,fps=FPS,native='540x960',output='720x1280 upscale',
        frames_time_s=round(frames_t,2),encode_time_s=round(enc_t,2),
        unique_hashes=len(set(hashes)),final=final,sheet=sheet_path)
    json.dump(report,open(os.path.join(OUT,'story25_report.json'),'w'),indent=1)
    print(report)
if __name__=='__main__': main()
