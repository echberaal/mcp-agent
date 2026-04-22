# 🤖 MCP Agent — GitHub → Notion → Gmail

> Guide complet pour développeur Fullstack — De zéro à l'implémentation d'un agent IA multi-serveurs MCP

---

## 📚 Table des matières

1. [C'est quoi MCP ?](#cest-quoi-mcp)
2. [Client vs Serveur MCP](#client-vs-serveur-mcp)
3. [Comment ils se connectent](#comment-ils-se-connectent)
4. [Architecture du projet](#architecture-du-projet)
5. [Installation & Lancement](#installation--lancement)
6. [Explication de chaque fichier](#explication-de-chaque-fichier)
7. [Flux d'exécution complet](#flux-dexécution-complet)
8. [FAQ & Dépannage](#faq--dépannage)

---

## C'est quoi MCP ?

En tant que dev Fullstack, tu connais déjà les **API REST** :

```
Browser (client) → fetch() → ton API (serveur) → Base de données
```

**MCP c'est la même idée, mais pour les LLMs.**

C'est un protocole standardisé (créé par Anthropic en 2024) qui permet à un
modèle d'IA de "brancher" des outils externes (GitHub, Notion, Gmail…) de
manière structurée.

```
ANALOGIE PARFAITE : MCP = le standard USB-C du monde IA.

Avant USB-C → chaque appareil avait son propre câble.
MCP          → un standard universel pour que n'importe quel LLM
               parle à n'importe quel outil.
```

### Architecture générale MCP

```
┌────────────────────────────────────────────────────────────────┐
│                                                                │
│  👤 Toi          🧠 LLM Host       ⚡ MCP Client              │
│  (Humain)   →   (Claude/GPT)  →   (dans le Host)              │
│                                        │                       │
│                            ┌───────────┤                       │
│                            │           │                       │
│                            ▼           ▼                       │
│                     🔧 GitHub    🔧 Notion    🔧 Gmail         │
│                     MCP Server  MCP Server   MCP Server        │
│                            │           │           │           │
│                            ▼           ▼           ▼           │
│                      GitHub API  Notion API   Gmail SMTP       │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

### Les 3 primitives MCP

| Primitive | Description | Exemple |
|-----------|-------------|---------|
| **Tools** | Fonctions que le LLM peut appeler | `get_last_commit()`, `create_page()` |
| **Resources** | Données que le LLM peut lire | Liste de repos, contenu d'un fichier |
| **Prompts** | Templates réutilisables | Prompt de résumé de code |

---

## Client vs Serveur MCP

### Analogie avec ton expérience Fullstack

```
REST CLASSIQUE              MONDE MCP
──────────────              ─────────
🌐 Browser (client)    ≈   ⚡ LLM + MCP Client
       │                          │
   fetch()                    tool_call()
       │                          │
🖥️  ton API (serveur)  ≈   🔧 MCP Server
       │                          │
   DB Query                   API Call
       │                          │
🗄️  Base de données    ≈   📡 GitHub / Notion API
```

### MCP Client — "Côté LLM"

```
┌─────────────────────────────────────────────┐
│              ⚡ MCP CLIENT                   │
│                                             │
│  Rôle : Pilote le LLM et les connexions     │
│                                             │
│  → Vit à l'intérieur de ton app IA          │
│  → Maintient la connexion avec les serveurs │
│  → Traduit les intentions du LLM en appels  │
│  → Reçoit les résultats et les donne au LLM │
│  → Gère l'authentification et les sessions  │
│                                             │
│  Exemples : LangChain, Claude Desktop,      │
│             Cursor, ton app Python          │
└─────────────────────────────────────────────┘
```

### MCP Server — "Côté Service"

```
┌─────────────────────────────────────────────┐
│              🔧 MCP SERVER                   │
│                                             │
│  Rôle : Wrapper d'une API externe           │
│                                             │
│  → Processus séparé (script Python/Node)    │
│  → Expose des tools, resources et prompts   │
│  → Parle à l'API externe (GitHub, Notion…)  │
│  → Répond aux requêtes JSON-RPC             │
│  → Peut tourner en local ou en remote       │
│                                             │
│  Exemples : github-mcp, notion-mcp,         │
│             ton custom MCP                  │
└─────────────────────────────────────────────┘
```

---

## Comment ils se connectent

MCP utilise **JSON-RPC 2.0** comme protocole. Il y a 3 modes de transport :

| Mode | Usage | Exemple |
|------|-------|---------|
| **stdio** | Local, sous-processus | `python server.py` — le plus courant |
| **SSE (HTTP)** | Serveur distant, production | `http://localhost:8000/sse` |
| **WebSocket** | Temps réel bidirectionnel | `ws://localhost:8000` |

### Séquence de connexion

```
MCP Client (LangChain)                  MCP Server (GitHub)
        │                                       │
        │  1. initialize {version: "1.0"}       │
        │ ─────────────────────────────────►    │
        │                                       │
        │  2. capabilities {tools: [...]}       │
        │  ◄─────────────────────────────────   │
        │                                       │
        │  3. tools/list {}                     │
        │ ─────────────────────────────────►    │
        │                                       │
        │  4. [get_latest_repo, get_latest_commit]│
        │  ◄─────────────────────────────────   │
        │                                       │
        │  5. tools/call {                      │
        │       name: "get_latest_repo",        │
        │       args: {}                        │
        │     }                                 │
        │ ─────────────────────────────────►    │
        │                                       │  → GitHub API call
        │                                       │
        │  6. result: {name, full_name, url...} │
        │  ◄─────────────────────────────────   │
```

### Étapes détaillées

```
ÉTAPE 1 — Handshake
  Client envoie "initialize" avec sa version MCP.
  Serveur répond avec ses capacités.

ÉTAPE 2 — Discovery
  Client demande "tools/list".
  Serveur répond avec les signatures JSON Schema de chaque tool.

ÉTAPE 3 — Injection dans le Prompt
  Les tools sont convertis en descriptions pour le LLM.
  Le modèle "voit" les outils et peut décider de les appeler.

ÉTAPE 4 — Tool Call
  Le LLM génère un "tool_call".
  Le client intercepte et envoie "tools/call" au serveur.

ÉTAPE 5 — Résultat → Contexte
  Le serveur exécute l'action réelle (appel API).
  Le client injecte le résultat dans le contexte du LLM.
  Le LLM continue son raisonnement.
```

---

## Architecture du projet

```
mcp-agent/
│
├── .env                        ← Toutes tes clés API (JAMAIS sur Git)
├── .env.example                ← Template des variables à remplir
├── requirements.txt            ← Dépendances Python
├── main.py                     ← Point d'entrée — lance tout
│
├── servers/                    ← MCP Servers (processus séparés)
│   ├── github_server.py        ← Expose tools GitHub au LLM
│   ├── notion_server.py        ← Expose tools Notion au LLM
│   └── gmail_server.py         ← Expose tools Gmail au LLM
│
├── agent/                      ← Le cerveau — LLM + orchestration
│   ├── __init__.py
│   ├── llm.py                  ← Config du modèle Claude
│   ├── client.py               ← MultiServerMCPClient config
│   └── agent.py                ← Création agent ReAct + System Prompt
│
└── docs/                       ← Documentation détaillée
    ├── ARCHITECTURE.md         ← Schémas d'architecture
    ├── SETUP_GITHUB.md         ← Comment obtenir le token GitHub
    ├── SETUP_NOTION.md         ← Comment obtenir la clé Notion
    └── SETUP_GMAIL.md          ← Comment configurer Gmail SMTP
```

### Pourquoi cette séparation ?

```
servers/              agent/               main.py
   │                    │                    │
Responsabilité       Responsabilité       Point
UNIQUE :             UNIQUE :             d'entrée
"Parler à            "Raisonner et        unique
 une API"             orchestrer"
   │                    │                    │
   └────────────────────┴────────────────────┘
          Principe Single Responsibility
          (comme ton architecture REST)

Si tu veux ajouter Slack :
  1. Crée servers/slack_server.py   ← SEUL fichier à créer
  2. Ajoute 5 lignes dans client.py ← SEULE modification
  3. L'agent le voit automatiquement ✅
```

---

## Installation & Lancement

### Prérequis

- Python 3.11+
- Node.js 18+ (pour npx, optionnel)
- Un compte GitHub, Notion, Gmail

### 1. Installation

```bash
# Clone ou extrait le dossier
cd mcp-agent

# Crée un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate      # Mac/Linux
venv\Scripts\activate         # Windows

# Installe les dépendances
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copie le template
cp .env.example .env

# Édite .env avec tes vraies clés
# Voir docs/ pour obtenir chaque clé
```

### 3. Lancement

```bash
python main.py
```

### 4. Sortie attendue

```
🚀 Démarrage du workflow MCP...

✅ 4 tools chargés :
   • github__get_latest_repo
   • github__get_latest_commit
   • notion__create_commit_summary_page
   • gmail__send_notion_link_email

📨 Tâche : Cherche mon dernier commit...

────────────────────────────────────────────────────────────
[Agent - Tour 1] Appel: get_latest_repo
[Agent - Tour 2] Appel: get_latest_commit
[Agent - Tour 3] Appel: create_commit_summary_page
[Agent - Tour 4] Appel: send_notion_link_email

✅ RÉSULTAT FINAL :
────────────────────────────────────────────────────────────
J'ai complété les 4 étapes avec succès :

1. ✅ Repo trouvé : mon-super-projet (mis à jour il y a 2h)
2. ✅ Commit : abc1234 — "feat: add user authentication"
   - 3 fichiers modifiés : auth.py, routes.py, models.py
   - +127 lignes ajoutées, -12 supprimées
3. ✅ Page Notion créée : https://notion.so/abc123xyz
4. ✅ Email envoyé à toi@gmail.com
```

---

## Explication de chaque fichier

### `servers/github_server.py`

Le serveur MCP qui parle à l'API GitHub.

```
Pourquoi FastMCP ?
  FastMCP = l'"Express.js" du monde MCP Python.
  Il gère pour toi : JSON-RPC, sérialisation, transport stdio.
  Tu te concentres sur ta logique métier, pas le protocole.

Pourquoi PyGithub ?
  SDK officiel GitHub. Gère l'auth, la pagination, les rate limits.
  Pas besoin de gérer les headers HTTP à la main.

Tools exposés :
  → get_latest_repo()           Trouve le dernier repo modifié
  → get_latest_commit(repo)     Récupère le dernier commit avec fichiers
```

### `servers/notion_server.py`

Le serveur MCP qui crée des pages dans Notion.

```
Pourquoi notion-client ?
  SDK officiel Notion. Gère les "blocks" (le format natif Notion).
  Chaque élément d'une page Notion est un block typé.

Concept Notion Blocks :
  heading_2      → Titre de section
  paragraph      → Texte normal
  bulleted_list  → Liste à puces
  divider        → Ligne de séparation

Tools exposés :
  → create_commit_summary_page(...)   Crée une page formatée avec tout
```

### `servers/gmail_server.py`

Le serveur MCP qui envoie des emails.

```
Pourquoi SMTP et pas l'API Gmail officielle ?
  API Gmail officielle → OAuth2, credentials.json, refresh tokens... lourd.
  SMTP + App Password  → 10 lignes de code, parfait pour envoyer.

Pourquoi Port 465 et pas 587 ?
  465 = SMTP over SSL  → Chiffré dès le début (recommandé par Google)
  587 = SMTP STARTTLS  → Commence non chiffré, puis upgrade

En production → utilise SendGrid ou Resend (meilleure délivrabilité).

Tools exposés :
  → send_notion_link_email(...)   Envoie email HTML avec lien Notion
```

### `agent/llm.py`

Configuration du modèle Claude.

```
Pourquoi Claude Sonnet 3.5 ?
  → Excellent en "tool use" (appel d'outils structuré)
  → Supérieur pour les tâches multi-étapes complexes
  → Meilleur rapport qualité/coût/vitesse en 2025

temperature=0 → Réponses déterministes
  Pour des tâches avec une bonne réponse : 0
  Pour de la créativité (rédaction) : 0.7-1.0

Pourquoi une factory function get_llm() ?
  → Testable (mock dans les tests unitaires)
  → Flexible (changer de modèle sans toucher à l'agent)
```

### `agent/client.py`

Configuration de la connexion multi-serveurs.

```
MultiServerMCPClient — Le "chef d'orchestre" des connexions

Ce qu'il fait :
  1. Lance chaque serveur comme sous-processus Python
  2. Ouvre les pipes stdin/stdout pour communiquer
  3. Fait le handshake MCP (initialize + tools/list)
  4. Agrège les tools de TOUS les serveurs en une liste
  5. Ajoute les préfixes (github__, notion__, gmail__)
  6. Ferme proprement les processus à la fin

Pourquoi des préfixes ?
  Si GitHub et Notion ont tous deux un tool "search",
  le LLM distingue "github__search" de "notion__search".
```

### `agent/agent.py`

L'agent ReAct — le cœur du système.

```
Pattern ReAct (Reason + Act) — inventé par Google DeepMind (2022)

Boucle jusqu'à la complétion de la tâche :

  REASON  → Le LLM réfléchit : "Je dois d'abord trouver le repo..."
  ACT     → Le LLM appelle un tool : get_latest_repo()
  OBSERVE → Le LLM lit le résultat : {name: "mon-app", ...}
  REASON  → "Maintenant je cherche le dernier commit..."
  ACT     → get_latest_commit("username/mon-app")
  OBSERVE → {sha: "abc1234", message: "feat: ...", files: [...]}
  ...     → continue jusqu'à "Email envoyé ✅"

Différence vs LLM simple :
  LLM simple  → 1 réponse, c'est fini
  ReAct Agent → N tours jusqu'à la completion de la tâche
```

### `main.py`

Le point d'entrée qui orchestre tout.

```
Pourquoi async/await ?
  MultiServerMCPClient gère N sous-processus en parallèle.
  Au lieu de bloquer le thread en attendant GitHub, puis Notion...
  asyncio permet d'attendre sans bloquer.
  C'est comme async/await en JavaScript — tu connais déjà !

async with MultiServerMCPClient(config) as client:
  → Entrée  : Lance les 3 serveurs, fait les handshakes
  → Sortie  : Ferme proprement les 3 sous-processus
```

---

## Flux d'exécution complet

```
python main.py
     │
     ▼
main() démarre
     │
     ├─ MultiServerMCPClient lance 3 sous-processus :
     │    PID 1234 → servers/github_server.py
     │    PID 1235 → servers/notion_server.py
     │    PID 1236 → servers/gmail_server.py
     │
     ├─ Handshake avec chacun → 4 tools récupérés
     │
     └─ agent.ainvoke(user_question)
              │
              ▼
         ┌────────────────────────────────────────┐
         │         BOUCLE ReAct                   │
         │                                        │
         │  TOUR 1                                │
         │  Reason: "Je cherche le dernier repo"  │
         │  Act:    get_latest_repo()             │
         │  Observe:{name:"mon-app", ...}         │
         │                                        │
         │  TOUR 2                                │
         │  Reason: "Je cherche le dernier commit"│
         │  Act:    get_latest_commit("x/mon-app")│
         │  Observe:{sha,message,files...}        │
         │                                        │
         │  TOUR 3                                │
         │  Reason: "Je rédige le résumé puis     │
         │           crée la page Notion"         │
         │  Act:    create_commit_summary_page()  │
         │  Observe:{page_url:"notion.so/..."}   │
         │                                        │
         │  TOUR 4                                │
         │  Reason: "Je envoie l'email"           │
         │  Act:    send_notion_link_email()      │
         │  Observe:{success:true}               │
         │                                        │
         │  RÉPONSE FINALE → Affichée dans        │
         │  le terminal                           │
         └────────────────────────────────────────┘
```

---

## FAQ & Dépannage

### "Module not found: mcp"
```bash
pip install mcp langchain-mcp-adapters
```

### "GitHub API rate limit"
Vérifie que ton token est bien dans `.env` et a les permissions `repo`.

### "Notion page not created"
Le `NOTION_PARENT_PAGE_ID` doit être une page où ton intégration a accès.
Va dans la page Notion → `···` → `Connections` → ajoute ton intégration.

### "Gmail authentication failed"
Utilise un **App Password**, pas ton vrai mot de passe Gmail.
Lien : myaccount.google.com → Sécurité → Mots de passe des applications

### "No repos found"
Vérifie que `GITHUB_USERNAME` est exactement ton username GitHub (case-sensitive).

---

*Guide créé pour développeurs Fullstack passant au monde des agents IA.*
*Architecture MCP — LangChain Python — Claude Sonnet 3.5*
