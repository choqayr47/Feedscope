"""Nettoyage des textes et déduplication documentée (Exigence 1)."""

from __future__ import annotations

import html
import re
import unicodedata
from dataclasses import dataclass

import pandas as pd

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_REPEATED_PUNCT_RE = re.compile(r"([!?.,;:])\1+")
_WHITESPACE_RE = re.compile(r"\s+")
_NON_WORD_RE = re.compile(r"[^a-z0-9\s]")


def strip_accents(text: str) -> str:
    """Supprime les diacritiques Unicode pour des comparaisons insensibles aux accents."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def clean_display_text(text: object) -> str:
    """Nettoie un commentaire tout en conservant sa lisibilité en français."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    value = html.unescape(str(text))
    value = _HTML_TAG_RE.sub(" ", value)
    value = _URL_RE.sub(" ", value)
    value = _REPEATED_PUNCT_RE.sub(r"\1", value)
    value = _WHITESPACE_RE.sub(" ", value).strip()
    return value


def normalize_for_matching(text: object) -> str:
    """Normalise un texte en minuscules sans accents ni ponctuation pour le lexique et la déduplication."""
    cleaned = clean_display_text(text)
    if not cleaned:
        return ""
    # Conserver l'apostrophe comme séparateur de mots ("l'emballage" -> "l emballage")
    lowered = cleaned.lower().replace("’", "'").replace("'", " ")
    no_accents = strip_accents(lowered)
    alnum = _NON_WORD_RE.sub(" ", no_accents)
    return _WHITESPACE_RE.sub(" ", alnum).strip()


def tokenize_normalized(text: str) -> list[str]:
    """Découpe un texte déjà normalisé en liste de jetons."""
    if not text:
        return []
    return [tok for tok in text.split(" ") if tok]


@dataclass
class CleaningReport:
    """Synthèse chiffrée de l'étape de nettoyage et de déduplication."""

    nb_bruts: int
    nb_doublons_supprimes: int
    nb_doublons_exacts: int
    nb_doublons_normalises: int
    nb_uniques: int
    nb_notes_manquantes: int
    nb_commentaires_vides: int


def clean_and_deduplicate(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, CleaningReport]:
    """Nettoie les avis et supprime les doublons en documentant chaque suppression.

    Règles :
    - `commentaire_brut` est conservé tel quel.
    - `note` manquante est conservée (colonne `note_manquante = True`), jamais supprimée.
    - Clé de déduplication = `(produit_normalise, texte_normalise)`.
    - Pour chaque doublon, la première occurrence (triée par date puis `id_avis`) est
      conservée et la ligne supprimée est consignée dans `journal_doublons`.
    """
    df = df_raw.copy()

    # Normalisation des types de colonnes attendues
    if "commentaire_brut" not in df.columns:
        raise ValueError("Colonne obligatoire manquante : 'commentaire_brut'")

    df["commentaire_brut"] = df["commentaire_brut"].fillna("").astype(str)
    df["note"] = pd.to_numeric(df["note"], errors="coerce").astype("Int64")
    # S'assurer que les notes hors [1, 5] deviennent NaN plutôt que corrompre les moyennes
    invalid_mask = df["note"].notna() & ((df["note"] < 1) | (df["note"] > 5))
    df.loc[invalid_mask, "note"] = pd.NA
    df["note_manquante"] = df["note"].isna()

    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    df["produit"] = df["produit"].fillna("Produit inconnu").astype(str).str.strip()
    df["canal"] = df["canal"].fillna("Inconnu").astype(str).str.strip()

    df["commentaire_nettoye"] = df["commentaire_brut"].apply(clean_display_text)
    df["texte_normalise"] = df["commentaire_brut"].apply(normalize_for_matching)
    df["_produit_norm"] = df["produit"].apply(normalize_for_matching)
    df["_date_sort"] = df["date"].fillna("9999-12-31")

    # Ordre déterministe : on conserve l'avis le plus ancien (puis plus petit id_avis)
    df = df.sort_values(by=["_date_sort", "id_avis"], ascending=[True, True], kind="mergesort")

    seen: dict[tuple[str, str], tuple[str, str]] = {}
    kept_indices: list[int] = []
    duplicate_records: list[dict] = []

    for idx, row in df.iterrows():
        norm_text = row["texte_normalise"]
        key = (row["_produit_norm"], norm_text)

        # Les commentaires totalement vides ne sont pas dédupliqués entre eux automatiquement
        if not norm_text:
            kept_indices.append(idx)
            continue

        if key not in seen:
            seen[key] = (str(row["id_avis"]), row["commentaire_brut"])
            kept_indices.append(idx)
        else:
            kept_id, kept_raw = seen[key]
            motif = (
                "Doublon exact"
                if row["commentaire_brut"] == kept_raw
                else "Quasi-doublon normalisé (casse/accents/espaces/ponctuation/URL)"
            )
            duplicate_records.append(
                {
                    "id_supprime": row["id_avis"],
                    "id_conserve": kept_id,
                    "motif_doublon": motif,
                    "produit": row["produit"],
                    "canal": row["canal"],
                    "date_supprime": row["date"],
                    "commentaire_brut": row["commentaire_brut"],
                    "commentaire_normalise": norm_text,
                }
            )

    df_clean = df.loc[kept_indices].drop(columns=["_produit_norm", "_date_sort"]).copy()
    df_clean = df_clean.sort_values(by="id_avis", kind="mergesort").reset_index(drop=True)

    dup_columns = [
        "id_supprime",
        "id_conserve",
        "motif_doublon",
        "produit",
        "canal",
        "date_supprime",
        "commentaire_brut",
        "commentaire_normalise",
    ]
    df_duplicates = pd.DataFrame(duplicate_records, columns=dup_columns)

    nb_exacts = (
        int((df_duplicates["motif_doublon"] == "Doublon exact").sum())
        if not df_duplicates.empty
        else 0
    )
    nb_norm = len(df_duplicates) - nb_exacts

    report = CleaningReport(
        nb_bruts=len(df_raw),
        nb_doublons_supprimes=len(df_duplicates),
        nb_doublons_exacts=nb_exacts,
        nb_doublons_normalises=nb_norm,
        nb_uniques=len(df_clean),
        nb_notes_manquantes=int(df_clean["note_manquante"].sum()),
        nb_commentaires_vides=int((df_clean["texte_normalise"] == "").sum()),
    )
    return df_clean, df_duplicates, report
