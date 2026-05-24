from typing import Annotated, Sequence
from typing_extensions import TypedDict, Literal
from langgraph.graph.message import add_messages

class MedicalState(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    next: str  # Le nœud suivant décidé par le supervisor
    question_count: int
    current_question: str
    interim_care: str
    diagnostic_summary: str
    physician_treatment: str
    final_report: str