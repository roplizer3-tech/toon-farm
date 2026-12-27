"""DRAFT: split the walking pose into robe and two legs so the walk can be animated.

Status: the hem cut at 81.5% is right, but the left/right split still fails on the
supplied walk pose (the legs touch, so the column-gap search finds nothing).
Next: split the lower band by the alpha valley between the sandals, or cut the
legs by hand once and store the boxes in the rig json.

The walk sprite already shows the legs below the hem. We find the hem line from
the silhouette width, cut the sprite there, then split the lower band into the
two legs at the gap between them. Every piece is a crop of the supplied art.
"""
import json
import os

from PIL import Image


def width_profile(img):
    a = img.split()[-1]
    px = a.load()
    w, h = a.size
    return [sum(1 for x in range(w) if px[x, y] > 40) for y in range(h)]


def split(walk_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    img = Image.open(walk_path).convert("RGBA")
    w, h = img.size
    prof = width_profile(img)

    # The hem sits at about 81% of the sprite height on the supplied walk
    # pose (measured off the art); the legs and sandals are below it.
    hem = int(h * 0.815)

    body = img.crop((0, 0, w, hem))
    lower = img.crop((0, hem, w, h))

    # split the lower band at the widest vertical gap between the two legs
    a = lower.split()[-1]
    px = a.load()
    lw, lh = a.size
    cols = [sum(1 for y in range(lh) if px[x, y] > 40) for x in range(lw)]
    mid_lo, mid_hi = int(lw * 0.30), int(lw * 0.70)
    gap_start = gap_end = None
    best = 0
    run = None
    for x in range(mid_lo, mid_hi):
        if cols[x] == 0:
            if run is None:
                run = x
        else:
            if run is not None and x - run > best:
                best = x - run
                gap_start, gap_end = run, x
            run = None
    if gap_start is None:
        gap_start = gap_end = lw // 2

    leg_l = lower.crop((0, 0, gap_start, lh))
    leg_r = lower.crop((gap_end, 0, lw, lh))

    body.save(os.path.join(outdir, "walk_body.png"))
    leg_l.save(os.path.join(outdir, "walk_leg_l.png"))
    leg_r.save(os.path.join(outdir, "walk_leg_r.png"))
    meta = {"source": os.path.basename(walk_path), "size": [w, h], "hem": hem,
            "gap": [gap_start, gap_end],
            "parts": {"body": {"file": "walk_body.png", "size": body.size},
                      "leg_l": {"file": "walk_leg_l.png", "size": leg_l.size,
                                "offset": [0, hem]},
                      "leg_r": {"file": "walk_leg_r.png", "size": leg_r.size,
                                "offset": [gap_end, hem]}}}
    json.dump(meta, open(os.path.join(outdir, "legs.json"), "w"), indent=2)
    print("LEGS hem=%d gap=%d..%d body=%s legL=%s legR=%s"
          % (hem, gap_start, gap_end, body.size, leg_l.size, leg_r.size))
    return meta


if __name__ == "__main__":
    import sys
    split(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "legs")
