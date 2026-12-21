"""Deterministic format exporters and terminal ASCII visualizer for EqPreset objects."""

from __future__ import annotations

import csv
import io
import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from iso_eq_presets.models import EqPreset

logger: Final[logging.Logger] = logging.getLogger(__name__)

SOURCE_REPO_URL: Final[str] = "https://github.com/fm-radio-hifi/iso-32band-eq-presets"
EASY_EFFECTS_Q: Final[float] = 4.36
EASY_EFFECTS_WIDTH: Final[float] = 4.0
EASY_EFFECTS_FILTER_MODE: Final[str] = "RLC (BT)"
EASY_EFFECTS_FILTER_SLOPE: Final[str] = "x1"
EASY_EFFECTS_FILTER_TYPE: Final[str] = "Bell"
EASY_EFFECTS_EQ_MODE: Final[str] = "IIR"

ASCII_HALF_WIDTH: Final[int] = 18
ASCII_FULL_WIDTH: Final[int] = ASCII_HALF_WIDTH * 2 + 1
ASCII_MAX_DISPLAY_DB: Final[float] = 6.0
ASCII_CHARS_PER_DB: Final[float] = ASCII_HALF_WIDTH / ASCII_MAX_DISPLAY_DB
ASCII_DIVIDER_WIDTH: Final[int] = 64


@dataclass(frozen=True, slots=True)
class ExportSummary:
    """Result summary produced by export_all_presets."""

    preset_count: int
    equalizer_apo_dir: Path
    autoeq_dir: Path
    easyeffects_dir: Path
    csv_dir: Path


def format_frequency(frequency_hz: float) -> str:
    """Format an ISO center frequency without trailing '.0' for whole Hz values."""
    if frequency_hz.is_integer():
        return str(int(frequency_hz))
    return f"{frequency_hz:.1f}"


def _format_graphiceq_pairs(preset: EqPreset) -> str:
    """Render semicolon-separated 'freq gain' pairs used by EqualizerAPO and AutoEQ."""
    return "; ".join(
        f"{format_frequency(freq)} {gain:.1f}"
        for freq, gain in zip(preset.frequencies_hz, preset.gains_db, strict=True)
    )


def format_equalizer_apo(preset: EqPreset) -> str:
    """Format a preset as a Windows EqualizerAPO / Peace GUI configuration snippet."""
    pairs: str = _format_graphiceq_pairs(preset)
    lines: tuple[str, ...] = (
        f"# {preset.name} ({preset.id})",
        f"# Category: {preset.category.value} | Target: {preset.target_use}",
        f"# {preset.description}",
        f"# Source: {SOURCE_REPO_URL} (MIT)",
        f"Preamp: {preset.preamp_db:.1f} dB",
        f"GraphicEQ: {pairs}",
    )
    return "\n".join(lines) + "\n"


def format_autoeq_graphiceq(preset: EqPreset) -> str:
    """Format a preset as a single-line AutoEQ GraphicEQ file."""
    return f"GraphicEQ: {_format_graphiceq_pairs(preset)}\n"


def format_easyeffects_dict(preset: EqPreset) -> dict[str, Any]:
    """Build a Linux PipeWire EasyEffects 32-band Equalizer JSON payload."""
    bands: dict[str, dict[str, Any]] = {}
    for idx, (freq, gain) in enumerate(zip(preset.frequencies_hz, preset.gains_db, strict=True)):
        bands[f"band{idx}"] = {
            "frequency": float(freq),
            "gain": round(gain, 1),
            "mode": EASY_EFFECTS_FILTER_MODE,
            "mute": False,
            "q": EASY_EFFECTS_Q,
            "slope": EASY_EFFECTS_FILTER_SLOPE,
            "solo": False,
            "type": EASY_EFFECTS_FILTER_TYPE,
            "width": EASY_EFFECTS_WIDTH,
        }

    return {
        "output": {
            "blocklist": [],
            "equalizer#0": {
                "balance": 0.0,
                "bypass": False,
                "input-gain": round(preset.preamp_db, 1),
                "left": bands,
                "mode": EASY_EFFECTS_EQ_MODE,
                "num-bands": len(preset.frequencies_hz),
                "output-gain": 0.0,
                "pitch-left": 0.0,
                "pitch-right": 0.0,
                "right": {band_key: dict(band_cfg) for band_key, band_cfg in bands.items()},
                "split-channels": False,
            },
            "plugins_order": ["equalizer#0"],
        }
    }


