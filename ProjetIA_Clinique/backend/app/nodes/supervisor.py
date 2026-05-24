from ..state import MedicalState

def supervisor(state: MedicalState):
    count = state.get("question_count", 0)
    summary = state.get("diagnostic_summary", "")
    treatment = state.get("physician_treatment", "")
    
    # Logique de transition d'état purement algorithmique pour sécuriser le flux
    if count < 5 and not summary:
        return {"next": "diagnostic_agent"}
    elif not treatment:
        return {"next": "physician_review"}
    else:
        return {"next": "report_agent"}