import sys
import os

# Fix path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from orchestration.state import AgentState
from config.config import LLM_MODEL

# --- Import Our Agents ---
from agents.billing_agents import BillingCrew
from agents.network_agents import NetworkSupportTeam
from agents.service_agents import ServiceRecommendationAgent
from agents.knowledge_agents import KnowledgeAssistant

# --- Initialize Agent Instances (Singletons) ---
# We initialize them here so they stay ready in memory
billing_agent = BillingCrew()
network_agent = NetworkSupportTeam()
service_agent = ServiceRecommendationAgent()
knowledge_agent = KnowledgeAssistant()

llm = ChatOpenAI(model=LLM_MODEL, temperature=0)

# --- 1. The Classifier Node ---
def classify_input(state: AgentState):
    """
    Decides which agent should handle the query.
    """
    query = state["query"]
    
    prompt = f"""
    You are a Router for a Telecom Customer Service system.
    Classify the following user query into EXACTLY ONE of these categories:
    
    1. BILLING - Questions about bills, charges, invoices, usage history, or account balance.
    2. NETWORK - specific technical issues, no signal, slow internet, tower down, coverage checks.
    3. SERVICE - Questions about plan recommendations, upgrading, "what is the best plan", or sales.
    4. KNOWLEDGE - "How to" questions, technical guides (APN, VoLTE), general FAQs, or 5G deployment info.
    5. GENERAL - Greetings, "hi", "hello", or off-topic questions.
    
    Query: {query}
    
    Return ONLY the category name (BILLING, NETWORK, SERVICE, KNOWLEDGE, or GENERAL).
    """
    
    response = llm.invoke(prompt)
    category = response.content.strip().upper()
    
    print(f"--- Router Decision: {category} ---")
    return {"category": category}

# --- 2. The Worker Nodes ---

def handle_billing(state: AgentState):
    print("--> Routing to CrewAI (Billing)")
    result = billing_agent.run(state["query"])
    return {"response": result}

def handle_network(state: AgentState):
    print("--> Routing to AutoGen (Network)")
    result = network_agent.run(state["query"])
    return {"response": result}

def handle_service(state: AgentState):
    print("--> Routing to Service Bot (Sales)")
    result = service_agent.run(state["query"])
    return {"response": result}

def handle_knowledge(state: AgentState):
    print("--> Routing to LlamaIndex (Knowledge)")
    result = knowledge_agent.run(state["query"])
    return {"response": result}

def handle_general(state: AgentState):
    return {"response": "Hello! I am your Telecom Assistant. I can help with Billing, Network Issues, Plan Recommendations, or Technical Support. How can I assist you today?"}

# --- 3. Build the Graph ---

workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("classify", classify_input)
workflow.add_node("billing_node", handle_billing)
workflow.add_node("network_node", handle_network)
workflow.add_node("service_node", handle_service)
workflow.add_node("knowledge_node", handle_knowledge)
workflow.add_node("general_node", handle_general)

# Set Entry Point
workflow.set_entry_point("classify")

# Add Conditional Edges (The Routing Logic)
def route_logic(state: AgentState):
    category = state["category"]
    if category == "BILLING":
        return "billing_node"
    elif category == "NETWORK":
        return "network_node"
    elif category == "SERVICE":
        return "service_node"
    elif category == "KNOWLEDGE":
        return "knowledge_node"
    else:
        return "general_node"

workflow.add_conditional_edges(
    "classify",
    route_logic,
    {
        "billing_node": "billing_node",
        "network_node": "network_node",
        "service_node": "service_node",
        "knowledge_node": "knowledge_node",
        "general_node": "general_node"
    }
)

# Connect all nodes to END (Linear flow after processing)
workflow.add_edge("billing_node", END)
workflow.add_edge("network_node", END)
workflow.add_edge("service_node", END)
workflow.add_edge("knowledge_node", END)
workflow.add_edge("general_node", END)

# Compile
app = workflow.compile()

# --- Test Block ---
if __name__ == "__main__":
    print("## Starting Graph Test ##")
    
    # Test Case
    test_query = "Why is my bill so high?"
    result = app.invoke({"query": test_query})
    print(f"\nFinal Response: {result['response']}")