# agent/client.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  Configuration du MultiServerMCPClient                       │
# │                                                              │
# │  MultiServerMCPClient = le "chef d'orchestre" des            │
# │  connexions MCP. Il gère N serveurs simultanément.           │
# │                                                              │
# │  Ce qu'il fait en coulisses :                                │
# │    1. Lance chaque serveur comme sous-processus Python       │
# │    2. Ouvre les pipes stdin/stdout (transport stdio)          │
# │    3. Fait le handshake MCP avec chaque serveur              │
# │    4. Récupère la liste des tools de chaque serveur          │
# │    5. Agrège TOUS les tools en une seule liste               │
# │    6. Préfixe les tools par le nom du serveur                │
# │    7. Ferme proprement tout à la fin                         │
# │                                                              │
# │  Sans lui, tu devrais gérer tout ça à la main avec asyncio.  │
# └──────────────────────────────────────────────────────────────┘

import os
from dotenv import load_dotenv

load_dotenv()


def get_mcp_client_config() -> dict:
    """
    Retourne la configuration de tous les serveurs MCP.

    Format du dict :
    {
        "nom_serveur": {
            "command": str,     # Commande à exécuter
            "args": list,       # Arguments de la commande
            "transport": str,   # "stdio" | "sse" | "websocket"
            "env": dict,        # Variables d'env pour le sous-processus
        }
    }

    Le nom de la clé (ex: "github") devient le PRÉFIXE des tools :
        get_latest_repo  →  github__get_latest_repo

    Pourquoi des préfixes ?
    → Si GitHub et Notion exposent tous les deux un tool "search",
      le LLM distingue "github__search" de "notion__search"
    → Évite les conflits de noms entre serveurs

    Pourquoi passer les env vars au sous-processus ?
    → Chaque serveur tourne dans son propre processus Python
    → Les variables d'env ne se partagent pas automatiquement
    → On les passe explicitement pour que chaque serveur ait
      ses credentials (token GitHub, clé Notion, etc.)
    """
    return {

        # ── Serveur GitHub ──────────────────────────────────────
        # Lance : python servers/github_server.py
        # Tools exposés :
        #   github__get_latest_repo     → Trouve le dernier repo
        #   github__get_latest_commit   → Récupère le dernier commit
        "github": {
            "command": "python",
            "args": ["servers/github_server.py"],
            "transport": "stdio",
            "env": {
                "GITHUB_PERSONAL_ACCESS_TOKEN": os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN"),
                "GITHUB_USERNAME": os.getenv("GITHUB_USERNAME"),
            }
        },

        # ── Serveur Notion ──────────────────────────────────────
        # Lance : python servers/notion_server.py
        # Tools exposés :
        #   notion__create_commit_summary_page → Crée la page Notion
        "notion": {
            "command": "python",
            "args": ["servers/notion_server.py"],
            "transport": "stdio",
            "env": {
                "NOTION_API_KEY": os.getenv("NOTION_API_KEY"),
                "NOTION_PARENT_PAGE_ID": os.getenv("NOTION_PARENT_PAGE_ID"),
            }
        },

        # ── Serveur Gmail ───────────────────────────────────────
        # Lance : python servers/gmail_server.py
        # Tools exposés :
        #   gmail__send_notion_link_email → Envoie l'email HTML
        "gmail": {
            "command": "python",
            "args": ["servers/gmail_server.py"],
            "transport": "stdio",
            "env": {
                "GMAIL_FROM": os.getenv("GMAIL_FROM"),
                "GMAIL_TO": os.getenv("GMAIL_TO"),
                "GMAIL_APP_PASSWORD": os.getenv("GMAIL_APP_PASSWORD"),
            }
        },

        # ── Pour ajouter un nouveau serveur (ex: Slack) ─────────
        # "slack": {
        #     "command": "python",
        #     "args": ["servers/slack_server.py"],
        #     "transport": "stdio",
        #     "env": {
        #         "SLACK_BOT_TOKEN": os.getenv("SLACK_BOT_TOKEN"),
        #     }
        # },
    }
