# WELCOME TO SHANGHAI — render checkpoint
This is the Blender render package, not the finished film.
Map data © OpenStreetMap contributors, ODbL. See https://www.openstreetmap.org/copyright and https://download.geofabrik.de/asia/china/shanghai/.

```sh
sha256sum -c SHA256SUMS
cat parts/part-* > Shanghai_A10_Ready.zip
printf '%s\n' 'fd45be5a9358a6c1060893edeed6eeecd9692b5c8501b66f59de65383123625d  Shanghai_A10_Ready.zip' | sha256sum -c -
unzip -tq Shanghai_A10_Ready.zip
unzip -q Shanghai_A10_Ready.zip -d render
```

The render environment and GPU checks are documented in render/A10_README.txt.
