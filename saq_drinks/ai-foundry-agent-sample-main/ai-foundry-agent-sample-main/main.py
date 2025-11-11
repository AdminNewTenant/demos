import os
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import ConnectedAgentTool, OpenApiTool, OpenApiAuthDetails

load_dotenv()

project_endpoint = os.environ["PROJECT_ENDPOINT"]

project_client = AIProjectClient(
    endpoint=project_endpoint,
    credential=DefaultAzureCredential()
)

with project_client:

    recommendation_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="recommendation_agent",
        instructions="Suggests products based on taste preferences, food pairings, or past purchases"
    )

    recommendation_agent_tool = ConnectedAgentTool(
                        id=recommendation_agent.id,
                        name=recommendation_agent.name,
                        description=recommendation_agent.instructions
                    )
    
    compliance_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="compliance_agent",
        instructions="Performs age verification by asking for the customer's year of birth. If the customer is underage, it informs the customer_agent to stop further actions."
    )

    compliance_agent_tool = ConnectedAgentTool(
                        id=compliance_agent.id,
                        name=compliance_agent.name,
                        description=compliance_agent.instructions
                    )

    inventory_api_tool = OpenApiTool(
        name="inventory_api_tool",
        description="API for managing inventory. Provides product inventory details by category.",
        spec={"openapi":"3.1.0","info":{"title":"Inventory API","description":"API for managing inventory.","version":"1.0.0"},"servers":[{"url":os.environ.get("API_SERVER_URL", "http://localhost:8000")}],"paths":{"/get_product_inventory_by_category/{product_category}":{"get":{"summary":"Get Product Inventory by Category","description":"Returns the inventory details for a specific product category.","operationId":"get_product_inventory_by_category","parameters":[{"name":"product_category","in":"path","required":True,"schema":{"type":"string","title":"Product Category"}}],"responses":{"200":{"description":"Successful Response","content":{"application/json":{"schema":{}}}},"422":{"description":"Validation Error","content":{"application/json":{"schema":{"$ref":"#/components/schemas/HTTPValidationError"}}}}}}}},"components":{"schemas":{"HTTPValidationError":{"properties":{"detail":{"items":{"$ref":"#/components/schemas/ValidationError"},"type":"array","title":"Detail"}},"type":"object","title":"HTTPValidationError"},"ValidationError":{"properties":{"loc":{"items":{"anyOf":[{"type":"string"},{"type":"integer"}]},"type":"array","title":"Location"},"msg":{"type":"string","title":"Message"},"type":{"type":"string","title":"Error Type"}},"type":"object","required":["loc","msg","type"],"title":"ValidationError"}}}},
        auth=OpenApiAuthDetails(type="anonymous"),
    )

    inventory_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="inventory_agent",
        instructions="Checks stock availability in nearby stores or warehouses",
        tools=inventory_api_tool.definitions
    )

    inventory_agent_tool = ConnectedAgentTool(
                        id=inventory_agent.id,
                        name=inventory_agent.name,
                        description=inventory_agent.instructions
                    )
    
    promotion_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="promotion_agent",
        instructions="Suggests promotions or discounts based on customer preferences, inventory levels or loyality programs"
    )

    promotion_agent_tool = ConnectedAgentTool(
                        id=promotion_agent.id,
                        name=promotion_agent.name,
                        description=promotion_agent.instructions
                    )
    
    delivery_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="delivery_agent",
        instructions="Coordinates pickup or delivery options based on location and legal restrictions"
    )

    delivery_agent_tool = ConnectedAgentTool(
                        id=delivery_agent.id,
                        name=delivery_agent.name,
                        description=delivery_agent.instructions
                    )

    customer_agent = project_client.agents.create_agent(    
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        name="customer_agent",
        instructions="Interfaces with the customer (online or in-store kiosk). Must verify minimum age with the compliance_agent before proceeding. Understands the customer's intent (e.g., looking for wine for dinner, a gift, or a party). Delegates tasks to specialized agents and compiles the final recommendation or action. Always speak in Canadian French by default, but you can switch if the customers speaks another language",
        tools=inventory_agent_tool.definitions.__add__(
                recommendation_agent_tool.definitions).__add__(
                    compliance_agent_tool.definitions).__add__(
                        promotion_agent_tool.definitions).__add__(
                            delivery_agent_tool.definitions)
    )