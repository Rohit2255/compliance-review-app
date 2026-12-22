import os

import httpx
from dotenv import load_dotenv

load_dotenv()
r = httpx.get("https://api.groq.com/openai/v1/models",
              headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"})
print("status:", r.status_code)
if r.status_code == 200:
    for m in sorted(x["id"] for x in r.json()["data"]):
        print(m)
else:
    print(r.text[:300])