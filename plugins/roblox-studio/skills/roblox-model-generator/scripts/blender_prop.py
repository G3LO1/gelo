"""Blender-first prop workspace: author the offline checkpoint sample in a style from
references/styles.md, or prepare an existing GLB. Writes NAME.blend + NAME.glb, and with
--render also NAME.png (fixed 3/4 camera and light) and NAME-card.svg (model card for Figma).

1 Blender unit = 1 stud (Unit System None), like references/blender.md in roblox-animation-vfx.
Run as a new background Blender process:
  blender -b --factory-startup --python-exit-code 1 --python blender_prop.py -- --sample-checkpoint --style neon-industrial --output ./checkpoint --render
"""
import argparse
import base64
from math import radians
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model  # noqa: E402  (offline GLB triangle counter, no network)

CARD_TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "model-card.svg"

# Checkpoint contract shared by every style: same footprint, top height, collision box and signal
# parts, so variants can be swapped without touching the map or the checkpoint script.
FOOTPRINT = (10.0, 8.0)  # studs, X (width) by Y (depth); the player walks along +Y
DECK_TOP = 1.1           # studs, walkable surface
BEACON_X, BEACON_Y = 4.4, 3.4  # rear corners, on the base rim and off the walkable pad

# Palettes and materials from references/styles.md. Roles, not colours, are what the code uses.
STYLES = {
    "toy-blockout": {
        "label": "A · Toy Blockout",
        "palette": {"body": "#253146", "deck": "#79CBEA", "detail": "#F3EFDF", "signal": "#FFD35A"},
        "roughness": {"body": 0.65, "deck": 0.6, "detail": 0.6, "signal": 0.55},
        "bevel": 0.35, "segments": 2,
    },
    "neon-industrial": {
        "label": "B · Neon Industrial",
        "palette": {"body": "#1D2734", "deck": "#49627A", "detail": "#DDE7EE", "signal": "#A7F54B"},
        "roughness": {"body": 0.8, "deck": 0.55, "detail": 0.45, "signal": 0.5},
        "bevel": 0.08, "segments": 1,
    },
}


