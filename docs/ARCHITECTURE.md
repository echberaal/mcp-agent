# 🏗️ Architecture Complète — MCP Agent

## Vue d'ensemble

```
python main.py
     │
     ▼
┌────────────────────────────────────────────────────────────────┐
│                         main.py                                │
│                                                                │
│   ┌──────────────────────────────────────────────────────┐    │
│   │          MultiServerMCPClient (async with)            │    │
│   │                                                      │    │
│   │  Lance 3 sous-processus :                            │    │
│   │    PID 1234 → servers/github_server.py               │    │
│   │    PID 1235 → servers/notion_server.py               │    │
│   │    PID 1236 → servers/gmail_server.py                │    │
│   │                                                      │    │
│   │  Handshake → Récupère 4 tools au total               │    │
│   └──────────────────┬───────────────────────────────────┘    │
│                       │ tools = [...]                          │
│                       ▼                                        │
│   ┌──────────────────────────────────────────────────────┐    │
│   │              create_react_agent(llm, tools)           │    │
│   │                                                      │    │
│   │  BOUCLE ReAct jusqu'à completion :                   │    │
│   │    Tour 1 → get_latest_repo()                        │    │
│   │    Tour 2 → get_latest_commit(full_name)             │    │
│   │    Tour 3 → create_commit_summary_page(...)          │    │
│   │    Tour 4 → send_notion_link_email(...)              │    │
│   │    → Réponse finale                                  │    │
│   └──────────────────────────────────────────────────────┘    │
└────────────────────────────────────────────────────────────────┘
```

---

## Le protocole MCP en détail

### C'est quoi JSON-RPC ?

MCP utilise JSON-RPC 2.0 — un protocole simple de type
"requête/réponse" en JSON pur.

```
Requête (Client → Serveur) :
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "get_latest_repo",
    "arguments": {}
  }
}

Réponse (Serveur → Client) :
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "{\"name\": \"mon-app\", \"full_name\": \"user/mon-app\", ...}"
      }
    ]
  }
}
```

### Transport stdio

```
main.py (Client MCP)                    github_server.py
       │                                       │
       │ subprocess.Popen(                     │
       │   ["python", "servers/github_server.py"],
       │   stdin=PIPE,                         │
       │   stdout=PIPE                         │
       │ )                                     │
       │                                       │
       │ ──── stdin (requêtes JSON-RPC) ─────► │
       │                                       │ FastMCP lit stdin
       │                                       │ Exécute la fonction
       │                                       │ Écrit sur stdout
       │ ◄─── stdout (réponses JSON-RPC) ────  │
```

---

## Le pattern ReAct en détail

```
┌──────────────────────────────────────────────────────────────┐
│                    BOUCLE ReAct                               │
│                                                              │
│  State initial :                                             │
│  messages = [system_prompt, user_question]                   │
│                                                              │
│  ┌─ TOUR 1 ────────────────────────────────────────────┐    │
│  │  LLM reçoit : [system, user_question]               │    │
│  │  LLM génère : "Je dois appeler get_latest_repo"     │    │
│  │  + tool_call: {name: "get_latest_repo", args: {}}  │    │
│  │  Agent intercepte → envoie au serveur GitHub        │    │
│  │  Résultat → ajouté aux messages                     │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│  ┌─ TOUR 2 ────────────────────────────────────────────┐    │
│  │  LLM reçoit : [..., tool_result(get_latest_repo)]  │    │
│  │  LLM génère : "Je cherche le dernier commit"        │    │
│  │  + tool_call: {name: "get_latest_commit",           │    │
│  │                args: {repo_full_name: "user/app"}}  │    │
│  │  Résultat → ajouté aux messages                     │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│  ┌─ TOUR 3 ────────────────────────────────────────────┐    │
│  │  LLM reçoit : [..., tool_result(get_latest_commit)] │    │
│  │  LLM génère : "Je rédige le résumé et crée la page" │    │
│  │  + tool_call: {name: "create_commit_summary_page",  │    │
│  │                args: {sha, message, ..., summary}}   │    │
│  │  Résultat → {page_url: "https://notion.so/..."}     │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│  ┌─ TOUR 4 ────────────────────────────────────────────┐    │
│  │  LLM reçoit : [..., tool_result(create_page)]       │    │
│  │  LLM génère : "J'envoie l'email"                    │    │
│  │  + tool_call: {name: "send_notion_link_email",      │    │
│  │                args: {notion_page_url, ...}}         │    │
│  │  Résultat → {success: true}                         │    │
│  └─────────────────────────────────────────────────────┘    │
│                           │                                  │
│  ┌─ RÉPONSE FINALE ────────────────────────────────────┐    │
│  │  LLM reçoit : [..., tool_result(send_email)]        │    │
│  │  LLM génère : Texte de confirmation                 │    │
│  │  Pas de tool_call → FIN DE LA BOUCLE               │    │
│  └─────────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────────┘
```

