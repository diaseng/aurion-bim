# Ensaio IFC — rodada 52

Versao 0.52.0-anteprojeto · 36 abas · 41 folhas · PDF 42 paginas A3.

Anteprojeto; selo RT vazio. Ensaio local de prontidao, nao abertura em terceiro nem certificacao.

## Criterios
- moldura_step_e_esquema_ifc4: passa — ISO-10303-21 + FILE_SCHEMA IFC4 conferidos
- referencias_resolvem: passa — 109 entidades, nenhuma referencia quebrada
- globalid_unico: passa — 82 GlobalIds unicos de 22 caracteres
- arvore_espacial: passa — 3 agregacoes; projeto/terreno/edificio/2 pavimentos
- contencao_espacial: passa — 71 elementos contidos de 71
- unidades_si: passa — 4 unidades SI; comprimento em metro
- conjuntos_de_propriedades: passa — 1 conjunto(s) de propriedades
- representacao_geometrica: falha_nomeada — 0 representacoes geometricas para 71 elementos
- tipos_de_elemento: falha_nomeada — 70 de 71 elementos sao proxy generico
- abertura_visualizador_terceiro: ausencia_declarada — nenhum registro de abertura externa

## Ausencias declaradas
- abertura registrada em visualizador de terceiro (visualizador, versao, data e resultado em campo vazio; ensaio local nao substitui)
- representacao geometrica solida dos elementos (IfcShapeRepresentation/IfcExtrudedAreaSolid) e colocacao por elemento: falha nomeada do ensaio
- GitHub Actions ligado e primeiro check lido (check runs 0 apos push da R51; clique do dono em Settings)
- merge do PR#1: bloqueado sem check verde lido e sem revisar hf_deploy (dispara na main e publica a demo se HF_TOKEN e AURION_HF_REPO_ID existirem; push de workflow pelo conector retorna 403)
- licenca, cobranca, assinatura digital, SINAPI real, BDI, certidao e cliente real (dono/terceiros)
- 21 campos do RT (0/21), ART/RRT e teste com usuario real
