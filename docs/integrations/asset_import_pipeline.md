# Asset Import Pipeline

## Flow

1. User imports file or URL.
2. System extracts metadata.
3. System validates license.
4. Geometry is converted.
5. Proxy is generated.
6. Mesh is reduced.
7. Textures are optimized.
8. Thumbnail is created.
9. Family/Type is created.
10. Catalog entry is added.
11. Origin is registered.

## Metadata

Each imported asset records:

- source URL or file origin
- author when known
- license
- import date
- conversion tool
- generated files
- Family/Type mapping