def linear(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def material(name, hex_color, roughness):
    mat = bpy.data.materials.new(name)
    color = (*linear(hex_color), 1)
    mat.diffuse_color = color
    if mat.node_tree is None:  # Blender 4.x; 5.x+ materials always have nodes
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = 0.0  # matte; no glow either: Neon is set in Studio
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def block(name, location, size, mat, bevel, segments):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = min(bevel, min(size) * 0.45)
    if bevel > 0:
        modifier = obj.modifiers.new("Soft edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = segments
        modifier.limit_method = "ANGLE"
    return obj


def join(name, objects):
    """Apply modifiers and merge into one mesh (one MeshPart in Studio)."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        bpy.context.view_layer.objects.active = obj
        for modifier in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = merged.data.name = name
    return merged


def chevron(name, y, mat, bevel, segments, depth):
    """One solid arrow pointing along +Y (a single closed mesh, so no overlapping faces)."""
    half, arm, rise = 1.3, 0.5, 0.9  # half width, arm thickness, apex height (studs)
    outline = [(-half, -rise / 2), (0, rise / 2), (half, -rise / 2),
               (half, -rise / 2 - arm), (0, rise / 2 - arm), (-half, -rise / 2 - arm)]
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y + v, DECK_TOP - 0.02)) for x, v in outline])
    up = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[g for g in up["geom"] if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(mat)
    modifier = obj.modifiers.new("Soft edges", "BEVEL")
    modifier.width, modifier.segments, modifier.limit_method = bevel, segments, "ANGLE"
    return obj


def chevrons(mat, bevel, segments, depth):
    """Three arrows pointing along +Y: the direction cue that reads without colour."""
    return [chevron(f"Chevron {i}", y, mat, bevel, segments, depth) for i, y in enumerate((-1.9, 0.0, 1.9))]


def checkpoint(style_name):
    style = STYLES[style_name]
    mats = {role: material(f"{role.title()} ({style_name})", hex_color, style["roughness"][role])
            for role, hex_color in style["palette"].items()}
    w, d = FOOTPRINT
    bevel, seg = style["bevel"], style["segments"]
    body, deck, detail = [], [], []
    if style_name == "toy-blockout":
        # 2-4 big chunky masses: rounded base, inset deck, soft pylons; wide bevels everywhere.
        body.append(block("Base", (0, 0, 0.4), (w, d, 0.8), mats["body"], bevel, seg))
        deck.append(block("Deck", (0, -0.3, 0.95), (8.2, 6.2, 0.3), mats["deck"], 0.15, seg))
        for x in (-BEACON_X, BEACON_X):
            body.append(block("Pylon", (x, BEACON_Y, 1.5), (1.2, 1.2, 1.4), mats["body"], 0.4, seg))
        detail += chevrons(mats["detail"], 0.06, 1, 0.12)
        beacon_size, beacon_bevel = (1.0, 1.0, 0.7), 0.3
    else:
        # Low plate with a chamfered front, separate steel frame, painted deck panel, thin inserts.
        body.append(block("Base", (0, 0, 0.4), (w, d, 0.8), mats["body"], 0.35, 1))
        deck.append(block("Deck", (0, -0.3, 0.95), (8.0, 6.0, 0.3), mats["deck"], bevel, seg))
        for x in (-4.15, 4.15):
            detail.append(block("Frame side", (x, -0.3, 0.98), (0.3, 6.6, 0.36), mats["detail"], 0.05, 1))
        for y in (-3.45, 2.85):
            detail.append(block("Frame end", (0, y, 0.98), (8.0, 0.3, 0.36), mats["detail"], 0.05, 1))
        for x in (-BEACON_X, BEACON_X):
            body.append(block("Pylon", (x, BEACON_Y, 1.6), (0.9, 0.9, 1.6), mats["body"], 0.1, 1))
        beacon_size, beacon_bevel = (0.8, 0.8, 0.5), 0.08
    signal = chevrons(mats["signal"], 0.04, 1, 0.08) if style_name == "neon-industrial" else []
    join("Body", body)
    join("Deck", deck)
    if detail:
        join("Detail", detail)
    if signal:
        join("Signal_Chevrons", signal)
    # Beacons stay separate meshes: the checkpoint script raises them when the state changes, so
    # the state reads by shape and motion as well as colour (styles.md: never colour alone).
    top = 2.2 if style_name == "toy-blockout" else 2.4  # pylon tops
    for side, x in (("L", -BEACON_X), ("R", BEACON_X)):
        beacon = block(f"Signal_Beacon_{side}", (x, BEACON_Y, top + beacon_size[2] / 2), beacon_size,
                       mats["signal"], beacon_bevel, seg)
        join(beacon.name, [beacon])


def tri_count(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def slim_imported(meshes, budget):
    for obj in meshes:
        count = tri_count(obj.data)
        if count <= budget:
            continue
        bpy.context.view_layer.objects.active = obj
        reducer = obj.modifiers.new("Roblox triangle budget", "DECIMATE")
        reducer.ratio = budget * 0.95 / count
        bpy.ops.object.modifier_apply(modifier=reducer.name)
        if tri_count(obj.data) > budget:
            raise ValueError(f"{obj.name}: could not meet triangle target; inspect in Blender.")


def bounds(meshes):
    corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
    lo = Vector(tuple(min(c[i] for c in corners) for i in range(3)))
    hi = Vector(tuple(max(c[i] for c in corners) for i in range(3)))
    return lo, hi


def render(path, meshes, sample):
    scene = bpy.context.scene
    lo, hi = bounds(meshes)
    center = (lo + hi) / 2
    # The sample uses one fixed frame so style variants compare 1:1; imported props are framed.
    span = 13.5 if sample else max((hi - lo).length * 1.05, 1.0)
    bpy.ops.object.camera_add(location=center + Vector((1.0, -1.0, 0.82)).normalized() * span * 4)
    camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = span
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    bpy.ops.object.light_add(type="SUN", rotation=(radians(50), radians(12), radians(35)))
    bpy.context.object.data.energy = 3.0
    world = bpy.data.worlds.new("Studio grey")
    if world.node_tree is None:
        world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.47, 0.5, 1)
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 900
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    for obj in (camera, bpy.context.object):
        bpy.data.objects.remove(obj, do_unlink=True)


def card(path, name, style_label, meshes, glb, png, palette):
    """Fill assets/model-card.svg with values measured on the exported files."""
    counts = model.triangles_by_mesh(glb.read_bytes())
    lo, hi = bounds(meshes)
    size = hi - lo
    materials = sorted({m.name for obj in meshes for m in obj.data.materials if m})
    swatches = "".join(
        f'<rect x="{744 + i * 46}" y="560" width="36" height="36" rx="8" fill="{c}" stroke="#526072"/>'
        for i, c in enumerate(palette))
    image = ""
    if png and png.is_file():
        data = base64.b64encode(png.read_bytes()).decode("ascii")
        image = (f'<image x="81" y="235" width="606" height="349" preserveAspectRatio="xMidYMid meet" '
                 f'href="data:image/png;base64,{data}"/>')
    values = {
        "NAME": name, "STYLE": style_label, "STATUS": "DRAFT", "VERSION": "v0.1",
        "SIZE": f"{size.x:.1f} × {size.y:.1f} × {size.z:.1f} studs",
        "TRIS": f"{sum(counts):,} tris · {len(counts)} meshes",
        "MATERIALS": f"{len(materials)} materials, no textures",
        "FILES": f"{glb.with_suffix('.blend').name} · {glb.name}",
    }
    svg = CARD_TEMPLATE.read_text(encoding="utf-8")
    for key, value in values.items():
        svg = svg.replace("{{" + key + "}}", escape(value))
    svg = svg.replace("<!--{{SWATCHES}}-->", swatches).replace("<!--{{RENDER}}-->", image)
    if image:
        svg = re.sub(r'\s*<g id="render-placeholder">.*?</g>', "", svg, flags=re.S)
    path.write_text(svg, encoding="utf-8")


def main(argv):
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample-checkpoint", action="store_true")
    source.add_argument("--import-glb", type=Path)
    p.add_argument("--style", choices=sorted(STYLES), default="neon-industrial",
                   help="style from references/styles.md (sample only)")
    p.add_argument("--output", type=Path, required=True, help="output stem without .blend or .glb")
    p.add_argument("--mesh-budget", type=int, default=12000)
    p.add_argument("--render", action="store_true", help="also write NAME.png and NAME-card.svg")
    a = p.parse_args(argv)
    if a.output.suffix or not a.output.parent.is_dir():
        p.error("--output must be a name without extension in an existing folder")
    if not 1000 <= a.mesh_budget <= 20000:
        p.error("--mesh-budget must be between 1000 and 20000")
    out = a.output.resolve()
    blend, glb = out.with_suffix(".blend"), out.with_suffix(".glb")
    png, svg = out.with_suffix(".png"), out.parent / f"{out.name}-card.svg"
    outputs = (blend, glb, png, svg) if a.render else (blend, glb)
    if any(f.exists() or f.is_symlink() for f in outputs):
        p.error("output already exists")
    if a.import_glb and (a.import_glb.suffix.lower() != ".glb" or not a.import_glb.is_file()):
        p.error("--import-glb requires a local .glb file")

    # Always launch in a separate background Blender, never run in a user's open scene.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    units = bpy.context.scene.unit_settings
    units.system, units.system_rotation, units.scale_length = "NONE", "DEGREES", 1.0
    if a.sample_checkpoint:
        checkpoint(a.style)
    else:
        status = bpy.ops.import_scene.gltf(filepath=str(a.import_glb.resolve()))
        if "FINISHED" not in status:
            raise ValueError("Blender could not import the GLB.")
        # Props are static; an arbitrary animated GLB belongs in the rigging workflow.
        if any(o.type == "ARMATURE" for o in bpy.context.scene.objects) or bpy.data.actions:
            raise ValueError("Use the rigging workflow for animated or rigged assets.")
        for obj in list(bpy.context.scene.objects):
            if obj.type in {"CAMERA", "LIGHT"}:
                bpy.data.objects.remove(obj, do_unlink=True)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise ValueError("No visible mesh objects to prepare.")
    if a.import_glb:
        slim_imported(meshes, a.mesh_budget)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True, export_apply=True)
    print(f"Editable scene: {blend}\nRoblox export: {glb}")
    if a.render:
        render(png, meshes, a.sample_checkpoint)
        style = STYLES[a.style] if a.sample_checkpoint else None
        card(svg, out.name.replace("-", " ").replace("_", " ").title(),
             style["label"] if style else "Imported GLB", meshes, glb, png,
             list(style["palette"].values()) if style else [])
        print(f"Render: {png}\nModel card: {svg}")


if __name__ == "__main__":
    if not bpy.app.background:
        raise RuntimeError("Run as a new background Blender process, not in an open scene.")
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
