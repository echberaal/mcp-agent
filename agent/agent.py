# agent/agent.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  Création de l'agent ReAct                                   │
# │                                                              │
# │  ReAct = Reason + Act (Google DeepMind, 2022)               │
# │                                                              │
# │  C'est le pattern le plus utilisé pour les agents LLM.       │
# │  Le LLM alterne entre RAISONNER et AGIR en boucle            │
# │  jusqu'à compléter la tâche.                                 │
# │                                                              │
# │  Boucle ReAct :                                              │
# │    REASON  → "Je dois d'abord trouver le repo..."            │
# │    ACT     → tool_call: get_latest_repo()                   │
# │    OBSERVE → {name: "mon-app", full_name: "user/mon-app"}   │
# │    REASON  → "J'ai le repo. Je cherche le dernier commit..."│
# │    ACT     → tool_call: get_latest_commit("user/mon-app")  │
# │    OBSERVE → {sha: "abc1234", message: "feat: ...", ...}    │
# │    REASON  → "Je génère le résumé et crée la page Notion..." │
# │    ACT     → tool_call: create_commit_summary_page(...)     │
# │    OBSERVE → {page_url: "https://notion.so/..."}            │
# │    REASON  → "Page créée. J'envoie l'email."                │
# │    ACT     → tool_call: send_notion_link_email(...)         │
# │    OBSERVE → {success: true}                                │
# │    REASON  → "Tout est fait. Je rédige la réponse finale."  │
# │    RÉPONSE FINALE                                            │
# └──────────────────────────────────────────────────────────────┘

from langgraph.prebuilt import create_react_agent

# ══════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# ══════════════════════════════════════════════════════════════
#
# Le system prompt définit :
#   1. Le rôle de l'agent (sa "personnalité")
#   2. L'ordre précis des étapes à suivre
#   3. Les règles à respecter
#
# POURQUOI est-ce important ?
# Sans system prompt → le LLM improvise l'ordre des étapes
# Avec system prompt → le LLM suit un workflow précis et fiable
#
# C'est comme la "fiche de poste" de ton agent.

SYSTEM_PROMPT = """
Tu es un assistant technique expert en développement logiciel et en analyse de code.

Ta mission est d'exécuter un workflow précis pour analyser le dernier commit
GitHub d'un utilisateur, créer un résumé dans Notion, et envoyer un email.

══════════════════════════════════════════
WORKFLOW À SUIVRE (dans cet ordre exact)
══════════════════════════════════════════

ÉTAPE 1 — GITHUB : Trouver le dernier repo
  → Appelle get_latest_repo
  → Retient le champ "full_name" pour l'étape suivante

ÉTAPE 2 — GITHUB : Récupérer le dernier commit
  → Appelle get_latest_commit avec le full_name du repo trouvé
  → Retient : sha, message, author, date, url, files_changed, stats

ÉTAPE 3 — ANALYSE : Rédiger le résumé
  → AVANT d'appeler create_commit_summary_page, rédige mentalement le résumé
  → Le résumé doit inclure :
     • Ce qui a été fait (2-3 phrases claires)
     • Les fichiers principaux impliqués et leur rôle
     • L'impact probable de ce changement
  → Sois technique mais lisible par un non-expert

ÉTAPE 4 — NOTION : Créer la page
  → Appelle create_commit_summary_page avec TOUTES les données :
     - Les métadonnées du commit (sha, message, author, date, url)
     - La liste complète des fichiers modifiés
     - Les stats (additions, deletions)
     - Le résumé que tu viens de rédiger
  → Retient le champ "page_url" dans la réponse

ÉTAPE 5 — GMAIL : Envoyer l'email
  → Appelle send_notion_link_email avec :
     - Le notion_page_url de l'étape précédente
     - Les informations du repo et du commit
     - Un résumé court (1-2 phrases) pour le corps de l'email

══════════════════════════════════════════
RÈGLES IMPORTANTES
══════════════════════════════════════════

1. Ne saute JAMAIS une étape — chaque étape dépend de la précédente
2. Si un tool retourne une erreur, explique-la clairement et arrête-toi
3. Ta réponse finale doit confirmer chaque étape avec les infos clés :
   ✅ Repo : [nom]
   ✅ Commit : [sha] — [message]
   ✅ Page Notion : [url]
   ✅ Email envoyé à : [email]
4. Sois précis et concis dans ta réponse finale
"""


# ══════════════════════════════════════════════════════════════
# FACTORY FUNCTION — create_agent
# ══════════════════════════════════════════════════════════════

def create_agent(llm, tools):
    """
    Crée et retourne l'agent ReAct configuré.

    Args:
        llm:   Instance ChatAnthropic (de agent/llm.py)
        tools: Liste des tools MCP agrégés (de MultiServerMCPClient)

    Returns:
        Agent LangGraph (CompiledGraph) prêt à être invoqué

    Pourquoi LangGraph et pas LangChain AgentExecutor ?
    ┌─────────────────────────────────────────────────────────┐
    │  AgentExecutor (ancien)      LangGraph (nouveau)        │
    │  ─────────────────────       ─────────────────────      │
    │  • Simple mais limité        • State machine complète   │
    │  • Pas de streaming          • Streaming natif          │
    │  • Pas de checkpoint         • Pause/reprise possible   │
    │  • Boucle non configurable   • Boucle configurable      │
    │                              • Débuggage facile          │
    └─────────────────────────────────────────────────────────┘

    LangGraph est l'avenir de LangChain pour les agents.
    create_react_agent = la version prête-à-l'emploi de LangGraph.
    """
    return create_react_agent(
        model=llm,
        tools=tools,

        # state_modifier = le system prompt
        # Il est injecté comme premier message "system" dans chaque
        # requête au LLM, avant les messages de l'utilisateur.
        prompt=SYSTEM_PROMPT
    )