def format_csv(preset: EqPreset) -> str:
    """Format a preset as a two-column RFC 4180 CSV document."""
    buffer: io.StringIO = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(("frequency_hz", "gain_db"))
    for freq, gain in zip(preset.frequencies_hz, preset.gains_db, strict=True):
        writer.writerow((format_frequency(freq), f"{gain:.1f}"))
    return buffer.getvalue()


def export_all_presets(presets: Sequence[EqPreset], output_root: Path) -> ExportSummary:
    """Write validated presets to EqualizerAPO, AutoEQ, EasyEffects, and CSV directories."""
    apo_dir: Path = output_root / "equalizer-apo"
    autoeq_dir: Path = output_root / "autoeq-graphiceq"
    easyeffects_dir: Path = output_root / "easyeffects"
    csv_dir: Path = output_root / "csv"

    for directory in (apo_dir, autoeq_dir, easyeffects_dir, csv_dir):
        directory.mkdir(parents=True, exist_ok=True)

    for preset in presets:
        apo_path: Path = apo_dir / f"{preset.id}.txt"
        apo_path.write_text(format_equalizer_apo(preset), encoding="utf-8", newline="\n")

        autoeq_path: Path = autoeq_dir / f"{preset.id}.txt"
        autoeq_path.write_text(format_autoeq_graphiceq(preset), encoding="utf-8", newline="\n")

        easyeffects_path: Path = easyeffects_dir / f"{preset.id}.json"
        easyeffects_json: str = json.dumps(format_easyeffects_dict(preset), indent=2) + "\n"
        easyeffects_path.write_text(easyeffects_json, encoding="utf-8", newline="\n")

        csv_path: Path = csv_dir / f"{preset.id}.csv"
        csv_path.write_text(format_csv(preset), encoding="utf-8", newline="\n")

        logger.debug("Exported '%s' to 4 target formats under %s", preset.id, output_root)

    return ExportSummary(
        preset_count=len(presets),
        equalizer_apo_dir=apo_dir,
        autoeq_dir=autoeq_dir,
        easyeffects_dir=easyeffects_dir,
        csv_dir=csv_dir,
    )


def render_ascii_curve(preset: EqPreset) -> str:
    """Render an ASCII frequency-response curve without performing console I/O."""
    lines: list[str] = [
        f"=== {preset.name} (Preamp: {preset.preamp_db:+.1f} dB) ===",
        preset.description,
        "-" * ASCII_DIVIDER_WIDTH,
    ]
    for freq, gain in zip(preset.frequencies_hz, preset.gains_db, strict=True):
        label: str = f"{freq / 1000.0:.1f}k" if freq >= 1000.0 else f"{format_frequency(freq)}Hz"
        raw_pos: int = int(round((gain + ASCII_MAX_DISPLAY_DB) * ASCII_CHARS_PER_DB))
        clamped_pos: int = max(0, min(ASCII_FULL_WIDTH - 1, raw_pos))
        bar: list[str] = [" "] * ASCII_FULL_WIDTH
        bar[ASCII_HALF_WIDTH] = "|"
        if gain > 0.0:
            for idx in range(ASCII_HALF_WIDTH + 1, clamped_pos + 1):
                bar[idx] = "#"
            if raw_pos > ASCII_FULL_WIDTH - 1:
                bar[-1] = ">"
        elif gain < 0.0:
            for idx in range(clamped_pos, ASCII_HALF_WIDTH):
                bar[idx] = "-"
            if raw_pos < 0:
                bar[0] = "<"
        else:
            bar[ASCII_HALF_WIDTH] = "+"
        lines.append(f"{label:>7} | {''.join(bar)} | {gain:+5.1f} dB")

    return "\n".join(lines) + "\n"


def format_preset_table(presets: Sequence[EqPreset]) -> str:
    """Format a compact aligned summary table of presets for CLI listing."""
    id_width: int = max((len(p.id) for p in presets), default=9)
    cat_width: int = max((len(p.category.value) for p in presets), default=8)
    header: str = f"{'PRESET ID':<{id_width}}  {'CATEGORY':<{cat_width}}  {'PREAMP':>8}  NAME"
    divider: str = "-" * len(header)
    rows: list[str] = [header, divider]
    for preset in presets:
        rows.append(
            f"{preset.id:<{id_width}}  {preset.category.value:<{cat_width}}  "
            f"{preset.preamp_db:+6.1f}dB  {preset.name}"
        )
    return "\n".join(rows) + "\n"
