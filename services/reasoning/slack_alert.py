import os
import requests
from dotenv import load_dotenv
load_dotenv()

def send_slack_alert(service_name: str, severity: str, diagnosis: str, actions: list) -> bool:
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("Warning: SLACK_WEBHOOK_URL not set")
        return False
    
    # Format actions as numbered list
    actions_text = "\n".join([f"{i+1}. {a}" for i, a in enumerate(actions)])
    
    # Build Slack message
    message = {
        "text": f":rotating_light: *SRE ALERT - {severity}*",
        "blocks": [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🚨 SRE Alert - {severity} - {service_name}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Service:* {service_name}\n*Severity:* {severity}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Diagnosis:*\n{diagnosis}"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Recommended Actions:*\n{actions_text}"
                }
            }
        ]
    }
    
    try:
        response = requests.post(webhook_url, json=message, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Slack alert failed: {e}")
        return False
