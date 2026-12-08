import argparse
import os
import random
import time
from dotenv import load_dotenv

from src.linkedin import (
    LINKEDIN_ACTION_URL,
    build_connection_payload,
    create_session,
    fetch_network_profiles,
    filter_profiles,
)
from src.setup_env import load_config, parse_cookie_input, save_config, write_env_file
from src.ui import Colors, UI

VERSION = "1.0.0"


def has_auth() -> bool:
    load_dotenv(".env", override=True)
    return bool(os.getenv("LI_AT", "").strip() and os.getenv("JSESSIONID", "").strip())


def run_setup_wizard():
    UI.clear_screen()
    UI.print_banner()
    UI.print_info("Paste your LinkedIn Cookie header or 'Copy as cURL' (press Enter twice when done):")
    lines = []
    first = input(UI.input_prompt("Cookie / cURL"))
    lines.append(first)
    if first.rstrip().endswith("^") or first.rstrip().endswith("\\"):
        while True:
            nxt = input()
            if not nxt.strip():
                break
            lines.append(nxt)
    raw = "\n".join(lines).strip()
    parsed = parse_cookie_input(raw)

    if "LI_AT" not in parsed or "JSESSIONID" not in parsed:
        UI.print_warning("Could not find both li_at and JSESSIONID automatically; enter them manually:")
        li_at = input(UI.input_prompt("li_at")).strip()
        jsid = input(UI.input_prompt("JSESSIONID")).strip()
        if li_at:
            parsed["LI_AT"] = li_at
        if jsid:
            parsed["JSESSIONID"] = jsid

    if not parsed.get("LI_AT") or not parsed.get("JSESSIONID"):
        UI.print_error("Setup aborted: LI_AT and JSESSIONID are required.")
        return

    write_env_file(parsed, ".env")
    UI.print_success(f"Saved {len(parsed)} cookie(s) to .env")


def run_outreach(cfg: dict, dry_run_override: bool | None = None):
    dry_run = cfg.get("dry_run", True) if dry_run_override is None else dry_run_override
    sess = create_session(".env")
    if not sess:
        UI.print_error("No valid .env session found. Run Auto-Setup [03] first.")
        return

    UI.print_info("Fetching My Network suggestions...")
    profiles = fetch_network_profiles(sess)
    profiles = filter_profiles(profiles, cfg.get("filter_keywords"))
    limit = int(cfg.get("max_requests", 15))
    batch = profiles[:limit]

    if not batch:
        UI.print_warning("No matching connection profiles found.")
        return

    UI.print_success(f"Found {len(profiles)} profile(s) — processing {len(batch)} (dry_run={dry_run})")
    sent = 0
    for idx, prof in enumerate(batch, 1):
        name = f"{prof.get('firstName', '')} {prof.get('lastName', '')}".strip() or "Unknown"
        raw_urn = prof.get("inviteeUrn")
        urn_label = raw_urn.get("memberId", "") if isinstance(raw_urn, dict) else str(raw_urn or "")
        role = str(prof.get("occupation") or prof.get("headline") or prof.get("profileCanonicalUrl") or urn_label)

        if dry_run:
            UI.print_event(name, role[:48], f"PREVIEW {idx}/{len(batch)}", Colors.INFO)
            continue

        payload = build_connection_payload(prof)
        res = sess.post(LINKEDIN_ACTION_URL, json=payload, timeout=15)
        if res.status_code == 200 and '"Failed to create connection"' not in res.text:
            sent += 1
            UI.print_event(name, role[:48], f"SENT {sent}/{len(batch)}", Colors.SUCCESS)
        else:
            UI.print_event(name, f"HTTP {res.status_code}", "FAILED", Colors.ERROR)

        if idx < len(batch):
            delay = random.uniform(float(cfg.get("min_delay", 4.0)), float(cfg.get("max_delay", 9.0)))
            time.sleep(delay)

    UI.print_info(f"Done. Processed {len(batch)} profile(s), sent {sent}.")


