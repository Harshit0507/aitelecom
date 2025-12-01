from utils.database import db

print("\n--- Table Schema Test ---")
tables = db.get_table_info()
for table, columns in tables.items():
    print(f"Table: {table}")
    print(f"  Columns: {columns[:3]}...") # Print first 3 cols

print("\n--- Data Retrieval Test ---")
# Try fetching a customer
df = db.run_query("SELECT * FROM customers LIMIT 1")
print(df)