import requests
import json
from django.conf import settings

def paraphrase_text(text, tone):
    if not settings.GROQ_API_KEY:
        return "Error: GROQ_API_KEY not set."

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    prompt = (
        f"Paraphrase the following text in a {tone} tone. "
        f"Return ONLY the paraphrased text without any introduction or quotes.\n\n"
        f"Text: {text}"
    )

    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        result = response.json()
        return result['choices'][0]['message']['content'].strip()

    except Exception as e:
        error_msg = str(e)
        if hasattr(e, 'response') and e.response is not None:
             error_msg += f" Details: {e.response.text}"
        return f"Error generating content: {error_msg}"
