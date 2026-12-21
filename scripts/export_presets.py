#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ISO 32-Band Graphic EQ Preset Validator, Exporter & ASCII Visualizer
Zero external dependencies (Python 3.8+).

Exports all JSON presets in presets/json/ to:
  - presets/equalizer-apo/*.txt    (EqualizerAPO Preamp + GraphicEQ format)
  - presets/autoeq-graphiceq/*.txt (Single-line AutoEQ GraphicEQ format)
  - presets/csv/*.csv              (Two-column frequency_hz,gain_db CSV)

Usage:
  python scripts/export_presets.py            # Validate & export all formats
  python scripts/export_presets.py --plot vocal_news_clarity
"""

import os
import sys
import glob
import json

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
JSON_DIR = os.path.join(ROOT, "presets", "json")
APO_DIR = os.path.join(ROOT, "presets", "equalizer-apo")
AUTOEQ_DIR = os.path.join(ROOT, "presets", "autoeq-graphiceq")
CSV_DIR = os.path.join(ROOT, "presets", "csv")

ISO_32_BANDS_HZ = [
    20, 25, 31.5, 40, 50, 63, 80, 100,
    125, 160, 200, 250, 315, 400, 500, 630,
    800, 1000, 1250, 1600, 2000, 2500, 3150, 4000,
    5000, 6300, 8000, 10000, 12500, 16000, 18000, 20000,
]


def fmt_freq(f: float) -> str:
    return str(int(f)) if float(f).is_integer() else f"{f:.1f}"


def validate_preset(p: dict, fname: str) -> None:
    req = ("id", "name", "category", "description", "preamp_db", "frequencies_hz", "gains_db")
    for k in req:
        assert k in p, f"{fname}: missing required field '{k}'"
    freqs = p["frequencies_hz"]
    gains = p["gains_db"]
    assert len(freqs) == 32 and len(gains) == 32, f"{fname}: must have exactly 32 bands"
    assert freqs == ISO_32_BANDS_HZ, f"{fname}: frequencies_hz does not match ISO_32_BANDS_HZ"
    for g in gains:
        assert -12.0 <= float(g) <= 12.0, f"{fname}: gain {g} outside [-12.0, +12.0] dB"
    max_boost = max(0.0, max(float(g) for g in gains))
    preamp = float(p["preamp_db"])
    assert preamp <= 0.0, f"{fname}: preamp_db must be <= 0.0 dB"
    assert preamp <= round(-max_boost + 0.05, 2), (
        f"{fname}: digital clipping risk! max_boost=+{max_boost:.1f} dB requires preamp_db <= -{max_boost:.1f} dB (got {preamp:.1f} dB)"
    )


def export_all() -> int:
    for d in (APO_DIR, AUTOEQ_DIR, CSV_DIR):
        os.makedirs(d, exist_ok=True)
    files = sorted(glob.glob(os.path.join(JSON_DIR, "*.json")))
    assert files, f"No JSON presets found in {JSON_DIR}"
    for fp in files:
        fname = os.path.basename(fp)
        p = json.load(open(fp, "r", encoding="utf-8"))
        validate_preset(p, fname)
        pid = p["id"]
        pairs = "; ".join(f"{fmt_freq(f)} {float(g):.1f}" for f, g in zip(p["frequencies_hz"], p["gains_db"]))

        # 1. EqualizerAPO (.txt)
        apo_txt = (
            f"# {p['name']} ({pid})\n"
            f"# Category: {p['category']} | Target: {p.get('target_use', 'General')}\n"
            f"# {p['description']}\n"
            f"# Source: https://github.com/fm-radio-hifi/iso-32band-eq-presets (MIT)\n"
            f"Preamp: {float(p['preamp_db']):.1f} dB\n"
            f"GraphicEQ: {pairs}\n"
        )
        with open(os.path.join(APO_DIR, f"{pid}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(apo_txt)

        # 2. AutoEQ single-line GraphicEQ (.txt)
        with open(os.path.join(AUTOEQ_DIR, f"{pid}.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f"GraphicEQ: {pairs}\n")

        # 3. CSV (.csv)
        csv_lines = ["frequency_hz,gain_db"] + [
            f"{fmt_freq(f)},{float(g):.1f}" for f, g in zip(p["frequencies_hz"], p["gains_db"])
        ]
        with open(os.path.join(CSV_DIR, f"{pid}.csv"), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(csv_lines) + "\n")
    return len(files)


def plot_ascii(preset_id: str) -> None:
    fp = os.path.join(JSON_DIR, f"{preset_id}.json")
    if not os.path.exists(fp):
        raise SystemExit(f"Preset not found: {fp}")
    p = json.load(open(fp, "r", encoding="utf-8"))
    print(f"\n=== {p['name']} (Preamp: {p['preamp_db']:+.1f} dB) ===")
    print(p["description"])
    print("-" * 64)
    for f, g in zip(p["frequencies_hz"], p["gains_db"]):
        lbl = f"{f/1000:.1f}k" if f >= 1000 else f"{fmt_freq(f)}Hz"
        pos = int(round((g + 6.0) * 3))
        pos = max(0, min(36, pos))
        bar = [" "] * 37
        bar[18] = "|"
        if g > 0:
            for i in range(19, pos + 1):
                bar[i] = "#"
        elif g < 0:
            for i in range(pos, 18):
                bar[i] = "-"
        else:
            bar[18] = "+"
        print(f"{lbl:>7} | {''.join(bar)} | {g:+5.1f} dB")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--plot":
        plot_ascii(sys.argv[2])
    else:
        n = export_all()
        print(f"[PASS] Validated & exported {n} ISO 32-band EQ presets -> EqualizerAPO, AutoEQ GraphicEQ & CSV.")
