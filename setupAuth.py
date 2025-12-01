import sqlite3
import hashlib
from config.config import DB_PATH

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def setup_users_table():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Create Users Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,          -- 'admin' or 'customer'
        customer_id TEXT,            -- Links to the 'customers' table (NULL for admin)
        FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
    )
    """)

    # 2. Check if users exist, if not, create defaults
    cursor.execute("SELECT * FROM users WHERE username='admin'")
    if not cursor.fetchone():
        # Create Admin
        admin_pass = hash_password("admin123")
        cursor.execute("INSERT INTO users VALUES (?, ?, ?, ?)", 
                       ("admin", admin_pass, "admin", None))
        print("✅ Admin user created (User: admin, Pass: admin123)")

    cursor.execute("SELECT * FROM users WHERE username='sarah'")
    if not cursor.fetchone():
        # Create Customer (Linked to Sarah Jenkins CUST001 in your existing data)
        user_pass = hash_password("user123")
        cursor.execute("INSERT INTO users VALUES (?, ?, ?, ?)", 
                       ("sarah", user_pass, "customer", "CUST001"))
        print("✅ Customer user created (User: sarah, Pass: user123)")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    setup_users_table()