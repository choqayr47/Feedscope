"""Configuration centrale du projet d'analyse des feedbacks clients."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"
EXPORTS_DIR = BASE_DIR / "exports"
EMAILS_DIR = EXPORTS_DIR / "emails_simules"

RAW_REVIEWS_PATH = DATA_RAW_DIR / "avis_bruts.csv"
PROCESSED_REVIEWS_PATH = DATA_PROCESSED_DIR / "avis_analyses.csv"
DUPLICATES_LOG_PATH = DATA_PROCESSED_DIR / "journal_doublons.csv"

PRIORITIZED_EXPORT_PATH = EXPORTS_DIR / "liste_priorisee.csv"
PERIOD_SUMMARY_EXPORT_PATH = EXPORTS_DIR / "synthese_periodes.csv"
EXCEL_REPORT_PATH = EXPORTS_DIR / "rapport_feedbacks.xlsx"
HTML_REPORT_PATH = EXPORTS_DIR / "rapport_synthese.html"

# Séparateur CSV adapté à Excel en français
CSV_SEPARATOR = ";"
CSV_ENCODING = "utf-8-sig"

# Référentiel des 6 produits
PRODUCTS: list[str] = [
    "Casque Audio X200",
    "Montre Connectée Pulse",
    "Enceinte Portable Echo",
    "Clavier Mécanique Pro",
    "Souris Sans-Fil Air",
    "Station Charge Rapide",
]

# Référentiel des canaux de collecte
CHANNELS: list[str] = [
    "Web",
    "Application Mobile",
    "E-mail",
    "Réseaux Sociaux",
    "Support Chat",
]

# Motifs (thèmes) reconnus + étiquette de conservation si aucun thème trouvé
TOPICS: list[str] = ["Qualité", "Prix", "Livraison", "Service"]
NO_TOPIC_LABEL = "Sans thème"

# Paramètres de sentiment par lexique
SENTIMENT_POSITIVE_THRESHOLD = 0.15
SENTIMENT_NEGATIVE_THRESHOLD = -0.15
NEGATION_WINDOW = 3
INTENSIFIER_MULTIPLIER = 1.4
DOWNTONER_MULTIPLIER = 0.6

# Paramètres d'incohérence note vs texte
INCONSISTENCY_HIGH_RATING_MIN = 4
INCONSISTENCY_LOW_RATING_MAX = 2
INCONSISTENCY_STRONG_POLARITY_THRESHOLD = 0.65

# Pondérations par défaut de la priorité (doivent sommer à 1.0)
DEFAULT_WEIGHT_NEGATIVITY = 0.50
DEFAULT_WEIGHT_AGE = 0.20
DEFAULT_WEIGHT_RECURRENCE = 0.30
MAX_AGE_DAYS_NORMALIZATION = 180

# Seuils de niveau de priorité (sur 100)
PRIORITY_CRITICAL_MIN = 70.0
PRIORITY_HIGH_MIN = 45.0
PRIORITY_MEDIUM_MIN = 20.0

# Seuil d'alerte petit effectif dans les comparaisons produits / canaux
LOW_SAMPLE_WARNING_THRESHOLD = 15

# Date de référence par défaut pour le calcul d'ancienneté
DEFAULT_REFERENCE_DATE = "2026-12-26"

# Seed fixe pour reproductibilité totale
RANDOM_SEED = 42
TARGET_UNIQUE_REVIEWS = 120


def ensure_directories() -> None:
    """Crée tous les dossiers nécessaires s'ils n'existent pas encore."""
    for directory in (DATA_RAW_DIR, DATA_PROCESSED_DIR, EXPORTS_DIR, EMAILS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
