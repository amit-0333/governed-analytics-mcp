# -- call an OpenAI-compatible chat API (Groq) using only the standard library
import json
import os
import time
import urllib.error
import urllib.request

from core.settings import ROOT


def load_env_files():
    # -- read keys from llm.env or .env. a key already set in the terminal wins
    for name in ["llm.env", ".env"]:
        path = ROOT / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


load_env_files()


def groq_chat(llm, messages, tools):
    key = os.environ.get(llm["api_key_env"])
    if not key:
        raise RuntimeError(f"set the {llm['api_key_env']} environment variable first")

    body = {"model": llm["model"], "temperature": llm["temperature"], "messages": messages, "tools": tools}
    request = urllib.request.Request(
        llm["base_url"] + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "governed-analytics/1.0",
        },
    )

    bad_requests = 0
    for attempt in range(6):
        time.sleep(llm["seconds_between_calls"])
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.load(response)
            tokens = data.get("usage", {}).get("total_tokens", 0)
            return data["choices"][0]["message"], tokens
        except urllib.error.HTTPError as error:
            text = error.read().decode(errors="replace")
            if error.code == 429:
                wait = float(error.headers.get("retry-after", 30))
                # -- a long wait means the daily limit is used up
                if wait > 300:
                    raise RuntimeError(f"daily limit reached, run again later: {text}")
                print(f"  rate limit, waiting {wait:.0f}s")
                time.sleep(wait)
            elif error.code == 400 and "tool_use_failed" in text:
                # -- the model wrote a broken tool call
                bad_requests += 1
                if bad_requests == 3:
                    raise ValueError("model kept writing broken tool calls")
            elif error.code >= 500:
                time.sleep(10)
            else:
                raise RuntimeError(f"API error {error.code}: {text}")
        except (urllib.error.URLError, TimeoutError):
            time.sleep(10)
    raise RuntimeError("the API did not answer after 6 tries")
