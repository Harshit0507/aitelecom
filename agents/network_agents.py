import sys
import os

# Fix path for direct execution
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import autogen
from utils.database import db
from config.config import OPENAI_API_KEY, LLM_MODEL, DOCS_DIR

# --- 1. Define Tools ---

def query_database(query: str) -> str:
    """
    Executes a SQL query against the telecom database.
    Useful for checking network status, tower incidents, or coverage.
    """
    try:
        if "LIMIT" not in query.upper():
            query += " LIMIT 5"
        return db.run_query(query).to_string(index=False)
    except Exception as e:
        return f"Error executing SQL: {str(e)}"

def consult_network_manual(topic: str) -> str:
    """
    Reads the 'Network_Troubleshooting_Guide.txt' to find solution steps.
    Use this when you need standard operating procedures for network issues.
    Args:
        topic (str): The specific issue to search for (e.g., 'No Service', 'Slow 5G').
    """
    try:
        file_path = DOCS_DIR / "Network_Troubleshooting_Guide.txt"
        if not file_path.exists():
            return "Error: Troubleshooting guide not found."
            
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        # Simple RAG: Find paragraphs containing the keyword
        results = []
        paragraphs = content.split('\n\n') # Assuming paragraphs are separated by blank lines
        for p in paragraphs:
            if topic.lower() in p.lower():
                results.append(p)
                
        if not results:
            return "No specific manual entry found for this topic. Provide general advice."
            
        return "\n---\n".join(results[:3]) # Return top 3 matches
    except Exception as e:
        return f"Error reading manual: {str(e)}"

# --- 2. The Network Support System ---
class NetworkSupportTeam:
    def __init__(self):
        self.llm_config = {
            "config_list": [{"model": LLM_MODEL, "api_key": OPENAI_API_KEY}],
            "temperature": 0.1, 
        }

        self.schema_info = db.get_table_info()
        self.schema_str = "Database Schema: " + str(self.schema_info)

    def run(self, user_issue: str):
        # --- Define Agents ---

        # 1. User Proxy (The Executor)
        user_proxy = autogen.UserProxyAgent(
            name="User_Proxy",
            human_input_mode="NEVER",
            max_consecutive_auto_reply=10,
            is_termination_msg=lambda x: "TERMINATE" in x.get("content", ""),
            code_execution_config={"work_dir": "coding", "use_docker": False},
        )

        # 2. Network Diagnostics Agent (The SQL Engineer)
        diagnostics_agent = autogen.AssistantAgent(
            name="Network_Engineer",
            llm_config=self.llm_config,
            system_message=f"""
                You are a Senior Network Engineer.
                Your role is to CHECK THE FACTS using SQL.
                
                You have access to: {self.schema_str}
                
                Strategy:
                1. Extract the location from the user's query.
                2. Use `query_database` to check 'cell_towers' and 'network_incidents' in that location.
                3. Report the technical status (Active, Maintenance, Outage) to the Support Specialist.
            """
        )

        # 3. Support Specialist (The Manual Reader)
        support_agent = autogen.AssistantAgent(
            name="Support_Specialist",
            llm_config=self.llm_config,
            system_message="""
                You are a Customer Support Specialist.
                Your role is to PROPOSE SOLUTIONS based on technical findings and the MANUAL.
                
                Strategy:
                1. Read the Network Engineer's findings.
                2. If the network is healthy but the user has issues, you MUST use the `consult_network_manual` tool.
                3. Search for the specific symptom (e.g., 'Data Drop', 'No Signal').
                4. Provide the steps found in the manual to the user.
                
                End your final response with TERMINATE.
            """
        )

        # --- Register Tools ---
        
        # SQL Tool -> Diagnostics Agent
        autogen.register_function(
            query_database,
            caller=diagnostics_agent,
            executor=user_proxy,
            name="query_database",
            description="Execute SQL queries to check network status."
        )

        # Manual Tool -> Support Specialist
        autogen.register_function(
            consult_network_manual,
            caller=support_agent,
            executor=user_proxy,
            name="consult_network_manual",
            description="Search the troubleshooting guide for help steps."
        )

        # --- Setup Group Chat ---
        groupchat = autogen.GroupChat(
            agents=[user_proxy, diagnostics_agent, support_agent], 
            messages=[], 
            max_round=8
        )
        
        manager = autogen.GroupChatManager(groupchat=groupchat, llm_config=self.llm_config)

        # --- Start ---
        print(f"Starting Network Support for: {user_issue}")
        user_proxy.initiate_chat(
            manager, 
            message=f"Customer reports: '{user_issue}'. 1. Engineer check status. 2. Support provide solution."
        )
        
        # Return the last relevant message (usually the summary)
        return groupchat.messages[-1]["content"]

if __name__ == "__main__":
    print("## Starting AutoGen Network Team Test ##")
    system = NetworkSupportTeam()
    
    # Test: Implies the network might be fine, but the user has issues -> Triggers Manual Search
    result = system.run("My 5G is very slow in Pune even though the tower seems active.")
    
    print("\n\n########################")
    print("## FINAL RESPONSE ##")
    print("########################\n")
    print(result)