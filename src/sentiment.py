"""Analyse de sentiment par lexique et classification multi-thèmes (Exigence 2)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import pandas as pd

from src.cleaning import normalize_for_matching, tokenize_normalized
from src.config import (
    DOWNTONER_MULTIPLIER,
    INTENSIFIER_MULTIPLIER,
    NEGATION_WINDOW,
    NO_TOPIC_LABEL,
    SENTIMENT_NEGATIVE_THRESHOLD,
    SENTIMENT_POSITIVE_THRESHOLD,
    TOPICS,
)
from src.lexicons import (
    DOWNTONERS,
    INTENSIFIERS,
    NEGATION_WORDS,
    NEGATIVE_IDIOM_OVERRIDES,
    NEGATIVE_LEXICON,
    POSITIVE_IDIOM_OVERRIDES,
    POSITIVE_LEXICON,
    TOPIC_IGNORE_SINGLE_TOKENS,
    TOPIC_LEXICONS,
    TOPIC_MULTIWORD_OVERRIDES,
)


@dataclass
class SentimentTopicResult:
    """Résultat explicable de l'analyse lexicale pour un avis."""

    score_brut: float
    score_sentiment: float
    sentiment: str
    mots_positifs: list[str]
    mots_negatifs: list[str]
    expressions_inversees: list[str]
    themes_detectes: list[str]
    theme_principal: str


def _clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _check_idioms(normalized_text: str) -> tuple[float, list[str], list[str], set[str]]:
    """Détecte en priorité les expressions idiomatiques (ex: 'sans problème', 'ne tient pas')."""
    score = 0.0
    pos_hits: list[str] = []
    neg_hits: list[str] = []
    consumed_words: set[str] = set()

    padded = f" {normalized_text} "
    for phrase, weight in POSITIVE_IDIOM_OVERRIDES.items():
        if f" {phrase} " in padded:
            score += weight
            pos_hits.append(phrase)
            consumed_words.update(phrase.split(" "))

    for phrase, weight in NEGATIVE_IDIOM_OVERRIDES.items():
        if f" {phrase} " in padded:
            score += weight
            neg_hits.append(phrase)
            consumed_words.update(phrase.split(" "))

    return score, pos_hits, neg_hits, consumed_words


def analyze_sentiment_text(text: str) -> tuple[float, float, str, list[str], list[str], list[str]]:
    """Calcule un score de sentiment normalisé [-1, 1] avec explication des termes."""
    normalized = normalize_for_matching(text)
    if not normalized:
        return 0.0, 0.0, "Neutre", [], [], []

    idiom_score, pos_words, neg_words, consumed = _check_idioms(normalized)
    raw_score = idiom_score
    inverted_hits: list[str] = []
    hit_count = len(pos_words) + len(neg_words)

    tokens = tokenize_normalized(normalized)

    for idx, tok in enumerate(tokens):
        # Ne pas recompter un mot déjà consommé par une expression idiomatique prioritaire
        if tok in consumed:
            continue

        base_weight = POSITIVE_LEXICON.get(tok)
        if base_weight is None:
            base_weight = NEGATIVE_LEXICON.get(tok)
        if base_weight is None:
            continue

        # Contexte avant le mot : fenêtre de négation + modificateur d'intensité
        window_start = max(0, idx - NEGATION_WINDOW)
        window = tokens[window_start:idx]

        # Ignorer "pas" / "ne" si précédé d'un terme idiomatique déjà consommé
        negated = any(w in NEGATION_WORDS and w not in consumed for w in window)
        # Éviter d'inverser deux fois ("jamais reçu" déjà géré ou mot déjà positif)
        multiplier = 1.0
        for w in window:
            if w in INTENSIFIERS:
                multiplier = INTENSIFIER_MULTIPLIER
            elif w in DOWNTONERS:
                multiplier = DOWNTONER_MULTIPLIER

        final_weight = base_weight * multiplier
        if negated:
            final_weight = -final_weight * 0.9
            inverted_hits.append(f"négation+{tok}")

        raw_score += final_weight
        hit_count += 1

        if final_weight > 0:
            pos_words.append(tok if not negated else f"non-{tok}")
        elif final_weight < 0:
            neg_words.append(tok if not negated else f"non-{tok}")

    if hit_count == 0:
        normalized_score = 0.0
    else:
        # Normalisation douce : préserve la force des avis courts ("nul !") tout en bornant à [-1, 1]
        denominator = max(1.8, math.sqrt(hit_count) * 1.9)
        normalized_score = _clamp(raw_score / denominator, -1.0, 1.0)

    normalized_score = round(normalized_score, 3)
    raw_score = round(raw_score, 3)

    if normalized_score >= SENTIMENT_POSITIVE_THRESHOLD:
        label = "Positif"
    elif normalized_score <= SENTIMENT_NEGATIVE_THRESHOLD:
        label = "Négatif"
    else:
        label = "Neutre"

    return raw_score, normalized_score, label, pos_words, neg_words, inverted_hits


