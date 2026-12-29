"""Interface web FeedScope — Gestion et analyse des feedbacks clients (Projet 15).

Identité visuelle :
- Police : Inter (système en repli)
- Palette : Bleu marine foncé (#0F1F3A), Bleu (#1D4ED8), Blanc (#FFFFFF),
  Gris-bleu clair (#F6F8FB / #EDF1F6 / #DCE2EA)
- Sources de données : fichier importé ou avis saisis manuellement par l'utilisateur.
"""

from __future__ import annotations

import html
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from src.config import (
    DEFAULT_REFERENCE_DATE,
    DEFAULT_WEIGHT_AGE,
    DEFAULT_WEIGHT_NEGATIVITY,
    DEFAULT_WEIGHT_RECURRENCE,
    NO_TOPIC_LABEL,
    TOPICS,
)
from src.email_notifier import generate_critical_alert_email, generate_periodic_digest_email
from src.pipeline import (
    append_manual_review,
    build_blank_csv_template,
    export_all_reports,
    load_uploaded_feedback_file,
    run_pipeline,
)
from src.reporting import (
    PRIORITIZED_EXPORT_COLUMNS,
    build_period_summary,
    build_product_channel_matrix,
    compare_by_dimension,
)

# ---------------------------------------------------------------------------
# Palette — Bleu marine, bleu, blanc
# ---------------------------------------------------------------------------
BG_PRIMARY = "#F6F8FB"
BG_SECONDARY = "#EDF1F6"
SURFACE = "#FFFFFF"
NAVY = "#0F1F3A"
TEXT_PRIMARY = "#0F1F3A"
TEXT_SECONDARY = "#64748B"
ACCENT = "#1D4ED8"
ACCENT_SOFT = "#DBEAFE"
BORDER = "#DCE2EA"
POS_COLOR = "#1E6F50"
NEG_MUTED = "#B43C3C"
WARN_MUTED = "#A46619"
NEU_MUTED = "#64748B"

SENTIMENT_COLORS = {
    "Positif": POS_COLOR,
    "Neutre": NEU_MUTED,
    "Négatif": NEG_MUTED,
}

FAVICON_SVG = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%230F1F3A'/%3E"
    "%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' "
    "font-family='Inter,Arial,sans-serif' font-size='38' font-weight='700' fill='%23FFFFFF'%3EF%3C/text%3E"
    "%3C/svg%3E"
)

