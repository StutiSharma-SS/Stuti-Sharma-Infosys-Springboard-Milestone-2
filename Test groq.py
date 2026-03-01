
import requests
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv("GROQ_API_KEY")
print(f"Key found: {'Yes' if key else 'NO KEY FOUND'}")
print(f"Key starts with: {key[:10] if key else 'N/A'}")

response = requests.post(
    "https://api.groq.com/openai/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={
        "model": "llama-3.1-8b-instant",
        "messages": [{"role": "user", "content": "Say hello in JSON: {\"message\": \"hello\"}"}],
        "max_tokens": 50
    },
    timeout=30
)
print(f"Status: {response.status_code}")
print(f"Response: {response.text[:300]}")