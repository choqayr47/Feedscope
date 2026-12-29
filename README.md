# FeedScope — Gestion et analyse des feedbacks clients (Projet 15)

**Des retours clients aux décisions concrètes.**

Application Python permettant d'importer des fichiers d'avis clients (`.csv`, `.xlsx`, `.xls`) ou d'ajouter un avis manuellement, nettoyer et dédupliquer les données de façon documentée, analyser les sentiments par lexique, détecter les incohérences note/texte, prioriser le traitement selon une règle stable, visualiser les évolutions et exporter les rapports/alertes.

## Identité visuelle
- Palette sobre : bleu marine (`#0F1F3A`), bleu (`#1D4ED8`), blanc (`#FFFFFF`) et gris-bleu clair (`#F6F8FB`, `#EDF1F6`, `#DCE2EA`).
- Police : `Inter` (système en repli).
- Interface intégralement en français.

## Installation & Lancement

```powershell
python -m pip install -r requirements.txt
```

### Lancer l'application web
```powershell
python -m streamlit run app.py
```

### Exécuter le pipeline en ligne de commande
```powershell
python main.py --input data/raw/avis_bruts.csv
```
Options :
- `--freq W` : synthèse hebdomadaire (`M` mensuelle par défaut)
- `--send-smtp` : tente l'envoi SMTP réel si les variables d'environnement sont configurées

### E-mails depuis l'interface
- Le mode par défaut enregistre l'e-mail en `.eml` et `.html` localement, sans l'envoyer.
- Le mode Gmail demande l'adresse expéditrice et un mot de passe d'application Google au moment de l'envoi.
- Le mot de passe n'est pas écrit dans les fichiers du projet. Ne le mettez jamais dans le code ou dans Git.

### Lancer les tests de validation
```powershell
python -m pytest -v
```

## Format des fichiers importés
- Formats acceptés : `.csv` (UTF-8 / Latin-1, séparateurs `,`, `;` ou tabulation), `.xlsx`, `.xls`
- Colonne requise : `commentaire_brut` (alias acceptés : `commentaire`, `avis`, `texte`, `review`)
- Colonnes recommandées : `produit`, `canal`, `date`, `id_avis`
- Colonne optionnelle : `note` (valeurs de 1 à 5). Les avis sans note restent analysables.
- Dans l'interface, la page **Ajouter un avis** permet aussi de saisir un commentaire, son produit, son canal, sa date et une note facultative. L'identifiant est généré automatiquement s'il n'est pas renseigné.

## Données de test académiques
Le fichier `data/raw/avis_bruts.csv` (132 lignes brutes → 120 avis uniques après déduplication) est séparé du fonctionnement normal de l'application : aucun avis n'est chargé automatiquement. L'utilisateur peut importer un fichier ou commencer avec la saisie manuelle. Les avis saisis sont ajoutés au jeu de données actif dans la session Streamlit.
