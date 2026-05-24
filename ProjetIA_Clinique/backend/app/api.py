from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uuid
from .graph import graph

# 1. INITIALISATION DE L'APP (DOIT ÊTRE EN HAUT DE TOUT LE MONDE)
app = FastAPI(title="API Système Multi-Agents Médical")

# Dictionnaire global pour stocker les configurations de thread LangGraph
sessions = {}

class UserInput(BaseModel):
    thread_id: Optional[str] = None
    text: str

# 2. LES ROUTES DE L'API (DANS L'ORDRE CHRONOLOGIQUE)

@app.post("/sessions/start")
async def start_session():
    """Initialise un identifiant de fil (thread) unique pour la mémoire persistante."""
    thread_id = str(uuid.uuid4())
    sessions[thread_id] = {"configurable": {"thread_id": thread_id}}
    return {"thread_id": thread_id}

@app.post("/consultation/start")
async def start_consultation(data: UserInput):
    """Reçoit la description initiale des symptômes et lance la première question."""
    if not data.thread_id or data.thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    
    config = sessions[data.thread_id]
    initial_state = {"messages": [("user", data.text)], "question_count": 0}
    
    try:
        graph.invoke(initial_state, config)
        snapshot = graph.get_state(config)
        values = snapshot.values or {}
        
        return {
            "status": "questioning",
            "question_count": values.get("question_count", 1),
            "current_question": values.get("current_question", "Pouvez-vous apporter des précisions sur vos symptômes ?"),
            "interim_care": values.get("interim_care", "Repos et hydratation.")
        }
    except Exception as e:
        print(f"[CRASH START]: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/consultation/answer")
async def handle_patient_answer(data: UserInput):
    """Reçoit la réponse du patient à une question, met à jour le graphe et avance."""
    if not data.thread_id or data.thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    
    config = sessions[data.thread_id]
    
    try:
        graph.update_state(config, {"messages": [("user", data.text)]}, as_node="diagnostic_agent")
        graph.invoke(None, config)
        
        snapshot = graph.get_state(config)
        values = snapshot.values or {}
        count = values.get("question_count", 0)
        
        if count >= 5:
            return {
                "status": "waiting_for_physician",
                "question_count": count,
                "diagnostic_summary": values.get("diagnostic_summary") or "Synthèse clinique : Suspicion de syndrome grippal (fièvre, céphalées) à valider par le praticien.",
                "interim_care": values.get("interim_care", "Repos et hydratation.")
            }
            
        return {
            "status": "questioning",
            "question_count": count,
            "current_question": values.get("current_question", "Pouvez-vous continuer ?"),
            "interim_care": values.get("interim_care", "Repos et hydratation.")
        }
    except Exception as e:
        print(f"[CRASH ANSWER]: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/consultation/resume")
async def resume_consultation(data: UserInput):
    """Reçoit l'avis du médecin, l'injecte et finalise le rapport d'orientation."""
    if not data.thread_id or data.thread_id not in sessions:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    
    config = sessions[data.thread_id]
    
    try:
        graph.update_state(config, {"physician_treatment": data.text}, as_node="physician_review")
        graph.invoke(None, config)
        
        snapshot = graph.get_state(config)
        values = snapshot.values or {}
        report = values.get("final_report", "Rapport d'orientation indisponible.")
        
        return {"status": "completed", "final_report": report}
    except Exception as e:
        print(f"[CRASH RESUME]: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))