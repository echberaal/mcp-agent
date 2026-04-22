# servers/gmail_server.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  MCP SERVER — Gmail (SMTP)                                   │
# │                                                              │
# │  Envoie des emails HTML via SMTP avec un App Password Gmail  │
# │                                                              │
# │  Pourquoi SMTP et pas l'API Gmail officielle ?               │
# │                                                              │
# │  API Gmail officielle :                                      │
# │    → OAuth2, credentials.json, refresh tokens               │
# │    → Scopes à configurer, consentement utilisateur           │
# │    → Parfait pour de la PRODUCTION multi-utilisateurs        │
# │                                                              │
# │  SMTP + App Password (ce qu'on utilise) :                    │
# │    → 15 lignes de code, configuration en 2 minutes          │
# │    → Parfait pour un projet perso / outil interne           │
# │    → smtplib est dans la stdlib Python (pas de pip install)  │
# │                                                              │
# │  Pour de la production → SendGrid / Resend / Mailgun         │
# └──────────────────────────────────────────────────────────────┘

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("gmail-server")


# ══════════════════════════════════════════════════════════════
# TOOL — send_notion_link_email
# ══════════════════════════════════════════════════════════════

@mcp.tool()
def send_notion_link_email(
    notion_page_url: str,
    repo_name: str,
    commit_sha: str,
    commit_message: str,
    commit_author: str,
    summary: str
) -> dict:
    """
    Envoie un email HTML avec le lien vers la page Notion du résumé de commit.

    À appeler EN DERNIER, après que la page Notion a été créée.
    Le paramètre 'notion_page_url' vient du résultat de create_commit_summary_page.

    Args:
        notion_page_url: URL de la page Notion créée (ex: "https://notion.so/...")
        repo_name: Nom du repository GitHub
        commit_sha: SHA court du commit
        commit_message: Message du commit
        commit_author: Auteur du commit
        summary: Résumé court pour le corps de l'email

    Returns:
        dict avec : success, sent_to, subject
    """

    sender = os.getenv("GMAIL_FROM")
    recipient = os.getenv("GMAIL_TO")
    app_password = os.getenv("GMAIL_APP_PASSWORD")

    # ── Sujet de l'email ─────────────────────────────────────
    subject = f"✅ Résumé commit — {repo_name} ({commit_sha})"

    # ── Corps HTML (version riche, affichée par Gmail/Outlook) ──
    #
    # MIMEMultipart("alternative") = email avec 2 versions :
    #   1. text/plain  → Pour les clients mail sans HTML (rare)
    #   2. text/html   → Pour Gmail, Outlook, Apple Mail (prioritaire)
    # Le client mail choisit la meilleure version qu'il supporte.

    html_body = f"""
<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin:0; padding:0; background:#f4f4f5; font-family: -apple-system, Arial, sans-serif;">

  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5; padding:40px 20px;">
    <tr>
      <td>
        <table width="600" cellpadding="0" cellspacing="0" align="center"
               style="background:#ffffff; border-radius:12px; overflow:hidden;
                      box-shadow:0 2px 8px rgba(0,0,0,0.08); max-width:600px;">

          <!-- Header -->
          <tr>
            <td style="background:#111827; padding:32px 40px;">
              <h1 style="color:#ffffff; margin:0; font-size:22px; font-weight:700;">
                📦 Nouveau commit analysé
              </h1>
              <p style="color:#9ca3af; margin:8px 0 0 0; font-size:14px;">
                Agent MCP — GitHub → Notion → Gmail
              </p>
            </td>
          </tr>

          <!-- Infos commit -->
          <tr>
            <td style="padding:32px 40px 0 40px;">
              <h2 style="color:#111827; font-size:16px; margin:0 0 16px 0;">
                Informations du commit
              </h2>
              <table width="100%" cellpadding="0" cellspacing="0"
                     style="background:#f9fafb; border-radius:8px; padding:20px;">
                <tr>
                  <td style="padding:6px 0;">
                    <span style="color:#6b7280; font-size:13px;">Repository</span><br>
                    <strong style="color:#111827; font-size:14px;">{repo_name}</strong>
                  </td>
                </tr>
                <tr>
                  <td style="padding:6px 0; border-top:1px solid #e5e7eb;">
                    <span style="color:#6b7280; font-size:13px;">Commit SHA</span><br>
                    <code style="color:#6366f1; font-size:14px; font-family:monospace;">{commit_sha}</code>
                  </td>
                </tr>
                <tr>
                  <td style="padding:6px 0; border-top:1px solid #e5e7eb;">
                    <span style="color:#6b7280; font-size:13px;">Message</span><br>
                    <strong style="color:#111827; font-size:14px;">{commit_message}</strong>
                  </td>
                </tr>
                <tr>
                  <td style="padding:6px 0; border-top:1px solid #e5e7eb;">
                    <span style="color:#6b7280; font-size:13px;">Auteur</span><br>
                    <span style="color:#111827; font-size:14px;">{commit_author}</span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Résumé IA -->
          <tr>
            <td style="padding:24px 40px 0 40px;">
              <h2 style="color:#111827; font-size:16px; margin:0 0 12px 0;">
                🧠 Résumé IA
              </h2>
              <div style="background:#eff6ff; border-left:4px solid #3b82f6;
                          padding:16px 20px; border-radius:0 8px 8px 0;">
                <p style="color:#1e40af; margin:0; font-size:14px; line-height:1.6;">
                  {summary}
                </p>
              </div>
            </td>
          </tr>

          <!-- CTA Button -->
          <tr>
            <td style="padding:32px 40px; text-align:center;">
              <a href="{notion_page_url}"
                 style="display:inline-block; background:#111827; color:#ffffff;
                        padding:14px 32px; border-radius:8px; text-decoration:none;
                        font-weight:700; font-size:15px; letter-spacing:0.3px;">
                📄 Voir la page Notion complète →
              </a>
            </td>
          </tr>

          <!-- Footer -->
          <tr>
            <td style="padding:20px 40px 32px 40px; border-top:1px solid #f3f4f6;">
              <p style="color:#9ca3af; font-size:12px; margin:0; text-align:center;">
                Généré automatiquement par ton agent MCP (LangChain + Claude)<br>
                GitHub → Notion → Gmail
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>

</body>
</html>
    """

    # Version texte plain (fallback pour clients sans HTML)
    text_body = f"""
Nouveau commit analysé — {repo_name}

Repository : {repo_name}
Commit SHA : {commit_sha}
Message    : {commit_message}
Auteur     : {commit_author}

Résumé IA :
{summary}

Voir la page Notion :
{notion_page_url}

---
Généré par ton agent MCP (LangChain + Claude)
    """

    # ── Construction du message MIME ─────────────────────────
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Agent MCP <{sender}>"
    msg["To"] = recipient

    # IMPORTANT : Attacher le HTML EN DERNIER
    # MIMEMultipart("alternative") → le client mail prend la DERNIÈRE
    # version qu'il peut afficher. HTML = prioritaire sur plain text.
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # ── Envoi SMTP SSL ────────────────────────────────────────
    #
    # Port 465 = SMTP over SSL
    #   → Connexion chiffrée dès le début
    #   → Recommandé par Google pour les App Passwords
    #
    # Port 587 = SMTP STARTTLS
    #   → Commence en clair, puis upgrade vers TLS
    #   → Utiliser smtplib.SMTP() au lieu de SMTP_SSL()
    #
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, app_password)
        server.sendmail(sender, recipient, msg.as_string())

    return {
        "success": True,
        "sent_to": recipient,
        "subject": subject,
        "message": f"Email envoyé avec succès à {recipient}"
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
