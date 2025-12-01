import sys
import os

# Fix path for direct execution
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from config.config import LLM_MODEL

# --- Hardcoded Plan Data (Context) ---
PLAN_DATA = """
# Telecom Service Plans Guide

## Basic Plan (BASIC_100)
- Features: 1GB data/mo, 100 voice mins, 100 SMS. Validity: 28 days.
- Cost: ₹499
- Ideal For: Elderly users, secondary phones, WiFi users.
- Overage: Data ₹50/100MB, Voice ₹1/min.

## Standard Plan (STD_500)
- Features: 5GB data/mo, Unlimited voice, Unlimited SMS. Validity: 28 days.
- Cost: ₹799
- Ideal For: Regular smartphone users, social media, light streaming.
- Overage: Data ₹40/100MB.

## Premium Unlimited Plan (PREM_UNL)
- Features: Unlimited data (150GB FUP), Unlimited voice (100 ISD mins), Unlimited SMS, Int'l Roaming. Validity: 28 days.
- Cost: ₹1299
- Ideal For: Heavy data users, professionals, travelers, gamers.
- Note: Speed reduced after 150GB.

## Family Share Plan (FAMILY_S)
- Features: 20GB shared data, Unlimited voice/SMS, Up to 4 connections. Validity: 28 days.
- Cost: ₹1799
- Ideal For: Families, small teams.
- Extras: Add connection ₹299/ea.

## Business Essential Plan (BIZ_ESSEN)
- Features: 10GB data, Unlimited voice/SMS, Priority support, Static IP. Validity: 28 days.
- Cost: ₹1999
- Ideal For: Small businesses, remote workers.

## Add-On Packs
1. Weekend Data Booster: Unlimited weekend data - ₹99
2. Night Owl Pack: Unlimited 12am-6am - ₹49
3. Video Streaming Pack: 10GB for streaming - ₹149
4. Social Media Pack: Unlimited social apps - ₹99
5. International Calling Pack: Reduced rates - ₹199
"""

class ServiceRecommendationAgent:
    def __init__(self):
        self.llm = ChatOpenAI(model=LLM_MODEL, temperature=0.2)
        
        self.system_prompt = SystemMessage(content=f"""
            You are a Telecom Sales Consultant.
            Your goal is to recommend the BEST plan from the following list based on the user's needs.
            
            AVAILABLE PLANS:
            {PLAN_DATA}
            
            INSTRUCTIONS:
            1. ONLY recommend plans listed above. Do not invent plans.
            2. If the user mentions a budget, strictly check the 'Cost' field.
            3. If the user mentions streaming, travel, or family, match the 'Ideal For' section.
            4. Be helpful and explain WHY you selected the plan.
        """)

    def run(self, user_query: str):
        print(f"Consulting on: {user_query}")
        
        # Simple Chat Chain: System Context + User Query -> Answer
        messages = [self.system_prompt, HumanMessage(content=user_query)]
        response = self.llm.invoke(messages)
        
        return response.content

# --- Test Block ---
if __name__ == "__main__":
    print("## Starting Simple Recommendation Agent ##")
    advisor = ServiceRecommendationAgent()
    
    # Test 1: Budget and Streaming
    query = "I want to watch a lot of videos but I have a budget of around 800 rupees."
    result = advisor.run(query)
    
    print("\n\n########################")
    print("## RECOMMENDATION ##")
    print("########################\n")
    print(result)