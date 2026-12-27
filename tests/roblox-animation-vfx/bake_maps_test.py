"""bake_maps.py against real Blender (the `bpy` module): a dense slab with waves and two colors baked
onto a plain 12-triangle box, a light mesh that brings its own UVs, one that doesn't line up, objects
of the open scene, dry run and the command line.
Usage: python bake_maps_test.py <bake_maps.py> <tmp dir>"""
import math
import os
import shutil
import struct
import subprocess
import sys

import bpy
import bmesh
import numpy

bake_path, tmp = sys.argv[1], sys.argv[2]
namespace = {"BAKE_MAPS_IMPORT": True, "__name__": "bake_maps", "__file__": bake_path}
exec(compile(open(bake_path).read(), bake_path, "exec"), namespace)
run, BakeError = namespace["run"], namespace["BakeError"]

passed = failed = 0
WAVE, WAVES = 0.03, 3  # height in studs, waves across the 2-stud slab


def ok(condition, message):
    global passed, failed
    passed += bool(condition)
    failed += not condition
    print(f"  {'ok  ' if condition else 'FAIL'} {message}")


def paint(name, color, metallic):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    return material


def slab(name, dense, shift=0.0):
    """2 x 2 x 0.4 box; the dense one has waves on top, a red metal half and a blue half."""
    bpy.ops.mesh.primitive_cube_add(size=2)
    obj = bpy.context.active_object
    obj.name = name
    mesh = obj.data
    if dense:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=63, use_grid_fill=True)
        for v in bm.verts:
            if v.co.z > 0.999:
                v.co.z += WAVE / 0.2 * math.sin(math.pi * WAVES * (v.co.x + 1)) * (1 - v.co.x**8) * (1 - v.co.y**8)
        bm.to_mesh(mesh)
        bm.free()
        for material in (paint("RedMetal", (1, 0, 0), 1.0), paint("Blue", (0, 0, 1), 0.0)):
            mesh.materials.append(material)
        for polygon in mesh.polygons:
            polygon.material_index = int(polygon.center.x > 0)
    else:
        while mesh.uv_layers:
            mesh.uv_layers.remove(mesh.uv_layers[0])
    for v in mesh.vertices:
        v.co.z *= 0.2
        v.co.x += shift
    return obj


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def save(path):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB")


def pixels(path):
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    data = numpy.empty(image.size[0] * image.size[1] * 4, dtype=numpy.float32)
    image.pixels.foreach_get(data)
    return data.reshape(-1, 4)[:, :3]


def png(path):
    """(width, height, bits per channel, color type) from the file header."""
    with open(path, "rb") as f:
        return struct.unpack(">IIBB", f.read(26)[16:])


work = os.path.join(tmp, "bake")
shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
dense, light, moved, mapped, out = (os.path.join(work, n) for n in ("dense.glb", "light.glb", "moved.glb", "mapped.glb", "out"))
reset(), slab("Dense", True), save(dense)
reset(), slab("Slab", False), save(light)
reset(), slab("Slab", False, shift=1.0), save(moved)
reset()
own = slab("Slab", False)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.cube_project(cube_size=8)  # every face on its own spot is not guaranteed: overlaps
bpy.ops.object.mode_set(mode="OBJECT")
save(mapped)

print("dry run")
result = run(dense, light, out, name="Slab", size=256, dry_run=True)
ok(not os.path.exists(out), "writes nothing")
ok(result["files"] == [] and result["gap"] < 0.01 and WAVE < result["rayDistance"] < 5 * WAVE, f"measures the fit (gap {result['gap']}, rays {result['rayDistance']})")

