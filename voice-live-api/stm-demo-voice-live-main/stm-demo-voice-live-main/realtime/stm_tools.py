from datetime import datetime
from zoneinfo import ZoneInfo
import httpx
import asyncio
from urllib.parse import quote
import chainlit as cl
import json

# Function Definitions
get_current_datetime_def = {
    "name": "get_current_datetime",
    "description": "Returns the current date and time in ISO 8601 format."
}

get_itinerary_def = {
    "name": "get_itinerary",
    "description": "Returns the itinerary details for multiple location pairs.",
    "parameters": {
      "type": "object",
      "properties": {
        "itineraries": {
          "type": "array",
          "description": "Array of itinerary requests",
          "items": {
            "type": "object",
            "properties": {
              "from_location": {
                "type": "string",
                "description": "The starting location for the itinerary"
              },
              "to_location": {
                "type": "string",
                "description": "The destination location for the itinerary"
              },
              "direction": {
                "type": "string",
                "description": "The direction of the itinerary ('d' for departure or 'a' for arrival)"
              },
              "req_datetime": {
                "type": "string",
                "description": "The requested date and time for the itinerary (default is current date/time)"
              },
              "use_metro": {
                "type": "boolean",
                "description": "Whether to use the metro in the itinerary (default is true)"
              },
              "use_train": {
                "type": "boolean",
                "description": "Whether to use the train in the itinerary (default is true)"
              },
              "use_rem": {
                "type": "boolean",
                "description": "Whether to use the REM in the itinerary (default is true)"
              },
              "minimize_walk": {
                "type": "boolean",
                "description": "Whether to minimize walking in the itinerary (default is false)"
              },
              "minimize_transfers": {
                "type": "boolean",
                "description": "Whether to minimize transfers in the itinerary (default is false)"
              },
              "wheelchair_accessible": {
                "type": "boolean",
                "description": "Whether the itinerary should be wheelchair accessible (default is false)"
              }
            },
            "required": ["from_location", "to_location"]
          }
        }
      },
      "required": ["itineraries"]
    }
}

async def get_current_datetime_handler():
    current_datetime = datetime.now(ZoneInfo('America/Montreal')).isoformat()
    await cl.Message(
        content=f"🔧 Tool get_current_datetime returned {current_datetime}",
        author="System"
    ).send()
    return current_datetime

async def get_coordinates(location: str):
    async with httpx.AsyncClient() as client:
        client.headers.update({"origin": "https://www.stm.info"})
        response = await client.get(f"https://api.stm.info/pub/i3/v1c/api/en/itineraries/search?q={location}")
        if response.status_code != 200:
            raise Exception("Unable to get coordinates")
        else:
            result = response.json().get("result", [])
            if not result or len(result) == 0:
                raise Exception("Unable to find location")
            else:
                return { "description": result[0]["description"], "latitude": result[0]["lat"], "longitude": result[0]["lon"] }
  
async def get_single_itinerary(from_location: str, to_location: str, direction: str = 'd', req_datetime_str: str = '',
                              use_metro: bool = True, use_train: bool = True, use_rem: bool = True,
                              minimize_walk: bool = False, minimize_transfers: bool = False,
                              wheelchair_accessible: bool = False):
    if not req_datetime_str:
        req_datetime = datetime.now(ZoneInfo('America/Montreal'))
    else:
        try:
            req_datetime = datetime.fromisoformat(req_datetime_str)
        except ValueError:
            try:
                req_datetime = datetime.strptime(req_datetime_str, '%Y-%m-%dT%H:%M:%S')
            except ValueError:
              try:
                  req_datetime = datetime.strptime(req_datetime_str, '%Y-%m-%d %H:%M:%S')
              except ValueError:
                  raise Exception("Invalid datetime format")

    from_location_coordinates, to_location_coordinates = await asyncio.gather(
        get_coordinates(from_location),
        get_coordinates(to_location)
    )

    async with httpx.AsyncClient() as client:
        client.headers.update({"origin": "https://www.stm.info"})
        url = f"https://api.stm.info/pub/i3/v1c/api/en/itineraries?long_origin={from_location_coordinates['longitude']}&" \
                                                                f"lat_origin={from_location_coordinates['latitude']}&" \
                                                                f"long_dest={to_location_coordinates['longitude']}&" \
                                                                f"lat_dest={to_location_coordinates['latitude']}&" \
                                                                f"direction={direction}&" \
                                                                f"date={req_datetime.strftime('%Y%m%d')}&" \
                                                                f"time={req_datetime.strftime('%H%M')}&" \
                                                                f"walk={1 if minimize_walk else 0}&" \
                                                                f"correspondence={1 if minimize_transfers else 0}&" \
                                                                f"metro={1 if use_metro else 0}&" \
                                                                f"train={1 if use_train else 0}&" \
                                                                f"wheelchair={1 if wheelchair_accessible else 0}&" \
                                                                f"desc_origin={quote(from_location_coordinates['description'])}&" \
                                                                f"desc_dest={quote(to_location_coordinates['description'])}&" \
                                                                f"rem={1 if use_rem else 0}"
        response = await client.get(url)
        if response.status_code != 200:
            raise Exception("Unable to get itinerary")
        else:
            result = response.json()
            return {
                "from_location": from_location,
                "to_location": to_location,
                "result": result
            }
  
async def get_itinerary_handler(itineraries: list):
    """Returns the itinerary details for multiple location pairs."""
    
    # Process all itineraries concurrently
    tasks = []
    for itinerary in itineraries:
        # Set default values for optional parameters
        params = {
            "from_location": itinerary["from_location"],
            "to_location": itinerary["to_location"],
            "direction": itinerary.get("direction", "d"),
            "req_datetime_str": itinerary.get("req_datetime", ""),
            "use_metro": itinerary.get("use_metro", True),
            "use_train": itinerary.get("use_train", True),
            "use_rem": itinerary.get("use_rem", True),
            "minimize_walk": itinerary.get("minimize_walk", False),
            "minimize_transfers": itinerary.get("minimize_transfers", False),
            "wheelchair_accessible": itinerary.get("wheelchair_accessible", False)
        }
        tasks.append(get_single_itinerary(**params))
    
    # Execute all requests concurrently
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Process results and handle any exceptions
    processed_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            processed_results.append({
                "from_location": itineraries[i]["from_location"],
                "to_location": itineraries[i]["to_location"],
                "error": str(result)
            })
        else:
            processed_results.append(result)
    
    processed_results_pretty = json.dumps(processed_results, indent=2)
    await cl.Message(
        content=f"🔧 Tool get_itinerary returned {len(processed_results)} itinerary results:\n",
        author="System"
    ).send()
    await cl.Message(
        content=f"```json\n{processed_results_pretty}\n```",
        author="System"
    ).send()    
    
    print(f"Processed {len(processed_results)} itineraries")
    return processed_results

# Tools list
tools = [
    (get_current_datetime_def, get_current_datetime_handler),
    (get_itinerary_def, get_itinerary_handler)
]