import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "plugins/roblox-studio/skills/roblox-model-generator/scripts"))
import model


def glb(triangles=20):
    doc = {"asset": {"version": "2.0"}, "accessors": [{"type": "SCALAR", "count": triangles * 3}],
           "meshes": [{"primitives": [{"indices": 0}]}]}
    data = json.dumps(doc).encode()
    data += b" " * (-len(data) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 20 + len(data), len(data), 0x4E4F534A) + data


class ModelTest(unittest.TestCase):
    def setUp(self):
        path = tempfile.TemporaryDirectory()
        self.addCleanup(path.cleanup)
        self.image = Path(path.name) / "ref.png"
        self.image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"fixture")
        self.output = Path(path.name) / "prop.glb"
        self.args = [str(self.image), "--output", str(self.output)]
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def test_dry_run_never_calls_provider_or_writes_output(self):
        with patch.object(model, "generate") as gen:
            self.assertEqual(model.main(self.args), 0)
            gen.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_run_requires_local_key(self):
        with patch.dict(os.environ, {"FAL_KEY": ""}), patch.object(model, "generate") as gen:
            self.assertNotEqual(model.main(self.args + ["--run"]), 0)
            gen.assert_not_called()

    def test_run_validates_and_writes_once(self):
        with patch.dict(os.environ, {"FAL_KEY": "test-key"}), patch.object(model, "generate", return_value=glb()) as gen:
            self.assertEqual(model.main(self.args + ["--run"]), 0)
            self.assertNotEqual(model.main(self.args + ["--run"]), 0)
            gen.assert_called_once()
        self.assertEqual(self.output.read_bytes(), glb())

    def test_over_budget_does_not_write_or_retry(self):
        with patch.dict(os.environ, {"FAL_KEY": "test-key"}), patch.object(model, "generate", return_value=glb(20_001)) as gen:
            self.assertNotEqual(model.main(self.args + ["--run"]), 0)
            gen.assert_called_once()
        self.assertFalse(self.output.exists())

    def test_for_blender_preserves_source_above_roblox_budget(self):
        with patch.dict(os.environ, {"FAL_KEY": "test-key"}), patch.object(model, "generate", return_value=glb(20_001)):
            self.assertEqual(model.main(self.args + ["--run", "--for-blender"]), 0)
        self.assertEqual(self.output.read_bytes(), glb(20_001))

    def test_provider_uses_trellis_and_local_image_data(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        fake = SimpleNamespace(subscribe=Mock(return_value={"model_glb": {"url": "https://v3b.fal.media/x.glb"}}))
        with patch.dict(sys.modules, {"fal_client": fake}), patch.object(model, "download", return_value=glb()) as get:
            self.assertEqual(model.generate(self.image, 8000, 1024), glb())
        args, kwargs = fake.subscribe.call_args
        self.assertEqual(args, ("fal-ai/trellis-2",))
        self.assertTrue(kwargs["arguments"]["image_url"].startswith("data:image/png;base64,"))
        self.assertEqual(kwargs["arguments"]["decimation_target"], 8000)
        self.assertEqual(kwargs["arguments"]["texture_size"], "1024")
        get.assert_called_once_with("https://v3b.fal.media/x.glb")

    def test_download_rejects_non_provider_addresses(self):
        for url in ("http://fal.media/x", "https://fal.media.example/x", "https://fal.media@localhost/x",
                    "https://v3b.fal.media:8443/x", "file:///tmp/x"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                model.download(url)

    def test_glb_bad_length_is_rejected(self):
        with self.assertRaises(ValueError):
            model.triangles_by_mesh(glb()[:-1])

    def test_glb_checks_real_index_count(self):
        self.assertEqual(model.triangles_by_mesh(glb(5001)), [5001])

    def test_real_glbs_from_kaykit(self):
        fixtures = Path(__file__).resolve().parent / "fixtures" / "kaykit"
        self.assertEqual(model.triangles_by_mesh((fixtures / "wall_doorway.glb").read_bytes()), [620, 448])
        self.assertEqual(model.triangles_by_mesh((fixtures / "floor_wood_small.glb").read_bytes()), [78])
        self.assertEqual(model.main(["--check", str(fixtures / "wall_doorway.glb")]), 0)


if __name__ == "__main__":
    unittest.main()
