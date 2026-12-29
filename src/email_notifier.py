"""Génération locale et envoi optionnel d'e-mails d'alertes et de synthèses."""

from __future__ import annotations

import html
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import pandas as pd

from src.config import EMAILS_DIR, ensure_directories


def _build_message(
    subject: str,
    html_body: str,
    sender: str,
    recipient: str,
    attachments: list[Path] | None = None,
) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    if recipient:
        msg["To"] = recipient
    msg.set_content("Veuillez activer le rendu HTML pour consulter ce rapport.")
    msg.add_alternative(html_body, subtype="html")

    for path in attachments or []:
        if path and path.exists():
            data = path.read_bytes()
            msg.add_attachment(
                data,
                maintype="text",
                subtype="csv" if path.suffix.lower() == ".csv" else "octet-stream",
                filename=path.name,
            )
    return msg


def _send_via_smtp_if_configured(
    msg: EmailMessage,
    *,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
    smtp_user: str | None = None,
    smtp_password: str | None = None,
) -> tuple[bool, str]:
    """Envoie par SMTP avec des paramètres de session ou ceux de l'environnement."""
    host = smtp_host or os.getenv("SMTP_HOST")
    user = smtp_user or os.getenv("SMTP_USER")
    password = smtp_password or os.getenv("SMTP_PASSWORD")
    port = smtp_port or int(os.getenv("SMTP_PORT", "587"))

    if not (host and user and password):
        return False, "Envoi impossible : configuration SMTP incomplète."

    try:
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True, f"E-mail envoyé à {msg['To']}."
    except Exception as exc:  # pragma: no cover - dépend de l'environnement réseau
        return False, f"Échec de l'envoi SMTP : {exc}"


def _save_email_locally(
    message: EmailMessage,
    html_body: str,
    html_path: Path,
    eml_path: Path,
) -> None:
    html_path.write_text(html_body, encoding="utf-8")
    eml_path.write_bytes(message.as_bytes())


def generate_critical_alert_email(
    df_prioritized: pd.DataFrame,
    recipient: str | None = None,
    sender: str | None = None,
    send_smtp: bool = False,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
    smtp_user: str | None = None,
    smtp_password: str | None = None,
    save_local: bool = True,
) -> dict:
    """Crée une alerte e-mail ciblant les incohérences critiques (ex: 5★ texte négatif) et avis Critiques."""
    ensure_directories()
    target = (
        recipient
        if recipient is not None
        else os.getenv("ALERT_RECIPIENT", "qualite@entreprise.local")
    )

    alerts_df = df_prioritized[
        df_prioritized["est_incoherent"] | (df_prioritized["niveau_priorite"] == "Critique")
    ].head(10)

    rows_html = ""
    for _, row in alerts_df.iterrows():
        note_str = "Sans note" if pd.isna(row["note"]) else f"{int(row['note'])}/5"
        rows_html += (
            f"<tr>"
            f"<td>{html.escape(str(row['id_avis']))}</td>"
            f"<td>{html.escape(str(row['produit']))}</td>"
            f"<td>{html.escape(note_str)}</td>"
            f"<td>{html.escape(str(row['sentiment']))} ({row['score_sentiment']})</td>"
            f"<td>{html.escape(str(row['statut_coherence']))}</td>"
            f"<td><strong>{row['score_priorite']}</strong> ({html.escape(str(row['niveau_priorite']))})</td>"
            f"<td>{html.escape(str(row['commentaire_brut']))}</td>"
            f"</tr>"
        )

    subject = f"[ALERTE FEEDBACK] {len(alerts_df)} avis critique(s) / incohérent(s) à traiter"
    html_body = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><style>
