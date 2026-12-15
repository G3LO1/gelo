#!/usr/bin/env python3
"""Generate one Roblox prop with TRELLIS.2, or check a local glTF binary."""
import argparse
import base64
import json
import os
from pathlib import Path
import struct
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

MODEL = "fal-ai/trellis-2"
TRIANGLE_LIMIT = 20_000
IMAGE_LIMIT = 10 * 1024**2
GLB_LIMIT = 20 * 1024**2
SIGNATURES = {
    "image/png": lambda b: b.startswith(b"\x89PNG\r\n\x1a\n"),
    "image/jpeg": lambda b: b.startswith(b"\xff\xd8\xff"),
    "image/webp": lambda b: b[:4] == b"RIFF" and b[8:12] == b"WEBP",
}


def image_type(path):
    if not path.is_file() or not 0 < path.stat().st_size <= IMAGE_LIMIT:
        raise ValueError("Reference must be a local image up to 10 MiB.")
    with path.open("rb") as f:
        header = f.read(12)
    for mime, matches in SIGNATURES.items():
        if matches(header):
            return mime
    raise ValueError("Reference must be a PNG, JPEG or WebP.")


def triangles_by_mesh(data):
    if len(data) < 20 or len(data) > GLB_LIMIT:
        raise ValueError("Expected a GLB up to 20 MiB.")
    magic, version, length, json_length, kind = struct.unpack_from("<4sIIII", data)
    if (magic, version, length, kind) != (b"glTF", 2, len(data), 0x4E4F534A):
        raise ValueError("Invalid GLB 2.0 header.")
    end = 20 + json_length
    if json_length % 4 or not 20 < end <= len(data):
        raise ValueError("Invalid GLB JSON chunk.")
    if end < len(data):
        if len(data) - end < 8:
            raise ValueError("Truncated GLB.")
        bin_len, bin_kind = struct.unpack_from("<II", data, end)
        if bin_kind != 0x004E4942 or bin_len % 4 or end + 8 + bin_len != len(data):
            raise ValueError("Invalid GLB binary chunk.")
    try:
        doc = json.loads(data[20:end])
        if doc["asset"]["version"] != "2.0":
            raise ValueError("Expected a glTF 2.0 asset.")
        for item in doc.get("images", []) + doc.get("buffers", []):
            if "uri" in item and not item["uri"].startswith("data:"):
                raise ValueError("GLB must not depend on external files.")
        counts = []
        for mesh in doc["meshes"]:
            total = 0
            for primitive in mesh["primitives"]:
                if primitive.get("mode", 4) != 4:
                    raise ValueError("Only triangle meshes are supported.")
                accessor = primitive["indices"] if "indices" in primitive else primitive["attributes"]["POSITION"]
                if type(accessor) is not int or accessor < 0:
                    raise ValueError("Invalid primitive accessor.")
                count = doc["accessors"][accessor]["count"]
                if type(count) is not int or count < 3 or count % 3:
                    raise ValueError("Invalid triangle index or vertex count.")
                total += count // 3
            if not total:
                raise ValueError("Empty mesh.")
            counts.append(total)
        if not counts:
            raise ValueError("No meshes in GLB.")
    except (AttributeError, IndexError, KeyError, TypeError, UnicodeError) as e:
        raise ValueError("Invalid glTF mesh data.") from e
    return counts


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(url):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if (parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443)
            or not any(host == d or host.endswith("." + d) for d in ("fal.media", "fal.ai"))):
        raise ValueError("Expected a fal HTTPS download URL.")
    with build_opener(NoRedirect).open(url, timeout=60) as response:
        data = response.read(GLB_LIMIT + 1)
    if len(data) > GLB_LIMIT:
        raise ValueError("GLB exceeds 20 MiB.")
    return data


def generate(image, vertices, texture):
    mime = image_type(image)
    with image.open("rb") as f:
        raw = f.read(IMAGE_LIMIT + 1)
    if len(raw) > IMAGE_LIMIT:
        raise ValueError("Reference exceeds 10 MiB.")
    try:
        import fal_client
    except ImportError as e:
        raise ValueError("Install the provider: python -m pip install fal-client==1.1.0") from e
    encoded = base64.b64encode(raw).decode("ascii")
    try:
        result = fal_client.subscribe(
            MODEL, arguments={
                "image_url": f"data:{mime};base64,{encoded}",
                "decimation_target": vertices,
                "texture_size": str(texture),
            }, client_timeout=600,
        )
        url = result["model_glb"]["url"]
    except Exception as e:
        # Provider errors can contain uploaded image data or account information.
        raise RuntimeError(f"fal job failed ({type(e).__name__}). Check fal history before retrying.") from None
    if not isinstance(url, str):
        raise ValueError("Provider did not return a GLB URL.")
    return download(url)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--vertices", type=int, default=8000, help="provider target vertex count")
    parser.add_argument("--texture-size", type=int, choices=(1024, 2048), default=1024)
    parser.add_argument("--run", action="store_true", help="send the reference to fal; uses account credits")
    parser.add_argument("--for-blender", action="store_true", help="keep a source GLB for Blender even above the Roblox mesh budget")
    parser.add_argument("--check", type=Path, help="check an existing GLB without network access")
    a = parser.parse_args(argv)
    try:
        if a.check is not None:
            if a.run or a.image or a.output or a.for_blender:
                raise ValueError("--check cannot be combined with generation.")
            with a.check.open("rb") as f:
                data = f.read(GLB_LIMIT + 1)
        else:
            if not a.image or not a.output or a.output.suffix.lower() != ".glb":
                raise ValueError("Supply a reference image and --output NAME.glb.")
            if not 1000 <= a.vertices <= 9000:
                raise ValueError("--vertices must be between 1000 and 9000.")
            if a.output.exists() or a.output.is_symlink() or not a.output.parent.is_dir():
                raise ValueError("Output must be a new .glb in an existing folder.")
            image_type(a.image)
            if not a.run:
                print(f"Plan only: {a.image} -> {MODEL} -> {a.output} "
                      f"({a.vertices} target vertices, {a.texture_size}px texture).")
                print("Nothing sent or charged. --run sends the image to fal and uses credits.")
                return 0
            if not os.environ.get("FAL_KEY", "").strip():
                raise ValueError("Set FAL_KEY locally before running; do not share it.")
            data = generate(a.image, a.vertices, a.texture_size)
        counts = triangles_by_mesh(data)
        if max(counts) > TRIANGLE_LIMIT and not a.for_blender:
            raise ValueError(f"{max(counts):,} triangles in one mesh; Roblox limit is 20,000. "
                             "Use Blender to simplify or approve a new job with a lower --vertices value.")
        if not a.check:
            with a.output.open("xb") as f:
                f.write(data)
            print(f"Saved {a.output}")
        if a.for_blender:
            print("Source GLB for Blender. Check the mesh budget again after editing and export.")
            return 0
        print(f"Mesh budget OK: {len(counts)} mesh(es), {sum(counts):,} triangles total. "
              "Check materials and scale in Roblox Studio's 3D Importer.")
        return 0
    except (OSError, ValueError, RuntimeError) as e:
        # urllib HTTP errors are OSErrors; don't print response objects or request URLs.
        print(str(e) if type(e) in (ValueError, RuntimeError) else f"File or network error ({type(e).__name__}).",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
