# Relatório — pipeline comum aplicado (27/12/2026)

Teste mínimo real no Colab T4, Blender 4.5.3, 640×480, mesma câmera relativa por cena: Eevee preview → Cycles 16 samples + OIDN → clay → depth (+canny derivado). Tempo total da rodada válida: 140,7 s incluindo baixar Blender. Saldo Colab 204,56 → 204,27 unidades (0,29 no total, incluindo tentativas falhas de Eevee headless; sessão encerrada, 0 assignments).

| Frente | Cena existente | Eevee | Cycles+OIDN | Clay | Depth |
|---|---|---:|---:|---:|---:|
| Aurion | golden case GLB, caixas esquemáticas declaradas | 29,56 s | 6,82 s | 8,41 s | 6,29 s |
| Harpya | helicóptero OBJ de divulgação | 6,80 s | 6,71 s | 6,66 s | 7,61 s |
| Lavras 3D | centro GLB OSM/ODbL, alturas estimadas | 4,91 s | 8,73 s | 6,70 s | 7,50 s |

Conferência visual: antes/depois/clay/depth legíveis nas três frentes (`evidencia/antes-depois-tres-frentes.png`). Limites nomeados: Aurion ainda sem cena arquitetônica rica exportável (só caixas do golden case); Lavras clay/depth dominados pela base do modelo, prédios tênues — próximo passo é câmera de rua 1,65 m num quarteirão e população CC0/MIT registrada; Harpya sem materiais PBR no OBJ. ComfyUI/ControlNet não executado (um candidato por vez; adaptador pronto, conceito rotulado). LuxCore só still herói após tuning. Twinmotion não instalado/comprado. D5 Community fora de cliente. Nenhum asset externo/Epic usado. Nada publicado/vendido/subido ao Google.

Repos: Aurion branch `aurion/render-pipeline-comum-27dez`, Harpya branch `harpya/render-pipeline-comum-27dez`, sem merge. Marketing atualizado. % honesto inalterado: Aurion ~99,09%, Harpya ~99,21% — pipeline provado reduz lacuna de render, bloqueios comerciais seguem os mesmos.
