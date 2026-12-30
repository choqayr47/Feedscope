"""UI-ONLY : thème « Aetheris Telemetry » (tokens, CSS, style Plotly). Aucun calcul métier."""

from __future__ import annotations

import base64
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

# Logo (source : assets/logo.svg)
LOGO_URI = "data:image/svg+xml;base64," + base64.b64encode(
    (Path(__file__).parent / "assets" / "logo.svg").read_bytes()).decode()

# Surfaces, texte, bordures
BG = "#151219"
BG_RAIL = "#100D14"
SURFACE = "#1E1A22"
SURFACE_HIGH = "#2D2831"
BORDER = "#524534"
GRID = "#332A24"
TEXT = "#E8E0EB"
TEXT_MUTED = "#D7C3AE"
# Accents
BRASS = "#F5A623"
ON_BRASS = "#452B00"
CYAN = "#00E3FD"
# Sentiments et sévérité
POSITIVE = "#1EE0A1"
NEUTRAL = "#F5A623"
NEGATIVE = "#FF3B5C"
COPPER = "#E06D44"
# Catégories
CATEGORICAL = ["#00E5FF", "#F5A623", "#E06D44", "#FF2A85", "#1EE0A1", "#A855F7"]
PRIORITY_COLORS = {"Critique": NEGATIVE, "Haute": COPPER, "Moyenne": BRASS, "Basse": POSITIVE}
# Échelles continues
SCALE_NEGATIVE_RATE = [[0.0, POSITIVE], [0.55, BRASS], [1.0, NEGATIVE]]
SCALE_SENTIMENT = [[0.0, NEGATIVE], [0.5, BRASS], [1.0, POSITIVE]]
SCALE_HEATMAP = [[0.0, SURFACE], [0.5, "#6B2338"], [1.0, "#B81D3A"]]

HEAD_FONT = "'Space Grotesk', 'Segoe UI', sans-serif"
BODY_FONT = "'Commissioner', 'Segoe UI', sans-serif"
MONO_FONT = "'Space Mono', Consolas, monospace"

_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Commissioner:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&family=Space+Mono:wght@400;700&display=swap');

html, body, .stApp {{ background: {BG} !important; color: {TEXT} !important; font-family: {BODY_FONT} !important; }}
.block-container {{ max-width: 1440px !important; padding-top: 2.5rem !important; }}
h1, h2, h3, h4, .brand-title, .section-title, .hero-title, .overview-title, .import-title, .uc-title {{
  font-family: {HEAD_FONT} !important; color: {TEXT} !important; }}

/* L'en-tête reste actif : il porte le bouton d'ouverture du menu latéral */
header[data-testid="stHeader"] {{ display: block !important; background: transparent !important; }}
[data-testid="stToolbar"] {{ display: flex !important; }}
[data-testid="stToolbarActions"] {{ display: none !important; }}

