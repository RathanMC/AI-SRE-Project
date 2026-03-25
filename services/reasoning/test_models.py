import os
import requests
import json
from dotenv import load_dotenv
load_dotenv()
# All available Groq models to test
MODELS = [
   "gemma2-9b-it",
   "llama-3.1-8b-instant",
   "llama3-8b-8192",
   "llama-3.3-70b-versatile",
   "mixtral-8x7b-32768",
]
API_KEY = os.getenv("GROQ_API_KEY")
URL = "https://api.groq.com/openai/v1/chat/completions"
def test_model(model_name: str) -> bool:
   print(f"\n Testing: {model_name}")
   headers = {
       "Authorization": f"Bearer {API_KEY}",
       "Content-Type": "application/json"
   }
   payload = {
       "model": model_name,
       "messages": [
           {
               "role": "user",
               "content": "Reply with this exact JSON only: {\"diagnosis\": \"test ok\", \"recommended_actions\": [\"action 1\"]}"
           }
       ],
       "temperature": 0.2,
       "max_tokens": 100
   }
   try:
       response = requests.post(
           URL, headers=headers,
           json=payload, timeout=15
       )
       if response.status_code == 200:
           raw = response.json()["choices"][0]["message"]["content"]
           print(f" ✅ WORKS! Response: {raw[:80]}")
           return True
       else:
           print(f" ❌ Failed: {response.status_code} - {response.text[:100]}")
           return False
   except Exception as e:
       print(f" ❌ Error: {str(e)[:100]}")
       return False
def find_working_model():
   print("=" * 50)
   print("Testing all Groq models...")
   print(f"API Key starts with: {API_KEY[:10] if API_KEY else 'NONE'}")
   print("=" * 50)
   working = []
   for model in MODELS:
       if test_model(model):
           working.append(model)
   print("\n" + "=" * 50)
   print("RESULTS:")
   if working:
       print(f"✅ Working models: {working}")
       print(f"\n Use this in .env:")
       print(f" GROQ_MODEL={working[0]}")
   else:
       print("❌ No models worked!")
       print("Check your API key or internet connection")
   print("=" * 50)
if __name__ == "__main__":
   find_working_model()