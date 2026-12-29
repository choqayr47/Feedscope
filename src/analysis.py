"""Détection des incohérences note/texte et calcul de priorité stable (Exigence 3)."""

from __future__ import annotations

import pandas as pd

from src.config import (
    DEFAULT_REFERENCE_DATE,
    DEFAULT_WEIGHT_AGE,
    DEFAULT_WEIGHT_NEGATIVITY,
    DEFAULT_WEIGHT_RECURRENCE,
    INCONSISTENCY_HIGH_RATING_MIN,
    INCONSISTENCY_LOW_RATING_MAX,
    INCONSISTENCY_STRONG_POLARITY_THRESHOLD,
    MAX_AGE_DAYS_NORMALIZATION,
    PRIORITY_CRITICAL_MIN,
    PRIORITY_HIGH_MIN,
    PRIORITY_MEDIUM_MIN,
)


def _detect_inconsistency_row(note: object, sentiment: str, score_sentiment: float) -> tuple[bool, str]:
    """Détecte les contradictions entre la note attribuée et la polarité textuelle."""
    if pd.isna(note):
        return False, "Sans note (analysable)"

    rating = int(note)
    if rating >= INCONSISTENCY_HIGH_RATING_MIN and sentiment == "Négatif":
        return True, "Note élevée / Texte négatif"
    if rating <= INCONSISTENCY_LOW_RATING_MAX and sentiment == "Positif":
        return True, "Note basse / Texte positif"
    if rating == 3 and abs(score_sentiment) >= INCONSISTENCY_STRONG_POLARITY_THRESHOLD:
        return False, "Note neutre / Texte très polarisé (à vérifier)"
    return False, "Cohérent"


def _priority_level(score: float) -> str:
    if score >= PRIORITY_CRITICAL_MIN:
        return "Critique"
    if score >= PRIORITY_HIGH_MIN:
        return "Haute"
    if score >= PRIORITY_MEDIUM_MIN:
        return "Moyenne"
    return "Basse"


