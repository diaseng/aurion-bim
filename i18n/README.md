# i18n + pacotes por país

Locales pt-BR (base), pt-PT, en, es com paridade de chaves testada (**198 chaves**: 88 da rodada anterior + 110 strings reais novas extraídas das telas Aurion/Harpya/Verilastro; ver STRINGS-EXTRAIDAS.md e STRINGS-EXTRAIDAS-CONTINUACAO.md).
Seletor idioma+país original: `selector.js` (browser, persiste escolha, define `lang`, aria-label) e `selector.py` (Accept-Language), fallback pt-BR. País troca o locale para o do pacote.
Loader+wiring: `loader.js` `initI18n({base, mount})` monta os seletores, carrega locale+pacote e aplica `data-i18n`/`data-i18n-aria`/`data-i18n-placeholder`/`data-i18n-title` e `data-format-currency|date|length|area|mass` na tela; se os pacotes não carregarem, o texto original fica. Ligado nas telas reais: Harpya `viewer-25dez/index.html`, Verilastro `deployment/pages-demo/public/index.html` (cópia servível em `public/i18n/`), Aurion `frontend/src/i18n/` (messages gerado dos JSON + LanguageSelector no Header).
Formatação por pacote país: `format.js`/`format.py` — moeda, data (padrão do pacote), número (separadores), comprimento/área/massa; imperial só dual declarado com o métrico original primeiro, nunca conversão silenciosa.
Pacotes BR/PT/ES/MX/US/GB completos: country, locale, moeda/símbolo, unidades, separadores, formato de data, base de preço, normas, autoridade aviação/jurídica, formatos abertos, nota fiscal, status de revisão.
Equivalentes de base de preço (RSMeans/BCIS/CYPE-FIEBDC-3) só por importação da assinatura do cliente, nunca copiando/raspando.
Veredito é do profissional habilitado/autoridade em qualquer idioma; nenhum pacote promete certificação. Idioma não muda jurisdição nem dados.
Revisão nativa pendente (traduções revisadas internamente, sem revisor nativo).
Testes: `python3 test_i18n.py` e `node test_i18n.mjs` (paridade, seletor, formatação, apply).
