from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from .state import MedicalState
from .nodes.supervisor import supervisor
from .nodes.diagnostic_agent import diagnostic_agent
from .nodes.generation_pre_analyse import generation_pre_analyse
from .nodes.physician_review import physician_review
from .nodes.report_agent import report_agent

builder = StateGraph(MedicalState)

# 1. ENREGISTREMENT STRICT DES NŒUDS (L'ordre ici règle ton problème !)
builder.add_node("supervisor", supervisor)
builder.add_node("diagnostic_agent", diagnostic_agent)
builder.add_node("generation_pre_analyse", generation_pre_analyse) # <-- Déclaration officielle
builder.add_node("physician_review", physician_review)
builder.add_node("report_agent", report_agent)

# 2. POINT D'ENTRÉE DU GRAPHE
builder.add_edge(START, "supervisor")

# 3. ROUTEUR CONDITIONNEL DU SUPERVISEUR
def router(state: MedicalState):
    return state.get("next", "supervisor")

builder.add_conditional_edges(
    "supervisor",
    router,
    {
        "diagnostic_agent": "diagnostic_agent",
        "generation_pre_analyse": "generation_pre_analyse",
        "physician_review": "physician_review",
        "report_agent": "report_agent"
    }
)

# 4. LIAISONS DE RETOUR ET DE SORTIE
builder.add_edge("diagnostic_agent", "supervisor")
builder.add_edge("generation_pre_analyse", "supervisor") # <-- Plus d'erreur ici !
builder.add_edge("physician_review", "supervisor")

# Le rapport final ferme le cycle et va vers la fin
builder.add_edge("report_agent", END)

# 5. COMPILATION PERSISTANTE AVEC POINTS D'ARRÊT
memory = MemorySaver()

# - On arrête APRÈS le diagnostic_agent pour attendre la réponse du patient.
# - On arrête AVANT la physician_review pour bloquer le graphe tant que le médecin n'a pas validé.
graph = builder.compile(
    interrupt_after=["diagnostic_agent"],
    interrupt_before=["physician_review"],
    checkpointer=memory
)