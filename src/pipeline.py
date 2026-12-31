"""Orchestration du pipeline d'analyse à partir d'un fichier importé (CSV / Excel)."""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from uuid import uuid4

import pandas as pd

from src.analysis import compute_inconsistencies_and_priority
from src.cleaning import CleaningReport, clean_and_deduplicate
from src.config import (
    CSV_ENCODING,
    CSV_SEPARATOR,
    DEFAULT_REFERENCE_DATE,
    DEFAULT_WEIGHT_AGE,
    DEFAULT_WEIGHT_NEGATIVITY,
    DEFAULT_WEIGHT_RECURRENCE,
    DUPLICATES_LOG_PATH,
    PROCESSED_REVIEWS_PATH,
    ensure_directories,
)
from src.reporting import (
    build_period_summary,
    build_product_channel_matrix,
    compare_by_dimension,
    export_excel_report,
    export_html_report,
    export_period_summary_csv,
    export_prioritized_csv,
)
from src.sentiment import apply_sentiment_and_topics

REQUIRED_TEMPLATE_COLUMNS: list[str] = [
    "id_avis",
    "produit",
    "canal",
    "note",
    "date",
    "commentaire_brut",
]

# Synonymes courants acceptés lors de l'importation de fichiers clients
_COLUMN_ALIASES: dict[str, str] = {
    "id": "id_avis",
    "id_avis": "id_avis",
    "avis_id": "id_avis",
    "reference": "id_avis",
    "produit": "produit",
    "product": "produit",
    "article": "produit",
    "canal": "canal",
    "channel": "canal",
    "source": "canal",
    "note": "note",
    "rating": "note",
    "score": "note",
    "etoiles": "note",
    "stars": "note",
    "date": "date",
    "date_avis": "date",
    "commentaire": "commentaire_brut",
    "commentaire_brut": "commentaire_brut",
    "avis": "commentaire_brut",
    "texte": "commentaire_brut",
    "text": "commentaire_brut",
    "feedback": "commentaire_brut",
    "review": "commentaire_brut",
    "message": "commentaire_brut",
}


@dataclass
class PipelineOutputs:
    """Regroupe l'ensemble des tables et rapports produits par une exécution."""

    df_raw: pd.DataFrame
    df_analyzed: pd.DataFrame
    df_duplicates: pd.DataFrame
    cleaning_report: CleaningReport
    df_products: pd.DataFrame
    df_channels: pd.DataFrame
    matrix_counts: pd.DataFrame
    matrix_neg_rate: pd.DataFrame
    df_periods: pd.DataFrame


def build_blank_csv_template() -> bytes:
    """Retourne un modèle CSV vide (en-têtes uniquement) pour guider l'import."""
    empty_df = pd.DataFrame(columns=REQUIRED_TEMPLATE_COLUMNS)
    return empty_df.to_csv(sep=CSV_SEPARATOR, index=False).encode(CSV_ENCODING)


def _normalize_uploaded_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Harmonise les noms de colonnes d'un fichier CSV/Excel importé."""
    renamed: dict[str, str] = {}
    for col in df.columns:
        key = str(col).strip().lower().replace("\ufeff", "").replace(" ", "_")
        target = _COLUMN_ALIASES.get(key)
        if target and target not in renamed.values():
            renamed[col] = target

    out = df.rename(columns=renamed).copy()

    if "commentaire_brut" not in out.columns:
        raise ValueError(
            "Colonne de commentaire introuvable. Colonnes attendues : "
            "id_avis, produit, canal, note, date, commentaire_brut."
        )

    if "id_avis" not in out.columns:
        out.insert(0, "id_avis", [f"AV-{i:03d}" for i in range(1, len(out) + 1)])
    else:
        missing_id = out["id_avis"].isna() | (out["id_avis"].astype(str).str.strip() == "")
        if missing_id.any():
            out.loc[missing_id, "id_avis"] = [
                f"AV-{i:03d}" for i in range(1, int(missing_id.sum()) + 1)
            ]

    for col, default_val in [
        ("produit", "Produit non précisé"),
        ("canal", "Canal non précisé"),
        ("note", pd.NA),
        ("date", pd.NA),
    ]:
        if col not in out.columns:
            out[col] = default_val

    out["note"] = pd.to_numeric(out["note"], errors="coerce").astype("Int64")
    return out


def _read_csv_flexible(raw_bytes: bytes) -> pd.DataFrame:
    """Lit un CSV en détectant automatiquement l'encodage (UTF-8 / Latin-1) et le séparateur."""
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

        sample = text.splitlines()[0] if text.splitlines() else ""
        sep = ";" if sample.count(";") >= sample.count(",") else ","
        if "\t" in sample and sample.count("\t") > max(sample.count(";"), sample.count(",")):
            sep = "\t"

        return pd.read_csv(io.StringIO(text), sep=sep)

    raise ValueError("Impossible de décoder le fichier CSV (encodage non reconnu).")


def load_uploaded_feedback_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Charge et normalise un fichier CSV ou Excel (.xlsx/.xls) importé par l'utilisateur."""
    lower_name = filename.lower()
    if lower_name.endswith((".xlsx", ".xls")):
        raw_df = pd.read_excel(io.BytesIO(file_bytes))
    elif lower_name.endswith(".csv"):
        raw_df = _read_csv_flexible(file_bytes)
    else:
        raise ValueError("Format non pris en charge. Importez un fichier .csv, .xlsx ou .xls.")

    if raw_df.empty:
        raise ValueError("Le fichier importé ne contient aucun avis.")

    return _normalize_uploaded_columns(raw_df)


