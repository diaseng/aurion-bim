# Pipeline comum de render — Aurion · Harpya · Lavras 3D

Aplicação do documento “Opções gratuitas de renderização com IA” (27/12/2026). Nada aqui publica, vende ou sobe ao Google sem aprovação.

## Fluxo adotado
1. **Modelo fiel** do projeto exporta GLB/OBJ com hash registrado. Geometria, medida e norte vêm do modelo; render não corrige projeto.
2. **Eevee** para preview rápido e conferência de câmera.
3. **Cycles + OIDN** para still de entrega, licença comercial limpa, no Colab quando não houver GPU local.
4. **Clay + depth** da mesma câmera alimentam **ComfyUI/ControlNet opcional** no Colab. Canny deriva do clay/depth. Denoise baixo (0,2–0,3) para variação fiel; imagem de IA sempre rotulada **conceito** e conferida contra a geometria antes de qualquer uso.
5. **LuxCore** só para still herói, depois de tuning de samples/halt — candidato seguinte, um por vez.
6. **Twinmotion** candidato opcional, sem instalar/comprar nesta rodada; exige PC Windows/macOS com GPU e aprovação. Assets Epic não são extraídos para Blender/Godot.
7. **D5 Community fora de cliente** por licença não comercial; só estudo/protótipo.

## Ordem de candidatos (um por vez auditado)
Blender Cycles/Eevee+OIDN (esta rodada) → ComfyUI/ControlNet → LuxCore still herói → Twinmotion se houver PC+GPU. Cada adoção exige teste mínimo mesma câmera, antes/depois, tempo/custo e licença arquivada.

## Assets e licenças
- Nenhum asset externo foi usado no teste mínimo: só geometria própria dos três projetos e chão procedural.
- Biblioteca futura permitida com registro por asset: Poly Haven/ambientCG/Kenney (CC0), Rocketbox (MIT). Registrar nome, fonte, licença, data e hash em `LICENCAS-ASSETS.md` antes de usar.
- Nenhum asset Epic/Megascans extraído. OSM em Lavras segue ODbL com atribuição; alturas estimadas não são levantamento.

## Rotulagem honesta
- “Render do modelo” = Cycles/Eevee sobre geometria fiel.
- “Conceito IA” = qualquer passe generativo; nunca prova de projeto, aprovação ou medida.
- Aurion: cena exportável atual é esquemática (caixas do golden case), declarada como tal.
- Harpya: OBJ do helicóptero de divulgação, sem certificação.
- Lavras: GLB do centro a partir de OSM, alturas estimadas.
