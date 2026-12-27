"""Build a tiny, deterministic Cycles-CPU scene for benchmarking.

Usage (inside Blender):
    blender -b --factory-startup --python scripts/make_bench_scene.py -- \
        --out bench.blend --res 1080x1920 --samples 16 --start 1 --end 240

Everything is generated from primitives: no external assets are used.
"""
import argparse
import sys

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="bench.blend")
    p.add_argument("--res", default="1080x1920")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=240)
    return p.parse_args(argv)


def main():
    a = parse_args()
    width, height = (int(v) for v in a.res.lower().split("x"))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.fps = 24
    scene.frame_start = a.start
    scene.frame_end = a.end

    # A neutral world so the frame is not pure black.
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.05, 0.05, 0.06, 1.0)
    bg.inputs[1].default_value = 1.0

    # Spinning cube.
    cube = bpy.data.objects["Cube"]
    cube.rotation_mode = "XYZ"
    for frame, angle in ((a.start, 0.0), (a.end, 6.283185)):
        cube.rotation_euler[2] = angle
        cube.keyframe_insert("rotation_euler", frame=frame)
    cube.location = (-0.9, 0.0, 0.6)

    # A glossy sphere for a second, more expensive shading case.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.6, segments=64, ring_count=32,
                                         location=(1.0, -0.3, 0.6))
    sphere = bpy.context.active_object
    mat = bpy.data.materials.new("Gloss")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.1, 0.45, 0.9, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.15
    sphere.data.materials.append(mat)

    # Ground plane.
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))

    # Camera aimed at the subject.
    bpy.ops.object.empty_add(location=(0.0, 0.0, 0.6))
    target = bpy.context.active_object
    cam = bpy.data.objects["Camera"]
    cam.location = (0.0, -6.5, 2.6)
    cam.data.lens = 50
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Key light.
    light = bpy.data.objects["Light"]
    light.data.type = "AREA"
    light.data.energy = 800
    light.data.size = 4
    light.location = (3.5, -3.5, 5.0)
    light.rotation_euler = (0.6, 0.2, 0.6)

    bpy.ops.wm.save_as_mainfile(filepath=a.out)
    print("SCENE_OK %s %dx%d samples=%d frames=%d-%d"
          % (a.out, width, height, a.samples, a.start, a.end))


main()
