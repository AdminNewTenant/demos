import os
from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv()

app = FastAPI(
    title="Inventory API",
    description="API for managing inventory.",
    version="1.0.0",
    servers=[{"url": os.environ.get("API_SERVER_URL", "http://localhost:8000")}]
)

@app.get(
    "/get_product_inventory_by_category/{product_category}",
    summary="Get Product Inventory by Category",
    description="Returns the inventory details for a specific product category.",
    operation_id="get_product_inventory_by_category"
)
def get_product_inventory(product_category: str):
    return { "product_category": product_category, "products": [ 
        { "product_name": "Product 1", "inventory": 100 }, 
        { "product_name": "Product 2", "inventory": 200 } ] 
}
