"""Bakes a dense model's detail onto its light version, as the color and normal maps of a Roblox
SurfaceAppearance. Run inside Blender (no UI needed).

Generated and sculpted models have far more triangles than Roblox takes (20,000 per mesh), and
decimating them alone wipes out seams, wrinkles and engravings. The normal map keeps those.

  blender -b --python bake_maps.py -- dense.glb light.fbx --out build/maps [--name Chest] [--size 1024]
          [--new-uv] [--dry-run]
  python bake_maps.py dense.glb light.fbx ...      (a Python with the `bpy` module from PyPI)
  blender -b chest.blend --python bake_maps.py -- ChestDense Chest --out build/maps
  Blender MCP code tool: send this file with HIGH, LOW (and OUT) set below.
HIGH and LOW are files (fbx, obj, glb, gltf, blend), or names of two objects in the open scene: use
that for skinned characters, in their rest pose. The two must sit on top of each other at the same
size. Models that go through model_batch.py don't need this file run by hand: set "bake": 1024 in the
manifest and the dense original is baked onto the decimated copy.

Writes to out/: <Name>_Color.png (color without light, 24-bit; only when the dense model has colors),
<Name>_Normal.png (tangent space, OpenGL, as Roblox wants it) and, for files, <Name>.fbx with the maps on
it. Objects of the open scene only get a new material with the maps; the .blend isn't saved.
An existing UV map is kept unless --new-uv; a mesh without one is unwrapped. Exit code 1 when the
models don't line up, have an unapplied scale, or most of the light one has nothing to copy from.
--dry-run measures the fit and writes nothing.

Adapted from bake_ai_mesh.py, MIT License, Copyright (c) 2026 CodePawl: see references/third-party.md.
"""

import math
import os
import sys

import bpy  # first: with the bpy module from PyPI, mathutils only exists after it

import numpy  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HIGH = LOW = None  # set both when pasting into a Blender MCP code tool
OUT = "build/maps"

SIZES = (64, 128, 256, 512, 1024, 2048, 4096)  # Roblox takes up to 4096; its guide asks for 1024 on a whole character
MAX_GAP = 0.03  # mean distance between the meshes over the model's size: above it they don't line up
WARN_GAP = 0.01
MARGIN = 16  # texels at 1024 px copied outwards around each UV island, so mipmaps don't bleed
FLAT = (0.5, 0.5, 1.0)


class BakeError(Exception):
    pass


def check_size(size):
    if isinstance(size, bool) or size not in SIZES:
        raise BakeError(f"size must be one of {', '.join(map(str, SIZES))} (1024 covers a whole character, 256 a small prop)")


# ---------------------------------------------------------------- fit


def measure(high, low):
    """How far the light mesh is from the dense one, and how far bake rays have to reach (studs)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    to_high = high.matrix_world.inverted() @ low.matrix_world
    turn = to_high.to_3x3().inverted().transposed()
    tree = BVHTree.FromObject(high, depsgraph)
    for obj in (high, low):
        if any(abs(s - 1) > 1e-4 for s in obj.matrix_world.to_scale()):
            raise BakeError(f"{obj.name} has an unapplied scale: apply it first (Ctrl+A > Scale), it throws the bake's distances off")
    size = max(high.dimensions)
    if size <= 0:
        raise BakeError(f"{high.name} has no size")
    near = [tree.find_nearest(to_high @ v.co)[3] for v in low.data.vertices]
    near += [tree.find_nearest(to_high @ p.center)[3] for p in low.data.polygons]
    # Rays leave along the light mesh's normal, which can be much longer than the way to the nearest
    # point. Out and in are measured apart: one shared distance would start rays above lips and
    # overhangs and bake their undersides.
    outward, inward = [0.0], [0.0]
    for polygon in low.data.polygons:
        normal = (turn @ polygon.normal).normalized()
        origin = to_high @ polygon.center
        hits = []
        for way, found in ((normal, outward), (-normal, inward)):
            distance = tree.ray_cast(origin - way * 1e-5, way, size * 0.25)[3]
            if distance is not None:
                hits.append((distance, found))
        if hits:
            distance, found = min(hits, key=lambda hit: hit[0])
            found.append(distance)
    # A large flat polygon says nothing about the bumps between its corners: measure from the dense side too.
    light = BVHTree.FromObject(low, depsgraph)
    to_low = low.matrix_world.inverted() @ high.matrix_world
    for vertex in high.data.vertices[:: max(1, len(high.data.vertices) // 20000)]:
        point = to_low @ vertex.co
        nearest, normal, _, distance = light.find_nearest(point)
        (outward if (point - nearest).dot(normal) > 0 else inward).append(distance)
    floor = size * 0.0025
    extrusion = min(max(float(numpy.percentile(outward, 99)) * 1.25, floor), size * 0.1)
    reach = extrusion + min(max(float(numpy.percentile(inward, 99)) * 1.25, floor), size * 0.25)
    gap = float(numpy.mean(near)) / size
    if gap > MAX_GAP:
        raise BakeError(f"the two meshes don't line up: the light one is on average {gap:.0%} of the model's size away from the dense one (same position, rotation and scale needed)")
    return {"gap": round(gap, 5), "extrusion": extrusion, "rayDistance": reach}


# ---------------------------------------------------------------- UV map


def unwrap(low):
    while low.data.uv_layers:
        low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name="UVMap")
    select_only(low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")


def uv_area(low):
    """Total UV area of all faces; more than the texels they cover means faces share texels."""
    layer = low.data.uv_layers.active.data
    total = 0.0
    for polygon in low.data.polygons:
        points = [layer[i].uv for i in polygon.loop_indices]
        total += abs(sum(a.x * b.y - b.x * a.y for a, b in zip(points, points[1:] + points[:1]))) / 2
    return total


def check_uv(low):
    values = [c for loop in low.data.uv_layers.active.data for c in loop.uv]
    if min(values) < -1e-4 or max(values) > 1 + 1e-4:
        raise BakeError(f"{low.name}: UVs outside 0..1, which Roblox doesn't take (--new-uv unwraps it again)")


# ---------------------------------------------------------------- baking


def select_only(*objects):
    """Selects the objects; the last one is active."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1]


