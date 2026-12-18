#utils.py

import sqlite3
import os
from PIL import Image
import pytesseract
import PyPDF2
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from twilio.rest import Client
import os

# --- Load environment variables ---
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("Grok API Key not found. Please set it in the .env file.")

# --- Instantiate Grok LLM ---
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=GROQ_API_KEY,
    temperature=0,
    max_tokens=1024,
)

# --- Grok response function ---
def get_grok_response(input_text, prompt):
    """Get response from Grok LLM."""
    try:
        response = llm.invoke(prompt.format(text=input_text))
        return response.content
    except Exception as e:
        return f"An error occurred: {str(e)}"

# --- File extraction ---
def extract_text_from_file(uploaded_file):
    if uploaded_file.name.endswith('.pdf'):
        try:
            pdf_reader = PyPDF2.PdfReader(uploaded_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() or ""
            if not text:
                return "This PDF seems to contain only images. Text extraction is not supported for scanned PDFs in this version."
            return text
        except Exception as e:
            return f"Error reading PDF: {e}"
    elif uploaded_file.name.lower().endswith(('.png', '.jpg', '.jpeg')):
        try:
            image = Image.open(uploaded_file)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            return f"Error reading image: {e}"
    else:
        return "Unsupported file format. Please upload a PDF or an image."

# --- Database setup ---
DB_FILE = "medical_reports.db"

def db_connect():
    try:
        return sqlite3.connect(DB_FILE)
    except sqlite3.Error as e:
        print(e)
        return None

def setup_database():
    conn = db_connect()
    if conn is not None:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('Patient', 'Doctor'))
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_username TEXT NOT NULL,
                original_text TEXT NOT NULL,
                simple_summary TEXT,
                technical_summary TEXT,
                prediction TEXT,
                doctor_notes TEXT,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_username) REFERENCES users (username)
            );
        """)
        conn.commit()
        conn.close()
    else:
        print("Error! Cannot create the database connection.")

# --- User management ---
def add_user(username, password, role):
    conn = db_connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, role)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def check_user(username, password):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    user = cursor.fetchone()
    conn.close()
    return user[0] if user else None

# --- Report management ---
def save_report(patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes=""):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO reports (patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes))
    conn.commit()
    conn.close()

def get_patient_history(username):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, upload_date, simple_summary, doctor_notes
        FROM reports
        WHERE patient_username = ?
        ORDER BY upload_date DESC
    """, (username,))
    history = cursor.fetchall()
    conn.close()
    return history

