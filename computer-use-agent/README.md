# Compute-Use-Agent Groceries Example

This script is a browser automation tool that interacts with a web page using Playwright and integrates with the Azure OpenAI service 
to process user instructions and execute actions on the browser. The tool is designed to simulate user interactions such as clicking, 
scrolling, typing, and taking screenshots, while also handling model responses and reasoning.

**Modules:**
  - `os`: Provides functions to interact with the operating system.
  - `asyncio`: Enables asynchronous programming.
  - `base64`: Encodes and decodes data in Base64 format.
  - `openai.AzureOpenAI`: Azure OpenAI client for interacting with the OpenAI API.
  - `azure.identity`: Provides Azure authentication credentials.
  - `playwright.async_api`: Asynchronous API for Playwright browser automation.
    
**Functions:**
  - `validate_coordinates(x, y)`: Ensures that given coordinates are within the display bounds.
  - `handle_action(page, action)`: Executes various browser actions (e.g., click, scroll, type) based on the model's response.
  - `take_screenshot(page)`: Captures a screenshot of the current browser page and returns it as a Base64-encoded string.
  - `process_model_response(client, response, page, max_iterations)`: Processes the model's response, executes actions, and handles safety checks.
  - `main()`: Initializes the Azure OpenAI client and Playwright browser, handles user input, and coordinates the interaction loop.
    
**Constants:**
  - `AZURE_ENDPOINT`: The endpoint for the Azure OpenAI service.
  - `MODEL`: The model name used for processing.
  - `DISPLAY_WIDTH`, `DISPLAY_HEIGHT`: Dimensions of the browser window.
  - `API_VERSION`: The API version for Azure OpenAI.
  - `ITERATIONS`: Maximum number of iterations for processing model responses.
  - `INSTRUCTIONS`: Instructions read from a file to guide the model's behavior.
  - `KEY_MAPPING`: A dictionary mapping special keys to their Playwright equivalents.
    
**Usage:**
  - Run the script to launch a browser and interact with a web page.
  - Provide tasks as input, and the tool will execute them using the Azure OpenAI model's guidance.
  - The tool supports actions like clicking, typing, scrolling, and taking screenshots.
  - Safety checks are prompted for user acknowledgment before executing potentially unsafe actions.
    
**Note:**
  - The script requires valid Azure OpenAI credentials and access to the specified endpoint.
  - Ensure that the `instructions.txt` file is present in the same directory as the script.
