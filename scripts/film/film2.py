"""Pose-driven cartoon compositor.

The film is a list of shots. Each shot has a background, a camera move and a
schedule of real poses taken from the character's pose sheet (6 poses x mouth
closed/open). Poses blend into each other, the body carries a continuous bob
and sway, and the mouth follows a speech rhythm.

Nothing is drawn by hand: every pixel of the character comes from the sheet.
"""
import argparse
import json
import math
import os

import cairo

W, H = 1080, 1920
RIG = None
FADE = 4                      # frames of cross-fade between poses


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def speech_open(t, seed=0.0):
    """Irregular mouth rhythm: open in bursts, closed between phrases."""
    phrase = math.sin(2 * math.pi * (t * 0.23 + seed))
    if phrase < -0.15:
        return False
    return math.sin(2 * math.pi * (t * 4.1 + seed)) > -0.1


class Sheet:
    def __init__(self, posedir, name):
        meta = json.load(open(os.path.join(posedir, "poses.json")))
        self.sprites = {}
        for key, info in meta["sprites"].items():
            self.sprites[key] = cairo.ImageSurface.create_from_png(
                os.path.join(posedir, info["file"]))

    def get(self, pose, mouth_open):
        key = "%s_%s" % (pose, "open" if mouth_open else "closed")
        return self.sprites.get(key) or self.sprites.get("%s_closed" % pose)


class Legs:
    """Robe body plus two legs, from the walk pose."""

    def __init__(self, legdir):
        meta = json.load(open(os.path.join(legdir, "legs.json")))
        self.meta = meta
        self.body = cairo.ImageSurface.create_from_png(os.path.join(legdir, "walk_body.png"))
        self.leg_l = cairo.ImageSurface.create_from_png(os.path.join(legdir, "walk_leg_l.png"))
        self.leg_r = cairo.ImageSurface.create_from_png(os.path.join(legdir, "walk_leg_r.png"))

    def draw(self, ctx, cx, ground_y, height, t, stride_hz=1.0):
        full_h = self.meta["size"][1]
        scale = height / float(full_h)
        hem = self.meta["hem"]
        phase = 2 * math.pi * stride_hz * t
        lift_l = max(0.0, math.sin(phase)) * 0.045 * full_h
        lift_r = max(0.0, math.sin(phase + math.pi)) * 0.045 * full_h

        def blit(surf, dx, dy, angle):
            ctx.save()
            ctx.translate(cx + dx * scale, ground_y + dy * scale)
            ctx.rotate(angle)
            ctx.scale(scale, scale)
            ctx.set_source_surface(surf, -surf.get_width() / 2.0, -surf.get_height())
            ctx.paint()
            ctx.restore()

        # legs first so the robe hem covers their tops
        blit(self.leg_l, -(self.leg_l.get_width() / 2.0) - 2, -lift_l, -0.10 * math.sin(phase))
        blit(self.leg_r, (self.leg_r.get_width() / 2.0) + 2, -lift_r, 0.10 * math.sin(phase + math.pi))
        blit(self.body, 0, 0, 0)


SHOTS = [
    # 0-4s: wide, dawn street, standing then talking
    {"bg": "day", "t0": 0.0, "t1": 4.0,
     "cam": (1.05, 1.14), "cx": (-30, 10), "char_x": (0.34, 0.38),
     "char_h": (0.46, 0.50),
     "poses": [(0.0, 0.9, "stand", False), (0.9, 3.3, "talk", True),
               (3.3, 4.0, "point", False)]},
    # 4-8s: closer, pointing, camera push
    {"bg": "day", "t0": 4.0, "t1": 8.0,
     "cam": (1.18, 1.30), "cx": (40, -20), "char_x": (0.40, 0.44),
     "char_h": (0.58, 0.64),
     "poses": [(4.0, 5.2, "point", False), (5.2, 6.4, "talk", True),
               (6.4, 8.0, "surprise", False)]},
    # walking shot: the leg rig carries the step
    {"bg": "day", "t0": 12.0, "t1": 16.0, "walk": True,
     "cam": (1.08, 1.12), "cx": (-60, 40), "char_x": (0.30, 0.70),
     "char_h": (0.52, 0.52), "poses": [(12.0, 16.0, "walk", False)]},
    # 8-12s: cut to night, lean in, listening
    {"bg": "night", "t0": 8.0, "t1": 12.0,
     "cam": (1.20, 1.12), "cx": (-50, 30), "char_x": (0.62, 0.56),
     "char_h": (0.56, 0.54),
     "poses": [(8.0, 9.4, "lean", False), (9.4, 10.8, "talk", True),
               (10.8, 12.0, "stand", False)]},
]


