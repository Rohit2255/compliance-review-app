import os

import httpx
from dotenv import load_dotenv

load_dotenv()
r = httpx.post(
    "https://api.groq.com/openai/v1/chat/completions",
    headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"},
    json={"model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
          "messages": [{"role": "user", "content": "Say hi"}], "max_tokens": 5},
    timeout=30)
print("status:", r.status_code)
for k, v in r.headers.items():
    if k.lower().startswith(("x-ratelimit", "retry-after")):
        print(k, "=", v)
print(r.text[:600])