def classify_topics(text: str) -> tuple[list[str], str]:
    """Classe un avis en motifs (Qualité, Prix, Livraison, Service).

    Conserve impérativement les avis sans thème reconnu sous `Sans thème`.
    """
    normalized = normalize_for_matching(text)
    if not normalized:
        return [NO_TOPIC_LABEL], NO_TOPIC_LABEL

    counts: dict[str, int] = {topic: 0 for topic in TOPICS}
    padded = f" {normalized} "

    for phrase, target_topic in TOPIC_MULTIWORD_OVERRIDES.items():
        if f" {phrase} " in padded:
            counts[target_topic] += 2

    tokens = tokenize_normalized(normalized)
    for tok in tokens:
        if tok in TOPIC_IGNORE_SINGLE_TOKENS:
            continue
        for topic, keywords in TOPIC_LEXICONS.items():
            if tok in keywords:
                counts[topic] += 1

    matched = [topic for topic in TOPICS if counts[topic] > 0]
    if not matched:
        return [NO_TOPIC_LABEL], NO_TOPIC_LABEL

    # Thème principal : plus fort nombre d'occurrences, puis ordre déterministe de TOPICS
    primary = sorted(matched, key=lambda t: (-counts[t], TOPICS.index(t)))[0]
    ordered_matched = sorted(matched, key=lambda t: (-counts[t], TOPICS.index(t)))
    return ordered_matched, primary


def analyze_review_text(text: str) -> SentimentTopicResult:
    """Point d'entrée unifié pour analyser sentiment + motifs d'un commentaire."""
    raw_score, norm_score, label, pos_words, neg_words, inverted = analyze_sentiment_text(text)
    topics, primary = classify_topics(text)
    return SentimentTopicResult(
        score_brut=raw_score,
        score_sentiment=norm_score,
        sentiment=label,
        mots_positifs=pos_words,
        mots_negatifs=neg_words,
        expressions_inversees=inverted,
        themes_detectes=topics,
        theme_principal=primary,
    )


def apply_sentiment_and_topics(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Enrichit un DataFrame nettoyé avec sentiment lexical et thèmes détectés."""
    df = df_clean.copy()
    source_col = "commentaire_nettoye" if "commentaire_nettoye" in df.columns else "commentaire_brut"

    results = [analyze_review_text(str(txt)) for txt in df[source_col].fillna("")]

    df["score_brut_sentiment"] = [r.score_brut for r in results]
    df["score_sentiment"] = [r.score_sentiment for r in results]
    df["sentiment"] = [r.sentiment for r in results]
    df["mots_positifs"] = [", ".join(r.mots_positifs) for r in results]
    df["mots_negatifs"] = [", ".join(r.mots_negatifs) for r in results]
    df["expressions_inversees"] = [", ".join(r.expressions_inversees) for r in results]
    df["themes_detectes"] = [", ".join(r.themes_detectes) for r in results]
    df["theme_principal"] = [r.theme_principal for r in results]
    return df
