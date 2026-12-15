# gelo

<img src="plugins/roblox-studio/.claude-plugin/icon.png" alt="gelo icon" width="96" align="right">

Claude Code plugin for making Roblox games in Roblox Studio, callable as **`/gelo`** or **`@gelo`** in Claude Code,
ChatGPT, Codex, Gemini and any other LLM.

```
/gelo                   menu: what gelo can do, where is your game now?
/gelo idea <pitch>      /gelo plan      /gelo ui      /gelo code      /gelo anim
/gelo map               /gelo model     /gelo audit     /gelo launch
@gelo <anything>        gelo picks the right skill (and chains them for "make me a game")
```

| Where | How you call it | Setup |
| --- | --- | --- |
| Claude Code | `/gelo ...` (plugin: `/roblox-studio:gelo` if the short form isn't offered), or `@gelo` anywhere in a message | [Install](#install) |
| Codex | `$gelo ...` | `install.sh --for agents` ([below](#or-copy-the-skills-into-your-games-folder)) |
| ChatGPT | `@gelo` in any chat (Custom GPT), or `@gelo` in ChatGPT desktop | [`llm/`](llm/README.md#chatgpt-custom-gpt-then-gelo-in-any-chat) |
| Gemini CLI, Cursor, other Agent Skills tools | ask for gelo, or `/gelo ...` | `install.sh --for agents` |
| Gemini app, Claude.ai, any other LLM | `/gelo ...` / `@gelo ...` | [`llm/`](llm/README.md) (Gem, Project, system prompt) |

## Install

```
/plugin install roblox-studio --marketplace G3LO1/gelo
```

On older Claude Code versions, add the marketplace first:

```
/plugin marketplace add G3LO1/gelo
/plugin install roblox-studio@gelo
```

### Or copy the skills into your game's folder

One command puts all skills in the project's `.claude/skills/`, so they work for anyone who opens that folder in
Claude Code (commit them with the game) and show up as `/roblox-map-builder` etc. Run it from the game's folder:

```
# macOS / Linux / Git Bash
curl -fsSL https://raw.githubusercontent.com/G3LO1/gelo/main/install.sh | bash

# Windows PowerShell
irm https://raw.githubusercontent.com/G3LO1/gelo/main/install.ps1 | iex
```

From a clone: `bash install.sh [game-folder]` or `powershell -ExecutionPolicy Bypass -File install.ps1 [-Project "D:\Game"]`.
For other agents add `--for agents` / `-For agents` (-> `.agents/skills/`, read by Codex, ChatGPT desktop, Gemini CLI,
Cursor and other Agent Skills tools) or `--for all` / `-For all` for both folders; piped in, that's
`| bash -s -- --for all`.
For every project at once use `--global` / `-Global` (-> `~/.claude/skills/`); piped in, that's
`| bash -s -- --global` or `& ([scriptblock]::Create((irm https://raw.githubusercontent.com/G3LO1/gelo/main/install.ps1))) -Global`.
Running it again updates the skills and leaves your other skills alone. Use the plugin or the copied skills, not both,
or every skill shows up twice.

The skills work best with the Roblox Studio MCP tools connected, so Claude can build and playtest directly in your place. If you use Blender, connect a Blender MCP server too (e.g. [MCP for Blender](https://github.com/ahujasid/blender-mcp)); the skills ask about it when a task needs 3D models or animation and use it when it's there.

## Skills

| Skill | What it does |
| --- | --- |
| [`gelo`](plugins/roblox-studio/skills/gelo/SKILL.md) | The `/gelo` / `@gelo` entry point: shows the menu, routes a task to the right skill by alias or meaning, and chains the skills in pipeline order (idea -> plan -> UI -> code -> animation -> map -> audit -> launch) with a hand-off after each step. |
| [`roblox-map-builder`](plugins/roblox-studio/skills/roblox-map-builder/SKILL.md) | Builds aesthetic, correct and performant maps (terrain, buildings, lighting, props, procedural generation, validation) in any style. Kits in two passes (draft, then one hero piece sets the final style), one complete slice accepted at avatar scale before modules are duplicated (`slice_check.luau`: doors, route, steps, interior, eye-height viewpoints, grid, module sizes, overlaps, plus a walkthrough scene), and fair variant comparisons from one reference, one camera and one set of criteria (`compare_variants.py`). |
| [`roblox-game-idea-validator`](plugins/roblox-studio/skills/roblox-game-idea-validator/SKILL.md) | Judges a Roblox game idea before you build it: scores hook, core loop, retention, social value, market, mobile fit, monetization, scope and policy risk, then gives a GO / PIVOT / KILL verdict with fixes and a cheap test plan. |
| [`roblox-game-production-plan`](plugins/roblox-studio/skills/roblox-game-production-plan/SKILL.md) | Turns a (validated) idea into a full production plan: every system, 3D model, animation, UI screen, sound, VFX, monetization, analytics and publishing task, with owners, sizes, priorities, a capacity check and milestones. Uses current Roblox specs (mesh/texture limits, asset permissions, DataStore limits, Creator Rewards, maturity questionnaire). |
| [`roblox-luau-codegen`](plugins/roblox-studio/skills/roblox-luau-codegen/SKILL.md) | Writes the game's Luau code from the plan (Rojo project or straight into Studio): a tested template with session-locked player data, idempotent purchases and validated, rate-limited remotes, plus the game's own systems built from ready patterns, checked with StyLua/Selene. |
| [`roblox-ui-designer`](plugins/roblox-studio/skills/roblox-ui-designer/SKILL.md) | Designs and builds game UI in Figma, Photoshop or straight in Studio: proposes one of 11 researched UI styles with ready tokens, lays out mobile-safe screens, converts PSDs (`psd_to_spec.py`) and Figma designs, and turns everything into one `ui-spec.json` -> validated Studio build script + `.rbxmx` + browser preview with phone thumb-zone overlays. Ships layered `ItemCard` / `Button` components (separate glow layer, 9-slice frames, one `motion` table) with a `UiStates` runtime that gives them default / focused / pressed / disabled states for mouse, touch and gamepad. |
| [`roblox-security-perf-audit`](plugins/roblox-studio/skills/roblox-security-perf-audit/SKILL.md) | Audits an existing game: static Luau scanner (exploitable remotes, Toolbox backdoors, data-loss and purchase bugs, hard-coded Robux prices, lag patterns) plus a place audit that runs in Studio or on `.rbxl/.rbxm` files (physics, shadows, particles, NPCs, streaming), then a prioritized fix list. |
| [`roblox-launch-kit`](plugins/roblox-studio/skills/roblox-launch-kit/SKILL.md) | Gets a game launched and growing: publishing requirements (Kids/Select audiences, verification, fee, evaluation), questionnaire, store page copy and a checker for icon/thumbnails/title/description with a Home-tile preview that also compares each thumbnail with the in-game shot it came from and shows it at real tile sizes, repeatable scenes for test captures, trailers and thumbnail shots (`scene_spec.py` + `ShotDirector.luau`: camera path, actors, events on a beat grid, preload, silent rehearsal, reset), discovery signals, Managed Pricing, analytics and experiments, Ads Manager plan, events and a 30-day live-ops calendar. |
| [`roblox-model-generator`](plugins/roblox-studio/skills/roblox-model-generator/SKILL.md) | `/gelo model`: Blender-first props in studs, in a style from a prop style library (A Toy Blockout, B Neon Industrial, C Painted Adventure: forms, HEX palettes, CC0 references, rules for mixing styles). `blender_prop.py` builds the sample checkpoint in either style on one contract (same footprint, collision and `Signal_*` parts, state readable without colour), exports `.blend` + `.glb`, renders a fixed 3/4 view and fills a Figma model card with size and triangles measured after export; `model.py --check` checks any GLB offline. Textures from PhotoCraft or any editor (sRGB vs Non-Color, sizes by on-screen size). Optional, paid and opt-in: a TRELLIS.2 starting mesh from a reference image. |
| [`roblox-animation-vfx`](plugins/roblox-studio/skills/roblox-animation-vfx/SKILL.md) | Plans and wires animations and effects from the game's mechanics: rig choice, priorities, markers, Animation Graph and IK, an animation manifest validator that generates the Luau module, an `AnimationSet` runtime, a `Vfx` preset library (hits, pickups, level ups, purchases, glows, trails, layered 4x4 flipbooks with per-layer color variants) with quality and reduced-flashing settings, a flipbook sheet packer/checker/previewer, generated particle textures and a Studio showcase model validated against Roblox's API. Works with a Blender MCP server when you have one (offers to connect it otherwise): rig clean-up, animation blocking, flipbooks and FBX exports checked by `blender_check.py`, plus `model_batch.py` for whole prop sets (stand up, scale to studs, pivots and grip points, triangle budget, FBX + icons, dry run, resumable) and `anim_accept.py` for retargeted clips (feet, sliding, root, grip, prop clipping, loops, markers, R15 vs R6) with `AnimCheck.luau` after publishing; a sound effects manifest (`sfx_manifest.py`: plan with prices, checks for empty takes, silence before the sound and late hits, trim, approved ids) and an `Sfx` runtime that plays sound and effect on the same animation marker. |

See [`plugins/roblox-studio/README.md`](plugins/roblox-studio/README.md) for how to add new skills.

## ChatGPT, Gemini, Claude.ai and other LLMs

[`llm/`](llm/README.md) holds the same skills as a pack for chat models: a system prompt under 8,000 characters
(`llm/dist/gelo-instructions.md`, fits a Custom GPT), one knowledge file per skill, and a single all-in-one file.
Step-by-step setup for a Custom GPT (then `@gelo` works in any ChatGPT chat), a Gemini Gem, a Claude.ai Project and
any API or local model is in [`llm/README.md`](llm/README.md). The pack is generated from the skills
(`python3 llm/build.py`), so it never drifts from them.

## Example

[`examples/undead-eats`](examples/undead-eats) is a co-op food-truck survival prototype made with the plugin's
workflow (validated idea, production plan, Luau code from the template, UI from a ui-spec). Its HUD and upgrade
shop are covered by a client + server integration test: `lune run tests/undead-eats/run`.

## Development

The Luau template used by `roblox-luau-codegen` has behaviour tests (session locking across two simulated servers, purchases, shutdown saves, remote validation and rate limits) that run on [Lune](https://github.com/lune-org/lune) with a mocked Roblox engine:

```
cargo install lune --locked   # or rokit/aftman
lune run tests/roblox-luau-codegen/run
```

Run them after changing anything in `plugins/roblox-studio/skills/roblox-luau-codegen/assets/template/`.

The `roblox-ui-designer` pipeline (spec -> build script -> validation against Roblox's API database via Lune's `@lune/roblox`, broken-spec cases, the components example with its `UiStates` runtime, a rendered desktop/phone preview check when Playwright is installed, PSD export) has its own test:

```
pip install psd-tools pillow
bash tests/roblox-ui-designer/run.sh
```

The other skills' scripts have tests too:

```
bash tests/roblox-security-perf-audit/run.sh   # every scanner rule vs fixtures, no false positives on the template/example, place audit
bash tests/roblox-launch-kit/run.sh            # store asset checker (+ shot vs thumbnail), scene specs, ShotDirector (lune)
bash tests/roblox-map-builder/run.sh           # slice acceptance on built test slices (lune), walkthrough scene, variant comparisons
bash tests/roblox-animation-vfx/run.sh         # Vfx presets vs Roblox's API database, AnimationSet, manifest validator, textures, SFX
                                               # + blender_check.py, model_batch.py and anim_accept.py on real Blender when bpy is installed (BPY_PYTHON=...)
bash tests/install/run.sh                      # install.sh / install.ps1 (pwsh): folder, --global, --for, piped-in download
python3 llm/build.py --check                   # LLM pack in llm/dist matches the skills
```

CI (`.github/workflows/ci.yml`) runs all of the above plus `claude plugin validate`, StyLua and Selene on every push to `main` and every pull request.

To release: bump `version` in both manifests, add notes in `.github/releases/vX.Y.Z.md`, then push the tag
`vX.Y.Z` (or run the Release workflow from the Actions tab with that tag). `.github/workflows/release.yml` publishes the GitHub release with the ChatGPT / LLM pack, the all-in-one
prompt, the skills zip and the icon (`python3 scripts/package_release.py vX.Y.Z out` builds the same files locally).

## License

[MIT](LICENSE) © G3LO1. Use the skills, scripts and the Luau template in your own games, paid ones included; keep the copyright notice in copied files.
