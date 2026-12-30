# FeedScope : thème Aetheris Telemetry

## Mapping
| Token du ZIP | Composant FeedScope |
|---|---|
| surface #151219 / surface-container-lowest #100D14 | fond de page / rail latéral |
| surface-container-low #1E1A22 + bordure #524534 | cartes KPI, panneaux, graphiques, formulaires (rayon 12px) |
| primary-container #F5A623 | logo, navigation active, bouton principal |
| secondary-container #00E3FD | focus clavier, point du fichier actif, citation d'avis |
| #1EE0A1 / #F5A623 / #FF3B5C | Positif / Neutre / Négatif |
| Critique / Haute / Moyenne / Basse : #FF3B5C / #E06D44 / #F5A623 / #1EE0A1 | badge de priorité de l'inspecteur |
| chart S1 à S6 | palette catégorielle par défaut de Plotly |
| chart-grid #332A24 | grilles |
| Space Grotesk / Commissioner / Space Mono | titres / texte / KPI |

Choix personnel : la correspondance des niveaux de sévérité n'est pas définie dans le ZIP.

## Non repris de la maquette
Profil utilisateur, « Verified Buyers », « Last 30 days », NPS et tendances en % : fonctions inexistantes ou données fictives.
Les rapports HTML/Excel et les e-mails exportés reprennent la palette du site (les CSV n’ont pas de style).

## Checklist
Déjà passée par tests automatiques :
- [x] Les 5 pages sans exception (fichier complet, puis fichier d'un seul avis sans note ni thème)
- [x] Filtres donnant 0 résultat sur Aperçu, Comparaisons, Priorités
- [x] Ajout manuel : 132 -> 133 lignes en session, fichier source inchangé
- [x] Pack complet, alerte critique et synthèse en mode simulation
- [x] 15 tests pytest ; résultats d'analyse et synthèse par période identiques avant/après

À vérifier à la main :
- [ ] Aperçu : graphiques et infobulles lisibles
- [ ] Comparaisons : les 3 sous-onglets
- [ ] Priorités : inspecteur d'un avis Critique puis Basse
- [ ] Ajouter un avis : suggestions produit/canal
- [ ] Qualité & Exports : ouvrir les CSV et l'Excel téléchargés ou générés
- [ ] Envoi Gmail réel (non testé)
- [ ] Mobile : ouvrir et fermer le menu latéral
- [ ] Polices Google (repli système hors ligne)
