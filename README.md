# FeedScope — Gestion des feedbacks clients et analyse de sentiments


FeedScope est une application Python (Streamlit) qui collecte des avis clients, nettoie et déduplique les données de façon documentée, analyse les sentiments par lexique, classe les avis par thème, détecte les incohérences entre note et texte, calcule une priorité de traitement stable, compare produits et canaux, puis exporte des rapports (CSV, Excel, HTML) et des e-mails d'alerte ou de synthèse.

---

## Fonctionnalités (exigences du projet)

| Exigence | Ce que fait FeedScope |
| :--- | :--- |
| **1 — Collecte et nettoyage** | Import de fichiers `.csv`, `.xlsx` ou `.xls`, ou saisie manuelle d'un avis. Nettoyage du texte (HTML, URL, ponctuation répétée, accents/casse) et suppression des doublons **exacts** et **normalisés**, avec un journal détaillé (`journal_doublons`). Jeu de données académique fourni : 132 lignes brutes → 120 avis uniques sur 6 produits. |
| **2 — Sentiment et thèmes** | Score de sentiment par lexique (négations, intensificateurs, atténuateurs, expressions idiomatiques), classement en Positif / Neutre / Négatif, motifs **Qualité, Prix, Livraison, Service** et conservation des avis **Sans thème**. |
| **3 — Incohérences et priorité** | Détection des contradictions note/texte (ex. 5★ avec texte négatif). Score de priorité 0–100 combinant **négativité (50 %)**, **ancienneté (20 %)** et **récurrence (30 %)**, avec départage stable et déterministe. |
| **4 — Comparaisons et reporting** | Comparaison produits et canaux **avec leurs effectifs**, matrice croisée, synthèse des évolutions par période (mensuelle ou hebdomadaire), export de la liste priorisée, du classeur Excel et du rapport HTML, e-mails d'alerte et de synthèse. |

### Scénarios de validation couverts

- Un avis **5 étoiles au texte négatif** est signalé comme incohérent et remonte en priorité.
- Un avis **sans note** reste analysé, classé et priorisé.
- Une **égalité de priorité** suit une règle stable : score décroissant → incohérence → négativité → ancienneté → `id_avis` croissant.
- Les doublons supprimés sont documentés ; les avis sans thème sont conservés.

Ces scénarios sont vérifiés par la suite `tests/test_validation.py` (15 tests).

---

## Prérequis

- **Python 3.10 ou plus récent** (testé avec Python 3.14)
- `pip`
- Aucun serveur ni base de données n'est nécessaire.

## Installation

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> Sous Windows, si la commande `python` n'est pas reconnue, utilisez `py -m ...`.

## Lancement

### Application web (interface Streamlit)

```bash
python -m streamlit run app.py
```

L'application s'ouvre dans le navigateur (par défaut `http://localhost:8501`).

L'interface comporte cinq pages :

1. **Aperçu** — indicateurs clés, répartition des sentiments, motifs, tendance par période.
2. **Comparaisons** — produits, canaux et matrice Produit × Canal (effectifs toujours affichés).
3. **Priorités** — file d'avis priorisée, onglets Incohérences / Sans note / Sans thème et inspecteur détaillé.
4. **Ajouter un avis** — saisie manuelle d'un avis, avec note facultative.
5. **Qualité & Exports** — journal des doublons, exports CSV/Excel/HTML, e-mails d'alerte et de synthèse.

> Au démarrage, aucun jeu de données n'est chargé automatiquement : importez un fichier ou saisissez un avis.

### Pipeline en ligne de commande

```bash
python main.py --input data/raw/avis_bruts.csv
```

Options :

- `--input <chemin>` : fichier `.csv`, `.xlsx` ou `.xls` à analyser (obligatoire)
- `--freq M|W` : synthèse mensuelle (`M`, par défaut) ou hebdomadaire (`W`)
- `--send-smtp` : tente un envoi SMTP réel si les variables d'environnement sont configurées

Le pipeline écrit les données analysées dans `data/processed/` et les rapports dans `exports/` (dossiers générés automatiquement, ignorés par Git).

---

## Jeux de données fournis

| Fichier | Description | Utilisation |
| :--- | :--- | :--- |
| `data/raw/avis_bruts.csv` | Jeu de données académique principal : **132 lignes brutes → 120 avis uniques**, 6 produits, 5 canaux, 12 doublons documentés (6 exacts + 6 normalisés), 10 avis uniques sans note. | `python main.py --input data/raw/avis_bruts.csv` ou import dans l'interface |
| `data/raw/raw_reviews.csv` | **Fichier CSV de test supplémentaire** fourni pour vérifier l'import : 120 lignes, 6 produits, 4 canaux, séparateur virgule (UTF-8 avec BOM), colonne `commentaire` (alias accepté). Après nettoyage : 114 avis uniques (6 doublons exacts), 5 avis sans note. | `python main.py --input data/raw/raw_reviews.csv` ou import dans l'interface |

