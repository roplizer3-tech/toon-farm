"""Turn a character reference sheet into a cutout rig.

The reference is a full-body character on a flat background. We drop the
background by flood filling from the border, then slice the character into
parts at the joints and record each part's pivot in source pixels.

Nothing here is art we drew: every pixel comes from the supplied reference.
"""
import json
import os

from PIL import Image, ImageDraw

MAGIC = (255, 0, 255)


def drop_background(img, thresh=26):
    rgb = img.convert("RGB").copy()
    w, h = rgb.size
    for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        ImageDraw.floodfill(rgb, corner, MAGIC, thresh=thresh)
    out = img.convert("RGBA")
    px = rgb.load()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == MAGIC:
                opx[x, y] = (0, 0, 0, 0)
    return out


def cut(img, box, pivot):
    part = img.crop(box)
    return {"image": part, "pivot": (pivot[0] - box[0], pivot[1] - box[1]),
            "origin": (box[0], box[1])}


PARTS = {
    "head":   {"box": (320, 110, 590, 410),    "pivot": (450, 400)},
    "body":   {"box": (190, 390, 730, 1505),   "pivot": (450, 440)},
    "arm_l":  {"box": (120, 430, 340, 910),    "pivot": (305, 470)},
    "arm_r":  {"box": (590, 430, 800, 910),    "pivot": (640, 470)},
    "foot_l": {"box": (220, 1420, 460, 1610),  "pivot": (330, 1450)},
    "foot_r": {"box": (510, 1420, 750, 1610),  "pivot": (640, 1450)},
}


def build(ref_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    img = drop_background(Image.open(ref_path))
    meta = {"source": os.path.basename(ref_path), "size": img.size, "parts": {}}
    for name, spec in PARTS.items():
        part = cut(img, spec["box"], spec["pivot"])
        path = os.path.join(outdir, name + ".png")
        part["image"].save(path)
        meta["parts"][name] = {"file": name + ".png", "pivot": part["pivot"],
                               "origin": part["origin"],
                               "size": part["image"].size}
    with open(os.path.join(outdir, "rig.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    print("RIG_PARTS %d SOURCE %s" % (len(meta["parts"]), meta["source"]))
    return meta


if __name__ == "__main__":
    import sys
    build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "parts")
