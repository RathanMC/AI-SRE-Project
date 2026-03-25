import os
import requests
import json
from dotenv import load_dotenv
load_dotenv()
def call_groq(summary: str, service_name: str, severity: str) -> dict:
   url = "https://api.groq.com/openai/v1/chat/completions"
   api_key = os.getenv("GROQ_API_KEY")
   model = os.getenv("GROQ_MODEL", "gemma2-9b-it")
   # Print to confirm values loading
   print(f"Using model: {model}")
   print(f"API key starts with: {api_key[:10] if api_key else 'NONE'}")
   headers = {
       "Authorization": f"Bearer {api_key}",
       "Content-Type": "application/json"
   }
   prompt = f"""You are an SRE expert. Analyze this incident.
Service: {service_name}
Severity: {severity}
Summary: {summary}
Reply ONLY with this JSON, no extra text, no markdown:
{{
   "diagnosis": "one line explanation of what is wrong",
   "recommended_actions": ["action 1", "action 2", "action 3"]
}}"""
   payload = {
       "model": model,
       "messages": [{"role": "user", "content": prompt}],
       "temperature": 0.2,
       "max_tokens": 300
   }
   try:
       response = requests.post(
           url, headers=headers,
           json=payload, timeout=30
       )
       # Print full error if not 200
       if response.status_code != 200:
           print(f"Groq error {response.status_code}: {response.text}")
           raise Exception(f"{response.status_code}: {response.text}")
       raw = response.json()["choices"][0]["message"]["content"]
       print(f"Groq response: {raw}")
       raw = raw.strip()
       raw = raw.replace("```json", "").replace("```", "").strip()
       start = raw.find("{")
       end = raw.rfind("}") + 1
       clean_json = raw[start:end]
       return json.loads(clean_json)
   except Exception as e:
       print(f"Groq error: {e}")
       return {
           "diagnosis": f"Error: {str(e)}",
           "recommended_actions": [
               "Check service logs",
               "Monitor metrics",
               "Contact engineer"
           ]
       }