/* Rail de navigation */
[data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]) {{ display: none !important; }}
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] [data-testid="stRadioGroup"],
[data-testid="stSidebar"] [data-testid="stRadioGroup"] > div, [data-testid="stSidebar"] [data-testid="stRadioOption"] {{ width: 100% !important; }}
[data-testid="stSidebar"] {{ display: flex !important; background: {BG_RAIL} !important; border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] div[data-testid="stRadio"] > div {{
  flex-direction: column !important; background: transparent; border: 0; width: 100%; padding: 0; }}
div[data-testid="stRadio"] > div {{ background: {SURFACE}; border-color: {BORDER}; }}
div[data-testid="stRadio"] label {{ color: {TEXT_MUTED} !important; border: 1px solid transparent; }}
div[data-testid="stRadio"] label p {{ color: inherit !important; }}
div[data-testid="stRadio"] label:has(input:checked) {{
  background: {SURFACE_HIGH} !important; border-color: {BRASS}; color: {TEXT} !important; }}

.topbar {{ background: transparent; border-bottom: 1px solid {BORDER}; border-radius: 0; padding: 0 0 1rem 0; }}
.brand-mark {{ background: {BRASS}; color: {ON_BRASS}; }}
.brand-title {{ font-size: 1.75rem; }}
.brand-sub, .section-desc, .kpi-meta, .hero-sub, .import-desc, .overview-sub, .uc-desc,
.req-format, .req-card-note {{ color: {TEXT_MUTED} !important; }}
.file-pill {{ background: {SURFACE}; border-color: {BORDER}; color: {TEXT}; }}
.file-dot {{ background: {CYAN}; }}
.section-eyebrow {{ color: {BRASS}; font-family: {MONO_FONT}; }}

.kpi-card, .panel, .uc-card, .req-card, [data-testid="stExpander"], [data-testid="stForm"] {{
  background: {SURFACE} !important; border: 1px solid {BORDER} !important;
  border-radius: 12px !important; box-shadow: none !important; }}
.kpi-label {{ color: {TEXT_MUTED}; }}
.kpi-value {{ font-family: {MONO_FONT} !important; font-variant-numeric: tabular-nums; font-size: 1.6rem; }}
.kpi-accent {{ color: {POSITIVE} !important; }}
.kpi-alert {{ color: #FFB3B6 !important; }}
.uc-icon, .uc-badge, .req-column, .req-column code {{
  background: {SURFACE_HIGH} !important; border-color: {BORDER} !important; color: {TEXT} !important; }}
.uc-icon {{ color: {CYAN} !important; }}
.req-card--req {{ --card-accent: {NEGATIVE}; }}
.req-card--rec {{ --card-accent: {CYAN}; }}
.req-card--opt {{ --card-accent: {POSITIVE}; }}
.req-tag {{ background: transparent; color: var(--card-accent); border-color: var(--card-accent); }}
.overview-section, .req-card-note {{ border-top-color: {BORDER}; }}
.insight-strip {{ background: {SURFACE}; border-color: {BORDER}; border-left-color: {BRASS}; color: {TEXT}; }}
.inspector-quote {{ background: {SURFACE_HIGH}; border-left-color: {CYAN}; }}
.divider-line {{ background: {BORDER}; }}

.badge-pos, .chip-pos {{ background: #005138; color: #51FEBC; border-color: #005138; }}
.badge-neg, .chip-neg {{ background: #920028; color: #FFDADA; border-color: #920028; }}
.badge-neu, .chip {{ border-color: {BORDER}; }}
.badge-neu {{ background: {SURFACE_HIGH}; color: {TEXT_MUTED}; }}
.chip:not(.chip-pos):not(.chip-neg) {{ background: {SURFACE_HIGH}; color: {TEXT}; }}
.badge-warn {{ background: transparent; color: {BRASS}; border-color: currentColor; }}

[data-testid="stFileUploaderDropzone"], [data-testid="stFileUploaderDropzone"]:hover {{
  background: {SURFACE} !important; border-color: {BRASS} !important; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div > span::after {{ color: {TEXT}; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div > small::after {{ color: {TEXT_MUTED}; }}

.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{
  background: {SURFACE} !important; color: {TEXT} !important; border: 1px solid {BORDER} !important;
  border-radius: 8px !important; }}
.stButton button:hover, .stDownloadButton button:hover, [data-testid="stFormSubmitButton"] button:hover {{
  border-color: {BRASS} !important; color: {BRASS} !important; }}
button[kind="primary"], button[kind="primaryFormSubmit"] {{
  background: {BRASS} !important; border-color: {BRASS} !important; color: {ON_BRASS} !important; }}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {{ color: {ON_BRASS} !important; filter: brightness(1.08); }}
button:focus-visible {{ outline: 2px solid {CYAN} !important; outline-offset: 2px; }}

/* Console : grille gravée, cadres rivetés, filet laiton/cyan */
.stApp {{ background-image: linear-gradient({GRID}55 1px, transparent 1px), linear-gradient(90deg, {GRID}55 1px, transparent 1px) !important; background-size: 32px 32px !important; }}
.topbar {{ border-bottom: 2px solid; border-image: linear-gradient(90deg, {BRASS} 0 120px, {CYAN} 120px 150px, {BORDER} 150px) 1; }}
.kpi-card, .panel, .fs-panel {{ border-radius: 4px !important;
  background: radial-gradient(circle, {BRASS} 2px, transparent 2.5px) left 5px top 5px / 8px 8px no-repeat, radial-gradient(circle, {BRASS} 2px, transparent 2.5px) right 5px top 5px / 8px 8px no-repeat, radial-gradient(circle, {BRASS} 2px, transparent 2.5px) left 5px bottom 5px / 8px 8px no-repeat, radial-gradient(circle, {BRASS} 2px, transparent 2.5px) right 5px bottom 5px / 8px 8px no-repeat, {SURFACE} !important; }}
.fs-title {{ font-size: clamp(2rem, 4vw, 3.2rem); line-height: 1.05; margin: 1rem 0 .6rem; padding: 0; }}
.fs-sub {{ color: {TEXT_MUTED}; max-width: 34rem; font-size: 1rem; }}
.fs-panel {{ border: 1px solid {BORDER}; padding: 1.4rem 1.5rem; margin-top: 1rem; }}
.fs-panel h2 {{ font-size: 1rem; margin: 0 0 .9rem; padding: 0; }}
.fs-steps {{ list-style: none; padding: 0; margin: 0 0 1.3rem; }}
.fs-steps li {{ position: relative; margin: 0 0 0 6px !important; padding: 0 0 .9rem 1.4rem; border-left: 2px solid {BRASS}; font-size: .86rem; color: {TEXT_MUTED}; }}
.fs-steps li:last-child {{ border-color: transparent; padding-bottom: 0; }}
.fs-steps li::before {{ content: ""; position: absolute; left: -7px; top: 5px; width: 8px; height: 8px; border-radius: 50%; background: {BG}; border: 2px solid {CYAN}; }}
.fs-steps b {{ display: block; color: {TEXT}; font-family: {HEAD_FONT}; }}
.fs-cols {{ border-top: 1px solid {BORDER}; padding-top: .9rem; font-size: .8rem; color: {TEXT_MUTED}; line-height: 2; }}
.fs-cols code {{ background: {SURFACE_HIGH}; color: {TEXT}; }}

@media (max-width: 1024px) {{ .uc-grid {{ grid-template-columns: 1fr !important; }} }}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; }} }}
</style>
"""


_REFINE = """<style>
/* Règle graduée : une seule couleur, alignée sur la grille du contenu */
.topbar { border-image: none; border: 0; border-bottom: 1px solid __BORDER__; background: none !important; padding-bottom: 16px; }
.brand-mark { width: 44px; height: 44px; border-radius: 0; font-family: 'Space Grotesk', sans-serif;
  clip-path: polygon(30% 0, 70% 0, 100% 30%, 100% 70%, 70% 100%, 30% 100%, 0 70%, 0 30%); }
/* Cadres : équerres laiton en haut à gauche et en bas à droite */
.fs-panel, .kpi-card, .panel, [data-testid="stFileUploaderDropzone"] { border: 1px solid __BORDER__ !important; border-radius: 2px !important;
  background: linear-gradient(__BRASS__,__BRASS__) left top / 22px 2px no-repeat, linear-gradient(__BRASS__,__BRASS__) left top / 2px 22px no-repeat,
    linear-gradient(__BRASS__,__BRASS__) right bottom / 22px 2px no-repeat, linear-gradient(__BRASS__,__BRASS__) right bottom / 2px 22px no-repeat, __SURFACE__ !important; }
/* Chaîne de traitement : losanges et conduit partagent le même axe (x = 7px) */
.fs-steps li { border: 0 !important; margin: 0 !important; padding: 0 0 20px 34px !important; }
.fs-steps li:last-child { padding-bottom: 0 !important; }
.fs-steps li::before { left: 2px; top: 6px; width: 10px; height: 10px; box-sizing: border-box; border-radius: 0;
  border: 2px solid __BRASS__; background: __SURFACE__; transform: rotate(45deg); }
.fs-steps li::after { content: ""; position: absolute; left: 6.5px; top: 19px; bottom: -3px; width: 1px; background: __BORDER__; }
.fs-steps li:last-child::after { display: none; }
.fs-steps li:last-child::before { background: __BRASS__; }
.fs-panel { padding: 28px 30px; margin: 0; }
/* Accueil : centré dans la fenêtre, colonnes alignées */
.stApp:has(.fs-title) .block-container { min-height: 100vh; display: flex; flex-direction: column; justify-content: center; padding-bottom: 2.5rem !important; }
[data-testid="stHorizontalBlock"]:has(.fs-title) { align-items: center; }
[data-testid="stFileUploaderDropzone"] { border-style: solid !important; }
[data-testid="stFileUploaderDropzone"] button { font-size: 0 !important; background: __BRASS__ !important; border-color: __BRASS__ !important; color: __ON_BRASS__ !important; }
[data-testid="stFileUploaderDropzone"] button * { color: __ON_BRASS__ !important; }
[data-testid="stFileUploaderDropzone"] button::after { content: "Parcourir"; font-size: 14px; font-weight: 700; }
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button, [data-testid="stExpander"] { border-radius: 2px !important; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] { border-radius: 0 !important; border-width: 0 0 0 3px !important; border-style: solid; }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:not(:has(input:checked)) { border-color: transparent !important; }
[data-testid="stFileUploaderDropzone"] button * { display: none !important; }
.stApp:has(.fs-title) .block-container > div { flex: 0 0 auto !important; height: auto !important; }
[data-testid="stExpander"] details { border: 0 !important; }
/* Boutons : palette laiton uniquement, dans tous les états */
[data-testid^="stBaseButton-secondary"]:is(:hover,:focus,:active) { background: __SURFACE__ !important; border-color: __BRASS__ !important; color: __BRASS__ !important; }
html body .stApp [data-testid^="stBaseButton-primary"], html body .stApp [data-testid^="stBaseButton-primary"]:is(:hover,:focus,:active) { background: __BRASS__ !important; border-color: __BRASS__ !important; color: __ON_BRASS__ !important; }
[data-testid^="stBaseButton-primary"] * { color: __ON_BRASS__ !important; }
button:focus-visible { outline: 2px solid __BRASS__ !important; }
</style>"""
for _name in ("BRASS", "BORDER", "SURFACE", "ON_BRASS"):
    _REFINE = _REFINE.replace(f"__{_name}__", globals()[_name])


def inject_theme() -> None:
    """Injecte le CSS ; en cas d'échec, l'application garde le thème de config.toml."""
    try:
        logo = (f'<style>.brand-mark {{ background: url("{LOGO_URI}") center / contain no-repeat !important; '
                'font-size: 0 !important; clip-path: none !important; }</style>')
        st.markdown(_CSS + _REFINE + logo, unsafe_allow_html=True)
    except Exception:  # repli sûr : le style ne doit jamais bloquer l'application
        pass


def style_figure(fig: go.Figure, title: str = "", height: int = 360) -> go.Figure:
    """Fond, typographie, grille, marges et infobulles communs à tous les graphiques."""
    fig.update_layout(
        title=dict(text=title, x=0.0, xanchor="left", pad=dict(b=12, l=12),
                   font=dict(family=HEAD_FONT, size=15, color=TEXT)),
        font=dict(family=BODY_FONT, size=12, color=TEXT_MUTED),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        colorway=CATEGORICAL,
        height=height,
        margin=dict(l=20, r=20, t=76 if title else 28, b=36),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0,
                    font=dict(size=11.5, color=TEXT_MUTED), title=None),
        hoverlabel=dict(bgcolor=SURFACE_HIGH, bordercolor=BRASS,
                        font=dict(family=BODY_FONT, color=TEXT)),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=TEXT_MUTED, size=11))
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)",
                     tickfont=dict(color=TEXT_MUTED, size=11))
    return fig

LANDING_PANEL = """<div class="fs-panel"><h2>De l'avis brut à l'action</h2>
<ol class="fs-steps">
<li><b>Nettoyage</b>Les doublons sont écartés et journalisés.</li>
<li><b>Analyse</b>Sentiment, motif et écarts entre note et texte.</li>
<li><b>Priorité</b>Négativité, ancienneté et récurrence.</li>
<li><b>Diffusion</b>Exports CSV, Excel, HTML et alertes e-mail.</li>
</ol>
<div class="fs-cols">Obligatoire : <code>commentaire_brut</code><br>
Recommandées : <code>produit</code> <code>canal</code> <code>date</code><br>
Facultatives : <code>note</code> (1 à 5) <code>id_avis</code></div></div>"""
