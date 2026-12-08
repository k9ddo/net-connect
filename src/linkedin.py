import json
import os
import re
from typing import Dict, List, Optional
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

LINKEDIN_ACTION_URL = (
    "https://www.linkedin.com/flagship-web/rsc-action/actions/server-request"
    "?sduiid=com.linkedin.sdui.requests.mynetwork.addaAddConnection"
)
REQUIRED_FIELDS = {
    "inviteeUrn",
    "nonIterableProfileId",
    "renderMode",
    "firstName",
    "lastName",
    "isDisabled",
    "connectionState",
}


def extract_balanced_payloads(raw_text: str) -> List[Dict]:
    """Scan rehydration JSON text for balanced {...} objects matching connection payloads."""
    normalized = raw_text.replace(r"\u0026", "&").replace(r"\\\"", '"').replace(r"\"", '"')
    candidates: List[Dict] = []
    seen_urns = set()

    for match in re.finditer(r'"payload"\s*:\s*\{', normalized):
        start = match.end() - 1
        depth = 0
        in_str = False
        escape = False
        end = -1
        for idx in range(start, min(len(normalized), start + 8192)):
            ch = normalized[idx]
            if escape:
                escape = False
                continue
            if ch == "\\" and in_str:
                escape = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if not in_str:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        end = idx + 1
                        break
        if end == -1:
            continue
        try:
            obj = json.loads(normalized[start:end])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and REQUIRED_FIELDS.issubset(obj):
            urn = obj.get("inviteeUrn")
            urn_key = urn.get("memberId") if isinstance(urn, dict) else str(urn or "")
            if urn_key and urn_key not in seen_urns:
                seen_urns.add(urn_key)
                candidates.append(obj)

    return candidates


def filter_profiles(profiles: List[Dict], keywords: Optional[List[str]] = None) -> List[Dict]:
    if not keywords:
        return profiles
    terms = [k.strip().lower() for k in keywords if k.strip()]
    if not terms:
        return profiles
    matched = []
    for p in profiles:
        haystack = " ".join(
            str(p.get(k, "")) for k in ("firstName", "lastName", "occupation", "headline", "subline")
        ).lower()
        if any(term in haystack for term in terms):
            matched.append(p)
    return matched


def build_connection_payload(profile: Dict) -> Dict:
    cs = profile["connectionState"]
    conn_state_id = cs.get("key", "") if isinstance(cs, dict) else cs
    dis = profile["isDisabled"]
    disabled_id = dis.get("key", "") if isinstance(dis, dict) else dis

    return {
        "requestId": "com.linkedin.sdui.requests.mynetwork.addaAddConnection",
        "serverRequest": {
            "$type": "proto.sdui.actions.core.ServerRequest",
            "requestId": "com.linkedin.sdui.requests.mynetwork.addaAddConnection",
            "payload": profile,
            "requestedStates": [],
            "requestedArguments": {
                "$type": "proto.sdui.actions.requests.RequestedArguments",
                "payload": profile,
                "requestedStateKeys": [],
            },
            "onClientRequestFailureAction": {
                "actions": [
                    {
                        "$type": "proto.sdui.actions.core.SetState",
                        "stateKey": "",
                        "stateValue": "",
                        "state": {
                            "$type": "proto.sdui.State",
                            "stateKey": "",
                            "key": {
                                "$type": "proto.sdui.Key",
                                "value": {"$case": "id", "id": conn_state_id},
                            },
                            "namespace": "",
                        },
                        "value": {"$case": "stringValue", "stringValue": "Connect"},
                        "isOptimistic": False,
                    },
                    {
                        "$type": "proto.sdui.actions.core.SetState",
                        "stateKey": "",
                        "stateValue": "",
                        "state": {
                            "$type": "proto.sdui.State",
                            "stateKey": "",
                            "key": {
                                "$type": "proto.sdui.Key",
                                "value": {"$case": "id", "id": disabled_id},
                            },
                            "namespace": "",
                        },
                        "value": {"$case": "booleanValue", "booleanValue": False},
                        "isOptimistic": False,
                    },
                ]
            },
            "isStreaming": False,
            "rumPageKey": "",
        },
        "states": [],
        "requestedArguments": {
            "$type": "proto.sdui.actions.requests.RequestedArguments",
            "payload": profile,
            "requestedStateKeys": [],
            "states": [],
        },
    }


