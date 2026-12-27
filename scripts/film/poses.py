"""Cut the pose sheets into individual pose sprites.

A sheet holds 6 poses across and 2 rows (mouth closed, mouth open) on a flat
green screen. The cells are not on a clean grid, so the poses are found from
the alpha profile: gaps between characters give the columns, a gap across the
middle gives the rows. Labels and stray marks are dropped by width.

Every sprite is a crop of the supplied sheet. Nothing is redrawn.
"""
import json
import os

from PIL import Image

POSES = ["stand", "talk", "point", "lean", "walk", "surprise"]
ROWS = ["closed", "open"]


def drop_green(img):
    img = img.convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if g > 90 and g > r + 35 and g > b + 35:
                px[x, y] = (r, g, b, 0)
    return img


def runs(profile, threshold, min_len):
    out, start = [], None
    for i, v in enumerate(profile):
        if v > threshold and start is None:
            start = i
        elif v <= threshold and start is not None:
            if i - start >= min_len:
                out.append((start, i))
            start = None
    if start is not None and len(profile) - start >= min_len:
        out.append((start, len(profile)))
    return out


def extract(sheet_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    img = drop_green(Image.open(sheet_path))
    W, H = img.size
    px = img.split()[-1].load()

    rows_profile = [sum(1 for x in range(W) if px[x, y] > 40) for y in range(H)]
    bands = [b for b in runs(rows_profile, 3, 20) if b[1] - b[0] > H * 0.2]
    if len(bands) < 2:
        bands = [(0, H // 2), (H // 2, H)]
    bands = bands[:2]

    meta = {"sheet": os.path.basename(sheet_path), "size": [W, H], "sprites": {}}
    for r, (y0, y1) in enumerate(bands):
        col_profile = [sum(1 for y in range(y0, y1) if px[x, y] > 40) for x in range(W)]
        cols = runs(col_profile, 2, 40)
        if not cols:
            continue
        widest = max(x1 - x0 for x0, x1 in cols)
        cols = [(x0, x1) for x0, x1 in cols if (x1 - x0) >= widest * 0.45]
        for c, (x0, x1) in enumerate(cols[:6]):
            cell = img.crop((x0, y0, x1, y1))
            box = cell.split()[-1].getbbox()
            if not box:
                continue
            sprite = cell.crop(box)
            if sprite.height < (y1 - y0) * 0.4:
                continue
            name = "%s_%s" % (POSES[c], ROWS[r])
            sprite.save(os.path.join(outdir, name + ".png"))
            meta["sprites"][name] = {"file": name + ".png", "size": sprite.size,
                                     "offset": [x0 + box[0], y0 + box[1]]}
    json.dump(meta, open(os.path.join(outdir, "poses.json"), "w"), indent=2)
    print("POSES %d from %s" % (len(meta["sprites"]), meta["sheet"]))
    return meta


if __name__ == "__main__":
    import sys
    extract(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "poses")
