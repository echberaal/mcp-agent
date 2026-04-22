# servers/notion_server.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  MCP SERVER — Notion                                         │
# │                                                              │
# │  Crée des pages Notion structurées avec le résumé du commit  │
# │                                                              │
# │  Concept clé : Notion représente le contenu en "Blocks"      │
# │  Chaque élément de la page est un block typé :               │
# │    heading_2         → Titre de section (##)                 │
# │    paragraph         → Texte normal                          │
# │    bulleted_list_item→ Point de liste (•)                    │
# │    divider           → Ligne de séparation (---)             │
# │    code              → Bloc de code                          │
# └──────────────────────────────────────────────────────────────┘

import os
from datetime import datetime
from dotenv import load_dotenv
from notion_client import Client as NotionClient   # SDK officiel Notion
from mcp.server.fastmcp import FastMCP

load_dotenv()

mcp = FastMCP("notion-server")

# Client Notion — s'authentifie avec la clé d'intégration
notion = NotionClient(auth=os.getenv("NOTION_API_KEY"))


# ══════════════════════════════════════════════════════════════
# HELPER — Construction des blocks Notion
# ══════════════════════════════════════════════════════════════
#
# Ces fonctions créent des objets Python qui correspondent au
# format JSON attendu par l'API Notion.
# On les extrait en helpers pour éviter la répétition.

def make_heading(text: str, level: int = 2) -> dict:
    """Crée un block titre (heading_1, heading_2, heading_3)"""
    heading_type = f"heading_{level}"
    return {
        "object": "block",
        "type": heading_type,
        heading_type: {
            "rich_text": [{"type": "text", "text": {"content": text}}]
        }
    }


def make_paragraph(text: str) -> dict:
    """Crée un block paragraphe"""
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [{"type": "text", "text": {"content": text}}]
        }
    }


def make_bullet(text: str, url: str = None) -> dict:
    """Crée un bullet point, avec lien optionnel"""
    rich_text = []

    if url:
        # Texte avec lien cliquable dans Notion
        rich_text.append({
            "type": "text",
            "text": {"content": text, "link": {"url": url}}
        })
    else:
        rich_text.append({
            "type": "text",
            "text": {"content": text}
        })

    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": rich_text}
    }


def make_divider() -> dict:
    """Crée une ligne de séparation"""
    return {"object": "block", "type": "divider", "divider": {}}


def make_callout(text: str, emoji: str = "💡") -> dict:
    """Crée un bloc callout (encadré coloré)"""
    return {
        "object": "block",
        "type": "callout",
        "callout": {
            "rich_text": [{"type": "text", "text": {"content": text}}],
            "icon": {"type": "emoji", "emoji": emoji}
        }
    }


# ══════════════════════════════════════════════════════════════
# TOOL — create_commit_summary_page
# ══════════════════════════════════════════════════════════════
#
# POINT CLÉ : Le paramètre 'summary' est RÉDIGÉ PAR LE LLM
# avant d'appeler ce tool. C'est le pattern ReAct en action :
#
#   REASON → "J'ai les données du commit. Je génère le résumé."
#   (Le LLM rédige mentalement le résumé dans sa réponse)
#   ACT    → Appelle create_commit_summary_page(summary="...")
#
# Le LLM est donc à la fois le RÉDACTEUR et l'ORCHESTRATEUR.

@mcp.tool()
def create_commit_summary_page(
    repo_name: str,
    commit_sha: str,
    commit_message: str,
    commit_author: str,
    commit_date: str,
    commit_url: str,
    files_changed: list[dict],
    stats_additions: int,
    stats_deletions: int,
    summary: str            # ← Rédigé par le LLM lui-même avant l'appel
) -> dict:
    """
    Crée une page Notion structurée avec le résumé complet d'un commit Git.

    À appeler APRÈS avoir collecté les données GitHub et rédigé le résumé.
    Le paramètre 'summary' doit être un texte explicatif clair du commit.

    Args:
        repo_name: Nom du repository (ex: "mon-projet")
        commit_sha: SHA court du commit (ex: "a3f9c12")
        commit_message: Message du commit
        commit_author: Nom de l'auteur
        commit_date: Date au format string
        commit_url: URL GitHub du commit
        files_changed: Liste de dicts avec filename, status, additions, deletions
        stats_additions: Total lignes ajoutées
        stats_deletions: Total lignes supprimées
        summary: Résumé explicatif rédigé par l'IA

    Returns:
        dict avec : success, page_id, page_url, page_title
    """

    today = datetime.now().strftime("%d %b %Y")
    page_title = f"📦 Commit — {repo_name} — {today}"

    # ── Construction de tous les blocks de la page ──────────────

    blocks = []

    # Section 1 : Callout d'intro
    blocks.append(make_callout(
        f"Résumé automatique généré par l'agent IA — {today}",
        "🤖"
    ))
    blocks.append(make_divider())

    # Section 2 : Métadonnées du commit
    blocks.append(make_heading("📋 Informations du commit"))
    blocks.append(make_bullet(f"Repository : {repo_name}"))
    blocks.append(make_bullet(f"SHA : {commit_sha}"))
    blocks.append(make_bullet(f"Message : {commit_message}"))
    blocks.append(make_bullet(f"Auteur : {commit_author}"))
    blocks.append(make_bullet(f"Date : {commit_date}"))
    blocks.append(make_bullet(f"Voir sur GitHub →", url=commit_url))

    blocks.append(make_divider())

    # Section 3 : Résumé IA (le cœur de la page)
    blocks.append(make_heading("🧠 Résumé IA du commit"))
    blocks.append(make_paragraph(summary))

    blocks.append(make_divider())

    # Section 4 : Statistiques
    blocks.append(make_heading("📊 Statistiques"))
    total = stats_additions + stats_deletions
    blocks.append(make_bullet(f"Total de changements : {total} lignes"))
    blocks.append(make_bullet(f"Lignes ajoutées : +{stats_additions}"))
    blocks.append(make_bullet(f"Lignes supprimées : -{stats_deletions}"))

    blocks.append(make_divider())

    # Section 5 : Fichiers modifiés
    blocks.append(make_heading("📁 Fichiers modifiés"))

    # Emoji selon le statut du fichier
    status_emoji = {
        "added": "✅",
        "modified": "✏️",
        "removed": "❌",
        "renamed": "🔄"
    }

    for f in files_changed:
        emoji = status_emoji.get(f.get("status", "modified"), "📄")
        additions = f.get("additions", 0)
        deletions = f.get("deletions", 0)
        blocks.append(make_bullet(
            f"{emoji} {f['filename']}  (+{additions} / -{deletions})"
        ))

    # ── Création de la page via l'API Notion ────────────────────
    response = notion.pages.create(
        parent={
            "type": "page_id",
            "page_id": os.getenv("NOTION_PARENT_PAGE_ID")
        },
        properties={
            # Le titre de la page est une propriété spéciale
            "title": {
                "title": [{"type": "text", "text": {"content": page_title}}]
            }
        },
        children=blocks
    )

    # Construit l'URL de la page (format Notion sans tirets dans l'ID)
    page_id_clean = response["id"].replace("-", "")
    page_url = f"https://notion.so/{page_id_clean}"

    return {
        "success": True,
        "page_id": response["id"],
        "page_url": page_url,
        "page_title": page_title
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
