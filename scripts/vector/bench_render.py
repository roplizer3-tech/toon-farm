"""Time every rendering method on the same short clip and print the numbers."""
import argparse
import os
import resource
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_frames  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--methods", default="cairo,cairosvg,rsvg")
    a = ap.parse_args()

    work = tempfile.mkdtemp()
    rows = []
    for method in [m.strip() for m in a.methods.split(",") if m.strip()]:
        out = os.path.join(work, method)
        try:
            elapsed = render_frames.run(method, out, 1, a.frames, a.res, a.fps)
        except Exception as exc:
            print("METHOD %s UNAVAILABLE %s" % (method, exc))
            continue
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        size = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)
                   if f.endswith(".png"))
        rows.append((method, elapsed, elapsed / a.frames, peak, size))
        print("METHOD %s FRAMES %d WALL_SECONDS %.2f PER_FRAME %.4f PEAK_RSS_MB %.1f "
              "OUTPUT_MB %.1f" % (method, a.frames, elapsed, elapsed / a.frames,
                                  peak, size / 1048576.0))
        shutil.rmtree(out, ignore_errors=True)

    if rows:
        best = min(rows, key=lambda r: r[2])
        print("FASTEST %s PER_FRAME %.4f" % (best[0], best[2]))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
