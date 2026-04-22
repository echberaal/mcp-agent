# servers/github_server.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  MCP SERVER — GitHub                                         │
# │                                                              │
# │  Ce fichier EST un serveur MCP autonome.                     │
# │  Il est lancé comme sous-processus par le MCP Client         │
# │  (LangChain) et communique via stdin/stdout (stdio).         │
# │                                                              │
# │  Quand tu lances main.py :                                   │
# │    subprocess.Popen("python servers/github_server.py")       │
# │                                                              │
# │  Ce script tourne en arrière-plan et répond aux              │
# │  requêtes JSON-RPC du client LangChain.                      │
# └──────────────────────────────────────────────────────────────┘

import os
from dotenv import load_dotenv
from github import Github                   # PyGithub — SDK officiel GitHub
from mcp.server.fastmcp import FastMCP      # Crée un serveur MCP en quelques lignes

load_dotenv()

# ── Initialisation du serveur MCP ──────────────────────────────
#
# FastMCP("github-server") = ton serveur MCP nommé "github-server"
#
# FastMCP gère automatiquement pour toi :
#   - Le protocole JSON-RPC 2.0
#   - La sérialisation/désérialisation des messages
#   - Le transport stdio (stdin/stdout)
#   - La déclaration des tools via le décorateur @mcp.tool()
#   - La génération du JSON Schema de chaque tool (paramètres)
#
# Analogie : FastMCP est à MCP ce qu'Express est à HTTP Node.js
mcp = FastMCP("github-server")

# ── Client GitHub ───────────────────────────────────────────────
# PyGithub s'authentifie avec le Personal Access Token
# et gère pour toi : headers HTTP, pagination, rate limits
github_client = Github(os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN"))


# ══════════════════════════════════════════════════════════════
# TOOL 1 — get_latest_repo
# ══════════════════════════════════════════════════════════════
#
# @mcp.tool() = décorateur qui :
#   1. Enregistre cette fonction comme un "tool" MCP
#   2. Génère automatiquement le JSON Schema depuis les type hints
#   3. Expose le nom et la docstring au LLM (il les lit !)
#
# Le LLM lit la docstring pour décider QUAND appeler ce tool.
# Une bonne docstring = un LLM qui prend les bonnes décisions.

@mcp.tool()
def get_latest_repo() -> dict:
    """
    Retourne le dernier repository modifié de l'utilisateur GitHub.

    À appeler EN PREMIER pour identifier quel repo cibler
    avant de chercher des commits.

    Returns:
        dict avec : name, full_name, description, updated_at, url, default_branch
    """
    user = github_client.get_user(os.getenv("GITHUB_USERNAME"))

    # Récupère tous les repos et trie par date de mise à jour
    # reverse=True → le plus récemment modifié en premier
    repos = sorted(
        user.get_repos(),
        key=lambda r: r.updated_at,
        reverse=True
    )

    if not repos:
        return {"error": "Aucun repository trouvé pour cet utilisateur"}

    latest = repos[0]

    return {
        "name": latest.name,
        "full_name": latest.full_name,          # "username/repo-name" — nécessaire pour get_latest_commit
        "description": latest.description or "Pas de description",
        "updated_at": str(latest.updated_at),
        "url": latest.html_url,
        "default_branch": latest.default_branch  # généralement "main" ou "master"
    }


# ══════════════════════════════════════════════════════════════
# TOOL 2 — get_latest_commit
# ══════════════════════════════════════════════════════════════

@mcp.tool()
def get_latest_commit(repo_full_name: str) -> dict:
    """
    Retourne le dernier commit d'un repository GitHub avec tous les détails.

    À appeler APRÈS get_latest_repo, en passant le champ 'full_name'
    du résultat précédent.

    Args:
        repo_full_name: Format "username/repo-name" (ex: "johndoe/mon-projet")

    Returns:
        dict avec : sha, message, author, date, url, files_changed, stats
    """
    repo = github_client.get_repo(repo_full_name)
    commits = repo.get_commits()

    # PaginatedList de PyGithub — commits[0] = le plus récent
    latest = commits[0]

    # Récupère les détails de chaque fichier modifié dans ce commit
    files_changed = []
    for f in latest.files:
        files_changed.append({
            "filename": f.filename,
            "status": f.status,          # "added", "modified", "removed", "renamed"
            "additions": f.additions,    # Nombre de lignes ajoutées
            "deletions": f.deletions,    # Nombre de lignes supprimées
            "changes": f.changes         # Total changes (additions + deletions)
        })

    return {
        "sha": latest.sha[:7],               # SHA court (7 chars) : "a3f9c12"
        "sha_full": latest.sha,              # SHA complet pour les URLs
        "message": latest.commit.message,
        "author": latest.commit.author.name,
        "author_email": latest.commit.author.email,
        "date": str(latest.commit.author.date),
        "url": latest.html_url,
        "files_changed": files_changed,
        "stats": {
            "total_changes": latest.stats.total,
            "additions": latest.stats.additions,
            "deletions": latest.stats.deletions
        }
    }


# ══════════════════════════════════════════════════════════════
# LANCEMENT DU SERVEUR
# ══════════════════════════════════════════════════════════════
#
# mcp.run(transport="stdio") démarre la boucle d'écoute :
#   - Lit les requêtes JSON-RPC sur stdin
#   - Exécute le tool correspondant
#   - Écrit la réponse JSON-RPC sur stdout
#
# Ce processus tourne tant que le client est connecté.
# Quand le client (main.py) se ferme, ce processus s'arrête aussi.

if __name__ == "__main__":
    mcp.run(transport="stdio")
