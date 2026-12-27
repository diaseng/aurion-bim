# Geometria solida IFC — rodada 53

Versao 0.53.0-anteprojeto · 37 abas · 43 folhas · PDF 44 paginas A3.

Anteprojeto; selo RT vazio. Solido so de dimensao declarada; abertura grafica em terceiro segue ausencia.

## Criterios
- moldura_step_e_esquema_ifc4: passa — ISO-10303-21 + FILE_SCHEMA IFC4 conferidos
- referencias_resolvem: passa — 1047 entidades, nenhuma referencia quebrada
- globalid_unico: passa — 72 GlobalIds de elemento unicos, round-trip GUID federado conferido
- arvore_espacial: passa — projeto/terreno/edificio/2 pavimentos agregados
- contencao_espacial: passa — 72 elementos contidos no terreo
- unidades_si: passa — comprimento em metro (SI)
- conjuntos_de_propriedades: passa — 72 conjuntos (fonte/ausencia/volume por elemento)
- representacao_geometrica: passa — 22 solidos extrudados em 12 de 72 elementos; volume 26.54484 m3 recalculado do STEP
- tipos_de_elemento: passa — 43 tipados, 29 proxy (registro ou sem classe IFC4 direta) de 72 elementos
- abertura_visualizador_terceiro: ausencia_declarada — nenhum registro de abertura externa

## Ausencias declaradas
- abertura registrada em visualizador de terceiro (registro R52 em campo vazio; ensaio local nao substitui)
- espessura da parede declarada pelo RT: parede tipada IFCWALL sem solido, ausencia nomeada
- secao/espessura nao declarada de vigota, corrimao, guarda-corpo, calha, condutor, rufo, cumeeira, piso, forro, ceramica, ripado, rodape, soleira, peitoril, painel solar e degrau isolado: tipado sem solido
- posicao em planta nao declarada de escada, rampa, piscina e marcenaria: origem do pavimento, nao posicao de obra; altura/especie da flora nao declarada
- material, armadura e ligacao de cada elemento (RT); solido e envelope geometrico do anteprojeto
- licenca, cobranca, assinatura digital, SINAPI real, BDI, certidao e cliente real (dono/terceiros)
- 21 campos do RT (0/21), ART/RRT e teste com usuario real
