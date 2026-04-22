import os
from dotenv import load_dotenv
from github import Github                   # PyGithub — SDK officiel GitHub
from mcp.server.fastmcp import FastMCP      # Crée un serveur MCP en quelques lignes

load_dotenv()

mcp = FastMCP("github-server")
github_client = Github(os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN"))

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

    latest = commits[0]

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


if __name__ == "__main__":
    mcp.run(transport="stdio")
