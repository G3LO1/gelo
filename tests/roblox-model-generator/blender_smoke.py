"""blender_prop.py against real Blender (the `bpy` module from PyPI): both checkpoint styles share
one contract, use their palettes, stay under budget and get a filled model card; a KayKit GLB
goes through --import-glb.
Usage: python blender_smoke.py <path to blender_prop.py> <tmp dir>"""
import importlib.util
from pathlib import Path
import sys
import xml.dom.minidom

import bpy

script, tmp = Path(sys.argv[1]), Path(sys.argv[2])
tmp.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("blender_prop", script)
prop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prop)
fixtures = Path(__file__).resolve().parent / "fixtures" / "kaykit"


def srgb_hex(color):
    rgb = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in color[:3]]
    return "#" + "".join(f"{round(c * 255):02X}" for c in rgb)


sizes = {}
for style in sorted(prop.STYLES):
    out = tmp / f"checkpoint-{style}"
    prop.main(["--sample-checkpoint", "--style", style, "--output", str(out), "--render"])
    bpy.ops.wm.open_mainfile(filepath=str(out.with_suffix(".blend")))
    scene = bpy.context.scene
    assert scene.unit_settings.system == "NONE", "1 Blender unit must be 1 stud"
    meshes = [o for o in scene.objects if o.type == "MESH"]
    names = {o.name for o in meshes}
    assert {"Signal_Beacon_L", "Signal_Beacon_R", "Body", "Deck"} <= names, names
    assert not any(o.type in {"CAMERA", "LIGHT"} for o in scene.objects)
    for obj in meshes:
        assert len(obj.data.materials) == 1, f"{obj.name}: one material per mesh"
    colors = {srgb_hex(m.diffuse_color) for o in meshes for m in o.data.materials}
    assert colors == set(prop.STYLES[style]["palette"].values()), (style, colors)
    lo, hi = prop.bounds(meshes)
    sizes[style] = tuple(round(v, 2) for v in hi - lo)
    deck = scene.objects["Deck"]
    assert abs(prop.bounds([deck])[1].z - prop.DECK_TOP) < 0.01, "deck top moved"
    tris = sum(prop.model.triangles_by_mesh(out.with_suffix(".glb").read_bytes()))
    assert tris <= 1200, f"{style}: {tris} triangles, sample target is ~1,000"
    card = (tmp / f"{out.name}-card.svg").read_text(encoding="utf-8")
    xml.dom.minidom.parseString(card)
    assert "{{" not in card and "data:image/png;base64," in card and "10.0 × 8.0" in card
    assert out.with_suffix(".png").stat().st_size > 10_000
    print(f"  ok   {style}: {sizes[style]} studs, {tris} triangles, card filled")

assert len({s[:2] for s in sizes.values()}) == 1, f"footprints differ: {sizes}"
assert all(s[:2] == (10.0, 8.0) for s in sizes.values()), sizes

out = tmp / "wall"
prop.main(["--import-glb", str(fixtures / "wall_doorway.glb"), "--output", str(out)])
assert sum(prop.model.triangles_by_mesh(out.with_suffix(".glb").read_bytes())) == 1068
print("  ok   KayKit wall_doorway.glb through --import-glb")
print("blender_prop smoke OK")
