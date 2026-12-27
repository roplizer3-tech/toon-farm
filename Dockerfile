# Reproducible Blender headless image for CPU rendering.
# Build:  docker build -t toon-farm .
# Render: docker run --rm -v "$PWD/work:/work" toon-farm -b /work/bench.blend -a
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends blender ffmpeg ca-certificates time \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
ENTRYPOINT ["blender"]
CMD ["--version"]