body {{ font-family: 'Inter', 'Segoe UI', Arial, sans-serif; color: #0F1F3A; background: #F6F8FB; margin: 0; padding: 20px; }}
.card {{ background: #FFFFFF; border: 1px solid #DCE2EA; border-radius: 10px; overflow: hidden; }}
.head {{ background: #0F1F3A; color: #FFFFFF; padding: 14px 20px; }}
.head h2 {{ margin: 0; font-size: 16px; font-weight: 600; color: #FFFFFF; }}
.body {{ padding: 18px 20px; }}
p {{ color: #64748B; font-size: 13px; margin: 0 0 14px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 12px; border: 1px solid #DCE2EA; }}
.table-wrap {{ max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
.table-wrap table {{ min-width: 900px; }}
th, td {{ border-bottom: 1px solid #DCE2EA; padding: 8px 10px; text-align: left; vertical-align: top; }}
th {{ background: #EDF1F6; color: #0F1F3A; font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
</style></head><body><div class="card">
<div class="head"><h2>FeedScope — Alerte avis critiques &amp; incohérences</h2></div>
<div class="body">
<p>Généré le {datetime.now().strftime('%Y-%m-%d %H:%M')} · <strong>{len(alerts_df)}</strong> avis prioritaires nécessitent une revue rapide.</p>
<div class="table-wrap">
<table>
  <thead><tr>
    <th>ID</th><th>Produit</th><th>Note</th><th>Sentiment</th><th>Cohérence</th><th>Priorité</th><th>Commentaire</th>
  </tr></thead>
  <tbody>{rows_html}</tbody>
</table>
</div>
</div></div></body></html>"""

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_path = EMAILS_DIR / f"alerte_critique_{ts}.html"
    eml_path = EMAILS_DIR / f"alerte_critique_{ts}.eml"

    sender_address = sender or smtp_user or os.getenv(
        "SMTP_USER", "alertes-feedback@entreprise.local"
    )
    msg = _build_message(
        subject=subject,
        html_body=html_body,
        sender=sender_address,
        recipient=target,
    )

    sent = False
    status_msg = "Aperçu généré en mode simulation."
    if send_smtp:
        sent, status_msg = _send_via_smtp_if_configured(
            msg,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_user=smtp_user,
            smtp_password=smtp_password,
        )
    if save_local:
        _save_email_locally(msg, html_body, html_path, eml_path)

    return {
        "type": "alerte_critique",
        "subject": subject,
        "recipient": target,
        "count_alerts": len(alerts_df),
        "html_path": html_path if save_local else None,
        "eml_path": eml_path if save_local else None,
        "html_body": html_body,
        "sent": sent,
        "status": status_msg,
    }


def generate_periodic_digest_email(
    df_prioritized: pd.DataFrame,
    df_periods: pd.DataFrame,
    attachments: list[Path] | None = None,
    recipient: str | None = None,
    sender: str | None = None,
    send_smtp: bool = False,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
    smtp_user: str | None = None,
    smtp_password: str | None = None,
    save_local: bool = True,
) -> dict:
    """Crée un e-mail de synthèse périodique avec KPIs clés et pièces jointes CSV."""
    ensure_directories()
    target = (
        recipient
        if recipient is not None
        else os.getenv("ALERT_RECIPIENT", "direction@entreprise.local")
    )

    n_total = len(df_prioritized)
    n_pos = int((df_prioritized["sentiment"] == "Positif").sum())
    n_neg = int((df_prioritized["sentiment"] == "Négatif").sum())
    n_inc = int(df_prioritized["est_incoherent"].sum())
    note_avg = (
        f"{df_prioritized['note'].mean():.2f}/5"
        if df_prioritized["note"].notna().any()
        else "N/A"
    )
    last_period_html = ""
    if not df_periods.empty:
        last_period_html = df_periods.tail(3).to_html(index=False, escape=True)

    subject = f"[SYNTHÈSE FEEDBACK] Rapport périodique ({n_total} avis analysés)"
    html_body = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><style>
body {{ font-family: 'Inter', 'Segoe UI', Arial, sans-serif; color: #0F1F3A; background: #F6F8FB; margin: 0; padding: 20px; }}
.card {{ background: #FFFFFF; border: 1px solid #DCE2EA; border-radius: 10px; overflow: hidden; }}
.head {{ background: #0F1F3A; color: #FFFFFF; padding: 14px 20px; }}
.head h2 {{ margin: 0; font-size: 16px; font-weight: 600; color: #FFFFFF; }}
.body {{ padding: 18px 20px; }}
h3 {{ color: #0F1F3A; font-size: 13.5px; margin: 16px 0 8px 0; }}
ul {{ list-style: none; padding: 0; margin: 0 0 14px 0; display: flex; flex-wrap: wrap; gap: 10px; }}
li {{ background: #EDF1F6; border: 1px solid #DCE2EA; border-radius: 6px; padding: 7px 11px; font-size: 12.5px; color: #0F1F3A; }}
table {{ border-collapse: collapse; width: 100%; font-size: 12px; border: 1px solid #DCE2EA; }}
.table-wrap {{ max-width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
.table-wrap table {{ min-width: 900px; }}
th, td {{ border-bottom: 1px solid #DCE2EA; padding: 8px 10px; text-align: left; }}
th {{ background: #EDF1F6; color: #0F1F3A; font-weight: 600; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }}
.foot {{ color: #64748B; font-size: 12px; margin-top: 14px; }}
</style></head><body><div class="card">
<div class="head"><h2>FeedScope — Synthèse périodique</h2></div>
<div class="body">
<ul>
  <li><strong>Avis uniques :</strong> {n_total}</li>
  <li><strong>Note moyenne :</strong> {note_avg}</li>
  <li><strong>Positifs / Négatifs :</strong> {n_pos} / {n_neg}</li>
  <li><strong>Incohérences :</strong> {n_inc}</li>
</ul>
<h3>Dernières périodes</h3>
  <div class="table-wrap">
{last_period_html}
  </div>
<p class="foot">Les fichiers CSV (liste priorisée et synthèse des évolutions) sont joints à ce message (.eml).</p>
</div></div></body></html>"""

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_path = EMAILS_DIR / f"synthese_periodique_{ts}.html"
    eml_path = EMAILS_DIR / f"synthese_periodique_{ts}.eml"

    sender_address = sender or smtp_user or os.getenv(
        "SMTP_USER", "reporting-feedback@entreprise.local"
    )
    msg = _build_message(
        subject=subject,
        html_body=html_body,
        sender=sender_address,
        recipient=target,
        attachments=attachments,
    )

    sent = False
    status_msg = "Aperçu de synthèse généré en mode simulation."
    if send_smtp:
        sent, status_msg = _send_via_smtp_if_configured(
            msg,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            smtp_user=smtp_user,
            smtp_password=smtp_password,
        )
    if save_local:
        _save_email_locally(msg, html_body, html_path, eml_path)

    return {
        "type": "synthese_periodique",
        "subject": subject,
        "recipient": target,
        "html_path": html_path if save_local else None,
        "eml_path": eml_path if save_local else None,
        "html_body": html_body,
        "sent": sent,
        "status": status_msg,
    }
