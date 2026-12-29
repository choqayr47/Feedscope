"""Point d'entrée CLI pour analyser un fichier d'avis clients (CSV ou Excel)."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.email_notifier import generate_critical_alert_email, generate_periodic_digest_email
from src.pipeline import export_all_reports, load_feedback_file_from_path, run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyse des feedbacks clients depuis un fichier CSV ou Excel."
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Chemin vers le fichier de feedbacks (.csv ou .xlsx) à analyser.",
    )
    parser.add_argument(
        "--freq",
        choices=["M", "W"],
        default="M",
        help="Période d'agrégation pour la synthèse temporelle (M=mois, W=semaine).",
    )
    parser.add_argument(
        "--send-smtp",
        action="store_true",
        help="Tente l'envoi SMTP réel si les variables d'environnement sont configurées.",
    )
    args = parser.parse_args()

    df_raw = load_feedback_file_from_path(args.input)
    outputs = run_pipeline(df_raw=df_raw, period_freq=args.freq, persist_files=True)
    exported = export_all_reports(outputs)

    alert_email = generate_critical_alert_email(outputs.df_analyzed, send_smtp=args.send_smtp)
    digest_email = generate_periodic_digest_email(
        outputs.df_analyzed,
        outputs.df_periods,
        attachments=[exported["liste_priorisee_csv"], exported["synthese_periodes_csv"]],
        send_smtp=args.send_smtp,
    )

    rep = outputs.cleaning_report
    print("=== SYNTHÈSE DU NETTOYAGE ===")
    print(f"Avis bruts chargés       : {rep.nb_bruts}")
    print(
        f"Doublons supprimés       : {rep.nb_doublons_supprimes} "
        f"(exacts={rep.nb_doublons_exacts}, normalisés={rep.nb_doublons_normalises})"
    )
    print(f"Avis uniques analysés    : {rep.nb_uniques}")
    print(f"Avis sans note conservés : {rep.nb_notes_manquantes}")

    df = outputs.df_analyzed
    print("\n=== INDICATEURS CLÉS ===")
    print(
        f"Positifs / Neutres / Négatifs : {(df['sentiment'] == 'Positif').sum()} / "
        f"{(df['sentiment'] == 'Neutre').sum()} / {(df['sentiment'] == 'Négatif').sum()}"
    )
    print(f"Incohérences détectées        : {int(df['est_incoherent'].sum())}")
    print(f"Avis sans thème reconnu       : {int((df['theme_principal'] == 'Sans thème').sum())}")
    print(f"Avis de priorité Critique     : {int((df['niveau_priorite'] == 'Critique').sum())}")

    print("\n=== FICHIERS EXPORTÉS ===")
    for label, path in exported.items():
        print(f"- {label}: {path}")
    print(f"- alerte_email: {alert_email['html_path']} ({alert_email['status']})")
    print(f"- synthese_email: {digest_email['html_path']} ({digest_email['status']})")


if __name__ == "__main__":
    main()
