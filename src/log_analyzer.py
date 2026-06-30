"""
log_analyzer.py – Blue-Team Companion Tool
==========================================
Parses keylog.json and surfaces analyst-relevant insights:
  • Session timeline
  • Sensitive keyword hits (password, token, secret …)
  • Per-application keystroke breakdown
  • Clipboard captures

Usage:
    python log_analyzer.py [--file keylog.json] [--keywords custom_keywords.txt]
"""

import json
import argparse
from collections import Counter
from datetime import datetime

DEFAULT_SENSITIVE = [
    "password", "passwd", "secret", "token", "api_key", "apikey",
    "authorization", "bearer", "private_key", "ssh", "sudo",
    "admin", "root", "credential",
]

ANSI = {
    "red":    "\033[91m",
    "yellow": "\033[93m",
    "green":  "\033[92m",
    "cyan":   "\033[96m",
    "bold":   "\033[1m",
    "reset":  "\033[0m",
}


def color(text, *styles):
    return "".join(ANSI[s] for s in styles) + text + ANSI["reset"]


def load_log(path: str) -> list[dict]:
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return entries


def reconstruct_text(entries: list[dict]) -> str:
    """Rebuild typed text from keystroke entries (approximation)."""
    text = ""
    for e in entries:
        k = e.get("key", "")
        if k.startswith("[CLIPBOARD"):
            continue
        if k == "[BACKSPACE]":
            text = text[:-1]
        elif k in ("[ENTER]", "[RETURN]"):
            text += "\n"
        elif k == "[SPACE]":
            text += " "
        elif k == "[TAB]":
            text += "\t"
        elif not k.startswith("["):
            text += k
    return text


def find_sensitive(text: str, keywords: list[str]) -> list[str]:
    hits = []
    lower = text.lower()
    for kw in keywords:
        if kw in lower:
            hits.append(kw)
    return hits


def analyze(path: str, keywords: list[str]):
    entries = load_log(path)
    if not entries:
        print(color("[!] No entries found.", "red"))
        return

    print(color(f"\n{'='*60}", "cyan"))
    print(color(" KEYLOG ANALYSIS REPORT", "bold", "cyan"))
    print(color(f"{'='*60}\n", "cyan"))

    # ── Meta ──────────────────────────────────────────────────────
    host    = entries[0].get("host", "?")
    os_info = entries[0].get("os", "?")
    t_start = entries[0].get("timestamp", "?")
    t_end   = entries[-1].get("timestamp", "?")
    print(color("[ SESSION INFO ]", "bold"))
    print(f"  Host      : {host}")
    print(f"  OS        : {os_info}")
    print(f"  Start     : {t_start}")
    print(f"  End       : {t_end}")
    print(f"  Total keys: {len(entries)}\n")

    # ── Application breakdown ──────────────────────────────────────
    app_counts = Counter(e.get("window", "Unknown") for e in entries)
    print(color("[ KEYSTROKES BY APPLICATION ]", "bold"))
    for app, count in app_counts.most_common(10):
        bar = "█" * min(count // 5, 40)
        print(f"  {app[:35]:<35} {count:>5}  {bar}")
    print()

    # ── Clipboard captures ─────────────────────────────────────────
    clips = [e for e in entries if e.get("key", "").startswith("[CLIPBOARD")]
    if clips:
        print(color(f"[ CLIPBOARD CAPTURES ({len(clips)}) ]", "bold", "yellow"))
        for c in clips:
            print(f"  {c['timestamp']}  {c['key']}")
        print()

    # ── Sensitive keyword hits ─────────────────────────────────────
    reconstructed = reconstruct_text(entries)
    hits = find_sensitive(reconstructed, keywords)
    if hits:
        print(color(f"[ ⚠  SENSITIVE KEYWORDS DETECTED ]", "bold", "red"))
        for h in hits:
            print(color(f"  • {h}", "red"))
        print()
    else:
        print(color("[ ✓  No sensitive keywords matched ]", "green"))
        print()

    # ── Reconstructed text (truncated) ────────────────────────────
    print(color("[ RECONSTRUCTED TEXT (first 500 chars) ]", "bold"))
    preview = reconstructed[:500].replace("\n", "↵\n")
    print(f"  {preview}")
    print()
    print(color("="*60, "cyan"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keylog blue-team analyzer")
    parser.add_argument("--file",     default="keylog.json",  help="Path to keylog JSON-lines file")
    parser.add_argument("--keywords", default=None,            help="Optional file with extra keywords (one per line)")
    args = parser.parse_args()

    keywords = list(DEFAULT_SENSITIVE)
    if args.keywords:
        with open(args.keywords) as f:
            keywords += [l.strip().lower() for l in f if l.strip()]

    analyze(args.file, keywords)
