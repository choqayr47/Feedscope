# FeedScope — Complete Website Documentation

This guide documents **every screen, button, input, filter, slider, tab, KPI card, chart, table, export, email action, and calculation rule** in **FeedScope** ([app.py](app.py)).

---

## Table of Contents
1. [Global Visual System & Architecture](#1-global-visual-system--architecture)
2. [Screen 0 — Upload Studio (Landing Page)](#2-screen-0--upload-studio-landing-page)
3. [Persistent Header & Navigation Bar](#3-persistent-header--navigation-bar)
4. [Shared Filter & Priority Settings Drawer](#4-shared-filter--priority-settings-drawer)
5. [Page 1 — `Aperçu` (Executive Overview)](#5-page-1--aperçu-executive-overview)
6. [Page 2 — `Comparaisons` (Products & Channels)](#6-page-2--comparaisons-products--channels)
7. [Page 3 — `Priorités` (Priority Queue & Inspector)](#7-page-3--priorités-priority-queue--inspector)
8. [Page 4 — `Ajouter un avis` (Manual Review Entry)](#8-page-4--ajouter-un-avis-manual-review-entry)
9. [Page 5 — `Qualité & Exports` (Audit, Exports & Email Automation)](#9-page-5--qualité--exports-audit-exports--email-automation)
10. [Backend Rules & Formulas Reference](#10-backend-rules--formulas-reference)
11. [Accepted File Formats & Column Aliases](#11-accepted-file-formats--column-aliases)
12. [CLI, Tests & SMTP Environment Variables](#12-cli-tests--smtp-environment-variables)

---

## 1. Global Visual System & Architecture

The application is built with **Streamlit** + **Plotly** + **Pandas** + **OpenPyXL**, styled with a custom editorial design system defined in [app.py](app.py) and [.streamlit/config.toml](.streamlit/config.toml).

| Design Token | Value | Usage |
| :--- | :--- | :--- |
| Headings & UI Font | `Plus Jakarta Sans` | Titles, nav pills, buttons, KPI values, chart titles, badges |
| Body Font | `Inter` | Paragraphs, comments, table content, secondary captions |
| Primary Background | `#F8F7F4` (Warm Off-White) | Main page canvas |
| Secondary Background | `#F0EFEA` (Soft Ivory) | Nav container, table headers, insight strips, file pill |
| Surface | `#FFFFFF` (White) | Cards, upload dropzone, charts, inspector panel |
| Primary Text | `#202321` (Deep Charcoal) | Headings, values, body copy |
| Secondary Text | `#777C78` (Muted Slate) | Descriptions, axis ticks, metadata |
| Primary Accent | `#245C48` (Deep Forest Green) | Brand mark, primary buttons, positive sentiment, trendline |
| Secondary Accent | `#A8B9A5` (Sage Green) | Dropzone border, inspector quote accent, low-risk gradient |
| Borders | `#E5E5DF` (Soft Gray) | Dividers, card outlines, axes, table borders |
| Negative / Alert | `#9E4740` (Muted Terracotta) | Negative sentiment, inconsistencies, critical KPIs |
| Warning | `#A8793E` (Warm Ochre) | Priority badges and mid-level heatmap tones |
| Neutral | `#9AA09A` (Warm Slate) | Neutral sentiment and baseline badges |

**Default Streamlit Chrome Hidden**: The default sidebar, top toolbar, hamburger menu, and footer are hidden so the interface behaves like a standalone minimalist web application.

**Data Source Rule**: There is **no fake feedback generator** and **no preloaded dataset**. Analytics use the user's uploaded file or comments entered manually, stored in `st.session_state["uploaded_df"]` for the active Streamlit session.

---

## 2. Screen 0 — Upload Studio (Landing Page)

Shown automatically when no file has been loaded yet (`uploaded_df is None`).

| Element | Type | Behavior |
| :--- | :--- | :--- |
| Top bar (`AF` · `FeedScope`) | Header | Displays brand mark and subtitle `Analyse des avis clients et suivi de la satisfaction.`. No file pill is shown yet. |
| Hero section | Static banner | Eyebrow (`Analyse lexicale · Audit qualité · Priorisation`), headline, and short explanation stating that no data is auto-generated. |
| File Upload Dropzone | `st.file_uploader` | Accepts `.csv`, `.xlsx`, and `.xls`. On upload, calls `load_uploaded_feedback_file()` to decode encoding, detect delimiter, map column aliases, validate mandatory comment column, save into session state, and immediately reload into the dashboard. Shows a clear error banner if decoding fails, the file is empty, or the comment column is missing. |
| **`Télécharger le modèle CSV vide`** | Download button | Downloads `modele_avis_clients.csv` (UTF-8 BOM, `;` separator) containing only the header row: `id_avis;produit;canal;note;date;commentaire_brut`. Contains zero synthetic rows. |
| Format Specification Grid | 3 info cards | **Colonne requise**: `commentaire_brut` (and accepted aliases). **Dimensions recommandées**: `produit`, `canal`, `date`, `id_avis`. **Notes optionnelles**: `note` (`1–5`), noting that ratingless rows remain fully analyzed. |
| **`Ou saisir un avis manuellement`** | Expandable form | Lets the user start without a file and submit a comment, product, channel, date, and optional rating/ID. A blank ID is generated automatically. The new row enters the active session dataset and goes through the normal cleaning and analysis pipeline. |

---

## 3. Persistent Header & Navigation Bar

Displayed at the top of every page after a file is uploaded.

| Element | Type | Behavior |
| :--- | :--- | :--- |
| Brand mark (`AF` · `FeedScope`) | Header | Consistent identity across pages. |
| **Active File Pill** | Status badge | Green dot + `<filename> · <N> avis uniques`, where `<N>` is the exact count after deduplication. |
| **Horizontal Pill Navigation** | Styled `st.radio` | Switches between the 5 pages without reloading the active dataset: **`Aperçu`**, **`Comparaisons`**, **`Priorités`**, **`Ajouter un avis`**, **`Qualité & Exports`**. |
| **`Changer de fichier`** | Button | Clears `st.session_state["uploaded_df"]` and `uploaded_name`, then returns to the Upload Studio so a new file can be imported. |

---

## 4. Shared Filter & Priority Settings Drawer

An expandable panel titled **`Filtres & pondérations de priorité`** (collapsed by default) available on **`Aperçu`**, **`Comparaisons`**, and **`Priorités`**. All changes immediately recompute tables, KPIs, and charts.

| Control | Widget Type | Range / Options | Effect |
| :--- | :--- | :--- | :--- |
| **`Produits`** | Multiselect | All distinct values in `produit` | Keeps only selected products in the current view (`df_view`). Empty = all products. |
| **`Canaux`** | Multiselect | All distinct values in `canal` | Keeps only selected channels in `df_view`. Empty = all channels. |
| **`Sentiments`** | Multiselect | `Positif`, `Neutre`, `Négatif` | Filters reviews by lexicon-computed sentiment label. |
| **`Thème principal`** | Multiselect | `Qualité`, `Prix`, `Livraison`, `Service`, `Sans thème` | Filters reviews by their primary recognized topic (including unrecognized reviews under `Sans thème`). |
| **`Période`** | Date range picker | Min to max valid dates in dataset | Filters `date` inclusively between start and end date (only rendered if the file contains valid dates). |
| **`Négativité`** | Slider | `0.00` to `1.00` (step `0.05`, default `0.50`) | Controls weight of the negativity component inside the 0–100 priority score. Triggers a pipeline rerun on change. |
| **`Ancienneté`** | Slider | `0.00` to `1.00` (step `0.05`, default `0.20`) | Controls weight of review age inside the priority score. Triggers a pipeline rerun on change. |
| **`Récurrence`** | Slider | `0.00` to `1.00` (step `0.05`, default `0.30`) | Controls weight of `(produit, theme_principal)` issue recurrence inside the priority score. Triggers a pipeline rerun on change. |
| **`Granularité`** | Selectbox | `Mensuelle` (default), `Hebdomadaire` | Changes time-bucket aggregation (`M` = month, `W` = week) across the trendline chart and period summary export. |

**Important behavior**:
- If the three priority weights do not sum to `1.0`, the engine **automatically normalizes** them (`w / (w_neg + w_age + w_rec)`).
- If all three sliders are set to `0.0`, the engine falls back safely to defaults (`0.50 / 0.20 / 0.30`).
- **Note**: Priority weights and granularity affect the **full pipeline** (including exports and emails), whereas `Produits`, `Canaux`, `Sentiments`, `Thème principal`, and `Période` filter the **interactive analytical views** (`Aperçu`, `Comparaisons`, `Priorités`).

---

## 5. Page 1 — `Aperçu` (Executive Overview)

Gives a quick executive reading of the filtered dataset.

### KPI Cards (Top Row)
| Card | Value Shown | Subtitle / Tone |
| :--- | :--- | :--- |
| **`Avis uniques`** | Count of filtered unique reviews (`len(df_view)`) | `<X> doublons écartés` (from the file cleaning audit). |
| **`Note moyenne`** | Mean of non-null `note` values (`X.XX / 5`, or `—` if none) | `<Y> sans note conservé(s)`. Missing ratings are excluded from the mean but kept in analysis. |
| **`Part positive`** | `%` of filtered reviews labeled `Positif` | `<pos> pos · <neu> neu · <neg> nég`. Highlighted in Deep Forest Green (`#245C48`). |
| **`Incohérences`** | Count where `est_incoherent == True` | `Écarts note vs texte`. Highlighted in Muted Terracotta (`#9E4740`) when `> 0`. |
| **`Priorité critique`** | Count where `niveau_priorite == "Critique"` | `Score ≥ 70 / 100`. Highlighted in Muted Terracotta when `> 0`. |

### Insight Strip
- **`Point d'attention principal`**: Automatically identifies the product with the **highest negative review rate** (`taux_negatif_%`) in the current filter selection and recalls the number of detected rating-vs-text inconsistencies.

### Charts
| Chart Title | Plotly Type | What It Shows & Hover Details |
| :--- | :--- | :--- |
| **`Répartition des sentiments`** | Donut (`px.pie`, `hole=0.62`) | Percentage share of `Positif` (Forest Green), `Neutre` (Warm Slate), and `Négatif` (Terracotta). Center annotation displays the total filtered count `n`. |
| **`Distribution par motif (incluant « Sans thème »)`** | Stacked bar (`px.bar`) | Volume of reviews per `theme_principal` (`Qualité`, `Prix`, `Livraison`, `Service`, `Sans thème`), stacked by sentiment. Proves that unrecognized reviews are preserved instead of discarded. |
| **`Trajectoire mensuelle / hebdomadaire — volume & sentiment`** | Dual-axis combo (`go.Figure`) | Soft Ivory bars (left Y-axis) = review count per period; Deep Forest Green spline line with markers (right Y-axis, fixed `[-1, +1]`) = average lexical sentiment score. Title updates dynamically with the `Granularité` selector. |

### Preview Table
- **`Cinq avis les plus prioritaires`**: Displays the top 5 rows of `df_view` (already sorted by the stable priority tie-breaker). Columns: `rang_priorite`, `id_avis`, `date`, `produit`, `note`, `sentiment`, `theme_principal`, `statut_coherence`, `score_priorite`, `niveau_priorite`.

---

## 6. Page 2 — `Comparaisons` (Products & Channels)

Dedicated to comparing products and channels **always alongside their sample sizes (`effectifs`)**. Organized into 3 tabs:

### Tab 1 — `Par produit`
- **Chart `Taux négatif par produit (avec effectif)`**: Horizontal bar chart sorted from lowest to highest negative rate. Color gradient runs Sage Green → Warm Ochre → Muted Terracotta. Each bar prints **`n = <effectif>`** on the outside so high percentages on tiny samples are never misleading.
- **Chart `Volume par sentiment et par produit`**: Stacked vertical bar chart showing exact counts of `Positif`, `Neutre`, and `Négatif` per product.
- **Comparison Table**: Full metrics per product (sorted by `taux_negatif_% ↓`, `effectif_total ↓`, `produit ↑`).

### Tab 2 — `Par canal`
- **Chart `Effectif collecté par canal`**: Vertical bar chart showing exact volume `n` collected per channel, colored by each channel's negative rate (`taux_negatif_%`).
- **Chart `Sentiment moyen par canal`**: Vertical bar chart showing `score_sentiment_moyen` (`[-1, +1]`), labeled with **`n = <effectif>`** outside each bar and colored from Terracotta (`-1`) through neutral gray (`0`) to Forest Green (`+1`).
- **Conditional Warning Strip (`Prudence statistique`)**: Appears automatically whenever any channel has **`effectif_total < 15`**, reminding the reader to interpret percentages cautiously on small samples.
- **Comparison Table**: Same schema grouped by `canal`.

#### Columns in Both Product & Channel Comparison Tables
| Column | Meaning |
| :--- | :--- |
| `produit` / `canal` | Dimension name |
| `effectif_total` | Total unique reviews (`n`) |
| `part_total_%` | Percentage share of the filtered dataset |
| `nb_avec_note` | Reviews with a valid `1–5` rating |
| `nb_sans_note` | Reviews with no rating (`NaN`) |
| `note_moyenne` | Average rating computed strictly on `nb_avec_note` |
| `score_sentiment_moyen` | Mean lexical sentiment score (`[-1, +1]`) |
| `nb_positif` / `nb_neutre` / `nb_negatif` | Absolute sentiment counts |
| `taux_positif_%` / `taux_negatif_%` | Share of positive / negative reviews |
| `nb_incoherences` | Count of rating-vs-text contradictions |
| `nb_critiques` | Count of `Critique` priority reviews (`≥ 70`) |
| `theme_negatif_dominant` | Most frequent `theme_principal` among negative reviews (alphabetical tie-break, or `Aucun`) |
| `priorite_moyenne` | Average 0–100 priority score |
| `alerte_petit_effectif` | `True` if `effectif_total < 15` |

### Tab 3 — `Matrice Produit × Canal`
- **Table `Effectifs croisés`**: Contingency table (`pd.crosstab`) showing counts for every `(produit, canal)` pair, plus row/column `Total` margins.
- **Heatmap `% d'avis négatifs — Produit × Canal`**: Matrix heatmap (`px.imshow`) displaying the exact `%` negative value inside each cell, shaded from soft off-green (`0%`) through warm beige (`50%`) to Muted Terracotta (`100%`).

---

## 7. Page 3 — `Priorités` (Priority Queue & Inspector)

Displays the deterministically sorted action queue, isolates edge cases, and explains every score word-by-word.

### Rule Banner
Reminds users of the **stable tie-breaking order**:
1. `score_priorite` **descending**
2. `est_incoherent` **descending** (`True` before `False`)
3. `negativite_score` **descending**
4. `anciennete_jours` **descending** (oldest first)
5. `id_avis` **ascending** (unique ID ensures total deterministic ordering)

### Sub-tabs (with live counts)
| Tab | Rows Displayed |
| :--- | :--- |
| **`Tous (n)`** | All reviews in `df_view` |
| **`Incohérences (n)`** | Only rows where `est_incoherent == True` (e.g., `5★` review with negative text or `1★` review with positive text) |
| **`Sans note (n)`** | Only rows where `note` is missing (`NaN`), confirming they stay ranked and analyzed |
| **`Sans thème (n)`** | Only rows where `theme_principal == "Sans thème"`, confirming they are preserved |

**Columns in Queue Tables**: `rang_priorite`, `id_avis`, `date`, `produit`, `canal`, `note`, `sentiment`, `score_sentiment`, `theme_principal`, `statut_coherence`, `negativite_score`, `anciennete_jours`, `recurrence_nb`, `score_priorite`, `niveau_priorite`, `commentaire_brut`.

### `Inspecteur détaillé d'un avis` (Explainability Card)
- **Selectbox**: Pick any review from `df_view` (formatted as `ID · Produit (priorité XX.XX)`).
- **Detail Panel** displays:
  - **Header**: `id_avis`, `produit`, `canal`, `date`, and `Note` (shows `Sans note` if missing).
  - **3 Status Badges**: Sentiment + numeric score, Coherence status (highlighted Terracotta if inconsistent), and Priority score + level (`Critique`, `Haute`, `Moyenne`, `Basse`).
  - **Quoted Comment**: Exact unmodified `commentaire_brut`.
  - **`Lexique positif` Chips**: Every positive word/idiom detected (prefixed with `+`).
  - **`Lexique négatif` Chips**: Every negative word/idiom detected.
  - **`Composantes priorité`**: Exact `negativite_score`, `anciennete_jours` + normalized `anciennete_score`, `recurrence_nb` + normalized `recurrence_score`, all matched `themes_detectes`, and any `expressions_inversees` (negation flips).

---

## 8. Page 4 — `Ajouter un avis` (Manual Review Entry)

The page adds a single comment to the active dataset; it can also be used from the landing page before importing a file.

| Input | Required? | Behavior |
| :--- | :---: | :--- |
| **`Produit`** | Yes | Editable text input; suggestions from the uploaded file can be selected to fill it. The value is used in product comparisons and recurrence calculations. |
| **`Canal de collecte`** | Yes | Editable text input; suggestions from the uploaded file can be selected to fill it. The value is used in channel comparisons. |
| **`Date de l'avis`** | Yes | Defaults to today and feeds period summaries and age-based priority. |
| **`Note`** | No | Optional rating from `1/5` to `5/5`; `Sans note` keeps the review analyzable. |
| **`ID avis`** | No | Blank IDs are generated as unique `MAN-...` identifiers; duplicate IDs are rejected. |
| **`Commentaire client`** | Yes | Non-empty text is analyzed by the same sentiment, topic, inconsistency, and priority pipeline as imported rows. |

Submitted comments are appended to the active dataset in Streamlit session state. They are not a persistent database record; download/export the reports if you need a copy outside the current session. If the cleaning stage identifies the new review as a duplicate, the page reports that it was excluded from the analyzed results.

---

## 9. Page 5 — `Qualité & Exports` (Audit, Exports & Email Automation)

Focused on data auditability, reporting downloads, and automated email alerts. Operates on the **complete uploaded dataset** (`df_all`).

### Top Audit KPI Cards
| Card | Value | Subtitle |
| :--- | :--- | :--- |
| **`Avis importés`** | `nb_bruts` | Uploaded filename |
| **`Doublons supprimés`** | `nb_doublons_supprimes` | `<exacts> exacts · <normalisés> normalisés` |
| **`Avis uniques finaux`** | `nb_uniques` | `<X> sans note conservé(s)` |
| **`Sans thème`** | Count with `theme_principal == "Sans thème"` | `Conservés intégralement` |

### Tab 1 — `Journal des doublons`
Audit table documenting every removed duplicate row:
- `id_supprime` (dropped review ID)
- `id_conserve` (original kept review ID)
- `motif_doublon` (`Doublon exact` or `Quasi-doublon normalisé (casse/accents/espaces/ponctuation/URL)`)
- `produit`, `canal`, `date_supprime`
- `commentaire_brut` (original text of dropped row)
- `commentaire_normalise` (normalized matching key that triggered the duplicate detection)

### Tab 2 — `Exports & Tendances`
| Button / Element | Type | Behavior |
| :--- | :--- | :--- |
| **`Liste priorisée (.csv)`** | Primary download button | Instant browser download of `liste_priorisee.csv` (`utf-8-sig`, `;` separator for French Excel, 23 columns in stable priority order). |
| **`Synthèse périodes (.csv)`** | Download button | Instant browser download of `synthese_periodes.csv` (`utf-8-sig`, `;` separator, aggregated by current `Granularité`). |
| **`Générer pack complet (Excel + HTML)`** | Action button | Writes all 4 files to `exports/` and displays a confirmation table of generated paths: `liste_priorisee.csv`, `synthese_periodes.csv`, `rapport_feedbacks.xlsx` (8 tabs: `Synthèse`, `Liste Priorisée`, `Produits`, `Canaux`, `Évolution Périodes`, `Incohérences`, `Sans Note`, `Doublons Supprimés`), and `rapport_synthese.html` (printable report styled with the same editorial palette). |
| **`Aperçu — Évolutions par période`** | Table | Displays `periode`, `effectif`, `note_moyenne`, `score_sentiment_moyen`, `nb_positif`, `nb_neutre`, `nb_negatif`, `taux_positif_%`, `taux_neutre_%`, `taux_negatif_%`, `nb_incoherences`, `nb_sans_note`, `priorite_moyenne`, `theme_negatif_dominant`, `delta_sentiment`, `delta_note`, `delta_taux_negatif_pts`. |

### Tab 3 — `Automatisation E-mails`
| Control / Button | Type | Behavior |
| :--- | :--- | :--- |
| **`Que voulez-vous faire ?`** | Radio | `Enregistrer localement` creates `.html` and `.eml` files in `exports/emails_simules/` without sending. `Envoyer via Gmail` asks for the sender's Gmail address and Google App Password and attempts SMTP delivery over TLS; these widget values are not written to project files. |
| **`Destinataire`** | Text input | Required only for Gmail sending; not needed when saving a local preview. |
| **`Générer l'alerte critique & incohérences`** | Form submit button | Builds an HTML email listing up to 10 `est_incoherent` or `Critique` reviews, then saves it locally or attempts Gmail delivery according to the selected mode. Shows an inline HTML preview and the result status. |
| **`Générer la synthèse périodique (+ CSV)`** | Form submit button | Builds a digest with `liste_priorisee.csv` and `synthese_periodes.csv` attached, then saves it locally or attempts Gmail delivery according to the selected mode. Shows an inline HTML preview and the result status. |

Gmail delivery requires a Google App Password (the account must meet Google's eligibility requirements). The password is only supplied for the current form submission; do not save it in source code or commit it. The default local-save mode sends nothing.

---

## 10. Backend Rules & Formulas Reference

### Text Cleaning & Deduplication ([src/cleaning.py](src/cleaning.py))
- Keeps `commentaire_brut` completely untouched.
- `commentaire_nettoye`: unescapes HTML entities, removes HTML tags and URLs, collapses repeated punctuation (`!!!` → `!`), collapses extra whitespace.
- `texte_normalise`: lowercases, converts apostrophes to spaces, strips Unicode accents, removes non-alphanumeric characters.
- Deduplication key: `(produit_normalise, texte_normalise)`. Rows are sorted by `(date ↑, id_avis ↑)` before scanning so the **earliest** occurrence is always retained. Empty comments are never auto-deduplicated against one another.
- Ratings outside `[1, 5]` are coerced to `NA` and marked `note_manquante = True` rather than corrupting averages or dropping the review.

### Lexicon Sentiment ([src/sentiment.py](src/sentiment.py) & [src/lexicons.py](src/lexicons.py))
- **Idiom overrides** are checked first (`sans problème`, `rien à redire`, `ne recommande pas`, `ne tient pas`, `sans plus`, etc.) and consume their constituent words to avoid double-counting or accidental negation flips.
- **Negation window**: checks up to `3` tokens before each lexicon word (`ne`, `n`, `pas`, `plus`, `jamais`, `aucun`, `aucune`, `sans`, `ni`, `rien`); if present, flips polarity × `-0.9`.
- **Intensity modifiers**: intensifiers (`très`, `vraiment`, `trop`, `extrêmement`…) × `1.4`; downtoners (`peu`, `plutôt`, `assez`…) × `0.6`.
- **Normalization**: `score_sentiment = clamp(raw_score / max(1.8, sqrt(hit_count) * 1.9), -1.0, +1.0)`, rounded to 3 decimals.
- **Thresholds**: `≥ +0.15` → `Positif`, `≤ -0.15` → `Négatif`, otherwise `Neutre`.

### Topic Classification ([src/sentiment.py](src/sentiment.py))
- Multi-label keyword matching across `Qualité`, `Prix`, `Livraison`, and `Service` (with multi-word boosts for `service après vente`, `service client`, `rapport qualité prix`).
- `theme_principal` = highest match count; ties break stably by order `Qualité → Prix → Livraison → Service`.
- If zero keywords match → `themes_detectes = "Sans thème"`, `theme_principal = "Sans thème"` (always retained).

### Inconsistency Detection ([src/analysis.py](src/analysis.py))
| Condition | `est_incoherent` | `statut_coherence` |
| :--- | :---: | :--- |
| `note` is missing (`NA`) | `False` | `Sans note (analysable)` |
| `note ≥ 4` and `sentiment == "Négatif"` | `True` | `Note élevée / Texte négatif` |
| `note ≤ 2` and `sentiment == "Positif"` | `True` | `Note basse / Texte positif` |
| `note == 3` and `|score_sentiment| ≥ 0.65` | `False` | `Note neutre / Texte très polarisé (à vérifier)` |
| Otherwise | `False` | `Cohérent` |

### Priority Formula & Levels ([src/analysis.py](src/analysis.py))
$$
\text{score\_priorite} = \text{round}\!\Big(100 \times (w_N \cdot N + w_A \cdot A_{\text{eff}} + w_R \cdot R),\; 2\Big)
$$
- **Negativity `N ∈ [0, 1]`**:
  - Missing rating: `max(0, -score_sentiment)`
  - `Note élevée / Texte négatif`: `max(text_neg, 0.85)`
  - `Note basse / Texte positif`: `max(text_neg, 0.45)`
  - Normal negative review: `0.70 × text_neg + 0.30 × rating_neg` (where `rating_neg = max(0, (3 - note) / 2)`)
  - Normal non-negative review: `0.50 × text_neg + 0.25 × rating_neg`
- **Effective Age `A_eff ∈ [0, 1]`**: `min(age_days / 180, 1.0)` relative to reference date `2026-12-26`, applied only when `N > 0` or `est_incoherent == True` (otherwise `0.0`, so old glowing 5★ reviews don't outrank urgent complaints).
- **Recurrence `R ∈ [0, 1]`**: count of problematic reviews (`Négatif` or `est_incoherent`) sharing the same `(produit, theme_principal)`, divided by the maximum count observed across all pairs (applied when `N > 0` or `est_incoherent == True`).
- **Levels**: `Critique` (`≥ 70`), `Haute` (`45–69.99`), `Moyenne` (`20–44.99`), `Basse` (`< 20`).

---

## 11. Accepted File Formats & Column Aliases

The uploader accepts **`.csv`** (auto-detects UTF-8 BOM / UTF-8 / CP1252 / Latin-1 and `;` / `,` / `\t` separators) and **`.xlsx` / `.xls`**.

| Standard Column | Accepted Header Aliases (case-insensitive) | Required? |
| :--- | :--- | :---: |
| `commentaire_brut` | `commentaire`, `avis`, `texte`, `text`, `feedback`, `review`, `message` | **Yes** |
| `id_avis` | `id`, `avis_id`, `reference` | No (auto-numbered `AV-001…` if absent/blank) |
| `produit` | `product`, `article` | Recommended (defaults to `Produit non précisé`) |
| `canal` | `channel`, `source` | Recommended (defaults to `Canal non précisé`) |
| `note` | `rating`, `score`, `etoiles`, `stars` | No (blank = kept as ratingless) |
| `date` | `date_avis` | Recommended |

---

## 12. CLI, Tests & SMTP Environment Variables

```powershell
# Start the web application
python -m streamlit run app.py

# Run the CLI pipeline on any CSV or Excel file
python main.py --input data/raw/avis_bruts_test.xlsx
python main.py --input data/raw/avis_bruts_test.xlsx --freq W --send-smtp

# Run automated validation tests (10 tests)
python -m pytest -v
```

### Optional SMTP Environment Variables
If left unset, the app operates safely in local **simulation mode** (`.html` + `.eml` files saved in `exports/emails_simules/`):

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `SMTP_HOST` | *(unset)* | SMTP server hostname |
| `SMTP_PORT` | `587` | TLS port |
| `SMTP_USER` | *(unset)* | SMTP login username |
| `SMTP_PASSWORD` | *(unset)* | SMTP password / app password |
| `ALERT_RECIPIENT` | `qualite@entreprise.local` / `direction@entreprise.local` | Default recipient address |
