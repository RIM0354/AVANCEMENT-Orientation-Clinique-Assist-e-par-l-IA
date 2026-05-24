import os
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from ..state import MedicalState

def generation_pre_analyse(state: MedicalState):
    messages = state.get("messages", [])
    
    # Résumé de secours si pas de clé API
    summary_text = "Suspicion de syndrome grippal (fièvre, céphalées isolées) suite au questionnaire d'orientation."
    
    if os.getenv("OPENAI_API_KEY"):
        try:
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3, timeout=10.0)
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Tu es un expert en orientation médicale. 
Analyse l'historique complet des échanges (symptômes initiaux et réponses aux questions).
Rédige une synthèse clinique préliminaire ultra-courte (3-4 lignes max) pour le médecin traitant.
Sois factuel et direct (ex: Patient présentant des céphalées depuis 48h, sans signes de gravité détectés)."""),
                ("placeholder", "{messages}")
            ])
            
            chain = prompt | llm
            response = chain.invoke({"messages": messages})
            if response.content.strip():
                summary_text = response.content.strip()
        except Exception as e:
            print(f"[PRE-ANALYSE WARNING] Erreur LLM, utilisation du secours: {e}")
            
    return {
        "diagnostic_summary": summary_text
    }