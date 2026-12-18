#app.py


import streamlit as st
import pandas as pd
import plotly.express as px
from utils import send_whatsapp_template

from utils import ( LANGUAGES,
    setup_database, add_user, check_user, extract_text_from_file,
    get_grok_response, save_report, get_patient_history, llm
)

# --- Prompts for the LLM ---
PATIENT_PROMPT = """
You are an expert medical assistant. Summarize the following medical report for a patient in simple, easy-to-understand language.
Use clear bullet points and avoid complex medical jargon. Focus on key findings, what they mean for the patient's health, and any recommended next steps.
Here is the report:
{text}
"""

DOCTOR_PROMPT = """
You are a specialized medical AI assistant for physicians. Provide a brief, to-the-point technical summary of the following medical report.
Focus *only* on the most critical abnormal findings, key quantitative data, and likely differential diagnoses.
Omit minor details and general observations. The summary must be structured for extremely quick reading by a busy professional.
Here is the report:
{text}
"""

PREDICTION_PROMPT = """
Based on the medical report provided, analyze for potential health risks, suggest possible next steps for diagnosis or treatment,
and identify any significant trends or variabilities that a doctor should be aware of. Provide this as a predictive analysis.
Here is the report:
{text}
"""

CHATBOT_PROMPT = """
You are a helpful medical chatbot. Answer the user's question based *only* on the provided medical report context.
If the answer is not in the report, state that clearly. Do not provide external medical advice.
Context from the report:
{context}
Question: {question}
"""

# --- App Layout and Styling ---
st.set_page_config(page_title="AI Medical Report Summarizer", layout="wide")

# Initialize database
setup_database()

# --- Dashboards ---
def patient_dashboard():
    st.title(L["patient_dashboard_title"])
    st.markdown(L["upload_report"])

    uploaded_file = st.file_uploader(L["upload_report"], type=["pdf", "png", "jpg", "jpeg"])
    if uploaded_file:
        with st.spinner(L["analyzing"]):
            report_text = extract_text_from_file(uploaded_file)
            report_text = report_text.replace('/g3', ' ').replace('g3/', ' ')
            st.session_state['report_text'] = report_text

            if "Error" in report_text or not report_text.strip():
                st.error(f"{report_text}")
            else:
                # Language-aware summarization
                translate_instr = "" if st.session_state['language'] == "English" else f"Respond in {st.session_state['language']} language."
                summary = get_grok_response(report_text, PATIENT_PROMPT + "\n" + translate_instr)
                st.session_state['simple_summary'] = summary

    if st.session_state['simple_summary']:
        st.subheader(L["your_summary"])
        st.markdown(st.session_state['simple_summary'])

        st.subheader(L["chat_with_report"])
        st.markdown(L["ask_question"])

        for author, text in st.session_state.chat_history:
            with st.chat_message(author):
                st.markdown(text)

        user_question = st.chat_input(L["ask_question"])
        if user_question:
            st.session_state.chat_history.append(("user", user_question))
            with st.chat_message("user"):
                st.markdown(user_question)

            with st.spinner(L["thinking"]):
                lang_instruction = "" if st.session_state['language'] == "English" else f"Please answer in {st.session_state['language']}."
                prompt = CHATBOT_PROMPT.format(context=st.session_state['report_text'], question=user_question) + "\n" + lang_instruction
                response = llm.invoke(prompt).content
                st.session_state.chat_history.append(("assistant", response))
                with st.chat_message("assistant"):
                    st.markdown(response)

    st.subheader("📈 " + L["health_history"])
    if 'username' in st.session_state and st.session_state['username']:
        history = get_patient_history(st.session_state['username'])
    else:
        history = []

    if history:
        history_df = pd.DataFrame(history, columns=['ID', 'Date', 'Summary', 'Doctor Notes'])
        history_df['Date'] = pd.to_datetime(history_df['Date'])
        st.markdown(L["past_reports"])
        st.dataframe(history_df[['Date', 'Summary', 'Doctor Notes']], use_container_width=True)

        fig = px.line(history_df, x='Date', y=history_df.index, title='Report Timeline', markers=True,
                      labels={'y': 'Report Count'})
        fig.update_layout(yaxis_title="Cumulative Reports")
        st.plotly_chart(fig)
    else:
        st.info(L["no_reports"])


    # Health History Visualization
    st.subheader("📈 Your Health History")
if 'username' in st.session_state and st.session_state['username']:
    history = get_patient_history(st.session_state['username'])
else:
    history = []
    if history:
        history_df = pd.DataFrame(history, columns=['ID', 'Date', 'Summary', 'Doctor Notes'])
        history_df['Date'] = pd.to_datetime(history_df['Date'])

        st.markdown("Here are your past reports:")
        st.dataframe(history_df[['Date', 'Summary', 'Doctor Notes']], use_container_width=True)

        fig = px.line(history_df, x='Date', y=history_df.index, title='Report Timeline', markers=True,
                      labels={'y': 'Report Count'})
        fig.update_layout(yaxis_title="Cumulative Reports")
        st.plotly_chart(fig)
    else:
        st.info("No past reports found.")


