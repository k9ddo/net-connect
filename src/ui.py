import os
import platform
import re
import shutil
import sys
import time
from colorama import Style, init

init(autoreset=True)

if platform.system() == "Windows":
    try:
        os.system("chcp 65001 > nul")
    except Exception:
        pass
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def hex_to_ansi(hex_code: str) -> str:
    code = hex_code.lstrip("#")
    if len(code) == 3:
        code = "".join(c * 2 for c in code)
    r, g, b = int(code[0:2], 16), int(code[2:4], 16), int(code[4:6], 16)
    return f"\033[38;2;{r};{g};{b}m"


class Colors:
    PRIMARY = hex_to_ansi("#6366f1")
    SECONDARY = hex_to_ansi("#818cf8")
    SUCCESS = hex_to_ansi("#44ff00")
    WARNING = hex_to_ansi("#fcf803")
    ERROR = hex_to_ansi("#ff001e")
    INFO = hex_to_ansi("#03f8fc")
    DIM = hex_to_ansi("#808080")
    WHITE = hex_to_ansi("#ffffff")
    BRIGHT = Style.BRIGHT
    RESET = Style.RESET_ALL


class UI:
    LOG_LABEL = "NETCONNECT"

    @staticmethod
    def clear_screen():
        os.system("cls" if platform.system() == "Windows" else "clear")

    @staticmethod
    def calculate_width(text: str) -> int:
        return len(re.sub(r"\x1b\[[0-9;]*m", "", text))

    @staticmethod
    def print_banner():
        banner_lines = [
            "███╗   ██╗███████╗████████╗██████╗ ██╗   ██╗██╗     ███████╗███████╗",
            "████╗  ██║██╔════╝╚══██╔══╝██╔══██╗██║   ██║██║     ██╔════╝██╔════╝",
            "██╔██╗ ██║█████╗     ██║   ██████╔╝██║   ██║██║     ███████╗█████╗  ",
            "██║╚██╗██║██╔══╝     ██║   ██╔═══╝ ██║   ██║██║     ╚════██║██╔══╝  ",
            "██║ ╚████║███████╗   ██║   ██║     ╚██████╔╝███████╗███████║███████╗",
            "╚═╝  ╚═══╝╚══════╝   ╚═╝   ╚═╝      ╚═════╝ ╚══════╝╚══════╝╚══════╝",
        ]
        gradient = ["#4338ca", "#4f46e5", "#6366f1", "#7c3aed", "#8b5cf6", "#a78bfa"]
        term_w = shutil.get_terminal_size(fallback=(100, 24)).columns
        max_len = max(len(line) for line in banner_lines)
        pad = " " * max((term_w - max_len) // 2, 0)
        print()
        for idx, line in enumerate(banner_lines):
            color = hex_to_ansi(gradient[idx % len(gradient)])
            print(f"{color}{pad}{line}{Colors.RESET}")
        print()

    @staticmethod
    def print_centered_block(lines):
        term_w = shutil.get_terminal_size(fallback=(100, 24)).columns
        max_len = max((UI.calculate_width(l) for l in lines), default=0)
        pad = " " * max((term_w - max_len) // 2, 0)
        for line in lines:
            print(f"{pad}{line}")

    @staticmethod
    def tag(text: str, color: str | None = None) -> str:
        inner = color or Colors.DIM
        return f"{Colors.PRIMARY}[{inner}{text}{Colors.PRIMARY}]{Colors.RESET}"

    @staticmethod
    def input_prompt(prompt: str, label: str | None = None) -> str:
        lbl = label or UI.LOG_LABEL
        return (
            f"  {Colors.PRIMARY}[{Colors.DIM}{lbl}{Colors.PRIMARY}]{Colors.RESET} "
            f"{Colors.WHITE}{prompt} : {Colors.RESET}"
        )

    @staticmethod
    def log_prefix(label: str | None = None) -> str:
        lbl = label or UI.LOG_LABEL
        ts = time.strftime("%H:%M:%S")
        return (
            f"{Colors.PRIMARY}[{Colors.DIM}{lbl}{Colors.PRIMARY}]{Colors.RESET} "
            f"{Colors.DIM}[{ts}]{Colors.RESET} "
        )

    @staticmethod
    def print_log(message: str):
        print(f"{UI.log_prefix()}{Colors.WHITE}{message}{Colors.RESET}")

    @staticmethod
    def print_success(message: str):
        UI.print_log(f"{Colors.SUCCESS}{message}")

    @staticmethod
    def print_error(message: str):
        UI.print_log(f"{Colors.ERROR}{message}")

    @staticmethod
    def print_warning(message: str):
        UI.print_log(f"{Colors.WARNING}{message}")

    @staticmethod
    def print_info(message: str):
        UI.print_log(f"{Colors.INFO}{message}")

    @staticmethod
    def print_event(name: str, detail: str, status: str, status_color: str):
        prefix = UI.log_prefix()
        left = f"{UI.tag('Profile')} {Colors.INFO}→{Colors.RESET} {Colors.WHITE}{name}{Colors.RESET}"
        mid = f"{Colors.DIM}({detail}){Colors.RESET}" if detail else ""
        right = f"{Colors.PRIMARY}[{status_color}{status}{Colors.PRIMARY}]{Colors.RESET}"
        print(f"{prefix}{left} {mid} | {right}", flush=True)
