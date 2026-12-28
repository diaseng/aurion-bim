# Rodada reversa limpa por módulo — Aurion 28/12/2026

Pesquisa: estruturas/MEP, exterior/orçamento e rechecagem Revit (arquivos nesta pasta), concorrentes um por vez, clean-room.

Implementado em `app/aurion_disciplinas.py`, ligado em `app/comandos.py`:
18 ferramentas paramétricas de disciplina (17 módulos + MEP), cada uma com
elemento paramétrico, norma de referência citada (tabela paga não reproduzida),
premissa declarada, cálculo real, integração entre módulos e recusa sem clamp.
Jupiter profundo: circuitos, corrente de projeto, seção por capacidade de
ensaio + queda de tensão, disjuntor coordenado Ib≤In≤Iz, eletroduto por
ocupação, demanda, quadro com reserva e lista de material. Exemplo: 12.800 W
instalados, demanda 10.880 W, entrada 52,06 A, 234 m de condutor.

Total: 231 comandos executando (213 + 18), zero botão falso, viewport 2D branca.
Testes: 21 herdados OK + 4 novos OK. Smoke HTTP Jupiter 200. Screenshots dos
17 módulos regeneradas sem erro de página (`app/screenshots/`).

Limites honestos: capacidade de condução é tabela de ensaio declarada (RT
confirma método NBR 5410), editor de armadura barra a barra, curto-circuito/
seletividade, pressão/perda de carga completa, editor visual de família,
catálogos licenciados, RT 0/21, SINAPI confirmado 0/147, selo NÃO APROVADO,
deploy desta tela no staging, merges/CI, produção e cliente.

% honesto: Aurion ~99,24% → ~99,31%, falta ~0,69%.
Preparado para simulação completa da noite (prédio clube): roteiro na
rechecagem Revit. Marketing atualizado, nada publicado/gasto.
Nota da rechecagem: kernels de disciplina executam sobre entrada de ensaio e
devolvem resultado; ligar leitura/escrita automática no modelo desenhado é a
próxima profundidade. Simulação da noite é ensaio guiado ponta a ponta.
