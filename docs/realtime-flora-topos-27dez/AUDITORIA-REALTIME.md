# Auditoria — Realtime Landscaping Architect (fila lagos, candidato 2)

Fontes públicas consultadas 27/12/2026: ideaspectrum.com/professional-
landscaping-software-features e páginas de terceiros datadas dez/2026.
Preço público Architect US$599 único (confirmar no fornecedor).
Engenharia reversa limpa de fluxo: nada copiado de tela/texto/dataset/
biblioteca (biblioteca deles ~8.000 plantas NÃO adotada; catálogo Aurion
só com fonte/data própria).

## Fluxo público → lacuna Aurion → cobertura
| Fluxo | Lacuna | Cobertura atrás da tela |
|---|---|---|
| Importação de elevação DWG/DXF/Excel/CSV | Topos só intake nuvem/grade | `importar_elevacao_csv` x/y/z com fonte/data, quarentena nomeada |
| Ferramenta de curvas de nível abertas/fechadas controlando topografia | curvas só como saída E1 | `contorno_como_entrada` polilinha em cota vira pontos de controle + `curvas_nivel` marching squares |
| Plant Growth 3 meses–20 anos | Flora sem tempo | `crescimento_planta` projeção por premissa fonte/data, recusa sem premissa; `sombra_copa_futura` |
| Plant Label Wizard + legenda automática | legenda manual | `legenda_plantas` chave/nome/quantidade/recipiente, sem fonte = quarentena |
| Lista de materiais | parcial E8 | `lista_materiais` reconciliada com hash, preço SINAPI por estado |
| Lago/piscina qualquer forma, cascata | já E5+Pool Studio | sem duplicar; Naiade consome grade/curvas |

Não adotado: biblioteca de plantas/objetos deles, foto-imaging, walkthrough
com peixes/pássaros, símbolos proprietários. Próximo: Rhino+Lands Design.
