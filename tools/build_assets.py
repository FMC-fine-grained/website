"""Build every image the website serves, watermarked, from the unwatermarked originals.

    python tools/build_assets.py ORIG_DIR [--jobs 8]

ORIG_DIR layout (kept out of this repository; backed up with its checksums on FEMS branch backup-data):
    maps/live/MMDD.png, maps/dead10h/MMDD.png       365 daily statewide maps each, 2025
    canyon/{our_map,ncar_map,0.08}/NNNN.png          Canyon Fire frames, the 3 runs on the poster
    canyon_4k/{our_map,ncar_map,0.08}.png            last frame (8 Aug 23:00 UTC) at 3840 x 2160
    aug7/aug7_map.png                                the poster's 7 Aug map
    evaluation/results.png                           the poster's evaluation figure at 300 dpi
    poster/*.png                                     figures of the web poster (cut from the poster PDF)
Output: site/assets/... (same names, .webp for maps and frames, .png for figures), then site/SHA256SUMS.txt
lists every file under site/.
"""
import argparse
import hashlib
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import watermark as wm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CANYON = {"our_map": "ours", "ncar_map": "ncar", "0.08": "wrf_default_8"}   # original folder -> web folder


def jobs_list(orig):
    j = []
    for kind in ("live", "dead10h"):
        for f in sorted((orig / "maps" / kind).glob("*.png")):
            j.append((f, SITE / "assets/maps" / kind / (f.stem + ".webp"), 1.0))
    for src, dst in CANYON.items():
        for f in sorted((orig / "canyon" / src).glob("*.png")):
            j.append((f, SITE / "assets/canyon" / dst / (f.stem + ".webp"), 1.0))
        k4 = orig / "canyon_4k" / f"{src}.png"
        if k4.exists():
            j.append((k4, SITE / "assets/canyon" / dst / "final_4k.webp", 1.0))
    for sub in ("aug7", "evaluation", "poster"):
        for f in sorted((orig / sub).glob("*.png")):
            j.append((f, SITE / "assets" / sub / f.name, 1.0))
    return j


def one(job):
    src, dst, scale = job
    wm.save(wm.stamp(Image.open(src), "br", scale), dst)
    return dst


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_sums():
    files = sorted(p for p in SITE.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt")
    lines = [f"{sha256(p)}  {p.relative_to(SITE).as_posix()}" for p in files]
    (SITE / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    return len(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orig", type=Path)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--sums-only", action="store_true")
    a = ap.parse_args()
    if not a.sums_only:
        j = jobs_list(a.orig)
        print(f"{len(j)} images", flush=True)
        with ProcessPoolExecutor(a.jobs) as ex:
            for i, _ in enumerate(ex.map(one, j, chunksize=8), 1):
                if i % 200 == 0:
                    print(i, flush=True)
    print("SHA256SUMS.txt:", write_sums(), "files")


if __name__ == "__main__":
    os.nice(10)
    main()
