# Cinematic Stickman Studio

A free, open-source, reusable studio for making vertical (9:16) cartoon
shorts on a computer with no GPU and no paid tools.

It combines two parts:

1. **Cached Blender 3D background plates** — detailed scenes (a bank
   exterior, lobby and vault) are rendered once in Blender, then reused.
2. **A 2D character rig in Python (pycairo)** — a modular character with
   fixed limb lengths, two-bone IK arms and legs, planted feet, gaze
   targets, grip hands, expressions and costumes, composited over the
   plates with lighting that matches the scene.

Everything is procedural and original. No paid APIs, no stock assets and
no copyrighted material are used.

## What works today

- Modular character: multiple views, 12 expressions, costumes, hats,
  holding hands, props (gold bar, briefcase, lantern, flashlight, shovel)
- Rig with fixed proportions, two-bone IK, reach limits, foot locking,
  torso lean/weight shift and grip contact for picking up objects
- Blender scene builders for the bank exterior, interior and vault,
  plus a procedural material library (gold, brass, steel, marble,
  concrete, brick, wood, glass and more)
- JSON story format and a command-line still renderer
- Short animation tests: eased, non-sliding movement with anticipation,
  walk bounce, foot arcs and secondary motion (see `engine/vault_*.py`)

## Requirements

- Python 3.10+
- `pip install -r requirements.txt` (pycairo, Pillow, numpy)
- Blender 4.x/5.x only if you want to re-render the background plates;
  ready-made plates are included in `cache/`
- FFmpeg for assembling animation frames into MP4

## Quick start

Render the example story stills (540x960 preview):

```bash
python render_story.py stories/bank_story.json --preview
```

Full size (1080x1920):

```bash
python render_story.py stories/bank_story.json --final
```

Character sheets and scene composites:

```bash
python render_story.py --turnaround
python render_story.py --expressions
python render_story.py --bank-interior
python render_story.py --bank-vault
python render_story.py --bank-exterior
```

Re-render a Blender plate (example):

```bash
blender -b --python blender_scenes/phase15_scenes.py -- interior cache/phase15/interior_plate.png blender_scenes/phase15/bank_interior_v2.blend 720 1280 24
```

## Project layout

- `engine/` — character, rig, compositing and animation code
- `blender_scenes/` — Blender Python scene builders
- `materials/` — procedural Blender material presets
- `characters/`, `stories/` — JSON presets and example story
- `cache/` — pre-rendered background plates and occlusion masks
- `previews/` — example frames
- `documentation/` — render and rig reports with measured timings

## Roadmap

- More locations and character presets
- A general story-to-animation pipeline (today the animation tests are
  scene-specific)
- Audio/subtitle engine and camera moves over the cached plates
- Tests and a small example gallery

## License

MIT — see `LICENSE`.
