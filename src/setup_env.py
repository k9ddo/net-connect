import json
import os
import re
from typing import Dict

COOKIE_KEYS = {
    "JSESSIONID": "JSESSIONID",
    "li_at": "LI_AT",
    "bscookie": "BSCOOKIE",
    "bcookie": "BCOOKIE",
    "lidc": "LIDC",
    "timezone": "TIMEZONE",
    "liap": "LIAP",
}

DEFAULT_CONFIG = {
    "max_requests": 15,
    "min_delay": 4.0,
    "max_delay": 9.0,
    "dry_run": True,
    "filter_keywords": [],
}


def parse_cookie_input(raw_text: str) -> Dict[str, str]:
    """Extract LinkedIn cookies from a Cookie header, cURL (bash/cmd -b or -H), or key=value text."""
    text = raw_text.strip()
    # Unescape Windows Chrome "Copy as cURL (cmd)" caret/quote escaping
    text = text.replace("^\\^\"", "'").replace('^"', '"').replace("^&", "&").replace("^%", "%")
    text = text.replace("^{", "{").replace("^}", "}").replace("^[", "[").replace("^]", "]")
    text = re.sub(r"\^\r?\n\s*", " ", text)

    b_match = re.search(r'(?:-b|--cookie)\s+"([^"]+)"|(?:-b|--cookie)\s+\'([^\']+)\'', text)
    curl_match = re.search(r"(?:-H|--header)\s+(?P<q>['\"])cookie:\s*(.*?)(?P=q)", text, re.I)
    if b_match:
        text = b_match.group(1) or b_match.group(2)
    elif curl_match:
        text = curl_match.group(2)
    elif text.lower().startswith("cookie:"):
        text = text.split(":", 1)[1].strip()

    found: Dict[str, str] = {}
    for part in re.split(r"[;\n]+", text):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        key_clean = k.strip()
        val_clean = v.strip().strip('"').strip("'")
        mapped = COOKIE_KEYS.get(key_clean) or COOKIE_KEYS.get(key_clean.lower())
        if mapped and val_clean:
            found[mapped] = val_clean
        elif key_clean.upper() in COOKIE_KEYS.values() and val_clean:
            found[key_clean.upper()] = val_clean

    return found


def write_env_file(values: Dict[str, str], env_path: str = ".env") -> str:
    lines = [f"{env_key}={values.get(env_key, '')}" for env_key in COOKIE_KEYS.values()]
    with open(env_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return env_path


def load_config(config_path: str = "config.json") -> Dict:
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, dict):
                cfg.update(loaded)
    return cfg


def save_config(cfg: Dict, config_path: str = "config.json") -> None:
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
