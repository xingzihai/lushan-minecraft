#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PYTHONPATH=src
export PYTHONHASHSEED=0
mkdir -p gen build/mod out
if [ -e out/Lushan4 ]; then
  echo 'out/Lushan4 已经存在。请先把它移到别处。'
  exit 1
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
extra="shorelife cascades stream"
guide="../游览说明.txt"
export EDITION=山城溪谷
if [ "${1:-}" = 3 ]; then
 extra=""
 export EDITION=山城
 guide="../山城版说明.txt"
fi
cp baseline/* gen/
if [ "${REGENERATE:-0}" = 1 ]; then python3 src/input4.py; fi
cp gen/lushan4.bin.gz build/mod/
java tools/Compile.java -d build src/lu/Terrain.java src/lu/Routes.java src/lu/Export.java
if [ "${REGENERATE:-0}" = 1 ]; then
for unit in lakes town falls summits west temples suburbs street waterside cloudwalk headlands oldpath ravine dalin verandas boneeast bonewest bonegorge woodwalk peakpath guling home assemblyhall $extra; do
  python3 src/run.py "$unit"
done
fi
python3 src/assemble.py woodwalk boneeast bonewest bonegorge lakes town falls summits west temples suburbs street waterside cloudwalk headlands oldpath ravine dalin verandas peakpath guling home assemblyhall $extra
python3 src/level.py
java -XX:ActiveProcessorCount=4 -Xmx4300M -cp build:build/mod lu.Export
python3 src/read4.py
python3 src/probe.py
python3 tools/checkpeak.py
cp ../icon.png out/Lushan4/
cp "$guide" out/Lushan4/游览说明.txt
for unit in gulingqa homeqa hallqa routeprobe;do python3 tools/$unit.py;done
if [ -n "$extra" ];then
 for unit in streamqa hydro cascadeqa shoreqa mirror;do python3 tools/$unit.py;done
fi
