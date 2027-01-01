"""Configuration loading, defaults and first-run initialisation."""

from __future__ import annotations

import copy
import json
import os

CONFIG_DIR = os.path.expanduser("~/.config/dowse")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
DATA_DIR = os.path.expanduser("~/.local/share/dowse")

PACKS: dict[str, list[str]] = {
    "web": [
        "security", "pentesting", "web-security", "bug-bounty", "osint",
        "graphql", "api-security", "http", "recon",
    ],
    "hardware": [
        "firmware", "hardware-hacking", "bios", "uefi", "jtag", "spi-flash",
        "bios-unlock", "embedded", "sdr", "rfid", "nfc", "smartcard", "thinkpad",
    ],
    "mobile": [
        "android", "frida", "xposed", "jailbreak", "ios", "emulation",
        "reverse-engineering", "frida-scripts",
    ],
    "reverse": [
        "reverse-engineering", "ghidra", "ida", "disassembler", "decompiler",
        "binary-analysis", "malware-analysis", "shellcode",
    ],
    "all": [
        "security", "pentesting", "osint", "bug-bounty", "red-team",
        "reverse-engineering", "network-security", "malware-analysis",
        "web-security", "forensics", "exploit", "firmware", "hardware-hacking",
        "bios", "uefi", "jtag", "spi-flash", "bios-unlock", "android", "frida",
        "xposed", "jailbreak", "ios", "emulation", "drm", "sdr", "rfid", "nfc",
        "smartcard", "ctf", "shellcode", "keygen", "embedded", "thinkpad",
    ],
}

DEFAULTS: dict = {
    "llm": {
        "enabled": True,
        "base_url": "https://api.venice.ai/api/v1",
        "model": "deepseek-v4-flash",
        "api_key_env": "DOWSE_API_KEY",
        "providers": [],
    },
    "github": {
        "token_env": "GITHUB_TOKEN",
        "min_stars": 15,
        "max_stars": 100,
        "max_age_days": 1500,
        "max_push_age_days": 120,
        "lookback_days": 90,
    },
    "sources": {
        "pack": "all",
        "packs": PACKS,
        "topics": PACKS["all"],
        "keywords": [
            "bios unlock", "ec firmware", "spi programmer", "uefi bypass",
            "bootkit", "icloud bypass", "android frp", "drm removal",
            "jtag dump", "firmware dump", "rtl-sdr", "nfc clone", "usb exploit",
            "ch341a", "tsop flash", "badusb", "proxmark", "ghidra plugin",
        ],
        "hackernews": True,
        "lobsters": True,
        "per_run_topics": 8,
        "per_run_keywords": 4,
    },
    "output": {
        "max_tools": 10,
        "report_dir": "~/.local/share/dowse/reports",
        "summarize": True,
    },
}


def _merge(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def apply_pack(config: dict, name: str) -> bool:
    """Replace the topic list with a named pack. False when unknown."""
    topics = config["sources"].get("packs", PACKS).get(name)
    if topics is None:
        return False
    config["sources"]["pack"] = name
    config["sources"]["topics"] = list(topics)
    return True


def load(path: str = CONFIG_PATH) -> dict:
    """Load config merged over the defaults and create data directories."""
    config = copy.deepcopy(DEFAULTS)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            config = _merge(config, json.load(handle))
    config["output"]["report_dir"] = os.path.expanduser(config["output"]["report_dir"])
    os.makedirs(config["output"]["report_dir"], exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)
    return config


def write_default(path: str = CONFIG_PATH) -> str:
    """Write the default config file and return its path."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        raise FileExistsError(path)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(DEFAULTS, handle, indent=2)
        handle.write("\n")
    return path
