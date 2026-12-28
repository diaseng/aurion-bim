# Auditoria pública — fila residencial/mobile (27/12/2026)

Engenharia reversa limpa de fluxo público, um candidato por vez.
Nada copiado de tela, texto, dataset, biblioteca, catálogo ou formato
proprietário.

## 1. Chief Architect
Fluxo público: defaults de frame por sistema, geração automática de
parede/piso/forro/telhado/deck/aberturas, edição manual depois da
geração e lista de materiais do modelo.
Fonte: https://www.chiefarchitect.com/support/article/KB-00465/general-framing-guidelines.pdf
Fonte: https://www.chiefarchitect.com/blog/comparing-chief-architect-premier-and-chief-architect-interiors
Lacuna Aurion coberta atrás da tela: rebuild por escopo preservando
membro manual e elemento fora do escopo, override
adicionar/remover/substituir, materiais com snapshot hash e diff.

## 2. Medeek
Fluxo público: módulos parede/treliça/piso/fundação/projeto, camadas,
grade, selo de dados e estimativa CSV por módulo; edição de membro.
Fonte: https://design.medeek.com/resources/medeekprojectplugin.pl
Fonte: http://www.medeek.com/resources/medeekwallplugin.html
Fonte: https://design.medeek.com/resources/medeekfloorplugin.pl
Lacuna coberta: registro modular próprio, grade/selo RT vazio,
estimativa agrupada, fundação concreto/armadura/ancoragem só por
premissa fonte/data, fabricante sem fonte/data/licença em quarentena,
aparar/estender/esquadria/dividir membro.

## 3. Plan7Architect
Fluxo público: desenho 2D com modelo 3D simultâneo, ambientes e
áreas, pavimentos, camadas de parede, telhado, cortes/elevações e
exportações de desenho/modelo; imagem de fundo calibrada.
Fonte: https://plan7architect.com/construction-plan-software-plan7architect-ai2/
Fonte: https://plan7architect.com/architecture-design-software-plan7architect-ai1/
Lacuna coberta: fonte única 2D/3D com hash, área/perímetro/volume,
parede por camadas, mezanino, telhado inclinado, calibração
pixel→metro, DXF e STL genéricos, objeto sem licença em quarentena.

## 4. Wood Framing Planner
Fluxo público mobile: planta, parede inclinada/duas águas, frame
automático, elevação, chapas, isolamento, desempenho térmico/
condensação, lista de corte e compra por estoque, DXF/PDF.
Fonte: https://www.woodframingplanner.com/
Fonte: https://www.woodframingplanner.com/wall-r-value-calculator/
Fonte: https://apps.apple.com/na/app/wood-framing-planner/id6796052175
Lacuna coberta: montante com altura do perfil, guia superior
inclinada, grade do canto para junta de chapa sobre montante, layout
numerado, isolamento, U por caminhos paralelos e Glaser simplificado
só por premissa fonte/data, compra 1D com kerf e sobra reconciliada,
pacote offline com hash e DXF de elevação.

Limites mantidos: sem catálogo de fabricante embutido, sem veredito
normativo/estrutural/térmico, RT vazio, prefeitura NÃO APROVADO,
preço fora do módulo e SINAPI sempre por estado no Saturno.
