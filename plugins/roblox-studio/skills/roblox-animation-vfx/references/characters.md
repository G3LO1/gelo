# Stylized low-poly characters for Roblox

From an idea or a drawing to a rigged character in Studio: NPCs, bosses, custom StarterCharacters, anime and chibi looks. Build steps adapted from CodePawl's character skills (`third-party.md`); limits checked against create.roblox.com (avatar/character-bodies/specifications, art/modeling/specifications, texture-specifications) on 27 December 2026. Tools and checks: `blender.md`. Motion: `animation.md`.

## Contents
1. Decide first
2. Budgets
3. Body
4. Head, face and hair
5. Paint and maps
6. Rig and weights
7. Into Studio
8. Faults and fixes

## 1. Decide first
Ask only what isn't known: player character or NPC, R15 or a custom rig, style with one or two references, how close the camera gets, how many are on screen at once. Then show a grey blockout from the front, side and three-quarter view before any detail.

- **Original design only.** Roblox removes characters copied from anime, films or other games. Take proportions, line and mood from a style, not a known face, outfit, name or logo.
- **15 separate parts** (one mesh per R15 part, bone-parented): simplest, no weights, joints hidden by overlapping round ends. Right for blocky and most low-poly looks.
- **One skinned mesh**: smooth elbows and knees, needs edge loops and clean weights (section 6).
- **R6** has no elbows or knees and suits only blocky designs. Check that the game allows it.

## 2. Budgets
Roblox's limits for avatar bodies on the Marketplace, and a sensible ceiling for any humanoid:

| Part | Triangles at most |
| --- | --- |
| Head | 4,000 |
| Upper + lower torso | 1,750 |
| Each arm with its hand | 1,248 |
| Each leg with its foot | 1,248 |
| Whole body | 10,742 |

A low-poly NPC needs 1,000-3,000 in all. Any other mesh: 20,000 at most, one material, closed, UVs within 0-1. Many enemies on screen: stay at the low end and share one texture.

## 3. Body
1. Measure the reference: how many heads tall (chibi 2-3, anime 6-7, realistic 7-8), and the heights of chin, shoulders, elbows, waist, crotch and knees. Write the numbers down and build to them.
2. Block out big parts with a Mirror modifier (Clipping on). Compare front, side and three-quarter views; the silhouette has to work in plain black.
3. Clothes are their own shapes: a jacket hem, cuff or boot top that steps outwards reads better than a painted line. Delete faces nobody sees inside sleeves and collars, then close what's left.
4. Arms and legs: 5-8 sides. Skinned joints get three edge loops across elbow, knee, shoulder and hip. Rest pose: a very slight bend, knees forward and elbows back, so IK knows which way to fold.
5. Hands: a mitten with a thumb is enough at normal camera distance.
6. Apply the Mirror before making left and right differ (hair, pockets, scars).

## 4. Head, face and hair
Never a box with a face painted on one flat side: from the side it reads as a mask.
- **Face**: a front patch with a real profile. Match the front view first, then pull rows in the side view: nose tip furthest, then brow and chin, and cheeks, temples and jaw corners back. Close the underside of the jaw.
- **Eyes**: large, a little below the middle of the face. Eye width about a third of the face's width; the upper lash line is the heaviest mark, the lower one thin. Small, high or wide-set eyes are why a face looks wrong: measure them on the reference.
- **Expressions and blinking**: give the face its own mesh with its own texture, and swap the texture in code (`neutral`, `blink`, `happy`, `hurt`). Preload them, or the first blink flashes.
- **Hair**: a cap over the skull, then bangs, side locks and back as tapered chunks with pointed tips. Few big shapes, 90-160 triangles for a simple style, more only near the camera. Each chunk has thickness: a single-sided card disappears from behind. Break the symmetry last.

## 5. Paint and maps
- UV map before painting. Flat colors first, then two or three steps per color (light, base, shadow), darker under the chin, hair and hem. No gradients over whole parts.
- Give the face and hands more texels than the soles. Leave 8 px around islands at 1024.
- One 1024 px texture covers a character; 512 is enough for a crowd NPC.
- **Matte cartoon look**: a `SurfaceAppearance` with your color map and a plain white roughness map (white = fully rough), no metalness. Without it, light glares off smooth plastic.
- A sculpted original: bake its wrinkles and seams with `scripts/bake_maps.py` (`blender.md` section 11).
- In Blender, look at colors with View Transform `Standard`: the default one greys them.

## 6. Rig and weights
- R15: Roblox's bone names and parents exactly, 1 unit = 1 stud, transforms applied, all scales 1.
- Hair, hats and the head's own parts follow `Head` 100%, a stiff collar or armor plate its one bone 100%. Automatic weights bleed the shoulder into the hair: fix that first.
- Blend elbows and knees over about the limb's own thickness. A sudden change turns faces inside out.
- At most 4 bones per vertex, adding up to 1, none on the root.
- Run `scripts/blender_check.py`: it checks all of this and bends every elbow, knee and spine bone 70 degrees.

## 7. Into Studio
1. Export with `blender_check.py --export` and import with the 3D Importer: R15 rig type for R15 names, Custom otherwise. Custom rigs can use R15 animations through Adaptive Animation (`animation.md` section 1).
2. Add the `SurfaceAppearance`. Check it at noon and at night in the game's own lighting, from the game's camera, next to a normal avatar.
3. Play idle, walk and one attack before finishing the details: problems at the shoulders and hips show there first.
4. `CollisionFidelity` `Box` on body parts, and `CanCollide`, `CanQuery` and `CanTouch` off on hair and decoration.
5. Upload with the account or group that owns the game, and wait for moderation before a release.

## 8. Faults and fixes

| What you see | Cause | Fix |
| --- | --- | --- |
| Crease or dark line down the middle | faces left on the mirror plane | delete them, Clipping on, merge by distance |
| Hair or collar stretches with the arm | automatic weights bled over | hair to `Head` 100%, collar to `UpperTorso` 100% |
| A vertex shoots away | weights add up to more than 1 | Normalize All |
| Knee folds the wrong way with IK | leg was perfectly straight at rest | bend it slightly forward at rest |
| Kneepad or stripe smears down the shin | one long face carries it | add an edge loop above and below |
| See-through gaps at neck or cuffs | missing underside faces | close them and paint them in the shadow color |
| Flat face like a mask | no profile in the side view | section 4: nose, brow, cheeks and jaw |
| Looks washed out next to the drawing | Blender's view transform, or Studio's exposure | `Standard` in Blender, then `Lighting.ExposureCompensation` and color correction in Studio |
| Lit side looks like wet plastic | no roughness map | white roughness map (section 5) |
