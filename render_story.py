#!/usr/bin/env python3
"""Cinematic Stickman Studio - still-frame renderer (animation after approval).
Story (JSON compatibility preserved):
  python render_story.py stories/bank_story.json --preview|--final [--scene N|--frame N]
Phase 1.5 test commands:
  python render_story.py --comparison|--turnaround|--expressions
  python render_story.py --bank-exterior|--bank-interior|--bank-vault
Scene commands composite Character V2 over cached Blender plates in cache/phase15/
(render plates first with blender_scenes/phase15_scenes.py; see README)."""
import argparse,json,os,sys,time,resource
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cairo
from engine.character_v2 import draw_character_v2
from engine import environments as env
ROOT=os.path.dirname(os.path.abspath(__file__))
PLATES={"bank_exterior":os.path.join(ROOT,"cache","phase15","exterior_plate.png"),
        "bank_vault":os.path.join(ROOT,"cache","phase15","vault_plate.png")}
PRESETS=json.load(open(os.path.join(ROOT,"characters/presets.json")))
LIGHTING={"bank_exterior":"night_cool","bank_interior":"lobby_warm","bank_vault":"vault_warm"}
def render_scene(scene,out_w,out_h):
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,1080,1920);ctx=cairo.Context(surf)
    t0=time.time();loc=scene["location"]
    if loc=="bank_exterior": env.frame_a(ctx,PLATES[loc])
    elif loc=="bank_interior": env.frame_b(ctx)
    elif loc=="bank_vault": env.frame_c(ctx,PLATES[loc])
    else: raise ValueError(f"location not implemented yet: {loc}")
    t_bg=time.time()-t0;t1=time.time()
    for ch in scene["characters"]:
        cfg=dict(PRESETS.get(ch.get("preset",""),{}));cfg.update({k:v for k,v in ch.items() if k not in ("preset","x","ground","height")})
        cfg.setdefault("lighting",LIGHTING.get(loc,"neutral"))
        if cfg.get("action")=="talk_gesture": cfg["action"]="talk_gesture"
        draw_character_v2(ctx,ch["x"]*1080,ch["ground"]*1920,ch["height"],cfg,t=0.12 if loc=='bank_interior' else 0.35)
    t_ch=time.time()-t1
    if (out_w,out_h)!=(1080,1920):
        small=cairo.ImageSurface(cairo.FORMAT_ARGB32,out_w,out_h);c2=cairo.Context(small)
        c2.scale(out_w/1080,out_h/1920);c2.set_source_surface(surf,0,0);c2.paint();surf=small
    return surf,t_bg,t_ch

def phase15(kind):
    from engine import sheets, composite_v2
    outdir=os.path.join(ROOT,"previews","phase15");os.makedirs(outdir,exist_ok=True)
    cache=os.path.join(ROOT,"cache","phase15")
    jobs={
      "comparison": lambda: sheets.comparison(os.path.join(outdir,"01_character_comparison.png")),
      "turnaround": lambda: sheets.turnaround(os.path.join(outdir,"02_character_turnaround.png")),
      "expressions": lambda: sheets.expression_sheet(os.path.join(outdir,"03_expression_sheet.png")),
      "bank_interior": lambda: composite_v2.interior(os.path.join(cache,"interior_plate.png"),
                                                     os.path.join(outdir,"04_bank_interior_v2.png")),
      "bank_vault": lambda: composite_v2.vault(os.path.join(cache,"vault_plate.png"),
                                               os.path.join(outdir,"05_bank_vault_v2.png")),
      "bank_exterior": lambda: composite_v2.exterior(os.path.join(cache,"exterior_plate.png"),
                                                     os.path.join(outdir,"06_bank_exterior_v2.png")),
    }
    t0=time.time();print(jobs[kind](),round(time.time()-t0,3),"sec")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("story",nargs="?")
    ap.add_argument("--preview",action="store_true");ap.add_argument("--final",action="store_true")
    ap.add_argument("--scene",type=int);ap.add_argument("--frame",type=int)
    for flag in ("comparison","turnaround","expressions","bank-exterior","bank-interior","bank-vault"):
        ap.add_argument("--"+flag,action="store_true")
    a=ap.parse_args()
    for flag in ("comparison","turnaround","expressions","bank_exterior","bank_interior","bank_vault"):
        if getattr(a,flag): phase15(flag);return
    if not a.story: ap.error("story JSON required (or a Phase 1.5 test flag)")
    story=json.load(open(a.story));w,h=(540,960) if a.preview else (1080,1920)
    scenes=story["scenes"]
    if a.scene: scenes=[scenes[a.scene-1]]
    if a.frame is not None: scenes=[scenes[min(a.frame//max(1,story.get("fps",24)),len(scenes)-1)]]
    os.makedirs(os.path.join(ROOT,"previews"),exist_ok=True);report=[]
    for sc in scenes:
        t0=time.time();surf,tbg,tch=render_scene(sc,w,h)
        out=os.path.join(ROOT,"previews",f"frame_{sc['id']}_{sc['location']}.png");surf.write_to_png(out)
        report.append({"scene":sc["id"],"file":out,"size":[w,h],"bg_sec":round(tbg,3),"char_sec":round(tch,3),"total_sec":round(time.time()-t0,3)})
        print(report[-1])
    print("peak_rss_mb",round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))
    json.dump(report,open(os.path.join(ROOT,"previews/report.json"),"w"),indent=1)
if __name__=="__main__": main()
