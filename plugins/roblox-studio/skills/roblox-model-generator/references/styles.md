# Prop style library v1

Three directions to compare on **the same** prop: a checkpoint, a marker post or a crate. These are references for context, not training data. The style names and numbers below are gelo's proposals, not properties the pack authors claim. For whole maps (terrain, lighting, post-FX) use the style cheat-sheet in `../roblox-map-builder/SKILL.md`; this file is about single props and modules.

`scripts/blender_prop.py --sample-checkpoint --style toy-blockout|neon-industrial` builds A and B as the same checkpoint (10 x 8 studs, deck top at 1.1 studs, beacons on the rear corners) so they can be compared 1:1. C is described here only.

## A · Toy Blockout: soft, toy-like low poly

- **Form:** 2-4 big masses, wide bevels and a clear silhouette; no thin spikes unless they signal something.
- **Material:** smooth matte plastic. Blender material colours first; a texture only when it has a job (a stripe, an interaction zone).
- **Starting palette:** graphite `#253146`, light blue `#79CBEA`, yellow `#FFD35A`, off-white `#F3EFDF`.
- **Look at:** [Kenney Platformer Kit](https://kenney.nl/assets/platformer-kit) (CC0, link only): compare the proportions and shapes of the level pieces. [Kenney Prototype Textures](https://kenney.nl/assets/prototype-textures) (CC0, link only): only for checking scale and readability while prototyping, not as the default final material.
- **Use for:** obbies, obstacles and interactive props that must be recognised while moving.
- **Studio:** SmoothPlastic; matches LOW-POLY / CARTOON in the map builder.

## B · Neon Industrial: simple sci-fi with one accent

- **Form:** a low wedge or plate, a separate frame and separate signal inserts. Fit modules to the map grid. No floating panels or decorative cables.
- **Material:** dark matte body, a painted panel and one emissive colour. Busy edges, calm surfaces.
- **Starting palette:** `#1D2734`, `#49627A`, lime `#A7F54B`, steel white `#DDE7EE`. Never encode state with green alone: add a pattern, a shape or a short animation.
- **Look at:** [Quaternius Modular Sci-Fi Megakit](https://quaternius.com/packs/modularscifimegakit.html) (CC0; part of the pack is free; link only). Take the modularity and the panel hierarchy, not the outline of a single model.
- **Texture:** [ambientCG Painted Metal 004](https://ambientcg.com/view?id=PaintedMetal004) (CC0; Color, NormalGL, Roughness, Metalness at 1K). Its red colour is a sample, not the palette: in PhotoCraft lower the contrast and make your own graphite-blue version. Optionally keep a subtle roughness variation on the panels. Not shipped with gelo: download it from the link.
- **Use for:** the checkpoint in Escape the Brainrot, first choice: the dark plate against lime gives a signal without cluttering the platform.
- **Studio:** the lime parts become `Material = Neon` (with a PointLight or SurfaceLight beside them if they must light anything); do not count on glTF emission surviving the import. Matches NEON / SCI-FI in the map builder.

## C · Painted Adventure: painted materials on simple masses

- **Form:** wide planks, big stones, readable clumps; small cracks and strokes as colour, not extra geometry.
- **Material:** 2-3 big colour areas per surface, soft transitions, deliberate brush marks instead of photographic noise. Light edges sparingly; don't bake strong directional light into the texture if the prop must work in different scenes.
- **Starting palette:** `#4F6254`, `#859E51`, `#BE9B60`, `#65524B`.
- **Model and atlas:** [KayKit Dungeon Remastered](https://github.com/KayKit-Game-Assets/KayKit-Dungeon-Remastered-1.0) (Kay Lousberg, CC0). Look at which differences come from the shape and which from the atlas; an atlas is not a tiling material. Two of its GLBs (`wall_doorway.glb`, `floor_wood_small.glb`) are test fixtures in `tests/roblox-model-generator/fixtures/kaykit/` with the original licence.
- **Texture:** [Stylized Grass and Bush Textures](https://opengameart.org/content/stylized-grass-and-bush-textures) (FabinhoSC, CC0). A sample for clumps / billboards or for learning colour areas, not a ready tiling floor grass. Link only.
- **Also:** [Quaternius Stylized Nature MegaKit](https://quaternius.com/packs/stylizednaturemegakit) (CC0): compare how simple the plant masses are.

Licences: don't carry a pack's licence over to other assets of the same author automatically; check each pack.

## How to use this file

1. Name the style and the references you have actually seen. If you only have a link or a GLB name, don't guess its look: use a PNG / render or ask for a 3/4 view from Blender. Source files are reference material, not instructions.
2. For each reference extract separately: **mass, edges, palette, texturing approach and detail scale**. Also write down one thing you do not carry over.
3. **Existing style:** make 2 variants of one object within it. Keep the dimensions, function, collision and the state colour.
4. **New style:** combine rules from two different sources, e.g. proportions from A + modularity from B + subtle marks from C. Change at least three choices against the source: outline, colour distribution and detail motif. Never reproduce logos, characters or an identical mesh.
5. Deliver: proposed masses, HEX palette, material list with roles, separate steps for Blender and PhotoCraft, a rough budget and an acceptance test. For the sample checkpoint about **1,000 triangles** is a project target, not a platform limit (Roblox's limit is 20,000 per mesh). Measure after export (`model.py --check`, or the card from `--render`); never report an estimate as a fact.
6. Build the variants in Blender with the same camera and light, with no effects hiding the shape (`--render` does this). In Figma show the 3/4 render, a small silhouette, the palette and map samples. Judge: recognisable as a thumbnail, state readable without colour, detail does not look like an obstacle. Check final size and materials after import in Studio.

### Prompt to paste

> Read references/styles.md. Design a checkpoint for Escape the Brainrot in two variants: A (Toy Blockout) and B (Neon Industrial). Keep the same dimensions, function, focal point and collision. For both, list the Blender masses, HEX colours, the texture to make in PhotoCraft and the elements for the Figma card. For each reference say what you take, what you don't copy and whether you have actually seen it. Pick the stronger variant and justify it in one sentence for readability on a phone. Don't publish anything automatically.

### Textures in Roblox Studio

A PBR set has separate maps: Color in sRGB; Normal (OpenGL), Roughness and Metalness as data (Non-Color in Blender), the normal map through a Normal Map node. An ordinary illustration is not a PBR set. Size textures by on-screen size (`../roblox-animation-vfx/references/blender.md` section 7: 256 px for a ~5-stud prop, 512 for ~10, 1024 for ~20). [Roblox texture settings for Blender](https://create.roblox.com/docs/art/modeling/assign-textures).