# --- MULTILANGUAGE DICTIONARY ---
LANGUAGES = {
    "English": {
        "welcome_title": "AI Medical Report Summarizer 🩺",
        "welcome_subtitle": "Your intelligent assistant for understanding complex medical documents.",
        "login": "Login", "signup": "Sign Up", "username": "Username", "password": "Password",
        "i_am_a": "I am a:", "patient": "Patient", "doctor": "Doctor",
        "phone_number": "Phone Number (e.g., +919876543210)",
        "signup_success": "Account created successfully! Please log in.",
        "signup_fail": "Username already exists.", "invalid_login": "Invalid username or password.",
        "logout": "Logout", "patient_dashboard_title": "Patient Dashboard",
        "upload_report": "Upload Medical Report", "analyzing": "Analyzing your report...",
        "your_summary": "📝 Your Report Summary", "chat_with_report": "🤖 Chat with Your Report",
        "ask_question": "Ask a question...", "thinking": "Thinking...", "health_history": "Health History",
        "past_reports": "Here are your past reports:", "no_reports": "No past reports found.",
        "upcoming_appointments": "Upcoming Appointments", "no_appointments": "You have no upcoming appointments.",
        "doctor_dashboard_title": "Doctor Dashboard", "enter_patient_username": "Enter Patient's Username",
        "original_report": "Original Report", "predictive_analysis": "🔬 Predictive Analysis",
        "technical_summary": "🩺 Technical Summary", "doctor_notes": "Doctor's Notes",
        "save_report_button": "Save Final Report", "notify_patient_notes": "Notify patient via SMS",
        "report_saved_success": "Report and notes saved successfully for patient: {}",
        "set_appointment_header": "Set New Appointment", "appointment_date": "Date",
        "appointment_time": "Time", "appointment_notes": "Notes for Patient",
        "set_appointment_button": "Set Appointment & Notify",
        "appointment_set_success": "Appointment set and patient notified for: {}",
    },
    "Hindi": {
        "welcome_title": "एआई मेडिकल रिपोर्ट सारांशक 🩺",
        "welcome_subtitle": "जटिल चिकित्सा दस्तावेजों को समझने के लिए आपका बुद्धिमान सहायक।",
        "login": "लॉग इन करें", "signup": "साइन अप करें", "username": "उपयोगकर्ता नाम", "password": "पासवर्ड",
        "i_am_a": "मैं एक हूँ:", "patient": "मरीज", "doctor": "डॉक्टर",
        "phone_number": "फ़ोन नंबर (उदा. +919876543210)", "signup_success": "खाता सफलतापूर्वक बन गया! कृपया लॉग इन करें।",
        "signup_fail": "यह उपयोगकर्ता नाम पहले से मौजूद है।", "invalid_login": "अमान्य उपयोगकर्ता नाम या पासवर्ड।",
        "logout": "लॉग आउट", "patient_dashboard_title": "रोगी डैशबोर्ड",
        "upload_report": "मेडिकल रिपोर्ट अपलोड करें", "analyzing": "आपकी रिपोर्ट का विश्लेषण किया जा रहा है...",
        "your_summary": "📝 आपकी रिपोर्ट का सारांश", "chat_with_report": "🤖 अपनी रिपोर्ट के साथ चैट करें",
        "ask_question": "एक प्रश्न पूछें...", "thinking": "सोच रहा है...", "health_history": "स्वास्थ्य इतिहास",
        "past_reports": "यहां आपकी पिछली रिपोर्ट हैं:", "no_reports": "कोई पिछली रिपोर्ट नहीं मिली।",
        "upcoming_appointments": "आगामी नियुक्तियाँ", "no_appointments": "आपकी कोई आगामी नियुक्ति नहीं है।",
        "doctor_dashboard_title": "डॉक्टर डैशबोर्ड", "enter_patient_username": "रोगी का उपयोगकर्ता नाम दर्ज करें",
        "original_report": "मूल रिपोर्ट", "predictive_analysis": "🔬 भविष्य कहनेवाला विश्लेषण",
        "technical_summary": "🩺 तकनीकी सारांश", "doctor_notes": "डॉक्टर के नोट्स",
        "save_report_button": "अंतिम रिपोर्ट सहेजें", "notify_patient_notes": "एसएमएस के माध्यम से रोगी को सूचित करें",
        "report_saved_success": "रोगी के लिए रिपोर्ट और नोट्स सफलतापूर्वक सहेजे गए: {}",
        "set_appointment_header": "नई नियुक्ति निर्धारित करें", "appointment_date": "तारीख",
        "appointment_time": "समय", "appointment_notes": "रोगी के लिए नोट्स",
        "set_appointment_button": "नियुक्ति निर्धारित करें और सूचित करें",
        "appointment_set_success": "नियुक्ति निर्धारित और रोगी को सूचित किया गया: {}",
    },
    "Marathi": {
        "welcome_title": "एआय मेडिकल रिपोर्ट सारांशक 🩺",
        "welcome_subtitle": "गुंतागुंतीचे वैद्यकीय दस्तऐवज समजून घेण्यासाठी तुमचा बुद्धिमान सहाय्यक.",
        "login": "लॉग इन करा", "signup": "साइन अप करा", "username": "वापरकर्तानाव", "password": "पासवर्ड",
        "i_am_a": "मी एक आहे:", "patient": "रुग्ण", "doctor": "डॉक्टर",
        "phone_number": "फोन नंबर (उदा. +919876543210)", "signup_success": "खाते यशस्वीरित्या तयार झाले! कृपया लॉग इन करा.",
        "signup_fail": "हे वापरकर्तानाव आधीपासून अस्तित्वात आहे.", "invalid_login": "अवैध वापरकर्तानाव किंवा पासवर्ड.",
        "logout": "लॉग आउट", "patient_dashboard_title": "रुग्ण डॅशबोर्ड",
        "upload_report": "वैद्यकीय अहवाल अपलोड करा", "analyzing": "तुमच्या अहवालाचे विश्लेषण करत आहे...",
        "your_summary": "📝 तुमच्या अहवालाचा सारांश", "chat_with_report": "🤖 तुमच्या अहवालाशी गप्पा मारा",
        "ask_question": "एक प्रश्न विचारा...", "thinking": "विचार करत आहे...", "health_history": "आरोग्य इतिहास",
        "past_reports": "येथे तुमचे मागील अहवाल आहेत:", "no_reports": "मागील अहवाल आढळले नाहीत.",
        "upcoming_appointments": "आगामी भेटी", "no_appointments": "तुमची कोणतीही आगामी भेट नाही.",
        "doctor_dashboard_title": "डॉक्टर डॅशबोर्ड", "enter_patient_username": "रुग्णाचे वापरकर्तानाव प्रविष्ट करा",
        "original_report": "मूळ अहवाल", "predictive_analysis": "🔬 पूर्वानुमानित विश्लेषण",
        "technical_summary": "🩺 तांत्रिक सारांश", "doctor_notes": "डॉक्टरांच्या नोट्स",
        "save_report_button": "अंतिम अहवाल जतन करा", "notify_patient_notes": "रुग्णाला एसएमएसद्वारे सूचित करा",
        "report_saved_success": "रुग्णासाठी अहवाल आणि नोट्स यशस्वीरित्या जतन केल्या: {}",
        "set_appointment_header": "नवीन भेट सेट करा", "appointment_date": "तारीख",
        "appointment_time": "वेळ", "appointment_notes": "रुग्णासाठी नोट्स",
        "set_appointment_button": "भेट सेट करा आणि सूचित करा",
        "appointment_set_success": "भेट सेट केली आणि रुग्णाला सूचित केले: {}",
    }
}

