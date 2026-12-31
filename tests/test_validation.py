"""Tests automatisés de validation couvrant toutes les exigences et scénarios."""

from __future__ import annotations

import pandas as pd
import pytest

import src.email_notifier as email_notifier
import src.pipeline as pipeline_module
import src.reporting as reporting_module
from src.analysis import compute_inconsistencies_and_priority, sort_prioritized_stable
from src.cleaning import clean_and_deduplicate
from src.config import NO_TOPIC_LABEL, PRODUCTS, RAW_REVIEWS_PATH
from src.email_notifier import generate_critical_alert_email, generate_periodic_digest_email
from src.pipeline import (
    append_manual_review,
    build_blank_csv_template,
    export_all_reports,
    load_feedback_file_from_path,
    load_uploaded_feedback_file,
    run_pipeline,
)
from src.sentiment import analyze_review_text, apply_sentiment_and_topics


@pytest.fixture(autouse=True)
def _isolate_generated_files(monkeypatch, tmp_path):
    """Redirige les exports, e-mails et fichiers traités vers un dossier temporaire."""
    exports_dir = tmp_path / "exports"
    emails_dir = exports_dir / "emails_simules"
    processed_dir = tmp_path / "processed"
    emails_dir.mkdir(parents=True)
    processed_dir.mkdir(parents=True)

    monkeypatch.setattr(pipeline_module, "ensure_directories", lambda: None)
    monkeypatch.setattr(reporting_module, "ensure_directories", lambda: None)
    monkeypatch.setattr(email_notifier, "ensure_directories", lambda: None)

    monkeypatch.setattr(email_notifier, "EMAILS_DIR", emails_dir)
    monkeypatch.setattr(pipeline_module, "PROCESSED_REVIEWS_PATH", processed_dir / "avis_analyses.csv")
    monkeypatch.setattr(pipeline_module, "DUPLICATES_LOG_PATH", processed_dir / "journal_doublons.csv")
    monkeypatch.setattr(reporting_module, "PRIORITIZED_EXPORT_PATH", exports_dir / "liste_priorisee.csv")
    monkeypatch.setattr(reporting_module, "PERIOD_SUMMARY_EXPORT_PATH", exports_dir / "synthese_periodes.csv")
    monkeypatch.setattr(reporting_module, "EXCEL_REPORT_PATH", exports_dir / "rapport_feedbacks.xlsx")
    monkeypatch.setattr(reporting_module, "HTML_REPORT_PATH", exports_dir / "rapport_synthese.html")


@pytest.fixture()
def full_outputs():
    df_raw = load_feedback_file_from_path(RAW_REVIEWS_PATH)
    return run_pipeline(df_raw=df_raw, period_freq="M", persist_files=False)


def test_upload_loader_handles_aliases_and_rejects_invalid_files():
    csv_bytes = (
        "product,channel,rating,date,review\n"
        "Casque Audio X200,Web,5,2026-12-01,Qualité excellente !\n"
    ).encode("utf-8")
    df = load_uploaded_feedback_file(csv_bytes, "clients.csv")
    assert len(df) == 1
    assert {"id_avis", "produit", "canal", "note", "date", "commentaire_brut"}.issubset(df.columns)

    template = build_blank_csv_template()
    assert b"commentaire_brut" in template

    with pytest.raises(ValueError):
        load_uploaded_feedback_file(b"foo,bar\n1,2\n", "bad.csv")


def test_manual_review_is_added_with_generated_id_and_analyzed(full_outputs):
    updated_raw, review_id = append_manual_review(
        full_outputs.df_raw,
        comment="Livraison très rapide, merci !",
        product="Casque Audio X200",
        channel="Web",
        review_date="2026-12-29",
    )

    assert review_id.startswith("MAN-")
    added_review = updated_raw[updated_raw["id_avis"] == review_id].iloc[0]
    assert added_review["note"] is pd.NA or pd.isna(added_review["note"])
    outputs = run_pipeline(updated_raw, persist_files=False)
    analyzed_review = outputs.df_analyzed[outputs.df_analyzed["id_avis"] == review_id].iloc[0]
    assert pd.isna(analyzed_review["note"])
    assert analyzed_review["sentiment"] == "Positif"


def test_manual_review_can_start_a_dataset_without_rating():
    raw, review_id = append_manual_review(
        None,
        comment="Le service client a répondu rapidement.",
        product="Produit personnalisé",
        channel="Support Chat",
        review_date="2026-12-29",
    )

    outputs = run_pipeline(raw, persist_files=False)
    assert outputs.df_analyzed.iloc[0]["id_avis"] == review_id
    assert pd.isna(outputs.df_analyzed.iloc[0]["note"])


