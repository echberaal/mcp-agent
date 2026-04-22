# agent/llm.py
#
# ┌──────────────────────────────────────────────────────────────┐
# │  Configuration du modèle LLM (Claude d'Anthropic)            │
# │                                                              │
# │  Pourquoi Claude Sonnet 3.5 ?                                │
# │    → Entraîné spécifiquement pour le "tool use" (appel      │
# │      d'outils structuré avec JSON)                           │
# │    → Excellent sur les tâches multi-étapes complexes         │
# │    → Meilleur rapport qualité / coût / vitesse en 2025       │
# │    → Anthropic met à jour le modèle derrière cet alias       │
# │                                                              │
# │  Alternatives possibles :                                    │
# │    GPT-4o        → OpenAI, aussi excellent en tool use       │
# │    Gemini 1.5    → Google, bon mais moins précis en tool use │
# │    Claude Opus   → Plus puissant mais 5x plus cher           │
# └──────────────────────────────────────────────────────────────┘

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm():
    """
    Factory function — retourne une instance configurée de Claude.

    Pourquoi une fonction plutôt qu'une variable globale ?

    Variable globale :                    Factory function :
      llm = ChatAnthropic(...)              def get_llm():
      # Créé au démarrage du module          return ChatAnthropic(...)
      # Difficile à tester (mock)          # Créé à la demande
      # Couplage fort                      # Testable (mock facile)
                                           # Flexible (changer modèle)
    """
    return ChatOpenAI(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        base_url="https://api.groq.com/openai/v1",
        temperature=0
    )