st.set_page_config(
    page_title="FeedScope — Des retours clients aux décisions concrètes.",
    page_icon=FAVICON_SVG,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# CSS Global — Interface sobre bleu marine / bleu / blanc
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

      /* Masquer l'habillage Streamlit par défaut */
      #MainMenu, footer, header[data-testid="stHeader"],
      [data-testid="stSidebar"], [data-testid="collapsedControl"],
      [data-testid="stToolbar"], [data-testid="stDecoration"] {{
        display: none !important;
      }}

      html, body, [class*="css"], .stApp {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        background-color: {BG_PRIMARY} !important;
        color: {TEXT_PRIMARY} !important;
      }}

      .block-container {{
        max-width: 1200px !important;
        padding: 1.5rem 2rem 3.5rem 2rem !important;
      }}

      h1, h2, h3, h4, .brand-title, .kpi-value, .section-title, .hero-title {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        color: {TEXT_PRIMARY} !important;
        letter-spacing: -0.02em !important;
      }}

      /* Barre supérieure bleu marine */
      .topbar {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.95rem 1.35rem;
        background: {NAVY};
        border-radius: 10px;
        margin-bottom: 1.5rem;
      }}
      .brand-wrap {{
        display: flex;
        align-items: center;
        gap: 0.8rem;
      }}
      .brand-mark {{
        width: 36px;
        height: 36px;
        border-radius: 8px;
        background: {ACCENT};
        display: flex;
        align-items: center;
        justify-content: center;
        color: #FFFFFF;
        font-weight: 700;
        font-size: 1.2rem;
        line-height: 1;
        flex-shrink: 0;
      }}
      .brand-title {{
        font-size: 1.08rem;
        font-weight: 700;
        line-height: 1.15;
        color: #FFFFFF !important;
        margin: 0;
      }}
      .brand-sub {{
        font-size: 0.77rem;
        color: #CBD5E1;
        margin-top: 2px;
      }}
      .file-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.36rem 0.8rem;
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.18);
        border-radius: 999px;
        font-size: 0.77rem;
        color: #F1F5F9;
        font-weight: 500;
      }}
      .file-dot {{
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #38BDF8;
        display: inline-block;
      }}

      /* Navigation horizontale */
      div[data-testid="stRadio"] > div {{
        flex-direction: row !important;
        gap: 0.35rem !important;
        flex-wrap: wrap !important;
        background: {BG_SECONDARY};
        padding: 0.3rem;
        border-radius: 8px;
        border: 1px solid {BORDER};
        display: inline-flex !important;
      }}
      div[data-testid="stRadio"] label {{
        padding: 0.44rem 0.95rem !important;
        border-radius: 6px !important;
        cursor: pointer !important;
        transition: background-color 0.15s ease, color 0.15s ease !important;
        margin: 0 !important;
        font-size: 0.84rem !important;
        font-weight: 500 !important;
        color: {TEXT_SECONDARY} !important;
      }}
      div[data-testid="stRadio"] label:has(input:checked) {{
        background: {NAVY} !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
      }}
      div[data-testid="stRadio"] label > div:first-child {{
        display: none !important;
      }}

      /* Cartes KPI */
      .kpi-card {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 1.05rem 1.2rem;
        height: 100%;
      }}
      .kpi-label {{
        font-size: 0.71rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: {TEXT_SECONDARY};
      }}
      .kpi-value {{
        font-size: 1.8rem;
        font-weight: 700;
        color: {TEXT_PRIMARY};
        margin-top: 0.35rem;
        line-height: 1.1;
      }}
      .kpi-meta {{
        font-size: 0.77rem;
        color: {TEXT_SECONDARY};
        margin-top: 0.35rem;
      }}
      .kpi-accent {{ color: {ACCENT} !important; }}
      .kpi-alert {{ color: {NEG_MUTED} !important; }}

      /* En-têtes de section & panneaux */
      .section-eyebrow {{
        font-size: 0.70rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {ACCENT};
        margin-bottom: 0.25rem;
      }}
      .section-title {{
        font-size: 1.45rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
      }}
      .section-desc {{
        font-size: 0.89rem;
        color: {TEXT_SECONDARY};
        margin: 0 0 1.2rem 0;
        max-width: 760px;
      }}
      .panel {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 1.3rem 1.45rem;
      }}
      .insight-strip {{
        background: #EFF4FC;
        border: 1px solid #CFDDF5;
        border-left: 3px solid {ACCENT};
        border-radius: 8px;
        padding: 0.85rem 1.1rem;
        font-size: 0.85rem;
        color: {TEXT_PRIMARY};
        margin-bottom: 1.2rem;
        line-height: 1.5;
      }}

      /* Page d'accueil & import */
      .hero-wrap {{
        max-width: 720px;
        margin: 2.1rem auto 1.6rem auto;
        text-align: center !important;
      }}
      .hero-wrap h1, .hero-wrap p {{
        text-align: center !important;
        margin-left: auto !important;
        margin-right: auto !important;
      }}
      .hero-title {{
        font-size: 2.15rem;
        font-weight: 700;
        line-height: 1.18;
        margin: 0 0 0.75rem 0 !important;
        color: #245D9C !important;
        text-align: center !important;
      }}
      .hero-sub {{
        font-size: 0.98rem;
        color: #52677F;
        line-height: 1.55;
        margin: 0 auto !important;
        max-width: 600px;
        text-align: center !important;
      }}
      .import-head {{
        text-align: center !important;
        margin: 0.4rem 0 0.85rem 0;
      }}
      .import-head p {{
        text-align: center !important;
        margin-left: auto !important;
        margin-right: auto !important;
      }}
      .import-title {{
        font-size: 1.12rem;
        font-weight: 600;
        color: #245D9C;
        margin: 0 0 0.25rem 0;
        text-align: center !important;
      }}
      .import-desc {{
        font-size: 0.86rem;
        color: #52677F;
        margin: 0;
        text-align: center !important;
      }}

      /* Cartes colonnes — accents éditoriaux et hauteur uniforme */
      .req-grid {{
        margin-top: 1.15rem;
      }}
      div[data-testid="stHorizontalBlock"]:has(.req-card) {{
        max-width: 1080px;
        margin-left: auto !important;
        margin-right: auto !important;
        margin-top: 1cm !important;
        align-items: stretch !important;
      }}
      div[data-testid="stHorizontalBlock"]:has(.req-card) > div[data-testid="column"] {{
        display: flex !important;
        flex-direction: column !important;
      }}
      .req-card {{
        background: #F7F9FC;
        border: 1px solid #AAB8C8;
        border-radius: 14px;
        height: 270px !important;
        min-height: 270px;
        width: 100%;
        box-sizing: border-box;
        box-shadow: 0 8px 20px rgba(32, 63, 99, 0.09);
        padding: 1.15rem 1.2rem 1rem 1.2rem;
        display: flex;
        flex-direction: column;
        gap: 0.6rem;
        position: relative;
        overflow: hidden;
        transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
      }}
      .req-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 14px 30px rgba(15, 31, 58, 0.11);
      }}
      .req-card::before {{
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: var(--card-accent, {ACCENT});
      }}
      .req-card--req {{
        --card-accent: #C0392B;
        background: rgba(192, 57, 43, 0.08);
        border-color: #C0392B;
      }}
      .req-card--rec {{
        --card-accent: #2563A6;
        background: rgba(37, 99, 166, 0.08);
        border-color: #2563A6;
      }}
      .req-card--opt {{
        --card-accent: #16806A;
        background: rgba(22, 128, 106, 0.08);
        border-color: #16806A;
      }}
      .req-tag {{
        display: inline-flex;
        align-items: center;
        align-self: flex-start;
        font-size: 0.68rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        line-height: 1.2;
      }}
      .req-tag-req {{
        background: rgba(255, 0, 0, 0.1);
        color: #8F2626;
        border: 1px solid rgba(255, 0, 0, 0.75);
      }}
      .req-tag-rec {{
        background: rgba(0, 0, 255, 0.1);
        color: #303F91;
        border: 1px solid rgba(0, 0, 255, 0.75);
      }}
      .req-tag-opt {{
        background: rgba(0, 255, 0, 0.1);
        color: #276B30;
        border: 1px solid rgba(0, 255, 0, 0.75);
      }}
      .req-card-title {{
        display: none;
      }}
      .req-card-list {{
        display: flex;
        flex-direction: column;
        gap: 0.45rem;
        margin-top: 0.1rem;
      }}
      .req-column {{
        display: flex;
        align-items: center;
        justify-content: flex-start;
        flex-wrap: wrap;
        gap: 0.5rem;
        padding: 0.38rem 0.55rem;
        border-radius: 8px;
        background: #FFFFFF;
        border: 1px solid #C7D2DD;
        font-size: 0.80rem;
      }}
      .req-column code {{
        background: {SURFACE};
        color: #203F63;
        border: 1px solid #B7C5D2;
        padding: 0.14rem 0.45rem;
        border-radius: 6px;
        font-size: 0.77rem;
        font-weight: 700;
        min-width: 0;
        white-space: nowrap;
        overflow-wrap: normal;
        word-break: normal;
      }}
      .req-format {{
        color: #52677F;
        font-size: 0.73rem;
        font-weight: 500;
        white-space: nowrap;
        flex-shrink: 0;
      }}
      .req-card-note {{
        margin-top: auto;
        padding-top: 0.65rem;
        border-top: 1px solid #CDD7E1;
        font-size: 0.75rem;
        color: #52677F;
        line-height: 1.4;
      }}

      /* Section présentation & cas d'usage */
      .overview-section {{
        max-width: 1020px;
        margin: 2.6rem auto 0.5rem auto;
        padding-top: 2rem;
        border-top: 1px solid {BORDER};
      }}
      .overview-head {{
        text-align: center !important;
        max-width: 680px;
        margin: 0 auto 1.6rem auto;
      }}
      .overview-head h2, .overview-head p {{
        text-align: center !important;
        margin-left: auto !important;
        margin-right: auto !important;
      }}
      .overview-title {{
        font-size: 1.32rem;
        font-weight: 700;
        color: {NAVY} !important;
        margin: 0 0 0.4rem 0;
      }}
      .overview-sub {{
        font-size: 0.90rem;
        color: {TEXT_SECONDARY};
        line-height: 1.55;
        margin: 0;
      }}
      .uc-grid {{
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.95rem;
      }}
      .uc-card {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 10px;
        min-height: 178px;
        padding: 1rem 1.05rem;
        transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
      }}
      .uc-card:hover {{
        transform: translateY(-3px);
        border-color: #A9BCD8;
        box-shadow: 0 8px 22px rgba(15, 31, 58, 0.08);
      }}
      .uc-icon {{
        width: 40px;
        height: 40px;
        border-radius: 8px;
        background: #EFF4FC;
        border: 1px solid #CFDDF5;
        color: {ACCENT};
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.62rem;
      }}
      .uc-title {{
        font-size: 0.92rem;
        font-weight: 700;
        color: {NAVY};
        margin: 0 0 0.35rem 0;
        line-height: 1.3;
      }}
      .uc-desc {{
        font-size: 0.79rem;
        color: {TEXT_SECONDARY};
        line-height: 1.42;
        margin: 0;
        overflow-wrap: anywhere;
      }}
      .uc-badge {{
        display: inline-block;
        margin-top: 0.58rem;
        padding: 0.18rem 0.48rem;
        border-radius: 999px;
        background: {BG_SECONDARY};
        border: 1px solid {BORDER};
        color: {TEXT_SECONDARY};
        font-size: 0.66rem;
        font-weight: 600;
        line-height: 1.3;
        white-space: nowrap;
      }}
      @media (max-width: 820px) {{
        .req-grid, .uc-grid {{
          grid-template-columns: 1fr !important;
        }}
      }}
      @media (max-width: 600px) {{
        .req-card {{
          height: auto !important;
          min-height: 220px;
        }}
      }}

      /* Zone d'importation Streamlit — libellés en français, sans mention 200MB */
      [data-testid="stFileUploaderDropzone"] {{
        width: 100% !important;
        min-height: 112px !important;
        background: #F7F9FC !important;
        border: 1.5px dashed #7F97B8 !important;
        border-radius: 10px !important;
        padding: 1.15rem 1.25rem !important;
        box-sizing: border-box !important;
        align-items: center !important;
        transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease !important;
      }}
      [data-testid="stFileUploaderDropzone"]:hover {{
        border-color: {ACCENT} !important;
        background: #EFF5FF !important;
        box-shadow: 0 6px 18px rgba(29, 78, 216, 0.08) !important;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div > span {{
        font-size: 0 !important;
        line-height: 0 !important;
        display: inline-block !important;
        max-width: 100%;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div > span::after {{
        content: "Glissez votre fichier ici ou parcourez vos fichiers.";
        font-size: 0.92rem;
        font-weight: 500;
        color: {NAVY};
        line-height: 1.4;
        white-space: normal;
        overflow: visible;
        text-overflow: clip;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div > small {{
        font-size: 0 !important;
        line-height: 0 !important;
        display: block;
        margin-top: 0.25rem;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div > small::after {{
        content: "Formats acceptés : CSV, XLSX, XLS.";
        font-size: 0.79rem;
        color: {TEXT_SECONDARY};
        line-height: 1.4;
      }}
      /* Boutons */
      .stButton > button, .stDownloadButton > button {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.83rem !important;
        border-radius: 7px !important;
        border: 1px solid {BORDER} !important;
        background: {SURFACE} !important;
        color: {TEXT_PRIMARY} !important;
        padding: 0.5rem 0.95rem !important;
        transition: border-color 0.15s ease, color 0.15s ease, background-color 0.15s ease !important;
      }}
      .stDownloadButton > button {{
        min-height: 42px !important;
        height: auto !important;
        line-height: 1.35 !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
      }}
      .stButton > button:hover, .stDownloadButton > button:hover {{
        border-color: {ACCENT} !important;
        color: {ACCENT} !important;
        background: #F8FBFF !important;
      }}
      .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
        background: {ACCENT} !important;
        color: #FFFFFF !important;
        border-color: {ACCENT} !important;
      }}
      .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{
        background: #1E40AF !important;
        color: #FFFFFF !important;
      }}

      /* Expanders, Tabs, Dataframes */
      [data-testid="stExpander"] {{
        background: {SURFACE} !important;
        border: 1px solid {BORDER} !important;
        border-radius: 8px !important;
      }}
      [data-testid="stExpander"] summary {{
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        color: {TEXT_PRIMARY} !important;
      }}
      button[data-baseweb="tab"] {{
        font-size: 0.85rem !important;
        font-weight: 500 !important;
        color: {TEXT_SECONDARY} !important;
        padding-bottom: 0.6rem !important;
      }}
      button[data-baseweb="tab"][aria-selected="true"] {{
        color: {ACCENT} !important;
        font-weight: 600 !important;
      }}
      [data-testid="stDataFrame"] {{
        border: 1px solid {BORDER} !important;
        border-radius: 8px !important;
        overflow: hidden !important;
      }}

      /* Badges de statut */
      .badge {{
        display: inline-block;
        padding: 0.2rem 0.58rem;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 600;
        border: 1px solid transparent;
      }}
      .badge-pos {{ background: #EAF5F0; color: {POS_COLOR}; border-color: #BFE0D2; }}
      .badge-neg {{ background: #FBEFEF; color: {NEG_MUTED}; border-color: #EACACA; }}
      .badge-neu {{ background: {BG_SECONDARY}; color: {TEXT_SECONDARY}; border-color: {BORDER}; }}
      .badge-warn {{ background: #FDF5EA; color: {WARN_MUTED}; border-color: #EED4B0; }}

      .chip {{
        display: inline-block;
        background: {BG_SECONDARY};
        color: {TEXT_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: 6px;
        padding: 0.16rem 0.5rem;
        font-size: 0.76rem;
        margin: 0.15rem 0.25rem 0.15rem 0;
      }}
      .chip-neg {{ background: #FBEFEF; color: {NEG_MUTED}; border-color: #EACACA; }}
      .chip-pos {{ background: #EAF5F0; color: {POS_COLOR}; border-color: #BFE0D2; }}

      .inspector-quote {{
        font-size: 0.95rem;
        line-height: 1.6;
        color: {TEXT_PRIMARY};
        background: {BG_SECONDARY};
        border-left: 3px solid {ACCENT};
        padding: 0.9rem 1.15rem;
        border-radius: 0 8px 8px 0;
        margin: 0.6rem 0 1rem 0;
      }}
      .divider-line {{
        height: 1px;
        background: {BORDER};
        margin: 1.4rem 0;
      }}
      
      
      
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Helpers UI & Graphiques Plotly harmonisés
# ---------------------------------------------------------------------------
def _style_fig(fig: go.Figure, title: str = "", height: int = 360) -> go.Figure:
    """Applique la charte éditoriale (typographie, grille fine, marges) à chaque graphique."""
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Inter, sans-serif", size=13.5, color=TEXT_PRIMARY),
            x=0.0,
            xanchor="left",
            pad=dict(b=12),
        ),
        font=dict(family="Inter, sans-serif", size=12, color=TEXT_SECONDARY),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        height=height,
        margin=dict(l=20, r=20, t=54 if title else 28, b=36),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            font=dict(size=11.5, color=TEXT_SECONDARY),
            title=None,
        ),
        hoverlabel=dict(
            bgcolor=TEXT_PRIMARY,
            font_color="#FFFFFF",
            font_family="Inter, sans-serif",
            bordercolor=TEXT_PRIMARY,
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=BORDER,
        tickfont=dict(color=TEXT_SECONDARY, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=11.5),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E9EEF4",
        zeroline=False,
        linecolor="rgba(0,0,0,0)",
        tickfont=dict(color=TEXT_SECONDARY, size=11),
        title_font=dict(color=TEXT_SECONDARY, size=11.5),
    )
    return fig


def _render_kpi(col, label: str, value: str, meta: str = "", tone: str = "") -> None:
    cls = f"kpi-value {tone}".strip()
    col.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-label">{html.escape(label)}</div>
          <div class="{cls}">{html.escape(value)}</div>
          <div class="kpi-meta">{html.escape(meta)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_section_header(eyebrow: str, title: str, desc: str) -> None:
    st.markdown(
        f"""
        <div class="section-eyebrow">{html.escape(eyebrow)}</div>
        <h1 class="section-title">{html.escape(title)}</h1>
        <p class="section-desc">{html.escape(desc)}</p>
        """,
        unsafe_allow_html=True,
    )


def _render_topbar(filename: str | None = None, row_count: int | None = None) -> None:
    pill_html = ""
    if filename:
        info = f"{filename} · {row_count} avis uniques" if row_count is not None else filename
        pill_html = (
            f'<div class="file-pill"><span class="file-dot"></span>'
            f'{html.escape(info)}</div>'
        )
    st.markdown(
        f"""
        <div class="topbar">
          <div class="brand-wrap">
            <div class="brand-mark">F</div>
            <div>
              <div class="brand-title">FeedScope</div>
              <div class="brand-sub">Des retours clients aux décisions concrètes.</div>
            </div>
          </div>
          {pill_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _reset_import_upload() -> None:
    st.session_state["uploaded_df"] = None
    st.session_state["uploaded_name"] = None
    st.session_state["upload_error"] = None
    st.session_state["uploader_nonce"] += 1
    st.rerun()


def _apply_manual_suggestion(suggestion_key: str, input_key: str) -> None:
    suggestion = st.session_state[suggestion_key]
    if suggestion != "— Choisir une suggestion —":
        st.session_state[input_key] = suggestion


def _render_manual_review_form(df_raw: pd.DataFrame | None, key_prefix: str) -> None:
    st.session_state.setdefault("manual_review_nonce", 0)
    form_key = f"{key_prefix}_{st.session_state['manual_review_nonce']}"
    product_key = f"{form_key}_product"
    channel_key = f"{form_key}_channel"

    product_suggestions = (
        sorted(
            {
                str(value).strip()
                for value in df_raw["produit"].dropna()
                if str(value).strip()
            }
        )
        if df_raw is not None and "produit" in df_raw.columns
        else []
    )
    channel_suggestions = (
        sorted(
            {
                str(value).strip()
                for value in df_raw["canal"].dropna()
                if str(value).strip()
            }
        )
        if df_raw is not None and "canal" in df_raw.columns
        else []
    )

    if product_suggestions:
        product_suggestion_key = f"{form_key}_product_suggestion"
        st.selectbox(
            "Suggestions de produits du fichier",
            ["— Choisir une suggestion —", *product_suggestions],
            key=product_suggestion_key,
            on_change=_apply_manual_suggestion,
            args=(product_suggestion_key, product_key),
        )
    if channel_suggestions:
        channel_suggestion_key = f"{form_key}_channel_suggestion"
        st.selectbox(
            "Suggestions de canaux du fichier",
            ["— Choisir une suggestion —", *channel_suggestions],
            key=channel_suggestion_key,
            on_change=_apply_manual_suggestion,
            args=(channel_suggestion_key, channel_key),
        )

    with st.form(form_key):
        first_row, second_row = st.columns(2)
        product = first_row.text_input(
            "Produit",
            placeholder="Ex. Casque Audio X200",
            key=product_key,
        )
        channel = second_row.text_input(
            "Canal de collecte",
            placeholder="Ex. Web, Application Mobile, E-mail",
            key=channel_key,
        )

        date_col, rating_col, id_col = st.columns(3)
        review_date = date_col.date_input(
            "Date de l'avis",
            value=date.today(),
            key=f"{form_key}_date",
        )
        rating_label = rating_col.selectbox(
            "Note (facultative)",
            ["Sans note", "1/5", "2/5", "3/5", "4/5", "5/5"],
            key=f"{form_key}_rating",
        )
        review_id = id_col.text_input(
            "ID avis (facultatif)",
            help="Un identifiant unique sera créé si ce champ reste vide.",
            key=f"{form_key}_id",
        )
        comment = st.text_area(
            "Commentaire client",
            placeholder="Saisissez le commentaire à analyser...",
            height=130,
            key=f"{form_key}_comment",
        )
        submitted = st.form_submit_button(
            "Ajouter et analyser cet avis",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        rating = None if rating_label == "Sans note" else int(rating_label[0])
        try:
            updated_df, generated_id = append_manual_review(
                df_raw,
                comment=comment,
                product=product,
                channel=channel,
                review_date=review_date,
                rating=rating,
                review_id=review_id,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state["uploaded_df"] = updated_df
            if not st.session_state.get("uploaded_name"):
                st.session_state["uploaded_name"] = "Saisie manuelle"
            st.session_state["manual_review_added_id"] = generated_id
            st.session_state["manual_review_nonce"] += 1
            st.session_state["pending_main_page"] = "Ajouter un avis"
            st.rerun()


# ---------------------------------------------------------------------------
# État de session — Aucune donnée fictive générée ni préchargée
# ---------------------------------------------------------------------------
if "uploaded_df" not in st.session_state:
    st.session_state["uploaded_df"] = None
if "uploaded_name" not in st.session_state:
    st.session_state["uploaded_name"] = None
if "upload_error" not in st.session_state:
    st.session_state["upload_error"] = None
st.session_state.setdefault("uploader_nonce", 0)

# ---------------------------------------------------------------------------
# ÉCRAN 0 : STUDIO D'IMPORTATION (quand aucun fichier n'est chargé)
# ---------------------------------------------------------------------------
if st.session_state["uploaded_df"] is None:
    _render_topbar()

    st.markdown(
        """
        <div class="hero-wrap">
          <h1 class="hero-title">Tous vos avis, au même endroit.</h1>
          <p class="hero-sub">
            Centralisez les retours clients, identifiez les problèmes récurrents et suivez leur évolution.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([0.2, 3.6, 0.2])
    with center_col:
        st.markdown(
            """
            <div class="import-head">
              <div class="import-title">Importer les avis</div>
              <p class="import-desc">Ajoutez un fichier contenant vos retours clients pour commencer l'analyse.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Importer un fichier de retours clients",
            type=["csv", "xlsx", "xls"],
            label_visibility="collapsed",
            key=f"feedback_uploader_{st.session_state['uploader_nonce']}",
        )
        if uploaded is None and st.session_state["upload_error"] is not None:
            st.session_state["upload_error"] = None

        if uploaded is not None:
            if st.session_state["upload_error"] is None:
                try:
                    parsed_df = load_uploaded_feedback_file(uploaded.getvalue(), uploaded.name)
                    st.session_state["uploaded_df"] = parsed_df
                    st.session_state["uploaded_name"] = uploaded.name
                    st.rerun()
                except Exception as exc:
                    st.session_state["upload_error"] = (
                        f"Impossible de lire ce fichier : {exc}"
                    )

        if st.session_state["upload_error"] is not None:
            st.markdown(
                """
                <style>
                  [data-testid="stFileUploaderDropzone"]
                  [data-testid="stBaseButton-borderlessIcon"] {
                    display: none !important;
                  }
                </style>
                """,
                unsafe_allow_html=True,
            )
            st.error(st.session_state["upload_error"])
            if st.button("Effacer le fichier et réessayer"):
                _reset_import_upload()

        if uploaded is None and st.session_state["upload_error"] is None:
            req_left, req_center, req_right = st.columns(3, gap="medium")

            req_left.markdown(
                """
                <div class="req-card req-card--req">
                  <span class="req-tag req-tag-req">Obligatoire</span>
                  <div class="req-card-list">
                    <div class="req-column"><code>commentaire_brut</code><span class="req-format">texte libre</span></div>
                  </div>
                  <div class="req-card-note">Alias : commentaire, avis, texte, review</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            req_center.markdown(
                """
                <div class="req-card req-card--rec">
                  <span class="req-tag req-tag-rec">Recommandées</span>
                  <div class="req-card-list">
                    <div class="req-column"><code>produit</code><span class="req-format">nom</span></div>
                    <div class="req-column"><code>canal</code><span class="req-format">source</span></div>
                    <div class="req-column"><code>date</code><span class="req-format">YYYY-MM-DD</span></div>
                  </div>
                  <div class="req-card-note">Comparaisons &amp; suivi par période</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            req_right.markdown(
                """
                <div class="req-card req-card--opt">
                  <span class="req-tag req-tag-opt">Optionnelle</span>
                  <div class="req-card-list">
                    <div class="req-column"><code>note</code><span class="req-format">(1–5)</span></div>
                    <div class="req-column"><code>id_avis</code><span class="req-format">identifiant</span></div>
                  </div>
                  <div class="req-card-note">Sans note : avis toujours analysable</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div style="height: 1.25rem;"></div>', unsafe_allow_html=True)
            _, tpl_col, _ = st.columns([0.8, 1.9, 0.8])
            tpl_col.download_button(
                "Télécharger un modèle CSV vide",
                data=build_blank_csv_template(),
                file_name="modele_avis_clients.csv",
                mime="text/csv",
                use_container_width=True,
            )

        with st.expander("Ou saisir un avis manuellement", expanded=False):
            st.caption(
                "Ajoutez un retour sans importer de fichier. Il sera analysé avec le même pipeline."
            )
            _render_manual_review_form(None, "manual_review_landing")

    st.markdown(
        """
        <div class="overview-section">
          <div class="overview-head">
            <h2 class="overview-title">Ce que fait FeedScope</h2>
            <p class="overview-sub">
              À partir de votre fichier d'avis clients, l'application automatise le nettoyage,
              l'analyse de sentiment, la détection d'incohérences et le reporting décisionnel.
            </p>
          </div>
          <div class="uc-grid">
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M7 12h10"/><path d="M10 18h4"/></svg>
              </div>
              <div class="uc-title">Nettoyage &amp; déduplication</div>
            <p class="uc-desc">Des commentaires propres, sans doublons cachés.</p>
            <span class="uc-badge">Bruit → données propres</span>
            </div>
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><line x1="9" y1="9" x2="9.01" y2="9"/><line x1="15" y1="9" x2="15.01" y2="9"/></svg>
              </div>
            <div class="uc-title">Analyse de sentiment</div>
            <p class="uc-desc">Une polarité claire : positif, neutre ou négatif.</p>
            <span class="uc-badge">Texte → émotion</span>
            </div>
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.59 13.41 11 3H4v7l9.59 9.59a2 2 0 0 0 2.82 0l4.18-4.18a2 2 0 0 0 0-2.82Z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg>
              </div>
              <div class="uc-title">Classification des motifs</div>
            <p class="uc-desc">Chaque retour relié à son thème principal.</p>
            <span class="uc-badge">Avis → motifs</span>
            </div>
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
              </div>
              <div class="uc-title">Détection d'incohérences</div>
            <p class="uc-desc">Les écarts entre note et commentaire sont signalés.</p>
            <span class="uc-badge">Écart → alerte</span>
            </div>
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
              </div>
              <div class="uc-title">Priorisation déterministe</div>
            <p class="uc-desc">Les urgences sont classées avec une règle stable.</p>
            <span class="uc-badge">Liste → priorité</span>
            </div>
            <div class="uc-card">
              <div class="uc-icon">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-3 3"/></svg>
              </div>
              <div class="uc-title">Comparaisons, exports &amp; alertes</div>
            <p class="uc-desc">Comparez, exportez et suivez les tendances clés.</p>
            <span class="uc-badge">Données → décisions</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.stop()


# ---------------------------------------------------------------------------
# APPLICATION PRINCIPALE (après importation d'un fichier)
# ---------------------------------------------------------------------------
df_raw_uploaded: pd.DataFrame = st.session_state["uploaded_df"]
filename_uploaded: str = st.session_state["uploaded_name"]

# Valeurs par défaut des paramètres de calcul
w_neg = st.session_state.get("w_neg", float(DEFAULT_WEIGHT_NEGATIVITY))
w_age = st.session_state.get("w_age", float(DEFAULT_WEIGHT_AGE))
w_rec = st.session_state.get("w_rec", float(DEFAULT_WEIGHT_RECURRENCE))
period_label = st.session_state.get("period_label", "Mensuelle")
period_freq = "M" if period_label == "Mensuelle" else "W"

outputs = run_pipeline(
    df_raw=df_raw_uploaded,
    reference_date=DEFAULT_REFERENCE_DATE,
    weight_negativity=w_neg,
    weight_age=w_age,
    weight_recurrence=w_rec,
    period_freq=period_freq,
    persist_files=True,
)
df_all = outputs.df_analyzed
df_dup = outputs.df_duplicates
rep = outputs.cleaning_report

# En-tête + Navigation horizontale
_render_topbar(filename=filename_uploaded, row_count=rep.nb_uniques)

pending_page = st.session_state.pop("pending_main_page", None)
if pending_page is not None:
    st.session_state["main_page"] = pending_page

nav_col, action_col = st.columns([4.2, 1.0])
with nav_col:
    page = st.radio(
        "Navigation",
        [
            "Aperçu",
            "Comparaisons",
            "Priorités",
            "Ajouter un avis",
            "Qualité & Exports",
        ],
        horizontal=True,
        label_visibility="collapsed",
        key="main_page",
    )
with action_col:
    if st.button("Changer de fichier", use_container_width=True):
        _reset_import_upload()

# Barre discrète de filtres & réglages
df_view = df_all.copy()
if page in {"Aperçu", "Comparaisons", "Priorités"}:
    with st.expander("Filtres & pondérations de priorité", expanded=False):
        f1, f2, f3, f4 = st.columns(4)
        sel_prod = f1.multiselect("Produits", sorted(df_all["produit"].unique().tolist()))
        sel_chan = f2.multiselect("Canaux", sorted(df_all["canal"].unique().tolist()))
        sel_sent = f3.multiselect("Sentiments", ["Positif", "Neutre", "Négatif"])
        sel_topic = f4.multiselect("Thème principal", TOPICS + [NO_TOPIC_LABEL])

        if sel_prod:
            df_view = df_view[df_view["produit"].isin(sel_prod)]
        if sel_chan:
            df_view = df_view[df_view["canal"].isin(sel_chan)]
        if sel_sent:
            df_view = df_view[df_view["sentiment"].isin(sel_sent)]
        if sel_topic:
            df_view = df_view[df_view["theme_principal"].isin(sel_topic)]

        valid_dates = pd.to_datetime(df_all["date"], errors="coerce").dropna()
        s1, s2, s3, s4, s5 = st.columns([1.2, 1, 1, 1, 1.1])
        if not valid_dates.empty:
            d_min, d_max = valid_dates.min().date(), valid_dates.max().date()
            chosen_dates = s1.date_input("Période", value=(d_min, d_max), min_value=d_min, max_value=d_max)
            if isinstance(chosen_dates, tuple) and len(chosen_dates) == 2:
                df_view = df_view[
                    (df_view["date"] >= chosen_dates[0].isoformat())
                    & (df_view["date"] <= chosen_dates[1].isoformat())
                ]
        new_w_neg = s2.slider("Négativité", 0.0, 1.0, float(w_neg), 0.05)
        new_w_age = s3.slider("Ancienneté", 0.0, 1.0, float(w_age), 0.05)
        new_w_rec = s4.slider("Récurrence", 0.0, 1.0, float(w_rec), 0.05)
        new_period = s5.selectbox(
            "Granularité",
            ["Mensuelle", "Hebdomadaire"],
            index=0 if period_label == "Mensuelle" else 1,
        )
        if (new_w_neg, new_w_age, new_w_rec, new_period) != (w_neg, w_age, w_rec, period_label):
            st.session_state["w_neg"] = new_w_neg
            st.session_state["w_age"] = new_w_age
            st.session_state["w_rec"] = new_w_rec
            st.session_state["period_label"] = new_period
            st.rerun()

st.write("")

# ---------------------------------------------------------------------------
# PAGE 1 : APERÇU EXÉCUTIF
# ---------------------------------------------------------------------------
if page == "Aperçu":
    _render_section_header(
        "Vue exécutive",
        "Synthèse des retours clients",
        "Lecture claire du ressenti lexical, des motifs récurrents, des contradictions note/texte et de la trajectoire dans le temps.",
    )

    n_total = len(df_view)
    n_pos = int((df_view["sentiment"] == "Positif").sum())
    n_neu = int((df_view["sentiment"] == "Neutre").sum())
    n_neg = int((df_view["sentiment"] == "Négatif").sum())
    n_inc = int(df_view["est_incoherent"].sum())
    n_crit = int((df_view["niveau_priorite"] == "Critique").sum())
    n_nonote = int(df_view["note"].isna().sum())
    note_avg = f"{df_view['note'].mean():.2f}" if df_view["note"].notna().any() else "—"

    k1, k2, k3, k4, k5 = st.columns(5)
    _render_kpi(k1, "Avis uniques", f"{n_total}", f"{rep.nb_doublons_supprimes} doublons écartés")
    _render_kpi(k2, "Note moyenne", f"{note_avg} / 5" if note_avg != "—" else "—", f"{n_nonote} sans note conservé(s)")
    _render_kpi(
        k3,
        "Part positive",
        f"{(100 * n_pos / max(1, n_total)):.1f}%",
        f"{n_pos} pos · {n_neu} neu · {n_neg} nég",
        tone="kpi-accent",
    )
    _render_kpi(
        k4,
        "Incohérences",
        f"{n_inc}",
        "Écarts note vs texte",
        tone="kpi-alert" if n_inc > 0 else "",
    )
    _render_kpi(
        k5,
        "Priorité critique",
        f"{n_crit}",
        "Score ≥ 70 / 100",
        tone="kpi-alert" if n_crit > 0 else "",
    )

    st.write("")
    if df_view.empty:
        st.info("Aucun avis ne correspond aux filtres sélectionnés.")
    else:
        top_prod_df = compare_by_dimension(df_view, "produit")
        worst_prod = top_prod_df.iloc[0]["produit"] if not top_prod_df.empty else "—"
        worst_rate = top_prod_df.iloc[0]["taux_negatif_%"] if not top_prod_df.empty else 0.0
        st.markdown(
            f"""
            <div class="insight-strip">
              <strong>Point d'attention principal :</strong> <em>{html.escape(str(worst_prod))}</em> concentre
              le taux d'insatisfaction le plus élevé (<strong>{worst_rate:.1f}%</strong> d'avis négatifs).
              <strong>{n_inc}</strong> incohérence(s) entre note et texte ont été détectées et remontées dans la file prioritaire.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_l, col_r = st.columns([1.0, 1.35])
        with col_l:
            sent_df = (
                df_view["sentiment"]
                .value_counts()
                .reindex(["Positif", "Neutre", "Négatif"], fill_value=0)
                .reset_index()
            )
            sent_df.columns = ["Sentiment", "Effectif"]
            fig_donut = px.pie(
                sent_df,
                names="Sentiment",
                values="Effectif",
                hole=0.62,
                color="Sentiment",
                color_discrete_map=SENTIMENT_COLORS,
            )
            fig_donut.update_traces(
                textinfo="percent",
                textfont=dict(family="Inter, sans-serif", size=12, color="#FFFFFF"),
                marker=dict(line=dict(color=SURFACE, width=3)),
            )
            fig_donut.add_annotation(
                text=f"<b>{n_total}</b><br><span style='font-size:11px;color:{TEXT_SECONDARY}'>avis</span>",
                showarrow=False,
                font=dict(family="Inter, sans-serif", size=22, color=TEXT_PRIMARY),
            )
            st.plotly_chart(_style_fig(fig_donut, "Répartition des sentiments", height=350), use_container_width=True)

        with col_r:
            topic_sent = (
                df_view.groupby(["theme_principal", "sentiment"])
                .size()
                .reset_index(name="Effectif")
            )
            fig_topics = px.bar(
                topic_sent,
                x="theme_principal",
                y="Effectif",
                color="sentiment",
                color_discrete_map=SENTIMENT_COLORS,
                barmode="stack",
                category_orders={"theme_principal": TOPICS + [NO_TOPIC_LABEL]},
                labels={"theme_principal": "", "Effectif": "Avis"},
            )
            fig_topics.update_traces(marker_line_width=0)
            fig_topics.update_layout(bargap=0.38)
            st.plotly_chart(
                _style_fig(fig_topics, "Distribution par motif (incluant « Sans thème »)", height=350),
                use_container_width=True,
            )

        df_p = build_period_summary(df_view, freq=period_freq)
        if not df_p.empty:
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Bar(
                    x=df_p["periode"],
                    y=df_p["effectif"],
                    name="Volume d'avis",
                    marker_color=BG_SECONDARY,
                    marker_line_color=BORDER,
                    marker_line_width=1,
                    yaxis="y",
                )
            )
            fig_trend.add_trace(
                go.Scatter(
                    x=df_p["periode"],
                    y=df_p["score_sentiment_moyen"],
                    name="Score sentiment moyen",
                    mode="lines+markers",
                    line=dict(color=ACCENT, width=2.8, shape="spline"),
                    marker=dict(size=7, color=ACCENT, line=dict(color=SURFACE, width=2)),
                    yaxis="y2",
                )
            )
            fig_trend.update_layout(
                yaxis=dict(title="Effectif", showgrid=True, gridcolor="#E9EEF4"),
                yaxis2=dict(
                    title="Score [-1, +1]",
                    overlaying="y",
                    side="right",
                    range=[-1, 1],
                    showgrid=False,
                    tickfont=dict(color=ACCENT, size=11),
                    title_font=dict(color=ACCENT, size=11.5),
                ),
                bargap=0.52,
            )
            st.plotly_chart(
                _style_fig(fig_trend, f"Trajectoire {period_label.lower()} — volume & sentiment", height=360),
                use_container_width=True,
            )

        st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-eyebrow">Action immédiate</div>'
            '<h3 style="margin:0 0 0.9rem 0;font-size:1.15rem;">Cinq avis les plus prioritaires</h3>',
            unsafe_allow_html=True,
        )
        preview_cols = [
            "rang_priorite",
            "id_avis",
            "date",
            "produit",
            "note",
            "sentiment",
            "theme_principal",
            "statut_coherence",
            "score_priorite",
            "niveau_priorite",
        ]
        st.dataframe(df_view.head(5)[preview_cols], use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# PAGE 2 : COMPARAISONS PRODUITS & CANAUX
# ---------------------------------------------------------------------------
elif page == "Comparaisons":
    _render_section_header(
        "Comparaison",
        "Produits & Canaux avec effectifs",
        "Évaluation équilibrée croisant volume d'avis (effectif n), note moyenne, polarité textuelle et récurrence des problèmes.",
    )

    if df_view.empty:
        st.info("Aucun avis ne correspond aux filtres sélectionnés.")
    else:
        df_prod = compare_by_dimension(df_view, "produit")
        df_chan = compare_by_dimension(df_view, "canal")
        mat_counts, mat_neg = build_product_channel_matrix(df_view)

        tab_p, tab_c, tab_x = st.tabs(["Par produit", "Par canal", "Matrice Produit × Canal"])

        with tab_p:
            c1, c2 = st.columns(2)
            fig_pn = px.bar(
                df_prod.sort_values("taux_negatif_%", ascending=True),
                x="taux_negatif_%",
                y="produit",
                orientation="h",
                text="effectif_total",
                color="taux_negatif_%",
                color_continuous_scale=[[0.0, "#93C5FD"], [0.55, WARN_MUTED], [1.0, NEG_MUTED]],
                labels={"taux_negatif_%": "% négatif", "produit": ""},
            )
            fig_pn.update_traces(texttemplate="n = %{text}", textposition="outside")
            fig_pn.update_layout(coloraxis_showscale=False, bargap=0.35)
            c1.plotly_chart(_style_fig(fig_pn, "Taux négatif par produit (avec effectif)", height=360), use_container_width=True)

            fig_ps = px.bar(
                df_prod,
                x="produit",
                y=["nb_positif", "nb_neutre", "nb_negatif"],
                labels={"value": "Effectif", "variable": "", "produit": ""},
                color_discrete_map={
                    "nb_positif": POS_COLOR,
                    "nb_neutre": NEU_MUTED,
                    "nb_negatif": NEG_MUTED,
                },
            )
            fig_ps.for_each_trace(
                lambda t: t.update(
                    name={"nb_positif": "Positif", "nb_neutre": "Neutre", "nb_negatif": "Négatif"}.get(t.name, t.name)
                )
            )
            fig_ps.update_layout(bargap=0.38)
            c2.plotly_chart(_style_fig(fig_ps, "Volume par sentiment et par produit", height=360), use_container_width=True)

            st.dataframe(df_prod, use_container_width=True, hide_index=True)

        with tab_c:
            c1, c2 = st.columns(2)
            fig_ce = px.bar(
                df_chan,
                x="canal",
                y="effectif_total",
                text="effectif_total",
                color="taux_negatif_%",
                color_continuous_scale=[[0.0, "#93C5FD"], [0.55, WARN_MUTED], [1.0, NEG_MUTED]],
                labels={"canal": "", "effectif_total": "Effectif"},
            )
            fig_ce.update_traces(textposition="outside")
            fig_ce.update_layout(coloraxis_showscale=False, bargap=0.42)
            c1.plotly_chart(_style_fig(fig_ce, "Effectif collecté par canal", height=360), use_container_width=True)

            fig_cs = px.bar(
                df_chan,
                x="canal",
                y="score_sentiment_moyen",
                text="effectif_total",
                color="score_sentiment_moyen",
                color_continuous_scale=[[0.0, NEG_MUTED], [0.5, "#CBD5E1"], [1.0, POS_COLOR]],
                range_color=[-1, 1],
                labels={"canal": "", "score_sentiment_moyen": "Score moyen"},
            )
            fig_cs.update_traces(texttemplate="n = %{text}", textposition="outside")
            fig_cs.update_layout(coloraxis_showscale=False, bargap=0.42)
            c2.plotly_chart(_style_fig(fig_cs, "Sentiment moyen par canal", height=360), use_container_width=True)

            if df_chan["alerte_petit_effectif"].any():
                st.markdown(
                    '<div class="insight-strip"><strong>Prudence statistique :</strong> certains canaux '
                    'présentent un effectif réduit (n &lt; 15) ; leurs proportions doivent être lues avec recul.</div>',
                    unsafe_allow_html=True,
                )
            st.dataframe(df_chan, use_container_width=True, hide_index=True)

        with tab_x:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown('<h4 style="margin:0 0 0.6rem 0;">Effectifs croisés</h4>', unsafe_allow_html=True)
                st.dataframe(mat_counts, use_container_width=True)
            with c2:
                fig_hm = px.imshow(
                    mat_neg,
                    text_auto=True,
                    aspect="auto",
                    color_continuous_scale=[[0.0, "#EFF4FC"], [0.5, "#CBD5E1"], [1.0, NEG_MUTED]],
                    labels=dict(x="", y="", color="% négatif"),
                )
                st.plotly_chart(_style_fig(fig_hm, "% d'avis négatifs — Produit × Canal", height=360), use_container_width=True)

# ---------------------------------------------------------------------------
# PAGE 3 : PRIORITÉS & INCOHÉRENCES
# ---------------------------------------------------------------------------
elif page == "Priorités":
    _render_section_header(
        "File d'action",
        "Priorités & Incohérences",
        "Classement déterministe combinant négativité, ancienneté et récurrence produit × motif.",
    )

    st.markdown(
        """
        <div class="insight-strip">
          <strong>Règle stable en cas d'égalité :</strong>
          score de priorité décroissant → incohérence détectée en premier → négativité décroissante →
          ancienneté décroissante → identifiant d'avis croissant.
        </div>
        """,
        unsafe_allow_html=True,
    )

    display_cols = [
        "rang_priorite",
        "id_avis",
        "date",
        "produit",
        "canal",
        "note",
        "sentiment",
        "score_sentiment",
        "theme_principal",
        "statut_coherence",
        "negativite_score",
        "anciennete_jours",
        "recurrence_nb",
        "score_priorite",
        "niveau_priorite",
        "commentaire_brut",
    ]

    t_all, t_inc, t_nonote, t_notopic = st.tabs(
        [
            f"Tous ({len(df_view)})",
            f"Incohérences ({int(df_view['est_incoherent'].sum())})",
            f"Sans note ({int(df_view['note'].isna().sum())})",
            f"Sans thème ({int((df_view['theme_principal'] == NO_TOPIC_LABEL).sum())})",
        ]
    )
    with t_all:
        st.dataframe(df_view[display_cols], use_container_width=True, hide_index=True)
    with t_inc:
        inc_df = df_view[df_view["est_incoherent"]]
        if inc_df.empty:
            st.info("Aucune incohérence dans la sélection courante.")
        else:
            st.dataframe(inc_df[display_cols], use_container_width=True, hide_index=True)
    with t_nonote:
        nn_df = df_view[df_view["note"].isna()]
        if nn_df.empty:
            st.info("Aucun avis sans note dans la sélection courante.")
        else:
            st.dataframe(nn_df[display_cols], use_container_width=True, hide_index=True)
    with t_notopic:
        nt_df = df_view[df_view["theme_principal"] == NO_TOPIC_LABEL]
        if nt_df.empty:
            st.info("Aucun avis sans thème reconnu dans la sélection courante.")
        else:
            st.dataframe(nt_df[display_cols], use_container_width=True, hide_index=True)

    if not df_view.empty:
        st.markdown('<div class="divider-line"></div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-eyebrow">Explicabilité</div>'
            '<h3 style="margin:0 0 0.7rem 0;font-size:1.2rem;">Inspecteur détaillé d\'un avis</h3>',
            unsafe_allow_html=True,
        )
        selected_id = st.selectbox(
            "Sélectionner un avis",
            df_view["id_avis"].tolist(),
            format_func=lambda i: (
                f"{i}  ·  {df_view.loc[df_view['id_avis'] == i, 'produit'].iloc[0]}  "
                f"(priorité {df_view.loc[df_view['id_avis'] == i, 'score_priorite'].iloc[0]})"
            ),
            label_visibility="collapsed",
        )
        row = df_view[df_view["id_avis"] == selected_id].iloc[0]
        note_str = "Sans note" if pd.isna(row["note"]) else f"{int(row['note'])} / 5"

        sent_cls = (
            "badge-pos" if row["sentiment"] == "Positif"
            else "badge-neg" if row["sentiment"] == "Négatif"
            else "badge-neu"
        )
        coh_cls = "badge-neg" if bool(row["est_incoherent"]) else "badge-neu"

        pos_chips = "".join(
            f'<span class="chip chip-pos">+{html.escape(w.strip())}</span>'
            for w in str(row["mots_positifs"]).split(",") if w.strip()
        ) or '<span style="color:#64748B;font-size:0.8rem;">Aucun terme positif</span>'

        neg_chips = "".join(
            f'<span class="chip chip-neg">{html.escape(w.strip())}</span>'
            for w in str(row["mots_negatifs"]).split(",") if w.strip()
        ) or '<span style="color:#64748B;font-size:0.8rem;">Aucun terme négatif</span>'

        inv_text = str(row["expressions_inversees"]).strip()
        inv_html = f'<span class="chip">{html.escape(inv_text)}</span>' if inv_text else "—"

        st.markdown(
            f"""
            <div class="panel">
              <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;">
                <div>
                  <strong style="font-size:1.03rem;color:{NAVY};">
                    {html.escape(str(row['id_avis']))} — {html.escape(str(row['produit']))}
                  </strong>
                  <span style="color:{TEXT_SECONDARY};font-size:0.82rem;margin-left:0.5rem;">
                    {html.escape(str(row['canal']))} · {html.escape(str(row['date']))} · Note : {html.escape(note_str)}
                  </span>
                </div>
                <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                  <span class="badge {sent_cls}">{html.escape(str(row['sentiment']))} ({row['score_sentiment']})</span>
                  <span class="badge {coh_cls}">{html.escape(str(row['statut_coherence']))}</span>
                  <span class="badge badge-warn">Priorité {row['score_priorite']} · {html.escape(str(row['niveau_priorite']))}</span>
                </div>
              </div>
              <div class="inspector-quote">« {html.escape(str(row['commentaire_brut']))} »</div>
              <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;font-size:0.82rem;">
                <div>
                  <div class="kpi-label" style="margin-bottom:0.35rem;">Lexique positif</div>
                  {pos_chips}
                </div>
                <div>
                  <div class="kpi-label" style="margin-bottom:0.35rem;">Lexique négatif</div>
                  {neg_chips}
                </div>
                <div>
                  <div class="kpi-label" style="margin-bottom:0.35rem;">Composantes priorité</div>
                  <div style="color:{TEXT_PRIMARY};line-height:1.6;">
                    Négativité : <strong>{row['negativite_score']}</strong><br>
                    Ancienneté : <strong>{int(row['anciennete_jours'])} j</strong> ({row['anciennete_score']})<br>
                    Récurrence : <strong>{int(row['recurrence_nb'])} cas</strong> ({row['recurrence_score']})<br>
                    Thèmes : <strong>{html.escape(str(row['themes_detectes']))}</strong> · Inversions : {inv_html}
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------------------------
# PAGE 4 : AJOUTER UN AVIS
# ---------------------------------------------------------------------------
elif page == "Ajouter un avis":
    _render_section_header(
        "Saisie manuelle",
        "Ajouter un avis client",
        "Renseignez les informations du retour ; il sera ajouté au jeu de données et analysé comme les avis importés.",
    )

    if "manual_review_added_id" in st.session_state:
        added_id = st.session_state.pop("manual_review_added_id")
        if df_all["id_avis"].astype(str).eq(added_id).any():
            st.success(f"L'avis {added_id} a été ajouté et analysé.")
        else:
            st.warning(
                f"L'avis {added_id} a été ajouté, mais écarté de l'analyse comme doublon."
            )

    _render_manual_review_form(df_raw_uploaded, "manual_review_page")

# ---------------------------------------------------------------------------
# PAGE 5 : QUALITÉ, EXPORTS & E-MAILS
# ---------------------------------------------------------------------------
elif page == "Qualité & Exports":
    _render_section_header(
        "Audit & Diffusion",
        "Qualité des données, Exports & E-mails",
        "Traçabilité complète du nettoyage, exportations prêtes à partager et alertes e-mail automatisées.",
    )

    q1, q2, q3, q4 = st.columns(4)
    _render_kpi(q1, "Avis importés", f"{rep.nb_bruts}", filename_uploaded)
    _render_kpi(q2, "Doublons supprimés", f"{rep.nb_doublons_supprimes}", f"{rep.nb_doublons_exacts} exacts · {rep.nb_doublons_normalises} normalisés")
    _render_kpi(q3, "Avis uniques finaux", f"{rep.nb_uniques}", f"{rep.nb_notes_manquantes} sans note conservé(s)", tone="kpi-accent")
    _render_kpi(q4, "Sans thème", f"{int((df_all['theme_principal'] == NO_TOPIC_LABEL).sum())}", "Conservés intégralement")

    st.write("")
    tab_dup, tab_exp, tab_mail = st.tabs(
        ["Journal des doublons", "Exports & Tendances", "Automatisation E-mails"]
    )

    with tab_dup:
        if df_dup.empty:
            st.info("Aucun doublon détecté dans le fichier importé.")
        else:
            st.dataframe(df_dup, use_container_width=True, hide_index=True)

    with tab_exp:
        c1, c2, c3 = st.columns(3)
        cols_export = [c for c in PRIORITIZED_EXPORT_COLUMNS if c in df_all.columns]
        c1.download_button(
            "Liste priorisée (.csv)",
            data=df_all[cols_export].to_csv(sep=";", index=False).encode("utf-8-sig"),
            file_name="liste_priorisee.csv",
            mime="text/csv",
            use_container_width=True,
            type="primary",
        )
        c2.download_button(
            "Synthèse périodes (.csv)",
            data=outputs.df_periods.to_csv(sep=";", index=False).encode("utf-8-sig"),
            file_name="synthese_periodes.csv",
            mime="text/csv",
            use_container_width=True,
        )
        if c3.button("Générer pack complet (Excel + HTML)", use_container_width=True):
            paths = export_all_reports(outputs)
            st.success("Tous les rapports ont été enregistrés dans le dossier `exports/`.")
            st.dataframe(
                pd.DataFrame(
                    [{"Rapport": k, "Chemin": str(v)} for k, v in paths.items()]
                ),
                use_container_width=True,
                hide_index=True,
            )

        st.markdown('<h4 style="margin:1.3rem 0 0.6rem 0;">Aperçu — Évolutions par période</h4>', unsafe_allow_html=True)
        st.dataframe(outputs.df_periods, use_container_width=True, hide_index=True)

    with tab_mail:
        delivery_mode = st.radio(
            "Que voulez-vous faire ?",
            ["Enregistrer localement", "Envoyer via Gmail"],
            horizontal=True,
            key="email_delivery_mode",
        )
        send_email = delivery_mode == "Envoyer via Gmail"
        if send_email:
            st.caption(
                "Utilisez votre adresse Gmail et un mot de passe d'application Google. "
                "Le mot de passe sert uniquement à cette tentative et n'est pas enregistré dans les fichiers."
            )
        else:
            st.caption(
                "Les e-mails seront enregistrés dans `exports/emails_simules/` et prévisualisés ici, sans envoi."
            )

        st.session_state.setdefault("email_form_nonce", 0)
        form_key = f"email_action_{st.session_state['email_form_nonce']}"
        with st.form(form_key):
            recipient = ""
            sender_email = ""
            app_password = ""
            if send_email:
                recipient = st.text_input(
                    "Destinataire",
                    placeholder="destinataire@exemple.com",
                    key=f"{form_key}_recipient",
                )
                sender_email = st.text_input(
                    "Votre adresse Gmail (expéditeur)",
                    placeholder="votre.adresse@gmail.com",
                    key=f"{form_key}_sender",
                )
                app_password = st.text_input(
                    "Mot de passe d'application Google",
                    type="password",
                    key=f"{form_key}_password",
                )

            bc1, bc2 = st.columns(2)
            generate_alert = bc1.form_submit_button(
                "Générer l'alerte critique & incohérences",
                use_container_width=True,
                type="primary",
            )
            generate_digest = bc2.form_submit_button(
                "Générer la synthèse périodique (+ CSV)",
                use_container_width=True,
            )

        if generate_alert or generate_digest:
            if send_email and not recipient.strip():
                st.session_state["email_action_result"] = {
                    "status": "Saisissez l'adresse e-mail du destinataire.",
                    "sent": False,
                    "send_requested": send_email,
                    "filename": None,
                    "html_body": None,
                }
            elif send_email and (not sender_email.strip() or not app_password):
                st.session_state["email_action_result"] = {
                    "status": "Saisissez votre adresse Gmail et votre mot de passe d'application.",
                    "sent": False,
                    "send_requested": True,
                    "filename": None,
                    "html_body": None,
                }
            elif generate_alert:
                alert_args = {
                    "recipient": recipient.strip() if send_email else "",
                    "send_smtp": send_email,
                }
                if send_email:
                    alert_args.update(
                        sender=sender_email.strip(),
                        smtp_host="smtp.gmail.com",
                        smtp_port=587,
                        smtp_user=sender_email.strip(),
                        smtp_password=app_password,
                        save_local=False,
                    )
                alert = generate_critical_alert_email(df_all, **alert_args)
                st.session_state["email_action_result"] = {
                    "status": alert["status"],
                    "sent": alert["sent"],
                    "send_requested": send_email,
                    "filename": alert["eml_path"].name if alert["eml_path"] else None,
                    "html_body": alert["html_body"],
                }
            else:
                paths = export_all_reports(outputs)
                digest_args = {
                    "attachments": [
                        paths["liste_priorisee_csv"],
                        paths["synthese_periodes_csv"],
                    ],
                    "recipient": recipient.strip() if send_email else "",
                    "send_smtp": send_email,
                }
                if send_email:
                    digest_args.update(
                        sender=sender_email.strip(),
                        smtp_host="smtp.gmail.com",
                        smtp_port=587,
                        smtp_user=sender_email.strip(),
                        smtp_password=app_password,
                        save_local=False,
                    )
                digest = generate_periodic_digest_email(
                    df_all,
                    outputs.df_periods,
                    **digest_args,
                )
                st.session_state["email_action_result"] = {
                    "status": digest["status"],
                    "sent": digest["sent"],
                    "send_requested": send_email,
                    "filename": digest["eml_path"].name if digest["eml_path"] else None,
                    "html_body": digest["html_body"],
                }

            st.session_state["email_form_nonce"] += 1
            st.rerun()

        email_result = st.session_state.get("email_action_result")
        if email_result:
            if email_result["sent"]:
                st.success(email_result["status"])
            elif email_result["send_requested"]:
                st.error(email_result["status"])
            else:
                st.info(
                    f"{email_result['status']} · Fichier : `{email_result['filename']}`"
                )
            if email_result["html_body"]:
                components.html(email_result["html_body"], height=390, scrolling=True)