def sort_prioritized_stable(df: pd.DataFrame) -> pd.DataFrame:
    """Trie la file priorisée selon une règle strictement déterministe (tie-breaker stable).

    Ordre de départage :
    1. `score_priorite` décroissant
    2. `est_incoherent` décroissant (`True` avant `False`)
    3. `negativite_score` décroissant (plus négatif d'abord)
    4. `anciennete_jours` décroissant (plus ancien d'abord)
    5. `id_avis` croissant (garantit un ordre total unique)
    """
    sorted_df = df.sort_values(
        by=[
            "score_priorite",
            "est_incoherent",
            "negativite_score",
            "anciennete_jours",
            "id_avis",
        ],
        ascending=[False, False, False, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    sorted_df["rang_priorite"] = range(1, len(sorted_df) + 1)
    return sorted_df


def compute_inconsistencies_and_priority(
    df_enriched: pd.DataFrame,
    reference_date: str | None = DEFAULT_REFERENCE_DATE,
    weight_negativity: float = DEFAULT_WEIGHT_NEGATIVITY,
    weight_age: float = DEFAULT_WEIGHT_AGE,
    weight_recurrence: float = DEFAULT_WEIGHT_RECURRENCE,
    max_age_days: int = MAX_AGE_DAYS_NORMALIZATION,
) -> pd.DataFrame:
    """Ajoute les indicateurs d'incohérence, composantes de priorité et score global (0–100)."""
    df = df_enriched.copy()

    # Normaliser les poids si l'utilisateur ajuste les curseurs du tableau de bord
    total_w = weight_negativity + weight_age + weight_recurrence
    if total_w <= 0:
        w_neg, w_age, w_rec = (
            DEFAULT_WEIGHT_NEGATIVITY,
            DEFAULT_WEIGHT_AGE,
            DEFAULT_WEIGHT_RECURRENCE,
        )
    else:
        w_neg = weight_negativity / total_w
        w_age = weight_age / total_w
        w_rec = weight_recurrence / total_w

    # 1. Détection des incohérences note vs texte
    inconsistency_results = [
        _detect_inconsistency_row(n, s, float(sc))
        for n, s, sc in zip(df["note"], df["sentiment"], df["score_sentiment"])
    ]
    df["est_incoherent"] = [r[0] for r in inconsistency_results]
    df["statut_coherence"] = [r[1] for r in inconsistency_results]

    # 2. Composante Négativité [0, 1]
    neg_scores: list[float] = []
    for note, sentiment, score_sent, is_inc, status in zip(
        df["note"],
        df["sentiment"],
        df["score_sentiment"],
        df["est_incoherent"],
        df["statut_coherence"],
    ):
        text_neg = max(0.0, -float(score_sent))
        if pd.isna(note):
            # Un avis sans note reste 100% analysable sur la seule base du texte
            neg = text_neg
        elif is_inc and status == "Note élevée / Texte négatif":
            # Signalement critique : un 5★/4★ avec texte négatif passe sous le radar sans cette règle
            neg = max(text_neg, 0.85)
        elif is_inc and status == "Note basse / Texte positif":
            # À vérifier (possible erreur de saisie), priorité modérée
            neg = max(text_neg, 0.45)
        else:
            rating_neg = max(0.0, (3.0 - float(note)) / 2.0)  # 1★ -> 1.0, 2★ -> 0.5, 3-5★ -> 0.0
            if sentiment == "Négatif":
                neg = 0.70 * text_neg + 0.30 * rating_neg
            else:
                neg = 0.50 * text_neg + 0.25 * rating_neg
        neg_scores.append(round(min(1.0, max(0.0, neg)), 4))
    df["negativite_score"] = neg_scores

    # 3. Composante Ancienneté [0, 1]
    ref_ts = pd.Timestamp(reference_date) if reference_date else pd.Timestamp.today().normalize()
    review_dates = pd.to_datetime(df["date"], errors="coerce")
    age_days = (ref_ts - review_dates).dt.days.fillna(0).clip(lower=0).astype(int)
    df["anciennete_jours"] = age_days

    raw_age_norm = (age_days / max(1, max_age_days)).clip(lower=0.0, upper=1.0)
    # L'ancienneté amplifie la priorité surtout pour les avis à traiter (négatifs ou incohérents)
    effective_age = [
        float(a) if (n > 0.0 or inc) else 0.0
        for a, n, inc in zip(raw_age_norm, df["negativite_score"], df["est_incoherent"])
    ]
    df["anciennete_score"] = [round(a, 4) for a in effective_age]

    # 4. Composante Récurrence [0, 1] : fréquence du couple (produit, thème_principal)
    # parmi les avis problématiques (négatifs ou incohérents)
    issue_mask = (df["sentiment"] == "Négatif") | df["est_incoherent"]
    issue_counts_series = (
        df.loc[issue_mask]
        .groupby(["produit", "theme_principal"])
        .size()
    )
    max_issue_count = int(issue_counts_series.max()) if not issue_counts_series.empty else 1

    recurrence_counts: list[int] = []
    recurrence_scores: list[float] = []
    for prod, topic, neg, inc in zip(
        df["produit"],
        df["theme_principal"],
        df["negativite_score"],
        df["est_incoherent"],
    ):
        cnt = int(issue_counts_series.get((prod, topic), 0))
        recurrence_counts.append(cnt)
        if neg > 0.0 or inc:
            recurrence_scores.append(round(min(1.0, cnt / max(1, max_issue_count)), 4))
        else:
            recurrence_scores.append(0.0)

    df["recurrence_nb"] = recurrence_counts
    df["recurrence_score"] = recurrence_scores

    # 5. Score de priorité combiné [0, 100]
    df["score_priorite"] = [
        round(100.0 * (w_neg * n + w_age * a + w_rec * r), 2)
        for n, a, r in zip(
            df["negativite_score"], df["anciennete_score"], df["recurrence_score"]
        )
    ]
    df["niveau_priorite"] = [_priority_level(s) for s in df["score_priorite"]]

    return sort_prioritized_stable(df)