def send_whatsapp_template(to_number, date, time):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    template_name = os.getenv("TEMPLATE_NAME")

    client = Client(account_sid, auth_token)

    message = client.messages.create(
        from_=from_number,
        to=f"whatsapp:{to_number}",
        content_sid="HXb5b62575e6e4ff6129ad7c8efe1f983e",  # We'll fix this below
        content_variables=f'{{"1":"{date}", "2":"{time}"}}'
    )

    return message.sid

#utils.py

import sqlite3
import os
from PIL import Image
import pytesseract
import PyPDF2
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from twilio.rest import Client
import os

# --- Load environment variables ---
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("Grok API Key not found. Please set it in the .env file.")

# --- Instantiate Grok LLM ---
llm = ChatGroq(
    model="llama-3.1-8b-instant",
    groq_api_key=GROQ_API_KEY,
    temperature=0,
    max_tokens=1024,
)

# --- Grok response function ---
def get_grok_response(input_text, prompt):
    """Get response from Grok LLM."""
    try:
        response = llm.invoke(prompt.format(text=input_text))
        return response.content
    except Exception as e:
        return f"An error occurred: {str(e)}"

# --- File extraction ---
def extract_text_from_file(uploaded_file):
    if uploaded_file.name.endswith('.pdf'):
        try:
            pdf_reader = PyPDF2.PdfReader(uploaded_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() or ""
            if not text:
                return "This PDF seems to contain only images. Text extraction is not supported for scanned PDFs in this version."
            return text
        except Exception as e:
            return f"Error reading PDF: {e}"
    elif uploaded_file.name.lower().endswith(('.png', '.jpg', '.jpeg')):
        try:
            image = Image.open(uploaded_file)
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            return f"Error reading image: {e}"
    else:
        return "Unsupported file format. Please upload a PDF or an image."

# --- Database setup ---
DB_FILE = "medical_reports.db"

def db_connect():
    try:
        return sqlite3.connect(DB_FILE)
    except sqlite3.Error as e:
        print(e)
        return None

def setup_database():
    conn = db_connect()
    if conn is not None:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('Patient', 'Doctor'))
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_username TEXT NOT NULL,
                original_text TEXT NOT NULL,
                simple_summary TEXT,
                technical_summary TEXT,
                prediction TEXT,
                doctor_notes TEXT,
                upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_username) REFERENCES users (username)
            );
        """)
        conn.commit()
        conn.close()
    else:
        print("Error! Cannot create the database connection.")

# --- User management ---
def add_user(username, password, role):
    conn = db_connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, role)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def check_user(username, password):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    user = cursor.fetchone()
    conn.close()
    return user[0] if user else None

# --- Report management ---
def save_report(patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes=""):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO reports (patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (patient_username, original_text, simple_summary, technical_summary, prediction, doctor_notes))
    conn.commit()
    conn.close()

def get_patient_history(username):
    conn = db_connect()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, upload_date, simple_summary, doctor_notes
        FROM reports
        WHERE patient_username = ?
        ORDER BY upload_date DESC
    """, (username,))
    history = cursor.fetchall()
    conn.close()
    return history