def append_manual_review(
    df_raw: pd.DataFrame | None,
    *,
    comment: str,
    product: str,
    channel: str,
    review_date: date | str,
    rating: int | None = None,
    review_id: str | None = None,
) -> tuple[pd.DataFrame, str]:
    """Ajoute un avis validé au jeu brut et génère un identifiant si nécessaire."""
    comment = comment.strip()
    product = product.strip()
    channel = channel.strip()
    if not comment:
        raise ValueError("Le commentaire est obligatoire.")
    if not product:
        raise ValueError("Le produit est obligatoire.")
    if not channel:
        raise ValueError("Le canal est obligatoire.")
    if rating is not None and rating not in range(1, 6):
        raise ValueError("La note doit être comprise entre 1 et 5.")

    parsed_date = pd.to_datetime(review_date, errors="coerce")
    if pd.isna(parsed_date):
        raise ValueError("La date saisie n'est pas valide.")

    base = (
        _normalize_uploaded_columns(df_raw)
        if df_raw is not None and not df_raw.empty
        else pd.DataFrame(columns=REQUIRED_TEMPLATE_COLUMNS)
    )
    existing_ids = set(base["id_avis"].astype(str).str.strip())
    normalized_id = str(review_id or "").strip()
    if not normalized_id:
        while True:
            normalized_id = f"MAN-{uuid4().hex[:12].upper()}"
            if normalized_id not in existing_ids:
                break
    elif normalized_id in existing_ids:
        raise ValueError(f"L'identifiant « {normalized_id} » existe déjà.")

    new_review = pd.DataFrame(
        [
            {
                "id_avis": normalized_id,
                "produit": product,
                "canal": channel,
                "note": rating if rating is not None else pd.NA,
                "date": parsed_date.date().isoformat(),
                "commentaire_brut": comment,
            }
        ]
    )
    return pd.concat([base, new_review], ignore_index=True, sort=False), normalized_id


def load_feedback_file_from_path(file_path: Path) -> pd.DataFrame:
    """Charge un fichier CSV ou Excel local depuis le disque (utilisé par le CLI)."""
    if not file_path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {file_path}. Fournissez un fichier CSV/Excel valide via --input."
        )
    return load_uploaded_feedback_file(file_path.read_bytes(), file_path.name)


def run_pipeline(
    df_raw: pd.DataFrame,
    reference_date: str | None = DEFAULT_REFERENCE_DATE,
    weight_negativity: float = DEFAULT_WEIGHT_NEGATIVITY,
    weight_age: float = DEFAULT_WEIGHT_AGE,
    weight_recurrence: float = DEFAULT_WEIGHT_RECURRENCE,
    period_freq: str = "M",
    persist_files: bool = True,
) -> PipelineOutputs:
    """Exécute la chaîne complète : nettoyage -> sentiment/thèmes -> priorité -> agrégats."""
    ensure_directories()
    if df_raw is None or df_raw.empty:
        raise ValueError("Aucune donnée d'avis fournie au pipeline.")

    raw = _normalize_uploaded_columns(df_raw)
    df_clean, df_duplicates, cleaning_report = clean_and_deduplicate(raw)
    df_sentiment = apply_sentiment_and_topics(df_clean)
    df_analyzed = compute_inconsistencies_and_priority(
        df_sentiment,
        reference_date=reference_date,
        weight_negativity=weight_negativity,
        weight_age=weight_age,
        weight_recurrence=weight_recurrence,
    )

    df_products = compare_by_dimension(df_analyzed, "produit")
    df_channels = compare_by_dimension(df_analyzed, "canal")
    matrix_counts, matrix_neg_rate = build_product_channel_matrix(df_analyzed)
    df_periods = build_period_summary(df_analyzed, freq=period_freq)

    if persist_files:
        df_analyzed.to_csv(PROCESSED_REVIEWS_PATH, sep=CSV_SEPARATOR, index=False, encoding=CSV_ENCODING)
        df_duplicates.to_csv(DUPLICATES_LOG_PATH, sep=CSV_SEPARATOR, index=False, encoding=CSV_ENCODING)

    return PipelineOutputs(
        df_raw=raw,
        df_analyzed=df_analyzed,
        df_duplicates=df_duplicates,
        cleaning_report=cleaning_report,
        df_products=df_products,
        df_channels=df_channels,
        matrix_counts=matrix_counts,
        matrix_neg_rate=matrix_neg_rate,
        df_periods=df_periods,
    )


def export_all_reports(outputs: PipelineOutputs) -> dict[str, Path]:
    """Génère tous les fichiers d'exportation (CSV, Excel, HTML)."""
    p_csv = export_prioritized_csv(outputs.df_analyzed)
    s_csv = export_period_summary_csv(outputs.df_periods)
    xlsx = export_excel_report(
        outputs.df_analyzed,
        outputs.df_products,
        outputs.df_channels,
        outputs.df_periods,
        outputs.df_duplicates,
    )
    html_file = export_html_report(
        outputs.df_analyzed,
        outputs.df_products,
        outputs.df_channels,
        outputs.df_periods,
        outputs.df_duplicates,
    )
    return {
        "liste_priorisee_csv": p_csv,
        "synthese_periodes_csv": s_csv,
        "rapport_excel": xlsx,
        "rapport_html": html_file,
    }
