# Still to check in Roblox Studio

What the automated tests can't cover: looks, playtests, uploads with the owner account. Tick items off as they are done.

## Layered VFX

- [ ] Upload `slash_4x4.png` with the owner account, paste the id into `Vfx.Textures.SlashSheet`.
- [ ] `lune run scripts/vfx_showcase.luau assets/Vfx.luau VfxShowcase.rbxmx`, insert the model, look at
  the `Slash`, `Slash_Ember`, `Slash_Frost` pads: no square around the frames, the three layers
  stay stacked, glow behind body behind core, the swing reads in under 0.5 s.
- [ ] Same with `--quality 0.3 --reduced-flashing`: the slash still reads without the glow layer.
- [ ] Older pads (HitSpark ... SpeedTrail) look as before.

## UI components

- [ ] Upload `assets/examples/images/*.png`, paste ids into `images`, rebuild with `BuildUi.luau`.
- [ ] Check that `StyleRule:SetDefaultPropertyTransition` exists in your Studio build (the builder warns
  and the states snap if not) and that `ImageLabel#Glow` class+name selectors match.
- [ ] Device Emulator: desktop 1920x1080 and a landscape phone; compare with the browser preview side by
  side (text about a sixth smaller is expected: Roblox measures the line height).
- [ ] Playtest with `UiStates.bind`: mouse hover/press, touch tap (no stuck focus), gamepad selection and A,
  Disabled attribute, `open()` stagger, reduced motion.

## Batch models

- [ ] Import one FBX from `build/models` (3D Importer, Insert Using Scene Position) and run
  `ModelSpecs.apply(meshPart)`: the part should be the listed size and the `Grip` Attachment should
  sit on the handle; this confirms the Blender -> Roblox axis mapping (`to_roblox`: -x, z, y).
- [ ] Hold it with a RigidConstraint from `RightGripAttachment` to `Grip` on an R15 character.
- [ ] Look at the icons in the item cards (point 2) at phone size.

## Retargeted animations

- [ ] Import one accepted clip per rig (Animation Editor > Import From FBX), add any markers the import
  dropped, publish, paste ids (`id`, `idR6`), regenerate `Animations.luau`.
- [ ] Run `AnimCheck.runAll(require(...Animations))` in the Command Bar: no problems.
- [ ] Playtest on R15 and R6 avatars (tall, short, blocky): feet on the floor while walking at the
  game's WalkSpeed, katana in the hand, Hit lands on the swing; compare with the Blender view.

## Sound effects

- [ ] Generate real takes (key from the environment, `plan` price approved), `check`, `trim`, listen and
  mark `picked`; upload with the owner account, wait for moderation, mark `approved`, run `luau`.
- [ ] Playtest Chop and Walk with `Sfx.bind`: sound, Slash/Dust and pose land together; repeats sound varied.

## Scenes and thumbnails

- [ ] Put Hero/Rival templates in `ReplicatedStorage/SceneAssets`, generate `Scenes.luau`, run
  `ShotDirector.run(Scenes.SwordClash, ...)` from a LocalScript in a playtest with the Studio MCP
  `screen_capture` in `onShot`: the camera looks at the actors (checks the real lookAt direction),
  nothing pops in on the take, the Clash shot lands on the slash.
- [ ] Save the Clash capture to `store/shots/`, make the thumbnail from it, run `check_store_assets.py`.

## Map slices

- [ ] Tag a real slice, run `slice_check.luau` with execute_luau, fix until it passes.
- [ ] Play the written walkthrough with ShotDirector and capture the four views; playtest the route.
- [ ] For pass 2 or a second builder, capture with the same scene file and run `compare_variants.py`.
