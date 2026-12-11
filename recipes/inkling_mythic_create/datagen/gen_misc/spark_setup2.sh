#!/bin/bash
set -e
cd ~/halo_fin
echo "=== build codeverify image (network on for build) ==="
docker build -f Dockerfile.codeverify -t codeverify:latest . 2>&1 | tail -4
echo "=== probe kicad via micromamba (arm64) ==="
cd ~
if [ ! -x ~/bin/micromamba ]; then
  mkdir -p ~/bin
  curl -Ls https://micro.mamba.pm/api/micromamba/linux-aarch64/latest -o /tmp/mm.tar.bz2
  python3 -c "import tarfile; tarfile.open('/tmp/mm.tar.bz2','r:bz2').extractall('/tmp/mmx')"
  cp /tmp/mmx/bin/micromamba ~/bin/micromamba
fi
~/bin/micromamba --version
export MAMBA_ROOT_PREFIX=~/mmroot
echo "--- kicad search ---"
~/bin/micromamba search -c conda-forge kicad 2>&1 | tail -4
echo "--- openscad search ---"
~/bin/micromamba search -c conda-forge openscad 2>&1 | tail -4
echo SETUP2_DONE
