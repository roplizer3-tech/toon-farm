"""Flat 2D cartoon character with a walk cycle.

One geometry function feeds both renderers, so the SVG path and the direct
cairo path draw the same picture. Nothing is loaded from disk: every shape is
computed from the frame number.
"""
import math

BG = "#F6E7CE"
SKIN = "#F3C39B"
SHIRT = "#3B6FA8"
PANTS = "#2E2E36"
SHOE = "#15151A"
STROKE = "#141414"
SHADOW = "#D9C8AC"


def rgb(hex_color, alpha=1.0):
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0,
            int(h[4:6], 16) / 255.0, alpha)


def layout(w, h, frame, fps):
    """Geometry for one frame. The walk cycle repeats once per second."""
    u = (frame - 1) / float(fps)
    step = math.sin(2 * math.pi * u)
    bob = math.sin(4 * math.pi * u)

    ch = 0.56 * h            # character height
    ground = 0.80 * h
    head_r = 0.095 * ch
    body_h = 0.34 * ch
    body_w = 0.22 * ch
    leg_len = 0.36 * ch
    arm_len = 0.30 * ch
    lw = max(3.0, 0.0085 * ch)

    dy = 0.010 * ch * bob
    cx = w / 2.0
    feet = ground + dy
    hip = feet - leg_len
    shoulder = hip - body_h
    head_cy = shoulder - 0.72 * head_r

    return {
        "w": w, "h": h, "ch": ch, "cx": cx, "ground": ground, "dy": dy,
        "head_r": head_r, "head_cy": head_cy, "body_w": body_w, "body_h": body_h,
        "hip": hip, "shoulder": shoulder, "leg_len": leg_len, "arm_len": arm_len,
        "lw": lw, "swing": 0.55 * step,
    }


def svg_frame(w, h, frame, fps):
    g = layout(w, h, frame, fps)
    cx, lw = g["cx"], g["lw"]
    body_w, body_h = g["body_w"], g["body_h"]
    hip, shoulder = g["hip"], g["shoulder"]
    leg_len, arm_len = g["leg_len"], g["arm_len"]
    head_r, head_cy = g["head_r"], g["head_cy"]
    swing = math.degrees(g["swing"])

    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
         'viewBox="0 0 %d %d">' % (w, h, w, h)]
    p.append('<rect width="%d" height="%d" fill="%s"/>' % (w, h, BG))
    p.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s"/>'
             % (cx, g["ground"] + 0.012 * g["ch"], body_w * 1.7, body_w * 0.36, SHADOW))

    def limb(x, y, angle, length, width, fill, foot=None):
        s = ['<g transform="translate(%.1f,%.1f) rotate(%.2f)">' % (x, y, angle)]
        s.append('<rect x="%.1f" y="0" width="%.1f" height="%.1f" rx="%.1f" '
                 'fill="%s" stroke="%s" stroke-width="%.1f"/>'
                 % (-width / 2, width, length, width / 2, fill, STROKE, lw))
        if foot:
            s.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" '
                     'fill="%s" stroke="%s" stroke-width="%.1f"/>'
                     % (-width * 0.7, length - width * 0.65, width * 1.7, width * 1.05,
                        width * 0.5, foot, STROKE, lw))
        s.append('</g>')
        return "".join(s)

    for side, ang in ((1, swing), (-1, -swing)):
        p.append(limb(cx + side * body_w * 0.26, hip, ang, leg_len, lw * 2.2, PANTS, SHOE))
    for side, ang in ((1, -swing), (-1, swing)):
        p.append(limb(cx + side * body_w * 0.52, shoulder + body_h * 0.16, ang,
                      arm_len, lw * 1.9, SHIRT))
    p.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" '
             'fill="%s" stroke="%s" stroke-width="%.1f"/>'
             % (cx - body_w / 2, shoulder, body_w, body_h, body_w * 0.45,
                SHIRT, STROKE, lw))
    p.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" '
             'stroke-width="%.1f"/>' % (cx, head_cy, head_r, SKIN, STROKE, lw))
    for side in (-1, 1):
        p.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'
                 % (cx + side * head_r * 0.34, head_cy - head_r * 0.12,
                    max(2.0, head_r * 0.10), STROKE))
    p.append('</svg>')
    return "".join(p)


def draw_cairo(ctx, w, h, frame, fps):
    g = layout(w, h, frame, fps)
    cx, lw = g["cx"], g["lw"]
    body_w, body_h = g["body_w"], g["body_h"]
    hip, shoulder = g["hip"], g["shoulder"]
    leg_len, arm_len = g["leg_len"], g["arm_len"]
    head_r, head_cy = g["head_r"], g["head_cy"]

    ctx.set_source_rgb(*rgb(BG)[:3])
    ctx.paint()

    ctx.set_source_rgb(*rgb(SHADOW)[:3])
    ctx.save()
    ctx.translate(cx, g["ground"] + 0.012 * g["ch"])
    ctx.scale(body_w * 1.7, body_w * 0.36)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()

    def limb(x, y, angle, length, width, fill, foot=None):
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(angle)
        ctx.rectangle(-width / 2, 0, width, length)
        ctx.set_source_rgb(*rgb(fill)[:3])
        ctx.fill_preserve()
        ctx.set_source_rgb(*rgb(STROKE)[:3])
        ctx.set_line_width(lw)
        ctx.stroke()
        if foot:
            ctx.rectangle(-width * 0.7, length - width * 0.65, width * 1.7, width * 1.05)
            ctx.set_source_rgb(*rgb(foot)[:3])
            ctx.fill_preserve()
            ctx.set_source_rgb(*rgb(STROKE)[:3])
            ctx.stroke()
        ctx.restore()

    swing = g["swing"]
    for side, ang in ((1, swing), (-1, -swing)):
        limb(cx + side * body_w * 0.26, hip, ang, leg_len, lw * 2.2, PANTS, SHOE)
    for side, ang in ((1, -swing), (-1, swing)):
        limb(cx + side * body_w * 0.52, shoulder + body_h * 0.16, ang,
             arm_len, lw * 1.9, SHIRT)

    ctx.rectangle(cx - body_w / 2, shoulder, body_w, body_h)
    ctx.set_source_rgb(*rgb(SHIRT)[:3])
    ctx.fill_preserve()
    ctx.set_source_rgb(*rgb(STROKE)[:3])
    ctx.set_line_width(lw)
    ctx.stroke()

    ctx.arc(cx, head_cy, head_r, 0, 2 * math.pi)
    ctx.set_source_rgb(*rgb(SKIN)[:3])
    ctx.fill_preserve()
    ctx.set_source_rgb(*rgb(STROKE)[:3])
    ctx.stroke()

    ctx.set_source_rgb(*rgb(STROKE)[:3])
    for side in (-1, 1):
        ctx.arc(cx + side * head_r * 0.34, head_cy - head_r * 0.12,
                max(2.0, head_r * 0.10), 0, 2 * math.pi)
        ctx.fill()
