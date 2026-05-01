from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import anthropic
import requests
import json
import math
from datetime import datetime
from typing import List

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic()

tools = [
    {
        "name": "get_weather",
        "description": "Get current weather and temperature for any city.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name e.g. 'Bali', 'Tokyo'"}
            },
            "required": ["city"]
        }
    },
    {
        "name": "currency_converter",
        "description": "Convert money between currencies.",
        "input_schema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number"},
                "from_currency": {"type": "string", "description": "e.g. USD, INR, EUR"},
                "to_currency": {"type": "string"}
            },
            "required": ["amount", "from_currency", "to_currency"]
        }
    },
    {
        "name": "flight_time_estimator",
        "description": "Estimate flight duration between two cities.",
        "input_schema": {
            "type": "object",
            "properties": {
                "origin": {"type": "string"},
                "destination": {"type": "string"}
            },
            "required": ["origin", "destination"]
        }
    },
    {
        "name": "budget_calculator",
        "description": "Calculate trip budget breakdown across accommodation, food, transport, activities.",
        "input_schema": {
            "type": "object",
            "properties": {
                "total_budget": {"type": "number"},
                "num_days": {"type": "integer"},
                "destination_type": {"type": "string", "description": "budget, mid-range, or luxury"}
            },
            "required": ["total_budget", "num_days", "destination_type"]
        }
    },
    {
        "name": "best_travel_months",
        "description": "Get the best months to visit a destination.",
        "input_schema": {
            "type": "object",
            "properties": {
                "destination": {"type": "string"}
            },
            "required": ["destination"]
        }
    },
    {
        "name": "packing_list_generator",
        "description": "Generate a packing list based on weather and trip type.",
        "input_schema": {
            "type": "object",
            "properties": {
                "weather": {"type": "string", "description": "hot, cold, rainy, or mixed"},
                "duration_days": {"type": "integer"},
                "trip_type": {"type": "string", "description": "beach, city, hiking, or business"}
            },
            "required": ["weather", "duration_days", "trip_type"]
        }
    }
]

def run_get_weather(city):
    try:
        r = requests.get(f"https://wttr.in/{city}?format=j1", timeout=5)
        d = r.json()["current_condition"][0]
        return {"city": city, "temp_c": int(d["temp_C"]), "temp_f": int(d["temp_F"]),
                "condition": d["weatherDesc"][0]["value"], "humidity": d["humidity"]}
    except:
        return {"city": city, "temp_c": 26, "temp_f": 79, "condition": "Partly cloudy", "humidity": "65"}

def run_currency_converter(amount, from_currency, to_currency):
    rates = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "INR": 83.5, "JPY": 149.5,
             "AUD": 1.53, "CAD": 1.36, "SGD": 1.34, "AED": 3.67, "THB": 35.2, "IDR": 15800}
    try:
        usd = amount / rates[from_currency.upper()]
        result = usd * rates[to_currency.upper()]
        return {"from": f"{amount} {from_currency}", "to": f"{round(result, 2)} {to_currency}",
                "rate": round(rates[to_currency.upper()] / rates[from_currency.upper()], 4)}
    except:
        return {"error": "Unknown currency"}

def run_flight_time(origin, destination):
    coords = {
        "bangalore": (12.97, 77.59), "mumbai": (19.08, 72.88), "delhi": (28.63, 77.22),
        "london": (51.51, -0.13), "new york": (40.71, -74.01), "tokyo": (35.68, 139.69),
        "paris": (48.85, 2.35), "dubai": (25.20, 55.27), "singapore": (1.35, 103.82),
        "sydney": (-33.87, 151.21), "bangkok": (13.75, 100.52), "bali": (-8.34, 115.09),
        "amsterdam": (52.37, 4.90), "rome": (41.90, 12.50), "barcelona": (41.39, 2.16)
    }
    def get(city):
        k = city.lower()
        for key, val in coords.items():
            if key in k or k in key:
                return val
        return None
    o, d = get(origin), get(destination)
    if not o or not d:
        return {"origin": origin, "destination": destination, "flight_hours": "unknown"}
    lat1, lon1 = math.radians(o[0]), math.radians(o[1])
    lat2, lon2 = math.radians(d[0]), math.radians(d[1])
    a = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    dist = round(6371 * 2 * math.asin(math.sqrt(a)))
    hours = round(dist / 800 + 1.5, 1)
    return {"origin": origin, "destination": destination, "distance_km": dist, "flight_hours": hours}