def doctor_dashboard():
    st.title("Doctor Dashboard")
    st.markdown("Upload a patient's report for technical analysis, predictions, and note-taking.")

    patient_username = st.text_input("Enter Patient's Username to save the report for")
    uploaded_file = st.file_uploader("Upload a report (PDF, PNG, JPG)", type=["pdf", "png", "jpg", "jpeg"])

    if uploaded_file and patient_username:
        with st.spinner("Performing advanced analysis..."):
            report_text = extract_text_from_file(uploaded_file)
            # Clean the extracted text to remove common formatting errors
            report_text = report_text.replace('/g3', ' ').replace('g3/', ' ')
            if "Error" in report_text or not report_text.strip():
                st.error(f"Could not process file. {report_text}")
            else:
                st.session_state['report_text'] = report_text
                st.session_state['technical_summary'] = get_grok_response(report_text, DOCTOR_PROMPT)
                st.session_state['prediction'] = get_grok_response(report_text, PREDICTION_PROMPT)
                # Also generate the simple summary in the background for saving
                st.session_state['simple_summary_for_patient'] = get_grok_response(report_text, PATIENT_PROMPT)


    if 'technical_summary' in st.session_state:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("📄 Original Report Text")
            st.text_area("Original", st.session_state['report_text'], height=300)
            st.subheader("🔬 Predictive Analysis & Trends")
            st.markdown(st.session_state['prediction'])

        with col2:
            st.subheader("🩺 Technical Summary")
            st.markdown(st.session_state['technical_summary'])

        st.subheader("Doctor's Observation Notes")
        doctor_notes = st.text_area("Add your notes here...", height=150)

        if st.button("Save Final Report for Patient"):
            try:
                save_report(
                    patient_username,
                    st.session_state['report_text'],
                    st.session_state['simple_summary_for_patient'],
                    st.session_state['technical_summary'],
                    st.session_state['prediction'],
                    doctor_notes
                )
                st.success(f"Report and notes saved successfully for patient: {patient_username}")
                # Clear session state for next report
                for key in ['report_text', 'technical_summary', 'prediction', 'simple_summary_for_patient']:
                    if key in st.session_state:
                        del st.session_state[key]
            except Exception as e:
                st.error(f"An error occurred while saving: {e}")


# --- Session State Management ---
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'username' not in st.session_state:
    st.session_state['username'] = ''
if 'role' not in st.session_state:
    st.session_state['role'] = ''
if 'report_text' not in st.session_state:
    st.session_state['report_text'] = ''
if 'chat_history' not in st.session_state:
    st.session_state['chat_history'] = []
if 'simple_summary' not in st.session_state:
    st.session_state['simple_summary'] = ''

# --- Authentication Pages ---
def login_page():
    st.header("Login")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Login"):
        role = check_user(username, password)
        if role:
            st.session_state['logged_in'] = True
            st.session_state['username'] = username
            st.session_state['role'] = role
            st.rerun()
        else:
            st.error("Invalid username or password")

# --- LANGUAGE SELECTION ---
if 'language' not in st.session_state:
    st.session_state['language'] = 'English'  # Default

selected_lang = st.sidebar.selectbox(
    "🌐 Select Language",
    options=list(LANGUAGES.keys()),
    index=list(LANGUAGES.keys()).index(st.session_state['language'])
)

st.session_state['language'] = selected_lang
L = LANGUAGES[st.session_state['language']]  # Shorthand dictionary for convenience


def signup_page():
    st.header("Sign Up")
    new_username = st.text_input("Choose a Username")
    new_password = st.text_input("Choose a Password", type="password")
    role = st.selectbox("I am a:", ["Patient", "Doctor"])
    if st.button("Sign Up"):
        if add_user(new_username, new_password, role):
            st.success("Account created successfully! Please log in.")
        else:
            st.error("Username already exists.")

# --- Main Application Logic ---
if not st.session_state['logged_in']:
    st.title("Welcome to the AI Medical Report Summarizer 🩺")
    st.markdown("Your intelligent assistant for understanding complex medical documents.")
    
    col1, col2 = st.columns(2)
    with col1:
        login_page()
    with col2:
        signup_page()
else:
    st.sidebar.title(f"Welcome, {st.session_state['role']} {st.session_state['username']}!")
    if st.sidebar.button(L["logout"]):

        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

    if st.session_state['role'] == 'Patient':
        patient_dashboard()
    else:
        doctor_dashboard()


        st.title("Send WhatsApp Appointment Reminder")

        user_phone = st.text_input("Enter customer's WhatsApp number (with +countrycode):", value="+91")
        appointment_date = st.date_input("Select appointment date")
        appointment_time = st.time_input("Select appointment time")

        if st.button("Send WhatsApp Reminder"):
            try:
                date_str = appointment_date.strftime("%m/%d")
                time_str = appointment_time.strftime("%I:%M %p")
                sid = send_whatsapp_template(user_phone, date_str, time_str)
                st.success(f"WhatsApp reminder sent! Message SID: {sid}")
            except Exception as e:
                st.error(f"Failed to send message: {e}")