def shot_at(t):
    for s in SHOTS:
        if s["t0"] <= t < s["t1"]:
            return s
    return SHOTS[-1]


def pose_at(shot, t):
    poses = shot["poses"]
    cur = poses[0]
    prev = None
    for i, p in enumerate(poses):
        if t >= p[0]:
            cur = p
            prev = poses[i - 1] if i else None
    return cur, prev


def draw_bg(ctx, surf, scale, dx, dy, alpha=1.0):
    ctx.save()
    ctx.translate(W / 2 + dx, H / 2 + dy)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surf, -W / 2, -H / 2)
    if alpha >= 1.0:
        ctx.paint()
    else:
        ctx.paint_with_alpha(alpha)
    ctx.restore()


def draw_sprite(ctx, surf, cx, ground_y, height, angle=0.0, alpha=1.0):
    sw, sh = surf.get_width(), surf.get_height()
    scale = height / float(sh)
    ctx.save()
    ctx.translate(cx, ground_y)
    ctx.rotate(angle)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surf, -sw / 2.0, -sh)
    if alpha >= 1.0:
        ctx.paint()
    else:
        ctx.paint_with_alpha(alpha)
    ctx.restore()


def frame(ctx, sheet, bg_day, bg_night, n, fps):
    t = (n - 1) / float(fps)
    shot = shot_at(t)
    p = (t - shot["t0"]) / max(1e-6, shot["t1"] - shot["t0"])

    cam = lerp(shot["cam"][0], shot["cam"][1], ease(p))
    cx = lerp(shot["cx"][0], shot["cx"][1], ease(p))
    char_x = W * lerp(shot["char_x"][0], shot["char_x"][1], ease(p))
    char_h = H * lerp(shot["char_h"][0], shot["char_h"][1], ease(p))

    bg = bg_day if shot["bg"] == "day" else bg_night
    draw_bg(ctx, bg, cam, cx * 0.35, 0)

    # ground shadow
    ctx.save()
    ctx.translate(char_x, H * 0.905)
    ctx.scale(1.0, 0.15)
    ctx.arc(0, 0, char_h * 0.28, 0, 2 * math.pi)
    ctx.set_source_rgba(0.05, 0.04, 0.02, 0.30)
    ctx.fill()
    ctx.restore()

    (pt0, pt1, pose, speaking), prev = pose_at(shot, t)
    mouth = speech_open(t) if speaking else False
    sprite = sheet.get(pose, mouth)

    # continuous life: breathing bob + weight shift
    bob = 0.004 * char_h * math.sin(2 * math.pi * 0.55 * t)
    sway = 0.012 * math.sin(2 * math.pi * 0.21 * t)
    alpha = 1.0
    if prev is not None:
        since = t - pt0
        if since * fps < FADE:
            k = since * fps / float(FADE)
            alpha = ease(k)
            prev_sprite = sheet.get(prev[2], mouth if prev[3] else False)
            draw_sprite(ctx, prev_sprite, char_x, H * 0.905 + bob, char_h,
                        angle=-sway, alpha=1.0 - alpha)
    if shot.get("walk"):
        RIG.draw(ctx, char_x, H * 0.905 + bob, char_h, t)
    else:
        draw_sprite(ctx, sprite, char_x, H * 0.905 + bob, char_h, angle=sway, alpha=alpha)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--poses", default="poses")
    ap.add_argument("--legs", default="legs")
    ap.add_argument("--assets", default="assets")
    ap.add_argument("--out", default="frames")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=288)
    ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    sheet = Sheet(a.poses, "sayed")
    global RIG
    RIG = Legs(a.legs)
    bg_day = cairo.ImageSurface.create_from_png(os.path.join(a.assets, "loc_street_dawn.png"))
    bg_night = cairo.ImageSurface.create_from_png(os.path.join(a.assets, "loc_street_night.png"))

    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surface)
    import time
    t0 = time.time()
    for n in range(a.start, a.end + 1):
        frame(ctx, sheet, bg_day, bg_night, n, a.fps)
        surface.write_to_png(os.path.join(a.out, "f_%04d.png" % n))
    dt = time.time() - t0
    count = a.end - a.start + 1
    print("FILM2_FRAMES %d WALL_SECONDS %.2f PER_FRAME %.4f" % (count, dt, dt / count))


if __name__ == "__main__":
    main()