def bare_colors(high):
    """Swaps the dense model's materials for copies that glow in their base color, so the bake takes
    the color alone: no light, and metal isn't black. Returns a function that puts them back."""
    mesh = high.data
    before = list(mesh.materials)
    made = []
    if not any(before) and mesh.color_attributes:  # painted per vertex, as many generators do
        material = bpy.data.materials.new("BakeColors")
        material.use_nodes = True
        tree = material.node_tree
        source = tree.nodes.new("ShaderNodeVertexColor")
        source.layer_name = mesh.color_attributes[0].name
        glow(tree, source.outputs["Color"])
        mesh.materials.clear()
        mesh.materials.append(material)
        made.append(material)
    else:
        for index, original in enumerate(before):
            if original is None or original.node_tree is None:
                continue
            material = original.copy()
            made.append(material)
            shader = next((n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if shader:
                color = shader.inputs["Base Color"]
                glow(material.node_tree, color.links[0].from_socket if color.links else tuple(color.default_value))
            mesh.materials[index] = material

    def restore():
        if len(mesh.materials) == len(before):
            for index, material in enumerate(before):
                mesh.materials[index] = material
        else:
            mesh.materials.clear()
            for material in before:
                mesh.materials.append(material)
        for material in made:
            bpy.data.materials.remove(material)

    return restore


def glow(tree, color):
    output = tree.get_output_node("ALL") or tree.nodes.new("ShaderNodeOutputMaterial")
    emission = tree.nodes.new("ShaderNodeEmission")
    if isinstance(color, tuple):
        emission.inputs["Color"].default_value = color
    else:
        tree.links.new(color, emission.inputs["Color"])
    tree.links.new(emission.outputs[0], output.inputs["Surface"])


def bake_pass(kind, size, low, high=None, fit=None):
    """One bake onto `low` as (RGB array, mask of the texels that got a value)."""
    target = bpy.data.images.new("BakeTarget", size, size, alpha=True, float_buffer=kind == "NORMAL")
    if kind == "NORMAL":
        target.colorspace_settings.name = "Non-Color"
    node = low.data.materials[0].node_tree.nodes["BakeTarget"]
    node.image = target
    low.data.materials[0].node_tree.nodes.active = node
    target.pixels.foreach_set(numpy.zeros(size * size * 4, dtype=numpy.float32))
    options = dict(type=kind, margin=0, use_clear=False)
    if high:
        select_only(high, low)
        options.update(use_selected_to_active=True, cage_extrusion=fit["extrusion"], max_ray_distance=fit["rayDistance"])
    else:
        select_only(low)
    if kind == "NORMAL":
        options.update(normal_space="TANGENT", normal_r="POS_X", normal_g="POS_Y", normal_b="POS_Z")
    bpy.ops.object.bake(**options)
    values = numpy.empty(size * size * 4, dtype=numpy.float32)
    target.pixels.foreach_get(values)
    bpy.data.images.remove(target)
    values = values.reshape(size, size, 4)
    return values[..., :3], values[..., 3] > 0.5


def grow(rgb, mask, steps, rest):
    """Copies the edge texels outwards `steps` times; what is still empty gets the color `rest`."""
    rgb, mask = rgb.copy(), mask.copy()
    for _ in range(steps):
        if mask.all():
            break
        total = numpy.zeros_like(rgb)
        count = numpy.zeros(mask.shape, dtype=numpy.float32)
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near = numpy.roll(mask, step, axis)
            total += numpy.roll(rgb, step, axis) * near[..., None]
            count += near
        new = (count > 0) & ~mask
        rgb[new] = total[new] / count[new][:, None]
        mask |= new
    rgb[~mask] = rest
    return rgb


def save_image(name, rgb, path, is_color):
    """Saves a 24-bit PNG and returns its image."""
    height, width = rgb.shape[:2]
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    image = bpy.data.images.new(name, width, height, alpha=False)
    image.colorspace_settings.name = "sRGB" if is_color else "Non-Color"
    rgba = numpy.ones((height, width, 4), dtype=numpy.float32)
    rgba[..., :3] = rgb
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    return image


def wear(low, name, color, normal):
    """One material with the maps on it: the FBX export embeds them."""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    if color:
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = color
        tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = normal
    bump = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(node.outputs["Color"], bump.inputs["Color"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    use_material(low, material)


def use_material(low, material):
    """Leaves one material on the mesh, or none."""
    low.data.materials.clear()
    if material:
        low.data.materials.append(material)
    for polygon in low.data.polygons:
        polygon.material_index = 0


def bake(high, low, out, name=None, size=1024, new_uv=False, dry_run=False):
    """Bakes object `high` onto object `low`. Returns {"gap", "rayDistance", "notes", "files"} and,
    unless dry_run, "coverage" (share of texels that found the dense model) and "insideOut"."""
    check_size(size)
    name = name or low.name
    fit = measure(high, low)
    notes = []
    if fit["gap"] > WARN_GAP:
        notes.append(f"the light mesh is {fit['gap']:.1%} of the model's size away from the dense one on average: check the maps for smears")
    result = {"gap": fit["gap"], "rayDistance": round(fit["rayDistance"], 5), "notes": notes, "files": []}
    if low.data.uv_layers and not new_uv:
        check_uv(low)
    if dry_run:
        return result

    scene = bpy.context.scene
    hidden = [(obj, obj.hide_render) for obj in (high, low)]
    kept = scene.render.engine, scene.cycles.samples, scene.cycles.device
    old_materials = list(low.data.materials)
    slots = [polygon.material_index for polygon in low.data.polygons]
    if new_uv or not low.data.uv_layers:
        unwrap(low)
    # one normal map over the whole mesh carries the hard edges too
    low.data.polygons.foreach_set("use_smooth", [True] * len(low.data.polygons))
    blank = bpy.data.materials.new("BakeTarget")
    blank.use_nodes = True
    blank.node_tree.nodes.new("ShaderNodeTexImage").name = "BakeTarget"
    use_material(low, blank)
    done = False
    try:
        for obj, _ in hidden:
            obj.hide_render = False
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 4
        _, island = bake_pass("EMIT", size, low)
        normal, hit = bake_pass("NORMAL", size, low, high, fit)
        hit &= island
        coverage = float(hit.sum() / max(1, island.sum()))
        inside_out = float((normal[hit][:, 2] < 0.5).mean()) if hit.any() else 0.0
        if coverage < 0.8:
            raise BakeError(f"only {coverage:.0%} of the light mesh found the dense one: parts are missing or too far away")
        if inside_out > 0.5:
            raise BakeError(f"{low.name}'s normals are flipped: it is inside out (Mesh > Normals > Recalculate Outside)")
        if coverage < 0.98:
            notes.append(f"{1 - coverage:.1%} of the texels found nothing on the dense mesh and copy their neighbours")
        if inside_out > 0.01:
            notes.append(f"{inside_out:.1%} of the normals point into the model: the light mesh misses a fold there, or some of its faces are flipped")
        if uv_area(low) > island.mean() * 1.25:
            notes.append("UV islands overlap, so parts share texels and the last one baked wins (--new-uv unwraps without overlaps)")
        color = None
        if any(high.data.materials) or high.data.color_attributes:
            restore = bare_colors(high)
            try:
                color, color_hit = bake_pass("EMIT", size, low, high, fit)
            finally:
                restore()
        os.makedirs(out, exist_ok=True)
        steps = max(2, MARGIN * size // 1024)
        images = []
        for kind, rgb, mask in (("Color", color, None if color is None else color_hit & island), ("Normal", normal, hit)):
            if rgb is None:
                images.append(None)
                continue
            rest = rgb[mask].mean(axis=0) if kind == "Color" else FLAT
            path = os.path.join(out, f"{name}_{kind}.png")
            images.append(save_image(f"{name}_{kind}", grow(rgb, mask, steps, rest), path, kind == "Color"))
            result["files"].append(path)
        wear(low, name, *images)
        done = True
    finally:
        if not done:
            low.data.materials.clear()
            for material in old_materials:
                low.data.materials.append(material)
            low.data.polygons.foreach_set("material_index", slots)
        bpy.data.materials.remove(blank)
        scene.render.engine, scene.cycles.samples, scene.cycles.device = kept
        for obj, was_hidden in hidden:
            obj.hide_render = was_hidden
    result.update(coverage=round(coverage, 4), insideOut=round(inside_out, 4))
    return result


# ---------------------------------------------------------------- run


def load_batch():
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    path = os.path.join(here, "model_batch.py")
    namespace = {"MODEL_BATCH_IMPORT": True, "__name__": "model_batch", "__file__": path}
    exec(compile(open(path, encoding="utf-8").read(), path, "exec"), namespace)
    return namespace


def run(high, low, out, name=None, size=1024, new_uv=False, dry_run=False):
    """`high` and `low`: two files, or the names of two objects in the open scene."""
    check_size(size)
    if high in bpy.data.objects and low in bpy.data.objects:
        return bake(bpy.data.objects[high], bpy.data.objects[low], out, name, size, new_uv, dry_run)
    batch = load_batch()
    name = name or os.path.splitext(os.path.basename(low))[0]
    batch["reset_scene"]()
    loaded = []
    for path, label in ((high, f"{name}Dense"), (low, name)):
        try:
            batch["import_source"](path)
        except (FileNotFoundError, ValueError) as error:
            raise BakeError(f"{error} (or two object names from the open scene)") from error
        obj = batch["collect_mesh"](label, None, [])
        for collection in list(obj.users_collection):  # out of the way of the next import
            collection.objects.unlink(obj)
        loaded.append(obj)
    for obj in loaded:
        bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    dense, light = loaded
    result = bake(dense, light, out, name, size, new_uv, dry_run)
    if not dry_run:
        select_only(light)
        path = os.path.join(out, f"{name}.fbx")
        batch["CHECK"]["export_fbx"](path, "model", selected_only=True)
        result["files"].append(path)
    return result


def main(argv):
    args = argv[argv.index("--") + 1 :] if "--" in argv else argv[1:]
    options = {"--out": OUT, "--name": None, "--size": "1024"}
    flags, sources = set(), []
    i = 0
    while i < len(args):
        if args[i] in options and i + 1 < len(args):
            options[args[i]] = args[i + 1]
            i += 1
        elif args[i].startswith("--"):
            flags.add(args[i])
        else:
            sources.append(args[i])
        i += 1
    if HIGH and LOW:
        sources = [HIGH, LOW]
    unknown = flags - {"--new-uv", "--dry-run"}
    if len(sources) != 2 or unknown or not options["--size"].isdigit():
        print(f"unknown option(s) {sorted(unknown)}" if unknown else __doc__)
        return 2
    try:
        result = run(*sources, options["--out"], options["--name"], int(options["--size"]), "--new-uv" in flags, "--dry-run" in flags)
    except BakeError as error:
        print(f"bake error: {error}")
        return 1
    print(f"gap {result['gap']:.2%} of the size, rays {result['rayDistance']:g} studs" + (f", {result['coverage']:.1%} of the texels found the dense mesh" if "coverage" in result else " (dry run: nothing written)"))
    for note in result["notes"]:
        print(f"  WARN {note}")
    for path in result["files"]:
        print(f"  wrote {path}")
    return 0


# Runs on `blender -b --python`, `python bake_maps.py` and when pasted into an MCP code tool (which
# keeps Blender open: no exit there). model_batch.py and the tests set BAKE_MAPS_IMPORT = True.
if not globals().get("BAKE_MAPS_IMPORT"):
    EXIT_CODE = main(sys.argv)
    if bpy.app.background:
        sys.exit(EXIT_CODE)
