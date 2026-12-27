# toon-farm

A GitHub Actions CPU render farm for Blender. Code only: no images, no assets, no
project files. Scenes are built by a script or pulled at run time.

## What it does

One `workflow_dispatch` run:

1. `plan` splits the frame range into N shards.
2. `render` fans out N parallel jobs (the matrix), each one renders its slice and
   uploads the PNG frames as an artifact.
3. `assemble` downloads every shard, merges the frames and encodes one MP4.

Frames keep their absolute numbers (`f_0001.png` ...), so merged shards form one
continuous sequence without renumbering.

## Run it

Actions -> render -> Run workflow:

| input | default | meaning |
| --- | --- | --- |
| `start_frame` | 1 | first frame |
| `end_frame` | 240 | last frame |
| `resolution` | 1080x1920 | WIDTHxHEIGHT |
| `samples` | 16 | Cycles samples per pixel |
| `shards` | 4 | number of parallel jobs |
| `scene_builder` | scripts/make_bench_scene.py | script that builds the .blend |

Outputs: `frames-<n>` artifacts (1 day) and `mp4` (3 days).

## Local benchmark

```bash
scripts/bench_local.sh 240 1080x1920 16
```

Prints wall time, seconds per frame and peak RSS.

## Notes

- CPU only. `ubuntu-latest` runners have no GPU, so Cycles runs on the CPU; EEVEE
  needs a GL context and is not usable here.
- A stock runner gives 4 vCPU and 16 GB RAM; the job log prints `nproc` and
  `free -h` for every run so the real figures are recorded, not assumed.
- Blender comes from the Ubuntu package (`apt-get install blender`). For a specific
  version, swap the install step for the official tarball from download.blender.org.
- Minutes: public repositories do not consume the free-minute quota, but runner
  time is still metered, so keep shards no larger than the work needs.
