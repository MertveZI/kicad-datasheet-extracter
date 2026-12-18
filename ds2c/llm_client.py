"""OpenAI-compatible клиент без зависимостей (urllib).

Конфиг: env DS2C_LLM_BASE / DS2C_LLM_KEY / DS2C_LLM_MODEL,
либо ds2c.json ({"llm": {base, key, model}}) рядом с запуском.
"""
import json
import os
import urllib.error
import urllib.request


def load_config():
    cfg = {"base": "", "key": "", "model": ""}
    path = os.environ.get("DS2C_CONFIG") or "ds2c.json"
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                cfg.update(json.load(fh).get("llm", {}))
        except Exception:
            pass
    cfg["base"] = os.environ.get("DS2C_LLM_BASE", cfg["base"])
    cfg["key"] = os.environ.get("DS2C_LLM_KEY", cfg["key"])
    cfg["model"] = os.environ.get("DS2C_LLM_MODEL", cfg["model"])
    return cfg


def chat(messages, cfg=None, temperature=0.1, timeout=120):
    cfg = cfg or load_config()
    if not cfg["base"]:
        raise RuntimeError("LLM endpoint not configured (DS2C_LLM_BASE or ds2c.json)")
    body = json.dumps({
        "model": cfg["model"] or "default",
        "messages": messages,
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        cfg["base"].rstrip("/") + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json",
                 **({"Authorization": "Bearer " + cfg.get("key", "")} if cfg.get("key") else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"LLM endpoint HTTP {exc.code}: {exc.reason}")
    except (urllib.error.URLError, OSError) as exc:
        raise RuntimeError(f"LLM endpoint недоступен: {exc}")
    return data["choices"][0]["message"]["content"]