def create_session(env_path: str = ".env") -> Optional[requests.Session]:
    load_dotenv(env_path, override=True)
    li_at = os.getenv("LI_AT", "").strip()
    jsessionid = os.getenv("JSESSIONID", "").strip()
    if not li_at or not jsessionid:
        return None

    sess = requests.Session()
    sess.headers.update({
        "Accept": "*/*",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "origin": "https://www.linkedin.com",
        "referer": "https://www.linkedin.com/mynetwork/grow/",
        "x-li-rsc-stream": "true",
        "x-li-anchor-page-key": "d_flagship3_people",
    })
    cookies = {
        "JSESSIONID": jsessionid,
        "li_at": li_at,
        "bscookie": os.getenv("BSCOOKIE", ""),
        "bcookie": os.getenv("BCOOKIE", ""),
        "lidc": os.getenv("LIDC", ""),
        "timezone": os.getenv("TIMEZONE", ""),
        "liap": os.getenv("LIAP", ""),
    }
    sess.cookies.update({k: v for k, v in cookies.items() if v})
    csrf = jsessionid.strip('"').replace("ajax:", "")
    sess.headers.update({"csrf-token": f"ajax:{csrf}"})
    return sess


def fetch_network_profiles(sess: requests.Session, count: int = 20) -> List[Dict]:
    pager_url = (
        "https://www.linkedin.com/flagship-web/rsc-action/actions/pagination"
        "?sduiid=com.linkedin.sdui.pagers.mynetwork.scribeMoreSuggestionsCohort"
    )
    pager_body = {
        "pagerId": "com.linkedin.sdui.pagers.mynetwork.scribeMoreSuggestionsCohort",
        "clientArguments": {
            "$type": "proto.sdui.actions.requests.RequestedArguments",
            "requestedStateKeys": [],
            "payload": {"startIndex": 0, "count": count},
            "requestMetadata": {"$type": "proto.sdui.common.RequestMetadata"},
            "states": [],
            "screenId": "com.linkedin.sdui.flagshipnav.mynetwork.Grow",
            "knownTemplateIds": [],
        },
        "paginationRequest": {
            "$type": "proto.sdui.actions.requests.PaginationRequest",
            "pagerId": "com.linkedin.sdui.pagers.mynetwork.scribeMoreSuggestionsCohort",
            "trigger": {
                "$case": "itemDistanceTrigger",
                "itemDistanceTrigger": {
                    "$type": "proto.sdui.actions.requests.ItemDistanceTrigger",
                    "preloadDistance": 3,
                    "preloadLength": 250,
                },
            },
            "retryCount": 2,
            "requestedArguments": {
                "$type": "proto.sdui.actions.requests.RequestedArguments",
                "requestedStateKeys": [],
                "payload": {"startIndex": 0, "count": count},
                "requestMetadata": {"$type": "proto.sdui.common.RequestMetadata"},
            },
        },
    }
    res = sess.post(pager_url, json=pager_body, timeout=15)
    if res.status_code == 200:
        profiles = extract_balanced_payloads(res.text)
        if profiles:
            return profiles

    ssr = sess.get("https://www.linkedin.com/mynetwork/", timeout=15)
    soup = BeautifulSoup(ssr.text, "html.parser")
    script = soup.find("script", {"id": "rehydrate-data"})
    if not script or not script.string:
        return []
    match = re.search(r"window\.__como_rehydration__\s*=\s*(\[[^\n]+)", script.string)
    if not match:
        return []
    return extract_balanced_payloads(match.group(1))