print("dense slab onto a box")
result = run(dense, light, out, name="Slab", size=256)
color_path, normal_path = os.path.join(out, "Slab_Color.png"), os.path.join(out, "Slab_Normal.png")
ok(result["files"] == [color_path, normal_path, os.path.join(out, "Slab.fbx")] and all(os.path.exists(f) for f in result["files"]), f"writes color, normal and FBX ({result['files']})")
ok(png(color_path) == (256, 256, 8, 2) and png(normal_path) == (256, 256, 8, 2), f"24-bit RGB at the asked size ({png(color_path)}, {png(normal_path)})")
normal = pixels(normal_path)
lean = numpy.hypot(normal[:, 0] - 0.5, normal[:, 1] - 0.5)
slope = WAVE * math.pi * WAVES
expected = 0.5 * slope / math.hypot(1, slope)
steepest = float(numpy.percentile(lean, 99))
ok(abs(steepest - expected) < 0.03, f"waves are in the normal map: leans {steepest:.3f}, the mesh leans {expected:.3f}")
flat = float((lean < 0.02).mean())
ok(flat > 0.3 and (normal[:, 2] < 0.5).mean() < 0.001, f"flat sides stay flat and nothing points inwards ({flat:.2f})")
color = pixels(color_path)
red = (color[:, 0] > 0.9) & (color[:, 2] < 0.1)
blue = (color[:, 2] > 0.9) & (color[:, 0] < 0.1)
ok(red.mean() > 0.2 and blue.mean() > 0.2, f"both colors kept, metal isn't black (red {red.mean():.2f}, blue {blue.mean():.2f})")
ok(result["coverage"] > 0.98 and result["insideOut"] < 0.01, f"rays hit everywhere ({result['coverage']}, {result['insideOut']})")
reset()
bpy.ops.import_scene.fbx(filepath=os.path.join(out, "Slab.fbx"))
obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
images = {n.image.name.split(".")[0] for m in obj.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
ok(len(obj.data.polygons) <= 12 and len(obj.data.materials) == 1 and "Slab_Color" in images, f"FBX: the light mesh, one material, its textures ({sorted(images)})")

print("light mesh with its own UVs")
result = run(dense, mapped, os.path.join(work, "own"), name="Slab", size=128)
ok(any("overlap" in note for note in result["notes"]), f"kept, and overlaps are reported ({result['notes']})")
result = run(dense, mapped, os.path.join(work, "own"), name="Slab", size=128, new_uv=True)
ok(not any("overlap" in note for note in result["notes"]), "new_uv unwraps again without overlaps")

print("bad input")
for args, needle in (
    (dict(high=dense, low=moved), "don't line up"),
    (dict(high=dense, low=light, size=300), "size must be"),
    (dict(high=dense, low=light, size=8192), "size must be"),
):
    try:
        run(out=os.path.join(work, "bad"), name="Slab", **{"size": 128, **args})
        ok(False, needle)
    except BakeError as error:
        ok(needle in str(error), f"{needle}: {error}")
ok(not os.path.exists(os.path.join(work, "bad")), "nothing written on errors")

print("objects of the open scene")
reset()
slab("Dense", True), slab("Slab", False)
result = run("Dense", "Slab", os.path.join(work, "scene"), size=128)
ok([os.path.basename(f) for f in result["files"]] == ["Slab_Color.png", "Slab_Normal.png"], "maps only, no FBX")
ok({o.name for o in bpy.context.scene.objects} == {"Dense", "Slab"} and [m.name for m in bpy.data.objects["Dense"].data.materials] == ["RedMetal", "Blue"], "the dense object and its materials are untouched")
ok([m.name for m in bpy.data.objects["Slab"].data.materials] == ["Slab"], "the light object wears the baked material")

bpy.data.objects["Slab"].data.flip_normals()
try:
    run("Dense", "Slab", os.path.join(work, "flipped"), size=128)
    ok(False, "flipped normals")
except BakeError as error:
    ok("flipped" in str(error) and [m.name for m in bpy.data.objects["Slab"].data.materials] == ["Slab"], f"flipped normals are refused, the old material stays: {error}")
bpy.data.objects["Slab"].scale = (2, 2, 2)
bpy.data.objects["Dense"].scale = (2, 2, 2)
bpy.context.view_layer.update()
try:
    run("Dense", "Slab", os.path.join(work, "scaled"), size=128)
    ok(False, "unapplied scale")
except BakeError as error:
    ok("apply" in str(error), f"unapplied scale is refused: {error}")

print("command line")
cli = subprocess.run([sys.executable, bake_path, dense, light, "--out", os.path.join(work, "cli"), "--name", "Slab", "--size", "64"], capture_output=True, text=True)
ok(cli.returncode == 0 and os.path.exists(os.path.join(work, "cli", "Slab_Normal.png")), f"exit {cli.returncode} {cli.stderr[-300:]}")
cli = subprocess.run([sys.executable, bake_path, dense, moved, "--out", os.path.join(work, "cli2"), "--size", "64"], capture_output=True, text=True)
ok(cli.returncode == 1 and "don't line up" in cli.stdout, f"misaligned: exit {cli.returncode}")

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
