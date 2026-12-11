# Compact build bundle

This compact checkpoint rebuilds the 3D scene rather than transferring Blender's saved scene database. It includes the original procedural modules, OSM-derived map layers, geographic textures and LED graphics. Audio and font assets are not included (see the larger main checkpoint). It is not a finished film.

Map data © OpenStreetMap contributors, ODbL: https://www.openstreetmap.org/copyright

```sh
sha256sum -c source/SHA256SUMS
cat source/part-* > render-source.zip
echo '235ea3647fe7a107894edce83fb2a63845f595a86cd9bbe99e8bce2f542c3a6b  render-source.zip' | sha256sum -c -
unzip -q render-source.zip -d scene-source
cd scene-source
blender -b --python-exit-code 9 --python scene_recovered.py -- --only-build --no-ray --percent 100 --out shanghai-gpu.blend
blender -b shanghai-gpu.blend --python-exit-code 9 --python recovered_render.py -- --start 451 --end 453 --mode cuda --samples 16 --out preflight
```
