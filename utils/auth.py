import sqlite3
import hashlib
import pandas as pd
from config.config import DB_PATH

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_login(username, password):
    """
    Verifies credentials. Returns (True, user_data) if successful, else (False, None).
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    pwd_hash = hash_password(password)
    
    cursor.execute("SELECT username, role, customer_id FROM users WHERE username=? AND password_hash=?", 
                   (username, pwd_hash))
    user = cursor.fetchone()
    conn.close()
    
    if user:
        return True, {"username": user[0], "role": user[1], "customer_id": user[2]}
    return False, None

def create_user(username, password, customer_id):
    """
    Registers a new customer.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        pwd_hash = hash_password(password)
        
        cursor.execute("INSERT INTO users VALUES (?, ?, ?, ?)", 
                       (username, pwd_hash, "customer", customer_id))
        conn.commit()
        conn.close()
        return True, "User created successfully"
    except Exception as e:
        return False, str(e)

def get_customer_details(customer_id):
    """
    Fetches the full profile of the logged-in user to inject into the AI context.
    """
    conn = sqlite3.connect(DB_PATH)
    # Read into a dictionary
    df = pd.read_sql(f"SELECT * FROM customers WHERE customer_id='{customer_id}'", conn)
    conn.close()
    
    if not df.empty:
        return df.iloc[0].to_dict()
    return {}