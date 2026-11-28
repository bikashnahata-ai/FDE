import os
import requests

def call_llm(messages):
    response = requests.post(
        os.getenv("TIGER_AI_GATEWAY_URL"),
        headers={"Authorization": f"Bearer {os.getenv('TIGER_AI_GATEWAY_API_KEY')}"},
        json={"model": os.getenv("TIGER_AI_GATEWAY_MODEL"), "max_tokens": 5120, "messages": messages},
        timeout=60,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
