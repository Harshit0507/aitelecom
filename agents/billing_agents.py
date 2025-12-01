import sys
import os

# Add the project root to the system path so we can import 'utils' and 'config'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from textwrap import dedent
from crewai import Agent, Task, Crew, Process
from crewai.tools import tool
from langchain_openai import ChatOpenAI
from utils.database import db
from config.config import LLM_MODEL

# --- 1. Define the Tools ---
class BillingTools:
    @tool("Execute SQL Query")
    def execute_sql(sql_query: str):
        """
        Executes a SQL query against the telecom database.
        Input should be a valid SQL string (e.g., "SELECT * FROM customers WHERE customer_id='CUST001'").
        Returns the query results as a string.
        """
        try:
            return db.run_query(sql_query).to_string(index=False)
        except Exception as e:
            return f"Error executing query: {str(e)}"

# --- 2. Define the Crew ---
class BillingCrew:
    def __init__(self):
        self.llm = ChatOpenAI(model=LLM_MODEL)
        
        # We inject the schema into the agent's context so it knows what tables to use.
        self.schema_context = self._get_schema_context()

    def _get_schema_context(self):
        """Helper to format the database schema for the agents."""
        tables = db.get_table_info()
        schema_desc = "Database Schema:\n"
        for table, columns in tables.items():
            schema_desc += f"- Table '{table}' has columns: {', '.join(columns)}\n"
        return schema_desc

    def run(self, query: str):
        # --- Agents ---
        
        # Agent 1: The Data Detective
        billing_specialist = Agent(
            role='Senior Billing Analyst',
            goal='Accurately retrieve billing and usage data from the database via SQL.',
            backstory=dedent(f"""
                You are an expert SQL analyst for a Telecom company.
                Your job is to convert natural language questions into precise SQL queries.
                You have access to the following tables:
                {self.schema_context}
                
                IMPORTANT: 
                - Always query the 'customers', 'service_plans', and 'customer_usage' tables for billing issues.
                - If looking for a specific user, use LIKE or assume the user identifies themselves.
                - specific user is 'CUST001' (Sarah Jenkins) for testing if not specified.
            """),
            tools=[BillingTools.execute_sql],
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        # Agent 2: The Customer Representative
        service_advisor = Agent(
            role='Customer Service Representative',
            goal='Explain technical billing data in a friendly, easy-to-understand manner.',
            backstory=dedent("""
                You are a helpful customer support agent.
                You receive raw data from the Billing Analyst and translate it into a helpful answer.
                Never show SQL code or raw tables to the user.
                Be empathetic if the bill is high.
                Offer detailed breakdowns based on the data provided.
            """),
            llm=self.llm,
            verbose=True,
            allow_delegation=False
        )

        # --- Tasks ---

        # Task 1: Get the data
        analysis_task = Task(
            description=f"""
                Analyze the user's query: "{query}"
                1. Formulate a SQL query to retrieve relevant data (usage, plan details, charges).
                2. Execute the query using the tool.
                3. Return the raw data found.
            """,
            agent=billing_specialist,
            expected_output="Raw database rows containing billing and usage information."
        )

        # Task 2: Explain it
        explain_task = Task(
            description="""
                Using the raw data provided by the Billing Analyst, answer the user's question.
                Break down the costs if applicable.
                Compare their usage to their plan limits.
                Keep the tone professional and helpful.
            """,
            agent=service_advisor,
            context=[analysis_task],
            expected_output="A natural language response explaining the billing situation to the customer."
        )

        # --- Crew Definition ---
        crew = Crew(
            agents=[billing_specialist, service_advisor],
            tasks=[analysis_task, explain_task],
            process=Process.sequential,
            verbose=True
        )

        return crew.kickoff()

# Standalone test function
if __name__ == "__main__":
    print("## Starting Billing Crew Test ##")
    billing_system = BillingCrew()
    result = billing_system.run("Why is my bill so high this month? My name is SivaPrasad Valluru.")
    print("\n\n########################")
    print("## FINAL RESPONSE ##")
    print("########################\n")
    print(result)