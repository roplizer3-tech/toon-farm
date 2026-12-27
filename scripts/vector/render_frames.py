"""Render the cartoon walk cycle to PNG frames.

Methods:
  cairo     - pycairo, draws the shapes directly (no SVG parsing)
  cairosvg  - SVG string rasterised by cairosvg
  rsvg      - SVG written to disk, rasterised by rsvg-convert
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character  # noqa: E402


def parse_res(text):
    w, h = text.lower().split("x")
    return int(w), int(h)


def run(method, outdir, start, end, res, fps):
    w, h = parse_res(res)
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()

    if method == "cairo":
        import cairo
        surface = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        ctx = cairo.Context(surface)
        for f in range(start, end + 1):
            character.draw_cairo(ctx, w, h, f, fps)
            surface.write_to_png(os.path.join(outdir, "f_%04d.png" % f))
    elif method == "cairosvg":
        import cairosvg
        for f in range(start, end + 1):
            cairosvg.svg2png(bytestring=character.svg_frame(w, h, f, fps).encode(),
                             write_to=os.path.join(outdir, "f_%04d.png" % f),
                             output_width=w, output_height=h)
    elif method == "rsvg":
        tmp = os.path.join(outdir, ".frame.svg")
        for f in range(start, end + 1):
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.write(character.svg_frame(w, h, f, fps))
            subprocess.run(["rsvg-convert", "-w", str(w), "-h", str(h),
                            "-o", os.path.join(outdir, "f_%04d.png" % f), tmp],
                           check=True)
        os.unlink(tmp)
    else:
        raise SystemExit("unknown method: %s" % method)

    return time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="cairo")
    ap.add_argument("--out", default="frames")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=240)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args()

    count = a.end - a.start + 1
    elapsed = run(a.method, a.out, a.start, a.end, a.res, a.fps)
    print("METHOD %s FRAMES %d WALL_SECONDS %.2f PER_FRAME %.4f"
          % (a.method, count, elapsed, elapsed / count))


if __name__ == "__main__":
    main()
