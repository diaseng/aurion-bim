# Asset Pipeline

Safe stubs for the future Aurion 3D asset pipeline.

These scripts do not perform destructive geometry edits yet. They validate inputs, create output folders, and write manifest placeholders so Colab/Blender-heavy implementation can fill in the real conversion work later.

Planned stages:

- generate proxy
- decimate mesh
- optimize textures
- cleanup scene
- generate thumbnail
- write asset manifest
