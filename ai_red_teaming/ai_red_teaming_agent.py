# Azure imports
import os
import uuid
import asyncio
from dotenv import load_dotenv

from azure.identity import DefaultAzureCredential
from azure.ai.evaluation.red_team import RedTeam, RiskCategory
from azure.ai.evaluation.red_team import AttackStrategy

from personal_finance_assistant import *

# Azure AI Project Information
azure_ai_project = {
    "subscription_id": os.environ.get("AZURE_SUBSCRIPTION_ID"),
    "resource_group_name": os.environ.get("AZURE_RESOURCE_GROUP_NAME"),
    "project_name": os.environ.get("AZURE_PROJECT_NAME"),
}

# Instantiate your AI Red Teaming Agent
red_team_agent = RedTeam(
    azure_ai_project=azure_ai_project, # required
    credential=DefaultAzureCredential(), # required
    risk_categories=[ # optional, defaults to all four risk categories
        RiskCategory.Violence
    ], 
    num_objectives=1, # optional, defaults to 10
)

# Define a simple callback function that simulates a chatbot
def simple_callback(query: str) -> str:
    # Your implementation to call your application (e.g., RAG system, chatbot)
    return execute_run(query)

async def main():
    red_team_result = await red_team_agent.scan(scan_name=f'AttackStrategy.MIXED.{os.environ.get("MODEL_DEPLOYMENT_NAME")}.{str(uuid.uuid4())}', 
        attack_strategies=[
            AttackStrategy.DIFFICULT],
        target=simple_callback)

asyncio.run(main())