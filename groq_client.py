import json
import requests
from groq import Groq
import config

_groq_client = Groq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None


def chat(system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
    if _groq_client:
        try:
            kwargs = {}
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            resp = _groq_client.chat.completions.create(
                model=config.GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                **kwargs,
            )
            return resp.choices[0].message.content
        except Exception as e:
            print(f"[groq_client] Groq call failed ({e}), falling back to shagufta...")

    if config.SHAGUFTA_FALLBACK_URL:
        try:
            r = requests.post(
                f"{config.SHAGUFTA_FALLBACK_URL}/chat/completions",
                json={
                    "model": config.SHAGUFTA_FALLBACK_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                },
                timeout=60,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[groq_client] shagufta fallback also failed ({e})")

    raise RuntimeError("Both Groq and shagufta fallback are unavailable right now.")


def chat_json(system_prompt: str, user_prompt: str) -> dict:
    raw = chat(system_prompt, user_prompt, json_mode=True)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        return json.loads(raw[start:end + 1])