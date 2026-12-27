# Animation Motion Checks Implementation Plan

> Status: carried out on 27 December 2026 (all 9 tasks). Found on the way and fixed: `model_batch.py` tore flat-shaded GLB files apart when decimating (vertices split at hard edges are now joined first).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `anim_accept.py` catches clips that move wrong (elbows and knees bent backwards, one-frame twitches, limbs spinning the long way, loops that stall), and the repo no longer refers to the YouTube channel behind the last rollout.

**Architecture:** The new checks go into the existing per-frame loop of `check_clip()` and report through the existing `Report`. Each check is a small function over sampled poses, so it can be tested on its own. Guidance goes into `references/animation.md`.

**Tech Stack:** Python 3.13, `bpy` 5.3.0, Bash, Lune 0.10.4 (existing suites).

**Spec:** none; the decisions and measurements below replace it.

## Decisions

- All seven features of the last rollout stay: it is our own code, covered by tests. Only the log that names the channel and its videos goes. Its "still to do in Studio" lists move to a neutral checklist, because nothing else records them.
- The useful parts of the external skills repo reviewed on 2026-12-27 are taken over, improved and fitted to Roblox. Parts under MIT (Keyframe Coach by Guilherme Mateus; CodePawl's 3d-generalist skills) are adapted, with their notices in `references/third-party.md`, which travels with the skill and the LLM pack. Parts without a licence are not copied: the checks they inspired (joints, twitches) are our own code with our own measured thresholds.
- Git history is not rewritten: commit `e061754` names the channel in its message, and rewriting `main` would break 9 open pull requests.
- Characters: a reference built on the MIT parts, not a separate skill.

## Measured on the test rigs (2026-12-27)

| Clip | Today's checker | Measurement behind the threshold |
| --- | --- | --- |
| Left elbow bent 60 deg backwards | 0 problems | clean clips bend 0 to 92 deg the right way |
| Arm out and back 40 deg within one frame | 0 problems | clean clips have no out-and-back step over 15 deg |
| Quaternion key with the opposite sign | 0 problems | limb turns 119 deg in one frame |
| Walk eased in and out at the loop point | not checked | seam speed 0.07 to 0.11 of the median; clean walks 0.65 or more |
| `Chop` after a floating `Walk` | false FAIL | passes with `--only Chop`: the pose leaks between clips |

## Global Constraints

- `anim_accept.py` stays one self-contained file (it is pasted into a Blender MCP code tool) and never saves the .blend.
- Python 3.13 and `bpy` 5.3.0 in tests; code must also accept Blender's pre-4.4 `action.fcurves`.
- FAIL makes the exit code 1; WARN does not.
- Settings are camelCase, listed in `DEFAULTS` (`anim_accept.py`) and `TOLERANCES` (`anim_manifest.py`), and can be overridden per animation.
- Repo text is English. After a skill's docs change, run `python3 llm/build.py` and commit `llm/dist`.
- No version bump: that happens at release.

## Review Focus

1. The user runs it in their open Blender scene: pose, assigned action and current frame are the same afterwards (Task 2).
2. A rig whose rest pose is a T-pose: a normal elbow bend is not called backwards (Task 3).
3. A fast, legitimate strike (90 deg in 3 frames between holds) gives no FAIL or WARN (Task 4).
4. A clip baked on every frame with mixed quaternion signs is fine, because the export samples whole frames (Task 4).
5. A breathing idle that rests at both ends is not called stalled (Task 5).

## File Structure

| File | Change |
| --- | --- |
| `docs/*-rollout.md` | deleted (the one file there; not named here so the Task 1 search stays clean) |
| `docs/studio-checklist.md` | new: what still needs Roblox Studio |
| `plugins/roblox-studio/skills/roblox-animation-vfx/scripts/anim_accept.py` | new checks, pose reset and restore |
| `plugins/roblox-studio/skills/roblox-animation-vfx/scripts/anim_manifest.py` | new tolerance names |
| `tests/roblox-animation-vfx/anim_accept_test.py`, `bad_accept.json`, `run.sh` | new cases |
| `.../references/animation.md`, `.../references/blender.md`, `.../SKILL.md`, both READMEs, `.github/workflows/ci.yml`, `llm/dist` | docs |

`$PY` below is a Python with `bpy`: `uv venv --python 3.13 /tmp/bv && uv pip install --python /tmp/bv/bin/python bpy==5.3.0 pillow`, then `PY=/tmp/bv/bin/python`. The Blender test command, called **ACCEPT**:

```bash
A=plugins/roblox-studio/skills/roblox-animation-vfx; $PY tests/roblox-animation-vfx/anim_accept_test.py $A/scripts/anim_accept.py $A/assets/examples/animations.json /tmp/accept
```

Baseline: `27 passed, 0 failed`.

---

### Task 1: Replace the rollout log with a Studio checklist

**Files:**
- Create: `docs/studio-checklist.md`
- Delete: `docs/*-rollout.md`

- [ ] **Step 1: Write `docs/studio-checklist.md`.** Title `# Still to check in Roblox Studio`, one intro line, then seven `##` sections in the log's order (Layered VFX, UI components, Batch models, Retargeted animations, Sound effects, Scenes and thumbnails, Map slices). Under each, copy that section's "Still to do" items unchanged as `- [ ]` items. Leave out sources, video links, "Landed" and "Verified".
- [ ] **Step 2: Count the items.** Run `grep -c '^- \[ \]' docs/studio-checklist.md`. Expected: `21`, one for each item in the log.
- [ ] **Step 3: Delete the log and search.**

```bash
git rm docs/*-rollout.md && git grep -niE "y[o]rus|youtube\.com|youtu\.be"
```

Expected: the search prints nothing.

- [ ] **Step 4: Commit** `Replace the rollout log with a Studio checklist`

### Task 2: Start every clip from the rest pose and leave the scene as it was

**Files:**
- Modify: `anim_accept.py` (`assign`, `run`)
- Test: `anim_accept_test.py`

**Interfaces:**
- Produces: `assign(armature, action)` resets every pose bone's `matrix_basis` to identity before assigning; `run()` keeps its signature.

- [ ] **Step 1: Write the failing tests** after the "broken variants" loop:

```python
print("clips don't affect each other or the open scene")
build(float_by=0.3)
grounded_chop = manifest_with(os.path.join(tmp, "grounded.json"), Chop={"grounded": True})
report = run(grounded_chop)
ok(has(report, "PASS", "Chop [R15]: feet: a foot on the floor on every frame"), "a floating Walk doesn't leak into Chop", report)

build()
rig = bpy.data.objects["R15"]
rig.animation_data.action = bpy.data.actions["Walk"]
bpy.context.scene.frame_set(7)
rig.pose.bones["Head"].matrix_basis = Matrix.Rotation(0.5, 4, "Z")  # unkeyed: only in the open scene
update()
before = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
run(example)
same = all((b.matrix_basis.to_quaternion().rotation_difference(before[b.name].to_quaternion()).angle < 1e-3) for b in rig.pose.bones)
ok(rig.animation_data.action.name == "Walk" and bpy.context.scene.frame_current == 7 and same, "action, frame and unkeyed pose are restored")
```

- [ ] **Step 2: Run ACCEPT.** Expected: both new checks FAIL, the first with `no foot on the floor on frames 1-21`.
- [ ] **Step 3: Implement.** `assign` resets the pose. `run` records, for every armature from `find_rigs()`, the action, action slot and each bone's `matrix_basis`, plus `scene.frame_current`; it restores them in a `finally`, with `matrix_basis` last because `frame_set` re-evaluates the action.
- [ ] **Step 4: Run ACCEPT.** Expected: `29 passed, 0 failed`.
- [ ] **Step 5: Commit** `Check each clip from the rest pose and restore the open scene`

### Task 3: Elbows and knees bend the right way

**Files:**
- Modify: `anim_accept.py`, `anim_manifest.py` (`TOLERANCES`)
- Test: `anim_accept_test.py`, `bad_accept.json`, `run.sh`

**Interfaces:**
- Produces: `hinge_bends(armature) -> dict[str, float]`: degrees at the current frame for `LeftLowerArm`, `RightLowerArm`, `LeftLowerLeg`, `RightLowerLeg`; positive is the natural way; a joint is left out when its bones are missing or its direction is unclear.
- Produces: setting `jointTolerance` (default `10`), constant `FOLD_LIMIT = 155`.

- [ ] **Step 1: Write the failing tests.** Shared helper, then the cases:

```python
def key_bone(bone, turns, axis="X", clip="Chop"):
    """Keys `bone` of the R15 rig in `clip`: {frame: degrees}."""
    rig = bpy.data.objects["R15"]
    namespace["assign"](rig, bpy.data.actions[clip])
    for frame, degrees in turns.items():
        rig.pose.bones[bone].matrix_basis = Matrix.Rotation(math.radians(degrees), 4, axis)
        update()
        key(rig, [bone], frame)
    return rig

print("joints")
every = range(1, 22)
build(); key_bone("LeftLowerArm", {f: 60 for f in every})
report = run(example)
ok(has(report, "FAIL", "Chop [R15]: LeftLowerArm bends backwards on frames 1-21 (up to 60 deg past straight)"), "elbow bent backwards", report)
build(); key_bone("LeftLowerArm", {f: -60 for f in every})
report = run(example)
ok(has(report, "PASS", "Chop [R15]: elbows and knees bend the right way"), "the same elbow bent forwards passes", report)
build(); key_bone("RightLowerLeg", {f: -60 for f in every})
ok(has(run(example), "FAIL", "Chop [R15]: RightLowerLeg bends backwards"), "knee bent forwards")
build(); key_bone("LeftLowerArm", {f: -165 for f in every})
ok(has(run(example), "WARN", "Chop [R15]: LeftLowerArm folds past 155 deg on frames 1-21"), "elbow folded too far warns")
build(); key_bone("LeftLowerArm", {f: 60 for f in every})
ok(not has(run(manifest_with(os.path.join(tmp, "loose.json"), Chop={"jointTolerance": 90})), "FAIL", "bends backwards"), "jointTolerance per clip")

bpy.ops.wm.read_factory_settings(use_empty=True)
T_ARMS = {"LeftUpperArm": ((1.0, 0, 3.6), (1.8, 0, 3.6)), "LeftLowerArm": ((1.8, 0, 3.6), (2.5, 0, 3.6)), "LeftHand": ((2.5, 0, 3.6), (2.9, 0, 3.6))}
rig = make_rig("R15", [(n, *T_ARMS.get(n, (h, t)), p) for n, h, t, p in R15], (0, 0, 0))
pose(rig, "LeftLowerArm", (0, -1, 0))  # forearm to the front
ok(80 < namespace["hinge_bends"](rig)["LeftLowerArm"] < 100, "T-pose rest: forearm to the front is a natural bend")
```

In `bad_accept.json` add `"jointTolerance": -5` to the manifest-level `accept`, and in `run.sh` next to the other `expect` lines:

```bash
expect "manifest: accept.jointTolerance must be a number >= 0" "negative joint tolerance"
```

- [ ] **Step 2: Run ACCEPT.** Expected: the new cases fail (`hinge_bends` raises `KeyError` at the T-pose case).
- [ ] **Step 3: Implement `hinge_bends`** with rest-pose axes, so the rig's facing and bone rolls don't matter:

```python
left = (LeftUpperLeg.head_local - RightUpperLeg.head_local).normalized()
up = (Head.head_local - LowerTorso.head_local).normalized()
front = left.cross(up)
# per joint; forearms fold to the front (+1), shins to the back (-1)
rest = upper bone's rest direction, head to tail
turn = upper.matrix (3x3) @ upper rest matrix (3x3) inverted
d = turn.inverted() @ (lower bone's posed direction)
along, across = d.dot(rest), sign * d.dot(front)
skip the joint when hypot(along, across) < 0.5       # bent sideways: no clear answer
bend = degrees(atan2(across, along))
```

- [ ] **Step 4: Report it in `check_clip`,** R15 only. FAIL when `bend < -jointTolerance`, WARN when `bend > FOLD_LIMIT`, otherwise the PASS line; use the message formats in the tests and `ranges()` for frames. Add `jointTolerance` to `DEFAULTS` and `TOLERANCES`.
- [ ] **Step 5: Run ACCEPT and** `bash tests/roblox-animation-vfx/run.sh`. Expected: 0 failed in both, and the clean scene still has no FAIL or WARN.
- [ ] **Step 6: Commit** `Report elbows and knees that bend backwards`

### Task 4: Twitches, snaps and limbs that spin the long way

**Files:**
- Modify: `anim_accept.py`, `anim_manifest.py` (`TOLERANCES`)
- Test: `anim_accept_test.py`

**Interfaces:**
- Consumes: `key_bone(bone, turns, axis, clip)` from Task 3.
- Produces: `local_rotations(armature) -> dict[str, Quaternion]`: each bone's evaluated rotation relative to its parent (from `pose.matrix`, so IK and constraints count).
- Produces: `check_clip` keeps `rotations: list[dict[str, Quaternion]]`, one per frame; Task 5 reads it.
- Produces: `turned(a: Quaternion, b: Quaternion) -> float`: shortest angle in degrees, 0 to 180.
- Produces: `flipped_keys(action, armature) -> list[tuple[str, int, int]]`: (bone, key frame, next key frame).
- Produces: settings `flickAngle` (default `25`) and `snapAngle` (default `60`).

- [ ] **Step 1: Write the failing tests:**

```python
print("twitches")
build(); key_bone("LeftUpperArm", {1: 0, 9: 0, 10: 40, 11: 0, 21: 0}, "Z")
ok(has(run(example), "FAIL", "Chop [R15]: LeftUpperArm flicks out and back at frame 10 (40 deg)"), "one-frame flick")
build(); key_bone("LeftUpperArm", {1: 0, 9: 0, 10: 80, 21: 80}, "Z")
report = run(example)
ok(has(report, "WARN", "Chop [R15]: LeftUpperArm snaps 80 deg between frames 9 and 10") and report.count("FAIL") == 0, "one-frame snap only warns", report)
build(); key_bone("LeftUpperArm", {1: 0, 9: 0, 10: 30, 11: 60, 12: 90, 21: 90}, "Z")
report = run(example)
ok(report.count("FAIL") == 0 and report.count("WARN") == 0, "a strike of 90 deg in 3 frames is fine", report)

def signed_keys(frames):
    """Chop with the left arm turning 20 deg; every second key has the opposite quaternion sign."""
    build()
    rig = bpy.data.objects["R15"]
    namespace["assign"](rig, bpy.data.actions["Chop"])
    bone = rig.pose.bones["LeftUpperArm"]
    for i, frame in enumerate(frames):
        turn = Matrix.Rotation(math.radians(20 * (frame - 1) / 20), 4, "X").to_quaternion()
        bone.rotation_quaternion = -turn if i % 2 else turn
        bone.keyframe_insert("rotation_quaternion", frame=frame)

signed_keys([1, 21])
ok(has(run(example), "FAIL", "Chop [R15]: LeftUpperArm turns the long way between keys 1 and 21"), "opposite quaternion signs on sparse keys")
signed_keys(range(1, 22))
report = run(example)
ok(report.count("FAIL") == 0, "the same signs on every frame are harmless", report)
```

- [ ] **Step 2: Run ACCEPT.** Expected: the flick, snap and sparse-sign cases fail; the two "is fine" cases pass.
- [ ] **Step 3: Implement.** With `step[i] = turned(frame i, frame i+1)` per bone:
  - flick, FAIL: `step[i-1]` and `step[i]` are both over `flickAngle`, and `turned(frame i-1, frame i+1)` is under half the smaller one. The message shows the larger step. For looped clips, also check the first frame against the frame before the last.
  - snap, WARN: `step[i] > snapAngle` and more than 4 times each neighbouring step. Skip it next to a reported flick.
  - long way, FAIL: neighbouring `rotation_quaternion` keys of one bone more than 1 frame apart with a negative dot product. Message: `{bone} turns the long way between keys {a} and {b} (negate one key's quaternion)`. Frames inside a reported pair give no flick or snap.
  - PASS when none applies: `no twitches or snaps`.
  - `flipped_keys` needs F-curves in the old and the slotted API. Copy the lookup from `blender_check.py` `fcurves_of()` (line 67) with a comment naming it; importing it would break pasting the file into an MCP tool.
- [ ] **Step 4: Add both settings** to `DEFAULTS` and `TOLERANCES`, then add this case so the two lists can't drift:

```python
manifest_tool = {"__name__": "anim_manifest"}
exec(compile(open(os.path.join(os.path.dirname(accept_path), "anim_manifest.py")).read(), "anim_manifest.py", "exec"), manifest_tool)
ok(set(namespace["DEFAULTS"]) == manifest_tool["TOLERANCES"], "anim_manifest.py accepts every tolerance anim_accept.py has")
```

- [ ] **Step 5: Run ACCEPT and** `bash tests/roblox-animation-vfx/run.sh`. Expected: 0 failed in both.
- [ ] **Step 6: Commit** `Report one-frame twitches, snaps and limbs that spin the long way`

### Task 5: Moving loops that stall at the loop point

**Files:**
- Modify: `anim_accept.py`
- Test: `anim_accept_test.py`

**Interfaces:**
- Consumes: `rotations` and `turned()` from Task 4.
- Produces: constant `STALL_RATIO = 0.25`.

- [ ] **Step 1: Give `walk_r15` a `phase=None` parameter:** a function from frame to cycle position; the default stays `(frame - 1) % 24`. `build` gets `walk_phase=None` and passes it on. Then write the failing tests:

```python
print("loop point")
def eased(frame):
    u = (frame - 1) / 24
    return (u * u * (3 - 2 * u) * 24 + 3) % 24

build(walk_phase=eased)
report = run(example)
ok(has(report, "WARN", "Walk [R15]: the whole body stops at the loop point"), "walk eased in and out warns", report)
build(walk_phase=lambda frame: (frame - 1 + 3) % 24)
ok(not has(run(example), "WARN", "stops at the loop point"), "the same walk at constant speed doesn't")
build(walk_phase=eased)
ok(not has(run(manifest_with(os.path.join(tmp, "idle.json"), Walk={"speed": 0})), "WARN", "stops at the loop point"), "a loop on the spot may rest at its ends")
```

- [ ] **Step 2: Run ACCEPT.** Expected: only `walk eased in and out warns` fails.
- [ ] **Step 3: Implement** for looped clips with `speed > 0`. Body speed of a step is the sum of all bones' `turned()`. WARN when both the first and the last step are under `STALL_RATIO` times the median step. Message: `the whole body stops at the loop point (first and last keys ease in and out; use linear or matching handles there)`.
- [ ] **Step 4: Run ACCEPT.** Expected: 0 failed.
- [ ] **Step 5: Commit** `Warn when a moving loop stalls at the loop point`

### Task 6: Documentation

**Files:**
- Modify: `references/animation.md`, `references/blender.md` (section 6, step 4), `SKILL.md`, `README.md`, `plugins/roblox-studio/README.md`, `.github/workflows/ci.yml` (step name only), the docstrings of `anim_accept.py` and `anim_manifest.py`
- Regenerate: `llm/dist`

- [ ] **Step 1: Extend `animation.md` section 9** with a table: message, usual cause, fix. Rows: bends backwards (fix the hips, chest or IK pole first, not the reported joint), folds past 155, flicks, snaps (may be intended), turns the long way, stops at the loop point. Add the new settings with their defaults, and one line saying that shoulders, wrists and ankles are not checked.
- [ ] **Step 2: Add section 10 "Timing in frames (30 FPS)".** Walk cycle 24 to 36 frames, run 16 to 22, idle loop 60 to 120. Player light attack: startup 2 to 5, active 2 to 4, recovery 8 to 15. Heavy startup 8 to 15; NPC telegraph 10 to 30. State the reason: a player's wind-up is input lag, an enemy's wind-up is the warning. Say these are starting points to playtest. Add the style dials (realistic, cartoon, blocky, anime), adapted from Keyframe Coach. Leave general principles out: open PR 4 adds them in `references/craft.md`.
- [ ] **Step 3: Add section 11 "Creatures with more than two legs".** One gait table (foot order as fractions of a cycle, feet on the ground): four-legged walk (left hind 0, left fore 0.25, right hind 0.5, right fore 0.75; 2 to 3 down), trot (diagonal pairs, 0 and 0.5), six-legged tripod (two groups of 3), eight-legged (two groups of 4). Then the Roblox side: custom rig with `AnimationController`, animate one leg and copy it with an offset, and `anim_accept.py` doesn't check these rigs. Find and open one independent source per gait, and link it. Drop any row without a source.
- [ ] **Step 4: Update the one-line lists of what `anim_accept.py` checks** in `blender.md`, `SKILL.md` (Build and Check), both READMEs, the CI step name and the docstrings. Update the Contents list in `animation.md`.
- [ ] **Step 5: Regenerate and verify everything:**

```bash
python3 llm/build.py && python3 llm/build.py --check
BPY_PYTHON=$PY bash tests/roblox-animation-vfx/run.sh
bash tests/install/run.sh
claude plugin validate plugins/roblox-studio && claude plugin validate .
git grep -niE "y[o]rus|youtube\.com|youtu\.be"
```

Expected: every suite ends with 0 failed, both validations pass, the search prints nothing.

- [ ] **Step 6: Commit** `Document the motion checks, frame timing and creature gaits`

### Task 7: Bake a dense model's detail onto its light version

**Files:** `scripts/bake_maps.py` (adapted from `bake_ai_mesh.py`, CodePawl, MIT), `references/blender.md` section 11, `references/third-party.md`, test `bake_maps_test.py`, `run.sh`, CI.

**Interfaces:** `bake_maps.run(high, low, out, size=1024, dry_run=False) -> dict` with `gap`, `rayDistance`, `coverage`, `insideOut`, `files`. Writes `<Name>_Color.png` and `<Name>_Normal.png` for a SurfaceAppearance, and `<Name>.fbx`.

Improvements over the source: Roblox texture limit and OpenGL normals, CPU rendering, no invented roughness, fails when the light model doesn't overlap the dense one, keeps an existing UV map, reads the formats `model_batch.py` reads.

- [ ] Tests on a generated dense relief and its flat version: the normal map carries the relief, colour is kept, files are 1024 px, a shifted light model fails, `--dry-run` writes nothing.
- [ ] Implement, document, commit.

### Task 8: Skin weights and a bend test in `blender_check.py`

**Files:** `scripts/blender_check.py` (adapted from `blender_asset_gates.py` `rig`, CodePawl, MIT), `blender_test.py`.

- [ ] Tests: vertices without weights and with more than 4 influences are errors; weights that don't add up to 1 warn; a vertex that follows a far bone is reported by the bend test; a clean rig has no new lines; the pose is restored.
- [ ] Implement, document, commit.

### Task 9: `references/characters.md`

- [ ] Stylized low-poly character route for Roblox (parts, joints, face, hair, paint, matte look, budgets, import), from CodePawl's `model-characters` with Roblox names, limits and checks. Commit.

## After the plan

- Open PRs 4, 8, 9, 10 and 12 also edit this skill's `SKILL.md`, `blender.md` or `run.sh`. Whichever merges second needs a small merge there and a fresh `python3 llm/build.py`. PR 13 changes `llm/dist` too.
- A person still has to run the checker on a real imported clip in Blender, then play that clip in Studio.