---

## Pourquoi chaque choix technologique

```
┌─────────────────────┬──────────────────────────────────────────┐
│ Technologie         │ Justification                            │
├─────────────────────┼──────────────────────────────────────────┤
│ FastMCP             │ Crée un serveur MCP en 5 lignes.         │
│                     │ Gère JSON-RPC, stdio, JSON Schema auto.  │
├─────────────────────┼──────────────────────────────────────────┤
│ MultiServerMCPClient│ Gère N serveurs simultanément.           │
│                     │ Agrège tous les tools, préfixes auto.    │
├─────────────────────┼──────────────────────────────────────────┤
│ create_react_agent  │ Boucle ReAct prête à l'emploi.           │
│                     │ State machine, streaming, checkpoint.    │
├─────────────────────┼──────────────────────────────────────────┤
│ Claude Sonnet 3.5   │ Excellent en tool use multi-étapes.      │
│                     │ Déterministe avec temperature=0.         │
├─────────────────────┼──────────────────────────────────────────┤
│ PyGithub            │ SDK officiel, gère pagination, auth.     │
│                     │ Pas de gestion manuelle des headers.     │
├─────────────────────┼──────────────────────────────────────────┤
│ notion-client       │ SDK officiel avec les block types.       │
│                     │ Sérialise les blocks complexes auto.     │
├─────────────────────┼──────────────────────────────────────────┤
│ SMTP + App Password │ Simple, fiable, stdlib Python.           │
│                     │ Pas d'OAuth complexe pour usage perso.   │
├─────────────────────┼──────────────────────────────────────────┤
│ asyncio             │ N serveurs en parallèle sans bloquer.    │
│                     │ Même concept qu'async/await JavaScript.  │
└─────────────────────┴──────────────────────────────────────────┘
```

---

## Comment étendre le projet

### Ajouter un nouveau service (ex: Slack)

```
1. Crée servers/slack_server.py :
   ────────────────────────────
   from mcp.server.fastmcp import FastMCP
   mcp = FastMCP("slack-server")

   @mcp.tool()
   def send_slack_message(channel: str, message: str) -> dict:
       """Envoie un message dans un channel Slack"""
       # ... logique Slack ...

   if __name__ == "__main__":
       mcp.run(transport="stdio")

2. Ajoute dans agent/client.py :
   ─────────────────────────────
   "slack": {
       "command": "python",
       "args": ["servers/slack_server.py"],
       "transport": "stdio",
       "env": {"SLACK_BOT_TOKEN": os.getenv("SLACK_BOT_TOKEN")}
   }

3. Ajoute dans .env :
   ──────────────────
   SLACK_BOT_TOKEN=xoxb-xxxxxxxxxxxx

4. C'est tout. L'agent voit automatiquement le nouveau tool.
```

### Changer de LLM

```python
# Dans agent/llm.py, remplace ChatAnthropic par :

# OpenAI
from langchain_openai import ChatOpenAI
return ChatOpenAI(model="gpt-4o", temperature=0)

# Google
from langchain_google_genai import ChatGoogleGenerativeAI
return ChatGoogleGenerativeAI(model="gemini-1.5-pro", temperature=0)
```

---

## Flux de données complet

```
Utilisateur : "Cherche mon dernier commit..."
      │
      ▼
main.py → agent.ainvoke(user_question)
      │
      ▼
LLM (Claude) reçoit :
  - system_prompt (workflow + règles)
  - user_question
  - Liste des 4 tools disponibles avec leurs descriptions JSON Schema
      │
      ▼
Tour 1 : LLM appelle get_latest_repo()
  Client → (JSON-RPC via stdin) → github_server.py
  github_server.py → PyGithub → GitHub REST API
  GitHub API → repos JSON
  github_server.py → (JSON-RPC via stdout) → Client
  Client → injecte résultat dans contexte LLM
      │
      ▼
Tour 2 : LLM appelle get_latest_commit("user/mon-app")
  Client → github_server.py → GitHub API → commit details
  github_server.py → Client → contexte LLM
      │
      ▼
Tour 3 : LLM rédige le résumé puis appelle create_commit_summary_page(...)
  Client → notion_server.py → notion-client → Notion API
  Notion API → crée la page → retourne page_id + page_url
  notion_server.py → Client → contexte LLM
      │
      ▼
Tour 4 : LLM appelle send_notion_link_email(notion_page_url, ...)
  Client → gmail_server.py → smtplib → Gmail SMTP
  Gmail SMTP → email livré dans ta boîte
  gmail_server.py → Client → contexte LLM
      │
      ▼
LLM génère la réponse finale de confirmation
      │
      ▼
main.py affiche le résultat dans le terminal
```