def test_manual_review_rejects_missing_fields_and_duplicate_ids(full_outputs):
    with pytest.raises(ValueError, match="commentaire est obligatoire"):
        append_manual_review(
            full_outputs.df_raw,
            comment=" ",
            product="Casque Audio X200",
            channel="Web",
            review_date="2026-12-29",
        )

    with pytest.raises(ValueError, match="existe déjà"):
        append_manual_review(
            full_outputs.df_raw,
            comment="Un nouvel avis.",
            product="Casque Audio X200",
            channel="Web",
            review_date="2026-12-29",
            review_id="AV-001",
        )


def test_exigence1_120_unique_reviews_6_products_and_documented_duplicates(full_outputs):
    rep = full_outputs.cleaning_report
    df = full_outputs.df_analyzed
    df_dup = full_outputs.df_duplicates

    assert rep.nb_uniques == 120
    assert len(df) == 120
    assert rep.nb_doublons_supprimes == 12
    assert len(df_dup) == 12
    assert rep.nb_doublons_exacts >= 1
    assert rep.nb_doublons_normalises >= 1
    assert set(df["produit"].unique()) == set(PRODUCTS)
    assert {"id_supprime", "id_conserve", "motif_doublon", "commentaire_brut"}.issubset(df_dup.columns)


def test_exigence2_negation_and_intensifier_in_lexicon():
    res_neg1 = analyze_review_text("Je ne suis pas satisfait du tout, produit mauvais.")
    res_neg2 = analyze_review_text("Je ne recommande pas ce produit.")
    res_pos = analyze_review_text("Livraison rapide et sans problème, très fiable.")
    res_neutral = analyze_review_text("Commande effectuée mardi.")

    assert res_neg1.sentiment == "Négatif"
    assert res_neg1.score_sentiment < -0.15
    assert res_neg2.sentiment == "Négatif"
    assert res_pos.sentiment == "Positif"
    assert res_neutral.sentiment == "Neutre"


def test_exigence2_topics_and_keep_unrecognized_topic(full_outputs):
    df = full_outputs.df_analyzed
    unrecognized = df[df["theme_principal"] == NO_TOPIC_LABEL]
    assert len(unrecognized) >= 3

    res = analyze_review_text("Globalement satisfait, merci beaucoup.")
    assert res.themes_detectes == [NO_TOPIC_LABEL]
    assert res.theme_principal == NO_TOPIC_LABEL

    multi = analyze_review_text("Livraison en retard et prix trop cher, produit cassé.")
    assert "Livraison" in multi.themes_detectes
    assert "Prix" in multi.themes_detectes
    assert "Qualité" in multi.themes_detectes


def test_validation_scenario_1_five_star_negative_review_flagged(full_outputs):
    df = full_outputs.df_analyzed
    av1 = df[df["id_avis"] == "AV-001"].iloc[0]

    assert int(av1["note"]) == 5
    assert av1["sentiment"] == "Négatif"
    assert bool(av1["est_incoherent"]) is True
    assert av1["statut_coherence"] == "Note élevée / Texte négatif"
    assert av1["niveau_priorite"] in {"Critique", "Haute"}

    av4 = df[df["id_avis"] == "AV-004"].iloc[0]
    assert int(av4["note"]) == 1
    assert av4["sentiment"] == "Positif"
    assert bool(av4["est_incoherent"]) is True
    assert av4["statut_coherence"] == "Note basse / Texte positif"


def test_validation_scenario_2_missing_rating_remains_analyzable(full_outputs):
    df = full_outputs.df_analyzed
    no_note = df[df["note"].isna()]
    assert len(no_note) >= 5

    for col in ["sentiment", "score_sentiment", "theme_principal", "score_priorite", "niveau_priorite"]:
        assert no_note[col].isna().sum() == 0

    av5 = df[df["id_avis"] == "AV-005"].iloc[0]
    assert pd.isna(av5["note"])
    assert bool(av5["note_manquante"]) is True
    assert av5["statut_coherence"] == "Sans note (analysable)"
    assert av5["sentiment"] == "Négatif"
    assert av5["theme_principal"] == "Qualité"
    assert float(av5["score_priorite"]) > 0


def test_validation_scenario_3_priority_tie_breaker_is_stable():
    df_tie = pd.DataFrame(
        [
            {
                "id_avis": "T-003",
                "date": "2026-10-10",
                "produit": "Casque Audio X200",
                "canal": "Web",
                "note": 2,
                "score_sentiment": -0.6,
                "sentiment": "Négatif",
                "est_incoherent": False,
                "negativite_score": 0.65,
                "anciennete_jours": 77,
                "score_priorite": 58.25,
            },
            {
                "id_avis": "T-001",
                "date": "2026-10-10",
                "produit": "Casque Audio X200",
                "canal": "E-mail",
                "note": 2,
                "score_sentiment": -0.6,
                "sentiment": "Négatif",
                "est_incoherent": False,
                "negativite_score": 0.65,
                "anciennete_jours": 77,
                "score_priorite": 58.25,
            },
            {
                "id_avis": "T-002",
                "date": "2026-10-10",
                "produit": "Casque Audio X200",
                "canal": "Support Chat",
                "note": 5,
                "score_sentiment": -0.6,
                "sentiment": "Négatif",
                "est_incoherent": True,
                "negativite_score": 0.65,
                "anciennete_jours": 77,
                "score_priorite": 58.25,
            },
        ]
    )

    order_a = sort_prioritized_stable(df_tie)["id_avis"].tolist()
    order_b = sort_prioritized_stable(df_tie.iloc[::-1])["id_avis"].tolist()
    order_c = sort_prioritized_stable(df_tie.sample(frac=1.0, random_state=7))["id_avis"].tolist()

    assert order_a == ["T-002", "T-001", "T-003"]
    assert order_b == order_a
    assert order_c == order_a


