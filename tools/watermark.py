"""Watermark one image: a corner label (authors, licence, DOI) plus the same text in the file's metadata.

    python watermark.py SRC DST [--corner br|bl|tr|tl] [--scale 1.0]

DST's extension picks the format (.webp, .png, .jpg). The label text comes from tools/citation.json, so after the
DOI is reserved, set "doi" there and run tools/build_assets.py again: every image is redrawn from its original.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT_DIR = Path("/home/csgrad/utkarshk/.TinyTeX/texmf-dist/fonts/opentype/adobe/sourcesans")


def citation():
    return json.loads((HERE / "citation.json").read_text())


def label_lines(c=None):
    c = c or citation()
    doi = f"doi:{c['doi']}" if c.get("doi") else "DOI pending"
    return [f"© {c['year']} {c['short_authors']}", f"{c['license']} · {doi}"]


def metadata_text(c=None):
    c = c or citation()
    doi = f"https://doi.org/{c['doi']}" if c.get("doi") else "DOI pending"
    return (f"{c['title']}. {', '.join(c['authors'])} ({c['year']}). Licence {c['license']} "
            f"({c['license_url']}). Cite: {doi}")


def font(size, bold=False):
    name = "SourceSans3-Semibold.otf" if bold else "SourceSans3-Regular.otf"
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default(size)


def stamp(img, corner="br", scale=1.0):
    """Return img with (1) a white footer strip below it carrying the label, so no data is covered, and
    (2) a faint diagonal mark across the image, so a crop without the footer still carries the credit."""
    im = img.convert("RGBA")
    w, h = im.size
    size = max(12, int(round(0.016 * min(max(w, h), 4000) * scale)))
    f1, f2 = font(size, bold=True), font(int(size * 0.92))
    lines = label_lines()
    d0 = ImageDraw.Draw(im)
    boxes = [d0.textbbox((0, 0), t, font=f) for t, f in zip(lines, (f1, f2))]
    pad, gap = int(size * 0.55), int(size * 0.2)
    fh = sum(b[3] - b[1] for b in boxes) + gap + 2 * pad

    # faint diagonal mark, centred
    c = citation()
    mark = f"\u00a9 {c['year']} {c['short_authors'].split(',')[0]} et al. \u00b7 {c['license']}"
    fm = font(max(14, int(min(w, h) * 0.055)), bold=True)
    tb = d0.textbbox((0, 0), mark, font=fm)
    tile = Image.new("RGBA", (tb[2] - tb[0] + 20, tb[3] - tb[1] + 20), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((10 - tb[0], 10 - tb[1]), mark, font=fm, fill=(255, 255, 255, 46))
    ImageDraw.Draw(tile)
    t2 = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    ImageDraw.Draw(t2).text((10 - tb[0] + 1, 10 - tb[1] + 1), mark, font=fm, fill=(28, 33, 43, 30))
    tile = Image.alpha_composite(t2, tile).rotate(28, expand=True, resample=Image.BICUBIC)
    if tile.width > w * 0.95:
        k = w * 0.95 / tile.width
        tile = tile.resize((int(tile.width * k), int(tile.height * k)), Image.LANCZOS)
    im.alpha_composite(tile, ((w - tile.width) // 2, (h - tile.height) // 2))

    # footer strip with the full label
    out = Image.new("RGBA", (w, h + fh), (255, 255, 255, 255))
    out.alpha_composite(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.line((0, h, w, h), fill=(220, 224, 230, 255), width=max(1, size // 12))
    ty = h + pad
    for t, f, b in zip(lines, (f1, f2), boxes):
        x = (w - (b[2] - b[0])) - pad - b[0] if corner[1] == "r" else pad - b[0]
        d.text((x, ty - b[1]), t, font=f, fill=(28, 33, 43, 255) if f is f1 else (92, 101, 115, 255))
        ty += (b[3] - b[1]) + gap
    return out


def save(im, dst, quality=90):
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    c = citation()
    exif = Image.Exif()
    exif[0x8298] = f"(c) {c['year']} {c['short_authors']}. {c['license']}"   # Copyright
    exif[0x010E] = metadata_text(c)                                          # ImageDescription
    exif[0x013B] = ", ".join(c["authors"])                                    # Artist
    ext = dst.suffix.lower()
    if ext == ".webp":
        im.save(dst, "WEBP", quality=quality, method=6, exif=exif.tobytes())
    elif ext in (".jpg", ".jpeg"):
        im.convert("RGB").save(dst, "JPEG", quality=quality, exif=exif.tobytes(), optimize=True)
    else:
        from PIL import PngImagePlugin
        info = PngImagePlugin.PngInfo()
        info.add_text("Copyright", exif[0x8298])
        info.add_text("Description", metadata_text(c))
        info.add_text("Author", exif[0x013B])
        im.save(dst, "PNG", pnginfo=info, optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--corner", default="br")
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    save(stamp(Image.open(a.src), a.corner, a.scale), a.dst)


if __name__ == "__main__":
    main()