# --- MULTILANGUAGE DICTIONARY ---
LANGUAGES = {
    "English": {
        "welcome_title": "AI Medical Report Summarizer 🩺",
        "welcome_subtitle": "Your intelligent assistant for understanding complex medical documents.",
        "login": "Login", "signup": "Sign Up", "username": "Username", "password": "Password",
        "i_am_a": "I am a:", "patient": "Patient", "doctor": "Doctor",
        "phone_number": "Phone Number (e.g., +919876543210)",
        "signup_success": "Account created successfully! Please log in.",
        "signup_fail": "Username already exists.", "invalid_login": "Invalid username or password.",
        "logout": "Logout", "patient_dashboard_title": "Patient Dashboard",
        "upload_report": "Upload Medical Report", "analyzing": "Analyzing your report...",
        "your_summary": "📝 Your Report Summary", "chat_with_report": "🤖 Chat with Your Report",
        "ask_question": "Ask a question...", "thinking": "Thinking...", "health_history": "Health History",
        "past_reports": "Here are your past reports:", "no_reports": "No past reports found.",
        "upcoming_appointments": "Upcoming Appointments", "no_appointments": "You have no upcoming appointments.",
        "doctor_dashboard_title": "Doctor Dashboard", "enter_patient_username": "Enter Patient's Username",
        "original_report": "Original Report", "predictive_analysis": "🔬 Predictive Analysis",
        "technical_summary": "🩺 Technical Summary", "doctor_notes": "Doctor's Notes",
        "save_report_button": "Save Final Report", "notify_patient_notes": "Notify patient via SMS",
        "report_saved_success": "Report and notes saved successfully for patient: {}",
        "set_appointment_header": "Set New Appointment", "appointment_date": "Date",
        "appointment_time": "Time", "appointment_notes": "Notes for Patient",
        "set_appointment_button": "Set Appointment & Notify",
        "appointment_set_success": "Appointment set and patient notified for: {}",
    },
    "Hindi": {
        "welcome_title": "एआई मेडिकल रिपोर्ट सारांशक 🩺",
        "welcome_subtitle": "जटिल चिकित्सा दस्तावेजों को समझने के लिए आपका बुद्धिमान सहायक।",
        "login": "लॉग इन करें", "signup": "साइन अप करें", "username": "उपयोगकर्ता नाम", "password": "पासवर्ड",
        "i_am_a": "मैं एक हूँ:", "patient": "मरीज", "doctor": "डॉक्टर",
        "phone_number": "फ़ोन नंबर (उदा. +919876543210)", "signup_success": "खाता सफलतापूर्वक बन गया! कृपया लॉग इन करें।",
        "signup_fail": "यह उपयोगकर्ता नाम पहले से मौजूद है।", "invalid_login": "अमान्य उपयोगकर्ता नाम या पासवर्ड।",
        "logout": "लॉग आउट", "patient_dashboard_title": "रोगी डैशबोर्ड",
        "upload_report": "मेडिकल रिपोर्ट अपलोड करें", "analyzing": "आपकी रिपोर्ट का विश्लेषण किया जा रहा है...",
        "your_summary": "📝 आपकी रिपोर्ट का सारांश", "chat_with_report": "🤖 अपनी रिपोर्ट के साथ चैट करें",
        "ask_question": "एक प्रश्न पूछें...", "thinking": "सोच रहा है...", "health_history": "स्वास्थ्य इतिहास",
        "past_reports": "यहां आपकी पिछली रिपोर्ट हैं:", "no_reports": "कोई पिछली रिपोर्ट नहीं मिली।",
        "upcoming_appointments": "आगामी नियुक्तियाँ", "no_appointments": "आपकी कोई आगामी नियुक्ति नहीं है।",
        "doctor_dashboard_title": "डॉक्टर डैशबोर्ड", "enter_patient_username": "रोगी का उपयोगकर्ता नाम दर्ज करें",
        "original_report": "मूल रिपोर्ट", "predictive_analysis": "🔬 भविष्य कहनेवाला विश्लेषण",
        "technical_summary": "🩺 तकनीकी सारांश", "doctor_notes": "डॉक्टर के नोट्स",
        "save_report_button": "अंतिम रिपोर्ट सहेजें", "notify_patient_notes": "एसएमएस के माध्यम से रोगी को सूचित करें",
        "report_saved_success": "रोगी के लिए रिपोर्ट और नोट्स सफलतापूर्वक सहेजे गए: {}",
        "set_appointment_header": "नई नियुक्ति निर्धारित करें", "appointment_date": "तारीख",
        "appointment_time": "समय", "appointment_notes": "रोगी के लिए नोट्स",
        "set_appointment_button": "नियुक्ति निर्धारित करें और सूचित करें",
        "appointment_set_success": "नियुक्ति निर्धारित और रोगी को सूचित किया गया: {}",
    },
    "Marathi": {
        "welcome_title": "एआय मेडिकल रिपोर्ट सारांशक 🩺",
        "welcome_subtitle": "गुंतागुंतीचे वैद्यकीय दस्तऐवज समजून घेण्यासाठी तुमचा बुद्धिमान सहाय्यक.",
        "login": "लॉग इन करा", "signup": "साइन अप करा", "username": "वापरकर्तानाव", "password": "पासवर्ड",
        "i_am_a": "मी एक आहे:", "patient": "रुग्ण", "doctor": "डॉक्टर",
        "phone_number": "फोन नंबर (उदा. +919876543210)", "signup_success": "खाते यशस्वीरित्या तयार झाले! कृपया लॉग इन करा.",
        "signup_fail": "हे वापरकर्तानाव आधीपासून अस्तित्वात आहे.", "invalid_login": "अवैध वापरकर्तानाव किंवा पासवर्ड.",
        "logout": "लॉग आउट", "patient_dashboard_title": "रुग्ण डॅशबोर्ड",
        "upload_report": "वैद्यकीय अहवाल अपलोड करा", "analyzing": "तुमच्या अहवालाचे विश्लेषण करत आहे...",
        "your_summary": "📝 तुमच्या अहवालाचा सारांश", "chat_with_report": "🤖 तुमच्या अहवालाशी गप्पा मारा",
        "ask_question": "एक प्रश्न विचारा...", "thinking": "विचार करत आहे...", "health_history": "आरोग्य इतिहास",
        "past_reports": "येथे तुमचे मागील अहवाल आहेत:", "no_reports": "मागील अहवाल आढळले नाहीत.",
        "upcoming_appointments": "आगामी भेटी", "no_appointments": "तुमची कोणतीही आगामी भेट नाही.",
        "doctor_dashboard_title": "डॉक्टर डॅशबोर्ड", "enter_patient_username": "रुग्णाचे वापरकर्तानाव प्रविष्ट करा",
        "original_report": "मूळ अहवाल", "predictive_analysis": "🔬 पूर्वानुमानित विश्लेषण",
        "technical_summary": "🩺 तांत्रिक सारांश", "doctor_notes": "डॉक्टरांच्या नोट्स",
        "save_report_button": "अंतिम अहवाल जतन करा", "notify_patient_notes": "रुग्णाला एसएमएसद्वारे सूचित करा",
        "report_saved_success": "रुग्णासाठी अहवाल आणि नोट्स यशस्वीरित्या जतन केल्या: {}",
        "set_appointment_header": "नवीन भेट सेट करा", "appointment_date": "तारीख",
        "appointment_time": "वेळ", "appointment_notes": "रुग्णासाठी नोट्स",
        "set_appointment_button": "भेट सेट करा आणि सूचित करा",
        "appointment_set_success": "भेट सेट केली आणि रुग्णाला सूचित केले: {}",
    }
}

def send_whatsapp_template(to_number, date, time):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_NUMBER")
    template_name = os.getenv("TEMPLATE_NAME")

    client = Client(account_sid, auth_token)

    message = client.messages.create(
        from_=from_number,
        to=f"whatsapp:{to_number}",
        content_sid="HXb5b62575e6e4ff6129ad7c8efe1f983e",  # We'll fix this below
        content_variables=f'{{"1":"{date}", "2":"{time}"}}'
    )

    return message.sid