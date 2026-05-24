import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Système Multi-Agents Médical", layout="centered")

st.title("🏥 Orientation Clinique Assistée par IA")
st.caption("Exercice Académique (PFA) - Gestion Dynamique des Agents")

# --- INITIALISATION SÉCURISÉE DES VARIABLES DE SESSION ---
if "backend_available" not in st.session_state:
    st.session_state.backend_available = False

if "thread_id" not in st.session_state:
    try:
        # Timeout court pour éviter que la page charge indéfiniment
        resp = requests.post(f"{API_URL}/sessions/start", timeout=2.0)
        if resp.status_code == 200:
            st.session_state.thread_id = resp.json()["thread_id"]
            st.session_state.backend_available = True
        else:
            st.session_state.backend_available = False
    except Exception:
        st.session_state.backend_available = False

if "step" not in st.session_state:
    st.session_state.step = "patient_input"
if "current_question" not in st.session_state:
    st.session_state.current_question = ""
if "question_count" not in st.session_state:
    st.session_state.question_count = 0
if "diagnostic_summary" not in st.session_state:
    st.session_state.diagnostic_summary = ""
if "interim_care" not in st.session_state:
    st.session_state.interim_care = ""
if "final_report" not in st.session_state:
    st.session_state.final_report = None


# --- SÉCURITÉ : BLOCAGE SI FASTAPI NE RÉPOND PAS ---
if not st.session_state.backend_available:
    st.error("❌ Impossible de joindre le Backend (FastAPI). Le serveur Uvicorn est éteint ou a crashé !")
    st.info("👉 Action requise : Ouvre ton terminal et lance la commande Uvicorn.")
    if st.button("🔄 Tenter de reconnecter le système"):
        st.session_state.clear()
        st.rerun()
    st.stop()  # Stoppe le rendu ici pour éviter le crash de la ligne 50 !


# --- ÉCRAN 1 : SAISIE DES SYMPTÔMES INITIAUX ---
if st.session_state.step == "patient_input":
    st.header("1. Description de vos symptômes")
    case_input = st.text_area("Décrivez précisément ce que vous ressentez :", placeholder="Ex: J'ai une forte fièvre...")

    if st.button("Démarrer la consultation"):
        if case_input:
            with st.spinner("Analyse initiale par le système..."):
                payload = {"thread_id": st.session_state.thread_id, "text": case_input}
                try:
                    res = requests.post(f"{API_URL}/consultation/start", json=payload)
                    if res.status_code == 200:
                        data = res.json()
                        st.session_state.current_question = data["current_question"]
                        st.session_state.question_count = data["question_count"]
                        st.session_state.interim_care = data["interim_care"]
                        st.session_state.step = "patient_questioning"
                        st.rerun()
                    else:
                        st.error(f"Erreur serveur ({res.status_code})")
                except Exception as e:
                    st.error(f"Erreur de communication : {e}")


# --- ÉCRAN 2 : QUESTIONNAIRE INTERACTIF (5 QUESTIONS) ---
elif st.session_state.step == "patient_questioning":
    st.header(f"2. Questionnaire d'orientation ({st.session_state.question_count} / 5)")
    
    if st.session_state.interim_care:
        st.info(st.session_state.interim_care)
        
    st.subheader(st.session_state.current_question)
    patient_answer = st.text_input("Votre réponse :", key=f"ans_{st.session_state.question_count}")

    if st.button("Envoyer la réponse"):
        if patient_answer:
            with st.spinner("Génération de la suite..."):
                payload = {"thread_id": st.session_state.thread_id, "text": patient_answer}
                try:
                    res = requests.post(f"{API_URL}/consultation/answer", json=payload)
                    if res.status_code == 200:
                        data = res.json()
                        if data["status"] == "waiting_for_physician":
                            st.session_state.diagnostic_summary = data["diagnostic_summary"]
                            st.session_state.interim_care = data["interim_care"]
                            st.session_state.step = "physician_review"
                        else:
                            st.session_state.current_question = data["current_question"]
                            st.session_state.question_count = data["question_count"]
                        st.rerun()
                    else:
                        st.error("Erreur lors de la transmission de la réponse.")
                except Exception as e:
                    st.error(f"Erreur réseau : {e}")


# --- ÉCRAN 3 : ESPACE MÉDECIN (HUMAN IN THE LOOP) ---
elif st.session_state.step == "physician_review":
    st.header("3. Validation par le Médecin Traitant")
    
    st.subheader("Synthèse clinique préliminaire de l'IA :")
    st.markdown(st.session_state.diagnostic_summary)
    
    st.subheader("Recommandation intermédiaire fournie au patient :")
    st.caption(st.session_state.interim_care)
    
    st.markdown("---")
    physician_input = st.text_area("Saisissez vos directives médicales et traitement final :", value="Confirmation de syndrome grippal. Repos à la maison, Hydratation, Paracétamol 1g si fièvre > 38.5°C (max 3g/j). À surveiller pendant 48h.")

    if st.button("Valider et finaliser le rapport"):
        if physician_input:
            with st.spinner("Génération du rapport d'orientation final..."):
                payload = {"thread_id": st.session_state.thread_id, "text": physician_input}
                try:
                    res = requests.post(f"{API_URL}/consultation/resume", json=payload)
                    if res.status_code == 200:
                        st.session_state.final_report = res.json()["final_report"]
                        st.session_state.step = "report_ready"
                        st.balloons()
                        st.rerun()
                    else:
                        st.error("Erreur lors de la finalisation du rapport.")
                except Exception as e:
                    st.error(f"Erreur réseau : {e}")


# --- ÉCRAN 4 : RAPPORT CLINIQUE FINAL ---
elif st.session_state.step == "report_ready":
    st.header("4. Rapport Clinique Final d'Orientation")
    if st.session_state.final_report:
        st.code(st.session_state.final_report, language="text")
    else:
        st.error("Rapport introuvable.")
        
    if st.button("Nouvelle consultation"):
        st.session_state.clear()
        st.rerun()