Les deux fichiers sont importables directement dans l'application **sans préparation**.

---

## Format des fichiers importés

- **Formats** : `.csv` (UTF-8 / UTF-8 BOM / CP1252 / Latin-1 ; séparateurs `,`, `;` ou tabulation détectés automatiquement), `.xlsx`, `.xls`.
- **Colonne obligatoire** : `commentaire_brut` — alias acceptés : `commentaire`, `avis`, `texte`, `text`, `feedback`, `review`, `message`.
- **Colonnes recommandées** : `produit` (`product`, `article`), `canal` (`channel`, `source`), `date` (`date_avis`), `id_avis` (`id`, `avis_id`, `reference`).
- **Colonne optionnelle** : `note` (`rating`, `score`, `etoiles`, `stars`), de 1 à 5. Une note absente ou invalide est conservée comme « sans note » et l'avis reste analysable.
- Un **modèle CSV vide** est téléchargeable depuis l'interface.

---

## Exports et e-mails

- `exports/liste_priorisee.csv` : file priorisée complète.
- `exports/synthese_periodes.csv` : synthèse des évolutions par période.
- `exports/rapport_feedbacks.xlsx` : classeur à 8 onglets (Synthèse, Liste Priorisée, Produits, Canaux, Évolution Périodes, Incohérences, Sans Note, Doublons Supprimés).
- `exports/rapport_synthese.html` : rapport synthétique imprimable.
- **E-mails** : par défaut, enregistrement local en `.eml` et `.html` dans `exports/emails_simules/` (aucun envoi réel). Le mode Gmail de l'interface demande l'adresse expéditrice et un mot de passe d'application Google au moment de l'envoi ; **aucun mot de passe n'est stocké dans le projet**.

Variables d'environnement optionnelles pour `--send-smtp` :

| Variable | Défaut | Rôle |
| :--- | :--- | :--- |
| `SMTP_HOST` | non défini | Serveur SMTP |
| `SMTP_PORT` | `587` | Port SMTP (TLS) |
| `SMTP_USER` | non défini | Identifiant SMTP |
| `SMTP_PASSWORD` | non défini | Mot de passe ou mot de passe d'application |
| `ALERT_RECIPIENT` | `qualite@entreprise.local` | Destinataire des alertes |

---

## Tests

```bash
python -m pytest -v
```

Les 15 tests couvrent le chargement de fichiers, la saisie manuelle, les quatre exigences, les scénarios de validation, les exports et la simulation d'e-mails. Les fichiers générés par les tests sont isolés dans un dossier temporaire : le projet reste propre après exécution.

---

## Structure du projet

```text
Feedscope/
├── app.py                      # Interface web Streamlit (5 pages)
├── main.py                     # Point d'entrée CLI
├── theme.py                    # Thème et styles de l'interface
├── src/
│   ├── config.py               # Paramètres, seuils, chemins, poids
│   ├── cleaning.py             # Nettoyage et déduplication documentée
│   ├── lexicons.py             # Lexiques sentiment et thèmes
│   ├── sentiment.py            # Analyse de sentiment et classification
│   ├── analysis.py             # Incohérences et score de priorité
│   ├── reporting.py            # Comparaisons, périodes et exports
│   ├── email_notifier.py       # Génération et envoi optionnel d'e-mails
│   └── pipeline.py             # Orchestration et import des fichiers
├── tests/
│   └── test_validation.py      # 15 tests de validation
├── data/raw/
│   ├── avis_bruts.csv          # Jeu de données académique principal
│   └── raw_reviews.csv         # Fichier CSV de test supplémentaire
├── assets/logo.svg             # Logo / favicon
├── .streamlit/config.toml      # Configuration Streamlit
├── requirements.txt
└── .gitignore
```

Les dossiers `data/processed/` et `exports/` sont créés automatiquement à l'exécution.

---

## Identité visuelle

Interface intégralement en français, thème sombre **Aetheris Telemetry** :

- Surfaces : `#151219` (fond), `#100D14` (rail), `#1E1A22` (cartes), bordures `#524534`
- Accents : ambre `#F5A623`, cyan `#00E3FD`
- Sentiments : positif `#1EE0A1`, neutre `#F5A623`, négatif `#FF3B5C`
- Polices : `Space Grotesk` (titres), `Commissioner` (texte), `Space Mono` (chiffres), avec polices système en repli
