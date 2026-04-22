# main.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  POINT D'ENTRÉE — Orchestre tout le workflow                 │
# │                                                              │
# │  Flux d'exécution :                                          │
# │    1. Charge les variables d'env (.env)                      │
# │    2. Initialise le LLM (Claude)                             │
# │    3. Lance les 3 serveurs MCP (sous-processus)              │
# │    4. Récupère et affiche les tools disponibles              │
# │    5. Crée l'agent ReAct                                     │
# │    6. Envoie la tâche à l'agent                              │
# │    7. L'agent boucle (ReAct) jusqu'à complétion              │
# │    8. Affiche le résultat final                              │
# │    9. Ferme proprement les serveurs MCP                      │
# └──────────────────────────────────────────────────────────────┘

import asyncio
import sys
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

from agent.llm import get_llm
from agent.client import get_mcp_client_config
from agent.agent import create_agent

load_dotenv()


# ══════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE
# ══════════════════════════════════════════════════════════════
#
# Pourquoi async ?
#
# MultiServerMCPClient gère N sous-processus en parallèle.
# Chaque appel de tool attend une réponse externe (GitHub API,
# Notion API, Gmail SMTP). Sans async, ces attentes bloqueraient
# le thread principal séquentiellement :
#
#   Sans async : GitHub(3s) + Notion(2s) + Gmail(1s) = 6s min
#   Avec async : Les attentes ne bloquent pas, meilleure gestion
#
# async/await en Python = même concept qu'en JavaScript.
# Tu connais déjà, tu l'utilises dans Node.js !

async def main():
    print("\n" + "═" * 60)
    print("  🤖 AGENT MCP — GitHub → Notion → Gmail")
    print("═" * 60)

    # ── Initialisation du LLM ──────────────────────────────────
    print("\n📡 Initialisation du modèle Claude...")
    llm = get_llm()

    # ── Récupération de la config des serveurs MCP ─────────────
    config = get_mcp_client_config()
    print(f"⚙️  {len(config)} serveurs MCP configurés : {', '.join(config.keys())}")

    # ── Démarrage des serveurs MCP ─────────────────────────────
    #
    # "async with" = Context Manager asynchrone
    #
    # À l'ENTRÉE du bloc :
    #   - Lance : python servers/github_server.py (PID 1234)
    #   - Lance : python servers/notion_server.py (PID 1235)
    #   - Lance : python servers/gmail_server.py  (PID 1236)
    #   - Fait le handshake MCP avec chacun
    #   - Agrège les tools de tous les serveurs
    #
    # À la SORTIE du bloc (même en cas d'exception) :
    #   - Ferme proprement les 3 sous-processus
    #   - Libère les pipes stdin/stdout
    #
    # C'est équivalent à try/finally — garantit le cleanup.

    print("\n🚀 Démarrage des serveurs MCP...")

    mcp_client = MultiServerMCPClient(config)
    try:
        tools = await mcp_client.get_tools()

        print(f"\n✅ {len(tools)} tools chargés :\n")
        for tool in tools:
            # Affiche le nom et les 60 premiers chars de la description
            desc = tool.description[:60] + "..." if len(tool.description) > 60 else tool.description
            print(f"   • {tool.name:<45} {desc}")

        # ── Création de l'agent ReAct ──────────────────────────
        print("\n🧠 Création de l'agent ReAct...")
        agent = create_agent(llm, tools)

        # ── La tâche utilisateur ───────────────────────────────
        # Simple, naturelle — le LLM comprend l'intention
        # et utilise le system prompt pour structurer l'exécution.
        user_task = """
        Cherche mon dernier commit sur GitHub de mon dernier repository,
        résume ce qui a été fait dans ce commit,
        crée une page Notion avec ce résumé,
        et envoie-moi le lien de la page par email Gmail.
        """

        print(f"\n{'─' * 60}")
        print("📨 Tâche :")
        print(user_task.strip())
        print(f"{'─' * 60}\n")

        print("⚡ Exécution du workflow... (peut prendre 30-60 secondes)\n")

        # ── Invocation de l'agent ──────────────────────────────
        #
        # agent.ainvoke() = version async de agent.invoke()
        # ("a" prefix = async dans LangChain)
        #
        # L'agent reçoit les messages et boucle (ReAct) :
        #   Tour 1 : Reason → Act (get_latest_repo) → Observe
        #   Tour 2 : Reason → Act (get_latest_commit) → Observe
        #   Tour 3 : Reason → Act (create_commit_summary_page) → Observe
        #   Tour 4 : Reason → Act (send_notion_link_email) → Observe
        #   → Génère la réponse finale
        #
        # result["messages"] contient TOUS les messages échangés :
        #   [user_message, ai_reasoning, tool_call, tool_result, ...]
        # Le dernier message est toujours la réponse finale.

        try:
            result = await agent.ainvoke({
                "messages": [
                    {"role": "user", "content": user_task}
                ]
            })

            # Le dernier message = réponse finale de l'agent
            final_response = result["messages"][-1].content

            print(f"{'═' * 60}")
            print("✅ RÉSULTAT FINAL :")
            print(f"{'═' * 60}\n")
            print(final_response)
            print(f"\n{'═' * 60}\n")

            # Optionnel : affiche le nombre de tours ReAct
            # pour voir combien d'itérations l'agent a fait
            nb_messages = len(result["messages"])
            print(f"ℹ️  Workflow complété en {nb_messages} messages échangés")

        except Exception as e:
            print(f"\n❌ Erreur lors de l'exécution : {e}")
            print("\nVérifie :")
            print("  1. Que ton fichier .env est correctement rempli")
            print("  2. Que tes tokens/clés API sont valides")
            print("  3. Que ton intégration Notion a accès à la page parent")
            sys.exit(1)
    except Exception as e:
        sys.exit(1)

# ══════════════════════════════════════════════════════════════
# POINT D'ENTRÉE PYTHON
# ══════════════════════════════════════════════════════════════
#
# asyncio.run(main()) = lance la boucle événementielle asyncio
# et exécute la coroutine main() jusqu'à sa complétion.
#
# C'est l'équivalent Python de :
#   // JavaScript
#   main().then(() => process.exit(0)).catch(console.error)

if __name__ == "__main__":
    asyncio.run(main())
