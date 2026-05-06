# AURION BIM WORKSTATION LAYOUT - SPRINT 88

## Layout intent

- top = active project / revision / view / scale / tool context
- top tabs = grouped by canonical product taxonomy
- left = persistent Project Browser / module tree
- center = dominant canvas / viewer
- right = persistent Properties palette
- bottom = compact production status

## ASCII layout

```text
+-------------------------------------------------------------------------------------------------------------------+
| Header                                                                                                            |
| - project | revision | view | scale | tool | selection                                                           |
| - NUCLEO tabs | DISCIPLINAS tabs | PLATAFORMA / IA tabs                                                          |
+-------------------------------------------------------------------------------------------------------------------+
| Ribbon / module task groups                                                                                       |
+------------------------------+-----------------------------------------------------------+------------------------+
| Project Browser              | Canvas / Viewer                                           | Properties Palette     |
| - project context            | - floor plan / 3D / section / elevation                  | - selection            |
| - views                      | - authoring / review / placement                         | - family / type        |
| - module tree                | - catalog-first placement                                | - standards / cost     |
| - publish / federation       | - viewer overlays and discipline context                 | - publish / federation |
| - active suite               |                                                           |                        |
+------------------------------+-----------------------------------------------------------+------------------------+
| Status bar: revision | view | scale | snap | selection | publish manual -> Mercurio                             |
+-------------------------------------------------------------------------------------------------------------------+
```

## Product rule

The shell now behaves more like BIM software and less like a dashboard, while still preserving SAFE MODE honesty about federation, sheets and scaffold modules.
