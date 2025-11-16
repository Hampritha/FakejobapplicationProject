import streamlit as st
import json
import os

# -------------------------------------------------------
# Load & Save Users
# -------------------------------------------------------
def load_users():
    if not os.path.exists("users.json"):
        with open("users.json", "w") as f:
            json.dump({}, f)
    with open("users.json", "r") as f:
        return json.load(f)

def save_users(users):
    with open("users.json", "w") as f:
        json.dump(users, f)

# -------------------------------------------------------
# Register Page
# -------------------------------------------------------
def register_page():
    st.title("📝 Register")

    new_user = st.text_input("Create Username")
    new_pass = st.text_input("Create Password", type="password")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Create Account"):
            users = load_users()

            if new_user == "" or new_pass == "":
                st.warning("Please enter both username and password.")
            elif new_user in users:
                st.error("❌ Username already exists.")
            else:
                users[new_user] = new_pass
                save_users(users)
                st.success("✔ Account created successfully!")
                st.session_state["page"] = "login"
                st.rerun()

    with col2:
        if st.button("Back to Login"):
            st.session_state["page"] = "login"
            st.rerun()

# -------------------------------------------------------
# Login Page
# -------------------------------------------------------
def login_page():
    st.title("🔐 Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Login"):
            users = load_users()

            if username in users and users[username] == password:
                st.success("✔ Login Successful!")
                st.session_state["logged_in"] = True
                st.session_state["page"] = "home"
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

    with col2:
        if st.button("Register"):
            st.session_state["page"] = "register"
            st.rerun()

# -------------------------------------------------------
# Home Page (After Login)
# -------------------------------------------------------
def home_page():
    st.title("🎉 Welcome to the App!")
    st.write("You are logged in successfully.")

    if st.button("Logout"):
        st.session_state["logged_in"] = False
        st.session_state["page"] = "login"
        st.rerun()

# -------------------------------------------------------
# Main Navigator
# -------------------------------------------------------
if "page" not in st.session_state:
    st.session_state["page"] = "login"

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if st.session_state["page"] == "login":
    login_page()
elif st.session_state["page"] == "register":
    register_page()
elif st.session_state["page"] == "home":
    home_page()
