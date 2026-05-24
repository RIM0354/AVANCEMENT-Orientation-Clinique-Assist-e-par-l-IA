import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from ..state import MedicalState

load_dotenv()

@tool
def ask_patient_question(question: str):
    """Enregistre la question d'orientation clinique générée."""
    return question

def diagnostic_agent(state: MedicalState):
    count = state.get("question_count", 0)
    messages = state.get("messages", [])
    
    # Banque de secours si le LLM échoue ou s'il n'y a pas de clé API
    questions_banque = [
        "Depuis combien de temps ressentez-vous ces symptômes ?",
        "Avez-vous mesuré votre température ? Si oui, à combien est-elle ?",
        "Ressentez-vous d'autres signes comme des frissons ou des maux de tête ?",
        "Avez-vous une toux sèche ou une fatigue intense ?",
        "Êtes-vous au courant de cas similaires dans votre entourage proche ?"
    ]
    
    # Sélection de la question par défaut
    generated_question = questions_banque[count] if count < len(questions_banque) else "Avez-vous d'autres détails à ajouter ?"
    
    # Tentative d'appel au LLM
    if os.getenv("OPENAI_API_KEY"):
        try:
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.5, timeout=5.0)
            prompt = ChatPromptTemplate.from_messages([
                ("system", """Tu es le Diagnostic Agent d'un système multi-agents médical.
Pose une question d'orientation clinique pertinente (Numéro {current_count}/5).
Adapte ta question selon les symptômes décrits par le patient.
Génère UNIQUEMENT la question courte, sans aucun commentaire autour."""),
                ("placeholder", "{messages}")
            ])
            chain = prompt | llm
            response = chain.invoke({"current_count": count + 1, "messages": messages})
            if response.content.strip():
                generated_question = response.content.strip()
        except Exception as e:
            print(f"[LLM WARNING] Utilisation de la question de secours. Motif : {e}")
    else:
        print("[LLM WARNING] Clé OPENAI_API_KEY manquante dans le .env. Mode déterministe activé.")

    # Exécution du Tool obligatoire (Section 4.3)
    tool_result = ask_patient_question.invoke({"question": generated_question})
    
    reco_intermediaire = "Recommandation : Repos, hydratation régulière et surveillance des symptômes."

    return {
        "current_question": tool_result,
        "interim_care": reco_intermediaire,
        "question_count": count + 1,
        "messages": [("assistant", generated_question)]
    }