def run_budget_calculator(total_budget, num_days, destination_type):
    splits = {
        "budget":    {"accommodation": 0.30, "food": 0.25, "transport": 0.20, "activities": 0.15, "emergency": 0.10},
        "mid-range": {"accommodation": 0.35, "food": 0.25, "transport": 0.15, "activities": 0.20, "emergency": 0.05},
        "luxury":    {"accommodation": 0.40, "food": 0.20, "transport": 0.15, "activities": 0.20, "emergency": 0.05},
    }
    split = splits.get(destination_type.lower(), splits["mid-range"])
    return {k: round(total_budget * v, 2) for k, v in split.items()} | {
        "daily_total": round(total_budget / num_days, 2), "total": total_budget, "days": num_days
    }

def run_best_months(destination):
    data = {
        "bali":      {"best": ["April","May","June","September"], "avoid": ["January","February"]},
        "tokyo":     {"best": ["March","April","October","November"], "avoid": ["July","August"]},
        "paris":     {"best": ["April","May","September","October"], "avoid": ["July","August"]},
        "london":    {"best": ["May","June","September"], "avoid": ["November","December"]},
        "dubai":     {"best": ["November","December","February","March"], "avoid": ["June","July","August"]},
        "singapore": {"best": ["February","March","April"], "avoid": ["November","December"]},
        "bangkok":   {"best": ["November","December","January","February"], "avoid": ["April","May"]},
    }
    key = destination.lower()
    for k, v in data.items():
        if k in key or key in k:
            return {"destination": destination, **v}
    return {"destination": destination, "best": ["March","April","October","November"], "avoid": ["Peak summer"]}

def run_packing_list(weather, duration_days, trip_type):
    base = ["Passport & docs", "Phone charger", "Power bank", "Travel insurance"]
    weather_items = {
        "hot": ["Sunscreen SPF50+", "Sunglasses", "Light cotton clothes", "Hat"],
        "cold": ["Winter jacket", "Thermal layers", "Gloves", "Warm boots"],
        "rainy": ["Waterproof jacket", "Umbrella", "Quick-dry clothes"],
        "mixed": ["Light jacket", "Layering clothes", "Compact umbrella"]
    }
    type_items = {
        "beach": ["Swimwear x3", "Beach towel", "Reef-safe sunscreen"],
        "city": ["Comfortable walking shoes", "Day backpack", "Smart casual outfit"],
        "hiking": ["Hiking boots", "First aid kit", "Hydration pack"],
        "business": ["Formal clothes", "Laptop", "Business cards"]
    }
    return {
        "essentials": base,
        "weather_specific": weather_items.get(weather.lower(), weather_items["mixed"]),
        "trip_specific": type_items.get(trip_type.lower(), type_items["city"]),
        "clothes": [f"T-shirts x{min(duration_days,7)}", f"Underwear x{min(duration_days,7)+1}"]
    }

def execute_tool(name, inp):
    if name == "get_weather": return run_get_weather(inp["city"])
    if name == "currency_converter": return run_currency_converter(inp["amount"], inp["from_currency"], inp["to_currency"])
    if name == "flight_time_estimator": return run_flight_time(inp["origin"], inp["destination"])
    if name == "budget_calculator": return run_budget_calculator(inp["total_budget"], inp["num_days"], inp["destination_type"])
    if name == "best_travel_months": return run_best_months(inp["destination"])
    if name == "packing_list_generator": return run_packing_list(inp["weather"], inp["duration_days"], inp["trip_type"])
    return {"error": f"Unknown tool: {name}"}

class ChatRequest(BaseModel):
    messages: List[dict]

@app.post("/chat")
async def chat(request: ChatRequest):
    async def generate():
        messages = request.messages
        step = 0

        while True:
            step += 1
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=2048,
                system="""You are an expert travel planning assistant. When a user asks about a trip:
1. Always check weather at the destination
2. Always estimate flight time from Bangalore
3. Always calculate budget breakdown
4. Convert budget to local currency
5. Suggest best travel months
6. Generate a packing list
7. Write a detailed day-by-day itinerary using all gathered information
Be proactive — use all relevant tools without being asked.""",
                tools=tools,
                messages=messages
            )

            if response.stop_reason == "end_turn":
                text = ""
                for block in response.content:
                    if hasattr(block, "text"):
                        text = block.text
                yield f"data: {json.dumps({'type': 'text', 'content': text})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                break

            if response.stop_reason == "tool_use":
                tool_calls = [b for b in response.content if b.type == "tool_use"]
                messages.append({"role": "assistant", "content": response.content})

                tool_results = []
                for tc in tool_calls:
                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tc.name, 'input': tc.input})}\n\n"
                    result = execute_tool(tc.name, tc.input)
                    yield f"data: {json.dumps({'type': 'tool_end', 'tool': tc.name, 'result': result})}\n\n"
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tc.id,
                        "content": json.dumps(result)
                    })

                messages.append({"role": "user", "content": tool_results})

            if step > 15:
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
                break

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )

@app.get("/health")
def health():
    return {"status": "ok"}