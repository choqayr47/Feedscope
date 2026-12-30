"""Comparaisons produits/canaux, synthèses périodiques et exports (Exigence 4)."""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd

from src.config import (
    CSV_ENCODING,
    CSV_SEPARATOR,
    EXCEL_REPORT_PATH,
    HTML_REPORT_PATH,
    LOW_SAMPLE_WARNING_THRESHOLD,
    PERIOD_SUMMARY_EXPORT_PATH,
    PRIORITIZED_EXPORT_PATH,
    ensure_directories,
)


def _top_negative_topic(group: pd.DataFrame) -> str:
    neg = group[group["sentiment"] == "Négatif"]
    if neg.empty:
        return "Aucun"
    counts = neg["theme_principal"].value_counts()
    # Tie-break alphabétique stable
    best_count = counts.max()
    tied = sorted(counts[counts == best_count].index.tolist())
    return tied[0]


def compare_by_dimension(df: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """Compare les performances et les effectifs par `produit` ou par `canal`."""
    total_all = max(1, len(df))
    rows: list[dict] = []

    for key, group in df.groupby(dimension, sort=True):
        n_total = len(group)
        n_with_note = int(group["note"].notna().sum())
        n_missing_note = int(group["note"].isna().sum())
        note_mean = round(float(group["note"].mean()), 2) if n_with_note > 0 else None
        sent_mean = round(float(group["score_sentiment"].mean()), 3)

        n_pos = int((group["sentiment"] == "Positif").sum())
        n_neu = int((group["sentiment"] == "Neutre").sum())
        n_neg = int((group["sentiment"] == "Négatif").sum())
        n_inc = int(group["est_incoherent"].sum())
        n_crit = int((group["niveau_priorite"] == "Critique").sum())

        rows.append(
            {
                dimension: key,
                "effectif_total": n_total,
                "part_total_%": round(100.0 * n_total / total_all, 1),
                "nb_avec_note": n_with_note,
                "nb_sans_note": n_missing_note,
                "note_moyenne": note_mean,
                "score_sentiment_moyen": sent_mean,
                "nb_positif": n_pos,
                "nb_neutre": n_neu,
                "nb_negatif": n_neg,
                "taux_positif_%": round(100.0 * n_pos / n_total, 1),
                "taux_negatif_%": round(100.0 * n_neg / n_total, 1),
                "nb_incoherences": n_inc,
                "nb_critiques": n_crit,
                "theme_negatif_dominant": _top_negative_topic(group),
                "priorite_moyenne": round(float(group["score_priorite"].mean()), 2),
                "alerte_petit_effectif": n_total < LOW_SAMPLE_WARNING_THRESHOLD,
            }
        )

    result = pd.DataFrame(rows)
    if not result.empty:
        result = result.sort_values(
            by=["taux_negatif_%", "effectif_total", dimension],
            ascending=[False, False, True],
            kind="mergesort",
        ).reset_index(drop=True)
    return result


def build_product_channel_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Construit deux matrices croisées Produit × Canal : effectifs et % d'avis négatifs."""
    counts = pd.crosstab(df["produit"], df["canal"], margins=True, margins_name="Total")
    neg_flag = (df["sentiment"] == "Négatif").astype(float) * 100.0
    neg_rate = (
        df.assign(_neg_pct=neg_flag)
        .pivot_table(index="produit", columns="canal", values="_neg_pct", aggfunc="mean")
        .round(1)
        .fillna(0.0)
    )
    return counts, neg_rate


def build_period_summary(df: pd.DataFrame, freq: str = "M") -> pd.DataFrame:
    """Produit une synthèse des évolutions par période ('M' = mois, 'W' = semaine)."""
    work = df.copy()
    dt = pd.to_datetime(work["date"], errors="coerce")
    work = work.loc[dt.notna()].copy()
    dt = dt.loc[dt.notna()]

    if freq == "W":
        work["periode"] = dt.dt.to_period("W").apply(lambda p: p.start_time.strftime("%Y-%m-%d"))
    else:
        work["periode"] = dt.dt.to_period("M").astype(str)

    rows: list[dict] = []
    for periode, group in work.groupby("periode", sort=True):
        n_total = len(group)
        n_with_note = int(group["note"].notna().sum())
        n_pos = int((group["sentiment"] == "Positif").sum())
        n_neu = int((group["sentiment"] == "Neutre").sum())
        n_neg = int((group["sentiment"] == "Négatif").sum())

        rows.append(
            {
                "periode": periode,
                "effectif": n_total,
                "note_moyenne": round(float(group["note"].mean()), 2) if n_with_note > 0 else None,
                "score_sentiment_moyen": round(float(group["score_sentiment"].mean()), 3),
                "nb_positif": n_pos,
                "nb_neutre": n_neu,
                "nb_negatif": n_neg,
                "taux_positif_%": round(100.0 * n_pos / n_total, 1),
                "taux_neutre_%": round(100.0 * n_neu / n_total, 1),
                "taux_negatif_%": round(100.0 * n_neg / n_total, 1),
                "nb_incoherences": int(group["est_incoherent"].sum()),
                "nb_sans_note": int(group["note"].isna().sum()),
                "priorite_moyenne": round(float(group["score_priorite"].mean()), 2),
                "theme_negatif_dominant": _top_negative_topic(group),
            }
        )

    summary = pd.DataFrame(rows)
    if not summary.empty:
        summary["delta_sentiment"] = summary["score_sentiment_moyen"].diff().round(3)
        summary["delta_note"] = pd.to_numeric(summary["note_moyenne"], errors="coerce").diff().round(2)
        summary["delta_taux_negatif_pts"] = summary["taux_negatif_%"].diff().round(1)
    return summary


PRIORITIZED_EXPORT_COLUMNS: list[str] = [
    "rang_priorite",
    "id_avis",
    "date",
    "produit",
    "canal",
    "note",
    "note_manquante",
    "sentiment",
    "score_sentiment",
    "theme_principal",
    "themes_detectes",
    "est_incoherent",
    "statut_coherence",
    "negativite_score",
    "anciennete_jours",
    "recurrence_nb",
    "recurrence_score",
    "score_priorite",
    "niveau_priorite",
    "mots_positifs",
    "mots_negatifs",
    "expressions_inversees",
    "commentaire_brut",
]


def export_prioritized_csv(df_prioritized: pd.DataFrame, path: Path | None = None) -> Path:
    """Exporte la liste priorisée en CSV UTF-8 BOM (compatible Excel français)."""
    ensure_directories()
    out = path or PRIORITIZED_EXPORT_PATH
    cols = [c for c in PRIORITIZED_EXPORT_COLUMNS if c in df_prioritized.columns]
    df_prioritized[cols].to_csv(out, sep=CSV_SEPARATOR, index=False, encoding=CSV_ENCODING)
    return out


def export_period_summary_csv(df_periods: pd.DataFrame, path: Path | None = None) -> Path:
    """Exporte la synthèse des évolutions par période en CSV UTF-8 BOM."""
    ensure_directories()
    out = path or PERIOD_SUMMARY_EXPORT_PATH
    df_periods.to_csv(out, sep=CSV_SEPARATOR, index=False, encoding=CSV_ENCODING)
    return out


def _style_workbook(book) -> None:
    """UI-ONLY : palette du site appliquée au classeur, sans toucher aux valeurs."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    def fill(color: str) -> PatternFill:
        return PatternFill("solid", fgColor=color)

    line = Side(style="thin", color="524534")
    border = Border(left=line, right=line, top=line, bottom=line)
    accents = {
        "Positif": "1EE0A1", "Neutre": "F5A623", "Négatif": "FF3B5C",
        "Critique": "FF3B5C", "Haute": "E06D44", "Moyenne": "F5A623", "Basse": "1EE0A1",
    }
    for sheet in book.worksheets:
        sheet.sheet_properties.tabColor = "F5A623"
        sheet.sheet_view.showGridLines = False
        sheet.freeze_panes = "A2"
        for row in sheet.iter_rows():
            for cell in row:
                header = cell.row == 1
                color = "452B00" if header else accents.get(str(cell.value), "E8E0EB")
                cell.fill = fill("F5A623" if header else "1E1A22")
                cell.font = Font(color=color, bold=header)
                cell.border = border
                cell.alignment = Alignment(vertical="top")
        for column in sheet.columns:
            width = max(len(str(c.value or "")) for c in column) + 3
            sheet.column_dimensions[column[0].column_letter].width = min(width, 60)


def export_excel_report(
    df_prioritized: pd.DataFrame,
    df_products: pd.DataFrame,
    df_channels: pd.DataFrame,
    df_periods: pd.DataFrame,
    df_duplicates: pd.DataFrame,
    path: Path | None = None,
) -> Path:
    """Exporte un classeur Excel multi-onglets prêt pour la soutenance ou la direction."""
    ensure_directories()
    out = path or EXCEL_REPORT_PATH
    cols = [c for c in PRIORITIZED_EXPORT_COLUMNS if c in df_prioritized.columns]
    df_incoherent = df_prioritized[df_prioritized["est_incoherent"]][cols]
    df_no_note = df_prioritized[df_prioritized["note"].isna()][cols]

    kpis = pd.DataFrame(
        [
            ("Total avis uniques analysés", len(df_prioritized)),
            ("Doublons documentés supprimés", len(df_duplicates)),
            ("Note moyenne (avis notés)", round(float(df_prioritized["note"].mean()), 2)),
            ("Avis sans note (analysés)", int(df_prioritized["note"].isna().sum())),
            ("Avis positifs", int((df_prioritized["sentiment"] == "Positif").sum())),
            ("Avis neutres", int((df_prioritized["sentiment"] == "Neutre").sum())),
            ("Avis négatifs", int((df_prioritized["sentiment"] == "Négatif").sum())),
            ("Incohérences détectées", int(df_prioritized["est_incoherent"].sum())),
            ("Avis sans thème reconnu", int((df_prioritized["theme_principal"] == "Sans thème").sum())),
            ("Avis de priorité Critique", int((df_prioritized["niveau_priorite"] == "Critique").sum())),
        ],
        columns=["Indicateur", "Valeur"],
    )

    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        kpis.to_excel(writer, sheet_name="Synthèse", index=False)
        df_prioritized[cols].to_excel(writer, sheet_name="Liste Priorisée", index=False)
        df_products.to_excel(writer, sheet_name="Produits", index=False)
        df_channels.to_excel(writer, sheet_name="Canaux", index=False)
        df_periods.to_excel(writer, sheet_name="Évolution Périodes", index=False)
        df_incoherent.to_excel(writer, sheet_name="Incohérences", index=False)
        df_no_note.to_excel(writer, sheet_name="Sans Note", index=False)
        df_duplicates.to_excel(writer, sheet_name="Doublons Supprimés", index=False)
        _style_workbook(writer.book)  # UI-ONLY

    return out


def export_html_report(
    df_prioritized: pd.DataFrame,
    df_products: pd.DataFrame,
    df_channels: pd.DataFrame,
    df_periods: pd.DataFrame,
    df_duplicates: pd.DataFrame,
    path: Path | None = None,
) -> Path:
    """Génère un rapport de synthèse HTML propre et imprimable (Export / PDF navigateur)."""
    ensure_directories()
    out = path or HTML_REPORT_PATH

    top_10 = df_prioritized.head(10)[
        [
            "rang_priorite",
            "id_avis",
            "produit",
            "canal",
            "note",
            "sentiment",
            "theme_principal",
            "statut_coherence",
            "score_priorite",
            "niveau_priorite",
            "commentaire_brut",
        ]
    ].copy()
    top_10["note"] = top_10["note"].astype(object).where(top_10["note"].notna(), "Sans note")

    n_total = len(df_prioritized)
    n_neg = int((df_prioritized["sentiment"] == "Négatif").sum())
    n_pos = int((df_prioritized["sentiment"] == "Positif").sum())
    n_inc = int(df_prioritized["est_incoherent"].sum())
    note_avg = (
        f"{df_prioritized['note'].mean():.2f} / 5"
        if df_prioritized["note"].notna().any()
        else "N/A"
    )

    content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>FeedScope — Rapport de synthèse</title>
<style>
  body {{ font-family: 'Inter', 'Segoe UI', Arial, sans-serif; color: #E8E0EB; margin: 36px auto; max-width: 1120px; padding: 0 24px; background: #151219; line-height: 1.5; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  .head {{ background: #100D14; color: #E8E0EB; padding: 20px 24px; border-radius: 2px; border-bottom: 2px solid #F5A623; margin-bottom: 22px; }}
  .head h1 {{ margin: 0 0 4px 0; font-size: 22px; font-weight: 700; color: #E8E0EB; letter-spacing: -0.02em; }}
  .head p {{ margin: 0; color: #D7C3AE; font-size: 13px; }}
  h2 {{ font-size: 15px; font-weight: 600; color: #E8E0EB; border-bottom: 2px solid #F5A623; padding-bottom: 6px; margin-top: 28px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 18px 0; }}
  .kpi {{ background: #1E1A22; border: 1px solid #524534; border-radius: 8px; padding: 14px 16px; }}
  .kpi .label {{ font-size: 11px; color: #D7C3AE; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }}
  .kpi .value {{ font-size: 24px; font-weight: 700; color: #E8E0EB; margin-top: 4px; }}
  table {{ border-collapse: collapse; width: 100%; background: #1E1A22; font-size: 12.5px; margin-top: 10px; border: 1px solid #524534; border-radius: 8px; overflow: hidden; }}
  th, td {{ border-bottom: 1px solid #524534; padding: 9px 11px; text-align: left; vertical-align: top; }}
  th {{ background: #2D2831; color: #F5A623; font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
  tr:last-child td {{ border-bottom: none; }}
</style>
</head>
<body>
  <div class="head">
    <h1>FeedScope — Rapport de synthèse</h1>
    <p>Des retours clients aux décisions concrètes.</p>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="label">Avis uniques</div><div class="value">{n_total}</div></div>
    <div class="kpi"><div class="label">Doublons retirés</div><div class="value">{len(df_duplicates)}</div></div>
    <div class="kpi"><div class="label">Note moyenne</div><div class="value">{html.escape(note_avg)}</div></div>
    <div class="kpi"><div class="label">Positifs / Négatifs</div><div class="value">{n_pos} / {n_neg}</div></div>
    <div class="kpi"><div class="label">Incohérences</div><div class="value">{n_inc}</div></div>
  </div>

  <h2>1. Top 10 des avis prioritaires</h2>
  {top_10.to_html(index=False, escape=True)}

  <h2>2. Comparaison par produit (avec effectifs)</h2>
  {df_products.to_html(index=False, escape=True)}

  <h2>3. Comparaison par canal (avec effectifs)</h2>
  {df_channels.to_html(index=False, escape=True)}

  <h2>4. Synthèse des évolutions par période</h2>
  {df_periods.to_html(index=False, escape=True)}
</body>
</html>
"""
    out.write_text(content, encoding="utf-8")
    return out
