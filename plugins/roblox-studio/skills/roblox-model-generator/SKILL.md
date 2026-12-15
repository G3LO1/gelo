---
name: "roblox-model-generator"
description: "Build and edit Roblox props in Blender in a chosen style, texture them externally (PhotoCraft or any editor), export GLB and document them on a Figma model card. Use for /gelo model, model 3D w Blenderze, a prop or checkpoint in a given style, textures for an asset, comparing style variants, or a model card. Optional TRELLIS.2 starting mesh from a reference image (paid, opt-in)."
---

# Blender-first model workflow

Use this for static props, not rigged avatars. Blender is the editable source of truth. Keep the `.blend` alongside the export. For assets built around a precise silhouette or modular construction, make the geometry in Blender first. When a Blender MCP integration is already available, use it for editable geometry, scale, UVs and render. Without it, use background Blender or provide commands; never claim Blender ran if it did not.

Units and axes follow `../roblox-animation-vfx/references/blender.md` section 5: Unit System None, **1 Blender unit = 1 stud**, glTF export needs no scale settings, Studio 3D Importer with Scale Unit Stud.

1. **Brief and style:** function, size **in studs** (decide it against the avatar: an R15 is about 5 studs tall, so a pad a player must land on from a jump on a phone wants 8-12 studs), collision, the state(s) it must show, and a style from `references/styles.md` (A Toy Blockout, B Neon Industrial, C Painted Adventure, or a mix by its rules). Ask with AskUserQuestion, recommended option first. Set the triangle budget now (~1,000 for a simple prop is a project target; Roblox's limit is 20,000 per mesh).
2. **Blender:** separate named meshes per role and per material (one material per mesh), UVs unwrapped when textured, applied transforms, pivot where the prop is placed. Parts that move or change with state stay separate meshes (`Signal_*`). State must read **without colour** too: shape, pattern or motion (styles.md). Show a three-quarter view and check scale against a 5-stud avatar.
3. **Textures (PhotoCraft or another editor):** export a UV layout from Blender if the art must align precisely. Make the maps in the editor and load them back into the Blender material. Size by on-screen size: 256 px for a ~5-stud prop, 512 for ~10, 1024 for ~20 (`blender.md` section 7). Base color in sRGB; roughness, metalness and the OpenGL tangent-space normal map as Non-Color (normal through a Normal Map node). If the editor only exports an ordinary image, use it as base color; don't claim it contains the other maps.
4. **Render and Figma card:** same camera and light for every variant, no effects hiding the shape. `--render` writes `NAME.png` (orthographic 3/4, transparent background) and `NAME-card.svg`: `assets/model-card.svg` filled with the render, style, palette, size in studs and triangle count measured **after export**. Drag the SVG into Figma as a frame; add a small silhouette and map samples there. Figma documents the asset; it is not the 3D or UV editor.
5. **Roblox Studio:** `model.py --check NAME.glb` (offline triangle and structure check; not a visual check), then File → Import (3D Importer: Scale Unit Stud, Import Only as a Model for multi-part files). Inspect scale, materials and collision (CollisionFidelity Box/Hull for props). Glow does not come over from glTF: set `Material = Neon` on the `Signal_*` parts in Studio and put a light beside them if they must light anything. Leave Upload to Roblox off unless asked to publish. For whole prop sets, exact pivots and grip points use `model_batch.py` from `roblox-animation-vfx` (it also takes `.glb`); for a scene audit `blender_check.py` (mode model).

## Offline sample: checkpoint in two styles

No key, no network. Blender 4.3+ (tested on 5.3); use the full path to the Blender binary if it is not on PATH. From the repo root:

```bash
skill=plugins/roblox-studio/skills/roblox-model-generator
for style in toy-blockout neon-industrial; do
  blender -b --factory-startup --python-exit-code 1 --python "$skill/scripts/blender_prop.py" -- \
    --sample-checkpoint --style "$style" --output "./checkpoint-$style" --render
  python3 "$skill/scripts/model.py" --check "./checkpoint-$style.glb"
done
```

PowerShell: `$skill = ".\plugins\roblox-studio\skills\roblox-model-generator"`, backslashes, `py -3` instead of `python3`, one `blender` line per style.

Both variants share one contract: 10 x 8 studs, walkable deck top at 1.1 studs, chevrons pointing along +Y (direction cue without colour), two beacons `Signal_Beacon_L/R` on the rear corners off the walkable deck. The checkpoint script changes state with colour **and** motion: raise the beacons (e.g. TweenService +1 stud) and switch them to Neon when touched. Toy Blockout is ~850 triangles in 5 meshes, Neon Industrial ~650 in 6 (measured on Blender 5.3). Open the `.blend`, adjust, re-export.

## Optional AI starting mesh from a reference

Use only when an AI starting mesh is wanted. It runs Microsoft's TRELLIS.2 through fal, not inside Blender, and needs no local GPU. First plan offline (no `--run`), then get approval for sending that specific local image and spending credits. Check [current provider pricing](https://fal.ai/models/fal-ai/trellis-2). Never request a key in chat or store it in game files. One paid submission per approval; check fal history before retrying.

```powershell
py -3 "$skill\scripts\model.py" .\reference.png --output .\rough.glb --for-blender
py -3 -m pip install fal-client==1.1.0
$env:FAL_KEY = Read-Host "fal API key" -MaskInput
py -3 "$skill\scripts\model.py" .\reference.png --output .\rough.glb --for-blender --run
Remove-Item Env:FAL_KEY
blender -b --factory-startup --python-exit-code 1 --python "$skill\scripts\blender_prop.py" -- --import-glb .\rough.glb --output .\prop --render
py -3 "$skill\scripts\model.py" --check .\prop.glb
```

`-MaskInput` requires PowerShell 7.2+. On other shells, set `FAL_KEY` locally through a secret manager. On macOS/Linux use `python3` and forward slashes. `--import-glb` decimates meshes above `--mesh-budget` (default 12,000); scale to studs and pivots are not set, so follow with `model_batch.py` or fix them in Blender. Inspect geometry, UVs and textures after any simplification. Never overwrite the original or publish automatically.

Sources: [TRELLIS.2](https://github.com/microsoft/TRELLIS.2), [provider API](https://fal.ai/models/fal-ai/trellis-2/api), [Roblox Importer](https://create.roblox.com/docs/studio/importer), [mesh specification](https://create.roblox.com/docs/art/modeling/specifications), [texture settings](https://create.roblox.com/docs/art/modeling/assign-textures).