def settings_menu(cfg: dict):
    while True:
        UI.clear_screen()
        UI.print_banner()
        lines = [
            f"{UI.tag('01')} Max Requests : {cfg['max_requests']}",
            f"{UI.tag('02')} Min Delay (s): {cfg['min_delay']}",
            f"{UI.tag('03')} Max Delay (s): {cfg['max_delay']}",
            f"{UI.tag('04')} Dry Run Mode : {'ON' if cfg['dry_run'] else 'OFF'}",
            f"{UI.tag('05')} Keywords     : {', '.join(cfg['filter_keywords']) or '(all)'}",
            f"{UI.tag('06')} Save & Back",
        ]
        UI.print_centered_block(lines)
        print()
        choice = input(UI.input_prompt("Setting")).strip()
        if choice == "1":
            cfg["max_requests"] = max(1, int(input(UI.input_prompt("Max requests")).strip()))
        elif choice == "2":
            cfg["min_delay"] = max(0.5, float(input(UI.input_prompt("Min delay (s)")).strip()))
        elif choice == "3":
            cfg["max_delay"] = max(cfg["min_delay"], float(input(UI.input_prompt("Max delay (s)")).strip()))
        elif choice == "4":
            cfg["dry_run"] = not cfg["dry_run"]
        elif choice == "5":
            raw_kw = input(UI.input_prompt("Comma-separated keywords (blank=all)")).strip()
            cfg["filter_keywords"] = [k.strip() for k in raw_kw.split(",") if k.strip()]
        elif choice == "6":
            save_config(cfg)
            return


def main_menu():
    cfg = load_config()
    while True:
        UI.clear_screen()
        UI.print_banner()
        cookie_state = f"{Colors.SUCCESS}LOADED" if has_auth() else f"{Colors.WARNING}NOT SET"
        status_line = (
            f"{UI.tag('Cookies')} >> {cookie_state}{Colors.RESET} - "
            f"{UI.tag('Limit')} >> {cfg['max_requests']} - "
            f"{UI.tag('Delay')} >> {cfg['min_delay']}-{cfg['max_delay']}s - "
            f"{UI.tag('DryRun')} >> {'ON' if cfg['dry_run'] else 'OFF'} - "
            f"{Colors.DIM}v{VERSION} @k9ddo{Colors.RESET}"
        )
        UI.print_centered_block([status_line])
        print()
        menu_line = (
            f"{UI.tag('01')} Start Connect   "
            f"{UI.tag('02')} Preview Profiles   "
            f"{UI.tag('03')} Auto-Setup Cookie   "
            f"{UI.tag('04')} Settings   "
            f"{UI.tag('05')} Exit"
        )
        UI.print_centered_block([menu_line])
        print()
        choice = input(UI.input_prompt("Choice")).strip()
        if choice in ("1", "01"):
            run_outreach(cfg, dry_run_override=False)
            input(UI.input_prompt("Press Enter to continue"))
        elif choice in ("2", "02"):
            run_outreach(cfg, dry_run_override=True)
            input(UI.input_prompt("Press Enter to continue"))
        elif choice in ("3", "03"):
            run_setup_wizard()
            input(UI.input_prompt("Press Enter to continue"))
        elif choice in ("4", "04"):
            settings_menu(cfg)
        elif choice in ("5", "05"):
            return


def cli():
    parser = argparse.ArgumentParser(description="net-connect — LinkedIn My Network CLI with auto-setup")
    parser.add_argument("--setup", action="store_true", help="Run 1-step cookie/cURL setup")
    parser.add_argument("--dry-run", action="store_true", help="Preview matching profiles without sending")
    parser.add_argument("--limit", type=int, help="Override max requests")
    parser.add_argument("--filter", type=str, help="Comma-separated keyword filter")
    args = parser.parse_args()

    if args.setup:
        run_setup_wizard()
        return

    if args.dry_run or args.limit or args.filter:
        cfg = load_config()
        if args.limit:
            cfg["max_requests"] = args.limit
        if args.filter:
            cfg["filter_keywords"] = [k.strip() for k in args.filter.split(",") if k.strip()]
        run_outreach(cfg, dry_run_override=args.dry_run or None)
        return

    main_menu()


if __name__ == "__main__":
    cli()
