import streamlit as st
import sys
import os
import shutil

# Ensure root path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from orchestration.graph import app as graph_app
from utils.auth import verify_login, create_user, get_customer_details
from config.config import DOCS_DIR, DATA_DIR

# --- Helper Functions ---
def login_user(username, password):
    success, user_data = verify_login(username, password)
    if success:
        st.session_state['logged_in'] = True
        st.session_state['user'] = user_data
        st.session_state['messages'] = [] # Clear chat on new login
        
        # If customer, fetch details immediately
        if user_data['role'] == 'customer':
            details = get_customer_details(user_data['customer_id'])
            st.session_state['customer_details'] = details
        else:
            st.session_state['customer_details'] = {}
        st.rerun()
    else:
        st.error("Invalid Username or Password")

def logout():
    st.session_state.clear()
    st.rerun()

def save_uploaded_file(uploaded_file):
    try:
        file_path = DOCS_DIR / uploaded_file.name
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return True
    except Exception as e:
        st.error(f"Error saving file: {e}")
        return False

# --- Main UI Logic ---
def main():
    st.set_page_config(page_title="Telecom Assistant", page_icon="📡", layout="wide")

    # Initialize Session State
    if 'logged_in' not in st.session_state:
        st.session_state['logged_in'] = False

    # --- 1. LOGIN / SIGNUP SCREEN ---
    if not st.session_state['logged_in']:
        st.title("📡 Telecom Assistant Portal")
        
        tab1, tab2 = st.tabs(["Login", "Signup"])
        
        with tab1:
            username = st.text_input("Username", key="login_user")
            password = st.text_input("Password", type="password", key="login_pass")
            if st.button("Login"):
                login_user(username, password)
                
        with tab2:
            st.write("Link a new account to an existing Customer ID (e.g., CUST002)")
            new_user = st.text_input("Choose Username")
            new_pass = st.text_input("Choose Password", type="password")
            cust_id = st.text_input("Your Customer ID")
            if st.button("Create Account"):
                if new_user and new_pass and cust_id:
                    success, msg = create_user(new_user, new_pass, cust_id)
                    if success:
                        st.success("Account created! Please login.")
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill all fields.")
        return # Stop execution here if not logged in

    # --- 2. MAIN DASHBOARD (Authenticated) ---
    
    user = st.session_state['user']
    role = user['role']
    
    # Sidebar
    with st.sidebar:
        st.title(f"Welcome, {user['username'].title()}!")
        st.caption(f"Role: {role.upper()}")
        
        if st.button("Logout"):
            logout()
            
        st.divider()
        
        # --- ROLE SPECIFIC SIDEBAR ---
        if role == 'customer':
            st.header("👤 My Details")
            details = st.session_state.get('customer_details', {})
            if details:
                st.write(f"**Name:** {details.get('name')}")
                st.write(f"**Plan:** {details.get('service_plan_id')}")
                st.write(f"**Status:** {details.get('account_status')}")
                st.write(f"**Phone:** {details.get('phone_number')}")
            else:
                st.warning("No profile found.")
                
        elif role == 'admin':
            st.header("📂 Admin Panel")
            st.write("Upload new knowledge base documents.")
            uploaded_file = st.file_uploader("Choose a text file", type=['txt', 'md'])
            
            if uploaded_file and st.button("Upload & Update"):
                if save_uploaded_file(uploaded_file):
                    st.success(f"Saved {uploaded_file.name}")
                    # Clear vector store storage to force re-index on next run
                    storage_path = DATA_DIR / "storage"
                    if storage_path.exists():
                        shutil.rmtree(storage_path)
                        st.info("Knowledge Base Index reset. It will rebuild on next query.")

    # --- CHAT INTERFACE ---
    st.title("💬 Telecom AI Support")

    # Display History
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat Input
    if prompt := st.chat_input("How can I help you?"):
        
        # 1. Show User Input
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 2. Context Injection (The Magic Part)
        # We wrap the user's query with their profile data invisible to them
        if role == 'customer':
            details = st.session_state.get('customer_details', {})
            context_str = f"""
            CONTEXT - CURRENT USER DETAILS:
            Customer ID: {details.get('customer_id')}
            Name: {details.get('name')}
            Current Plan: {details.get('service_plan_id')}
            Location: {details.get('address')}
            
            USER QUERY:
            {prompt}
            """
        else:
            context_str = prompt # Admins get raw queries

        # 3. Generate Response
        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            message_placeholder.markdown("Thinking... 🤖")
            
            try:
                # Send the CONTEXT string to the graph, not just the prompt
                inputs = {"query": context_str}
                result = graph_app.invoke(inputs)
                final_response = result.get("response", "No response generated.")
                
                message_placeholder.markdown(final_response)
                st.session_state.messages.append({"role": "assistant", "content": final_response})
                
            except Exception as e:
                message_placeholder.error(f"Error: {e}")

if __name__ == "__main__":
    main()