def test_exigence4_product_and_channel_totals_and_period_summary(full_outputs):
    df_prod = full_outputs.df_products
    df_chan = full_outputs.df_channels
    df_per = full_outputs.df_periods

    assert int(df_prod["effectif_total"].sum()) == 120
    assert int(df_chan["effectif_total"].sum()) == 120
    assert len(df_prod) == 6
    assert "effectif_total" in df_prod.columns
    assert "effectif_total" in df_chan.columns
    assert int(df_per["effectif"].sum()) == 120
    assert "delta_sentiment" in df_per.columns


def test_exports_and_email_simulation(full_outputs):
    paths = export_all_reports(full_outputs)
    for path in paths.values():
        assert path.exists()
        assert path.stat().st_size > 0

    alert = generate_critical_alert_email(full_outputs.df_analyzed, send_smtp=False)
    digest = generate_periodic_digest_email(
        full_outputs.df_analyzed,
        full_outputs.df_periods,
        attachments=[paths["liste_priorisee_csv"]],
        send_smtp=False,
    )
    assert alert["html_path"].exists()
    assert alert["eml_path"].exists()
    assert digest["html_path"].exists()
    assert digest["eml_path"].exists()
    assert alert["count_alerts"] >= 1
    for result in (alert, digest):
        html_body = result["html_path"].read_text(encoding="utf-8")
        assert ".table-wrap { max-width: 100%; overflow-x: auto;" in html_body
        assert '<div class="table-wrap">' in html_body


def test_local_email_does_not_require_recipient(full_outputs, monkeypatch, tmp_path):
    monkeypatch.setattr(email_notifier, "EMAILS_DIR", tmp_path)

    result = generate_critical_alert_email(
        full_outputs.df_analyzed,
        recipient="",
        send_smtp=False,
    )

    assert result["recipient"] == ""
    assert result["eml_path"].exists()
    assert "To:" not in result["eml_path"].read_text(encoding="utf-8")


def test_gmail_delivery_uses_user_credentials_without_saving_email(full_outputs, monkeypatch):
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent["connection"] = (host, port, timeout)

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def starttls(self):
            sent["starttls"] = True

        def login(self, username, password):
            sent["credentials"] = (username, password)

        def send_message(self, message):
            sent["message"] = message

    monkeypatch.setattr(email_notifier.smtplib, "SMTP", FakeSMTP)

    result = generate_critical_alert_email(
        full_outputs.df_analyzed,
        recipient="recipient@example.com",
        sender="sender@gmail.com",
        send_smtp=True,
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_user="sender@gmail.com",
        smtp_password="temporary-app-password",
        save_local=False,
    )

    assert result["sent"] is True
    assert result["status"] == "E-mail envoyé à recipient@example.com."
    assert result["eml_path"] is None
    assert result["html_path"] is None
    assert sent["connection"] == ("smtp.gmail.com", 587, 10)
    assert sent["starttls"] is True
    assert sent["credentials"] == ("sender@gmail.com", "temporary-app-password")
    assert sent["message"]["From"] == "sender@gmail.com"
    assert sent["message"]["To"] == "recipient@example.com"


def test_end_to_end_single_custom_review_without_rating():
    df_custom = pd.DataFrame(
        [
            {
                "id_avis": "CUSTOM-1",
                "produit": "Casque Audio X200",
                "canal": "Web",
                "note": None,
                "date": "2026-12-20",
                "commentaire_brut": "C'est cher et le colis est arrivé abîmé!!!",
            },
            {
                "id_avis": "CUSTOM-2",
                "produit": "Casque Audio X200",
                "canal": "Web",
                "note": None,
                "date": "2026-12-21",
                "commentaire_brut": "   C'EST CHER ET LE COLIS EST ARRIVE ABIME   ",
            },
        ]
    )
    df_clean, df_dup, report = clean_and_deduplicate(df_custom)
    assert report.nb_uniques == 1
    assert report.nb_doublons_supprimes == 1
    assert df_dup.iloc[0]["id_supprime"] == "CUSTOM-2"

    df_sent = apply_sentiment_and_topics(df_clean)
    df_res = compute_inconsistencies_and_priority(df_sent, reference_date="2026-12-26")
    assert df_res.iloc[0]["sentiment"] == "Négatif"
    assert pd.isna(df_res.iloc[0]["note"])
    assert df_res.iloc[0]["score_priorite"] > 0
