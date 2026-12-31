import json, os, sys
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loader import load_locale, load_country, t, interpolate, translate_server_label, LOCALES, COUNTRIES
from selector import resolve_locale, locale_for_country
from format import format_currency, format_date, format_length, format_area, format_mass, format_number
ref = set(load_locale("pt-BR"))
assert len(ref) >= 4145, len(ref)  # meta: 3911+234 continuação 22
for loc in LOCALES:
    d = load_locale(loc)
    assert set(d) == ref, (loc, ref ^ set(d))
    assert all(isinstance(v, str) and v.strip() for v in d.values()), loc
REQ = {"country","locale","currency","currency_symbol","units","length_unit","decimal_separator",
       "thousands_separator","date_format","number_locale","price_base","norms",
       "authority_aviation","authority_legal","formats","tax_note","review_status","paper_size","week_start"}
for c in COUNTRIES:
    p = load_country(c)
    assert REQ <= set(p) and p["country"] == c, c
    assert p["locale"] in LOCALES and p["currency"] and p["formats"]
    assert locale_for_country(c) == p["locale"], c
assert t("app.save", "en") == "Save"
assert t("harpya.conceptual_not_certified", "en") == "CONCEPTUAL — NOT CERTIFIED"
assert t("harpya.material_note", "es").startswith("Afecta solo")
assert t("verilastro.procedural_deadlines", "pt-PT") == "Prazos processuais"
assert t("chave.inexistente", "es") == "chave.inexistente"
assert resolve_locale(["pt-PT,pt;q=0.9"]) == "pt-PT"
assert resolve_locale(["en-US"]) == "en" and resolve_locale(["es-MX"]) == "es"
assert resolve_locale(["fr-FR"]) == "pt-BR" and resolve_locale([]) == "pt-BR"
# formatação por pacote país
br, pt, es, mx, us, gb = (load_country(c) for c in ["BR","PT","ES","MX","US","GB"])
assert format_currency(1234.56, br) == "R$ 1.234,56", format_currency(1234.56, br)
assert format_currency(1234.56, pt) == "€ 1.234,56"
assert format_currency(1234.56, us) == "$1,234.56"
assert format_currency(1234.56, gb) == "£1,234.56"
assert format_currency(1234.56, mx) == "$ 1,234.56"  # es-MX: separadores US, símbolo antes
assert format_number(1234567.89, br) == "1.234.567,89"
assert format_number(1234567.89, us) == "1,234,567.89"
d = date(2026, 12, 30)
assert format_date(d, br) == "30/12/2026" and format_date(d, pt) == "30/12/2026"
assert format_date(d, us) == "12/30/2026" and format_date(d, gb) == "30/12/2026"
assert format_length(10, br) == "10,00 m"
assert format_length(10, us) == "10.00 m (32.81 ft)"  # dual declarado, métrico primeiro
assert format_area(72, br) == "72,00 m²" and "ft²" in format_area(72, us)
assert format_mass(100, br) == "100,0 kg" and "lb" in format_mass(100, us)
assert "ft" not in format_length(10, gb)  # GB métrico no pacote
assert interpolate("Olá {nome}, {n} itens", {"nome": "Ana", "n": 3}) == "Olá Ana, 3 itens"
assert interpolate("Olá {nome}", {}) == "Olá {nome}"  # param ausente fica visível, não inventa
assert t("aurion.discipline", "en") == "Discipline"
assert t("verilastro.tour_done_message", "es").startswith("Guion recorrido")
assert t("harpya.no_solver_desc", "en").startswith("No solver is connected")
assert t("verilastro.ai_active_chain", "en", {"chain": "a→b"}) == "AI active · a→b"
assert t("harpya.live_total_mass", "es", {"mass": "500"}).startswith("Masa total estimada 500")
assert t("aurion.command_not_found_template", "pt-PT", {"text": "x"}) == "Comando não encontrado: x"
assert t("verilastro.measured_tokens_chip", "en", {"count": 42}) == "AI: 42 measured tokens"
assert t("harpya.no_result_shown", "es") == "no se muestra ningún resultado"
assert t("aurion.render_local_done", "en", {"elements": 3, "faces": 4, "bytes": 5, "hash": "h"}).startswith("Local render executed: 3")
assert t("verilastro.confirm_word_code", "en") == "confirmo"  # palavra digitada, igual em todos
assert t("verilastro.fact_from_crm_badge", "es") == "FACT_FROM_CRM"  # badge invariante
assert t("harpya.viewer_intro_pre", "en") == "This viewer draws a"
assert t("aurion.undo_redo_available_template", "en", {"undo": 2, "redo": 1}) == "undo available: 2 · redo: 1"
assert t("aurion.previous_autosave_found_template", "pt-PT", {"when": "x"}).startswith("Autosave anterior")
assert translate_server_label("Editar parâmetro", "en") == "Edit parameter"  # rótulo servidor/API
assert translate_server_label("Mapas: buscar camada temática", "es") == "Mapas: buscar capa temática"
assert translate_server_label("rótulo desconhecido do servidor", "en") == "rótulo desconhecido do servidor"  # fica como veio
assert t("aurion.cmd_modelo_editar_parametro", "pt-PT") == "Editar parâmetro"
assert t("aurion.user_file_quarantine_template", "en", {"index": 1, "hash": "h", "missing": "x"}).startswith("User file in quarantine")
assert load_country("US")["paper_size"] == "Letter" and load_country("BR")["paper_size"] == "A4"
assert load_country("PT")["week_start"] == "monday" and load_country("MX")["week_start"] == "sunday"
assert translate_server_label("Cadastra um cliente no escritório (persistência durável).", "en").startswith("Registers a client")  # catálogo skills
assert translate_server_label("escritorio", "en") == "office"  # categoria exata do servidor
assert translate_server_label("listagem do acervo do tenant demo", "es").startswith("listado del acervo")  # rota dedicada
assert t("aurion.workspace_module_selector_aria", "en") == "Workspace module selector"
assert t("aurion.console_selected_items_template", "en", {"count": 3}) == "3 item(s)"
assert t("aurion.tree_levels", "en") == "Levels" and t("aurion.tree_levels", "pt-PT") == "Níveis"
assert t("aurion.badge_tree", "es") == "árbol"
assert t("aurion.sidebar_modules_count_template", "en", {"count": 7}) == "7 modules"
assert t("aurion.pipeline_stage_template", "es", {"label": "Vesta"}) == "etapa: Vesta"
assert t("aurion.browser_no_items", "en") == "No items available."
assert translate_server_label("Revision context", "pt-PT") == "Contexto de revisão"
assert t("aurion.toolbar_column", "en") == "Column" and t("aurion.toolbar_column", "pt-PT") == "Pilar"
assert t("aurion.props_title", "es") == "Propiedades Contextuales"
assert t("aurion.main_fullscreen", "pt-PT") == "Ecrã inteiro"
assert t("aurion.main_stage_open_template", "en", {"label": "Vesta"}) == "Vesta opened from the main pipeline."
assert translate_server_label("Parede", "en") == "Wall"  # ribbon action display, contrato intacto
assert t("aurion.ob_welcome_title", "en") == "Welcome to Aurion BIM"
assert t("aurion.mp_installed_ok_template", "es", {"plugin": "x"}) == "Plugin x instalado con éxito."
assert t("aurion.admin_dashboard", "pt-PT") == "Painel"
assert t("aurion.cat_synced_template", "en", {"count": 3}).startswith("Catalog synced with 3")
assert t("aurion.ws_action_needed", "en") == "action needed"
assert translate_server_label("Atual", "en") == "Current"  # hub badge display
assert t("aurion.router_opening_template", "en", {"name": "Vesta"}) == "Opening Vesta"
assert t("aurion.entry_imported_status_template", "es", {"file": "a.ifc", "discipline": "architecture"}).startswith("a.ifc entró en Mercurio")
assert t("aurion.core_system_health", "pt-PT") == "Saúde do Sistema"
assert t("aurion.vulcano_column_summary_template", "en", {"level": "L1", "width": "0.3", "depth": "0.3", "height": "3"}) == "Level L1 | 0.3 x 0.3m | height 3m"
assert t("aurion.jupiter_spda", "en") == "Lightning protection"
assert t("aurion.netuno_capacity", "en") == "Capacity"
assert t("aurion.lares_items_loaded_template", "pt-PT", {"furniture": 2, "layouts": 1}) == "Itens carregados: 2 móveis e 1 layouts/análises."
assert t("aurion.hud_waiting", "es") == "Esperando acción"
assert translate_server_label("Hub operacional", "en") == "Operational hub"
assert translate_server_label("Documentacao", "es") == "Documentación"
assert t("aurion.lares_cabinetry", "en") == "Cabinetry"
assert t("aurion.minerva_run_minerva", "es") == "Ejecutar Minerva"
assert t("aurion.merc_open_federation", "pt-PT") == "Abrir federação"
assert t("aurion.insp_thickness", "en") == "Thickness"
assert t("aurion.plat_operational_trust", "es") == "Confianza Operacional"
assert t("aurion.sbd_guided_flow", "en") == "Guided flow"
assert t("aurion.lares_revision_revision_applied_to_the_lares_workspace_template", "en", {"revision": "R1"}) == "Revision R1 applied to the Lares workspace."
print("i18n parity OK", len(ref), "keys x", len(LOCALES), "locales,", len(COUNTRIES),
      "countries, selector+format+interpolate OK")
