import streamlit as st
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
import joblib
import re
import json
from hashlib import sha256
from datetime import datetime

# ---------------------------
# PAGE CONFIG
# ---------------------------
st.set_page_config(page_title="Fake Job Detector", layout="wide")

# ---------------------------
# UTILITIES
# ---------------------------
USERS_FILE = "users.json"
FEEDBACK_FILE = "feedback.csv"

def hash_pass(password):
    return sha256(password.encode()).hexdigest()

def load_users():
    try:
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def save_feedback(row):
    df = pd.DataFrame([row])
    if not st.session_state.get("feedback_saved", False):
        try:
            df.to_csv(FEEDBACK_FILE, index=False)
        except:
            df.to_csv(FEEDBACK_FILE, mode="a", header=False, index=False)
        st.session_state.feedback_saved = True

def clean_text(text):
    text = str(text).lower()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^a-zA-Z ]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def detect_gibberish(text):
    # basic gibberish detection
    text_alpha = re.sub(r'[^a-z]', '', text.lower())
    if len(text_alpha) < 3:
        return True
    vowels = sum(1 for c in text_alpha if c in "aeiou")
    if len(text_alpha) > 0 and (vowels / len(text_alpha) < 0.14):
        return True
    if re.search(r"(.)\1{4,}", text_alpha):
        return True
    return False

# ---------------------------
# LOGIN / REGISTER
# ---------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""

def show_login():
    st.title("🔐 Login")
    users = load_users()
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Login"):
            if username in users and users[username]["password_hash"] == hash_pass(password):
                st.success("Logged in successfully!")
                st.session_state.logged_in = True
                st.session_state.username = username
            else:
                st.error("❌ Invalid username or password")
    with col2:
        if st.button("Register"):
            st.session_state.show_register = True

def show_register():
    st.title("🆕 Register")
    users = load_users()
    new_user = st.text_input("Choose Username")
    new_pass = st.text_input("Choose Password", type="password")
    confirm_pass = st.text_input("Confirm Password", type="password")
    if st.button("Create Account"):
        if new_user.strip() == "" or new_pass.strip() == "":
            st.warning("Fill all fields")
        elif new_pass != confirm_pass:
            st.error("Passwords do not match")
        else:
            users[new_user] = {"password_hash": hash_pass(new_pass)}
            save_users(users)
            st.success("Account created! Please login.")
            st.session_state.show_register = False

if not st.session_state.logged_in:
    if st.session_state.get("show_register", False):
        show_register()
    else:
        show_login()
    st.stop()

# ---------------------------
# LOAD OR TRAIN MODEL
# ---------------------------
try:
    model = joblib.load("job_model.pkl")
    vectorizer = joblib.load("vectorizer.pkl")
except:
    st.warning("Please train the model first in the training section.")
    model = None
    vectorizer = None

# ---------------------------
# DATA AND TRAINING
# ---------------------------
st.title("🕵️‍♂️ Fake Job Detector")
data_path = r"C:\Users\Hamprith\Desktop\fake job detector\data\fake_job_postings.csv"

try:
    data = pd.read_csv(data_path)
except:
    st.warning("Dataset not found. Using sample data.")
    data = pd.DataFrame({
        "title": ["Software Engineer", "Work from Home", "Data Analyst", "Earn 1 lakh/month", "Web Developer", "Apply Now & Win Money"],
        "company_profile": ["", "", "", "", "", ""],
        "description": [
            "Looking for experienced Python developer",
            "Work from home, no experience needed",
            "Analyze data and create reports",
            "Quick money, no skills required, send bank details",
            "Build websites using HTML/CSS/JS",
            "Make money fast, join now"
        ],
        "requirements": ["", "", "", "", "", ""],
        "fraudulent": [0,1,0,1,0,1]
    })

data["text"] = (data["title"].fillna("") + " " + data["company_profile"].fillna("") + " " +
                data["description"].fillna("") + " " + data["requirements"].fillna(""))
data["text"] = data["text"].apply(clean_text)

if st.button("Train Model"):
    X = data["text"]
    y = data["fraudulent"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    vectorizer = TfidfVectorizer(stop_words="english", max_features=7000)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)
    model = LogisticRegression(max_iter=300)
    model.fit(X_train_vec, y_train)
    joblib.dump(model, "job_model.pkl")
    joblib.dump(vectorizer, "vectorizer.pkl")
    st.success("Model trained and saved!")
    pred = model.predict(X_test_vec)
    st.text(classification_report(y_test, pred))

# ---------------------------
# JOB CHECK SECTION
# ---------------------------
st.subheader("Check a Job Posting")
job_title = st.text_input("Job Title")
job_desc = st.text_area("Job Description")
job_req = st.text_area("Requirements (Optional)")

if st.button("Analyze Job"):
    if model is None or vectorizer is None:
        st.error("⚠ Please train or load model first")
        st.stop()

    new_text = job_title + " " + job_desc + " " + job_req
    cleaned = clean_text(new_text)

    # Gibberish detection
    if detect_gibberish(cleaned):
        st.error("❌ Detected gibberish — classified as FAKE")
        is_fake = True
        confidence = 0.0
    else:
        vec = vectorizer.transform([cleaned])
        pred = model.predict(vec)[0]
        prob = model.predict_proba(vec)[0]
        is_fake = (pred == 1)
        confidence = prob[1] if is_fake else prob[0]
        if is_fake:
            st.error(f"🚨 FAKE JOB — Confidence: {confidence*100:.2f}%")
        else:
            st.success(f"✔ REAL JOB — Confidence: {confidence*100:.2f}%")

    # Explanation
    st.info("""### Why this result?
- FAKE: Often short, no company info, unrealistic salary, urgent apply
- REAL: Structured, mentions responsibilities, skills, experience
""")

    # ---------------------------
    # Feedback Section
    # ---------------------------
    st.subheader("💬 Give Feedback")
    col1, col2, col3 = st.columns([1,1,1])
    with col1:
        if st.button("👍 Helpful"):
            st.session_state._emoji = "👍"
    with col2:
        if st.button("🙂 Okay"):
            st.session_state._emoji = "🙂"
    with col3:
        if st.button("👎 Not helpful"):
            st.session_state._emoji = "👎"

    feedback_text = st.text_area("Additional Feedback (optional)")
    if st.button("Submit Feedback"):
        emoji = st.session_state.get("_emoji", "✍️")
        save_feedback({
            "timestamp": datetime.utcnow().isoformat(),
            "user": st.session_state.username,
            "emoji": emoji,
            "text": feedback_text,
            "job_sample": cleaned[:300],
            "prediction_fake": is_fake
        })
        st.success("Thanks for your feedback!")
        st.session_state._emoji = None
