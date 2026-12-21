"""Unit tests for the iso_eq_presets package (stdlib unittest, zero third-party deps)."""

from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final[Path] = Path(__file__).resolve().parent.parent
SRC_DIR: Final[Path] = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from iso_eq_presets.cli import EXIT_ERROR, EXIT_OK, main  # noqa: E402
from iso_eq_presets.exporters import (  # noqa: E402
    export_all_presets,
    format_autoeq_graphiceq,
    format_csv,
    format_easyeffects_dict,
    format_equalizer_apo,
    format_preset_table,
    render_ascii_curve,
)
from iso_eq_presets.models import (  # noqa: E402
    BAND_COUNT,
    ISO_32_BANDS_HZ,
    EqPreset,
    PresetCategory,
    PresetValidationError,
    load_presets,
)

JSON_PRESETS_DIR: Final[Path] = REPO_ROOT / "presets" / "json"


def _make_valid_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid canonical preset dictionary for validation tests."""
    gains: list[float] = [0.0] * BAND_COUNT
    gains[10] = 2.0
    payload: dict[str, Any] = {
        "id": "unit_test_curve",
        "name": "Unit Test Curve",
        "category": PresetCategory.REFERENCE.value,
        "target_use": "Automated test harness",
        "description": "Balanced reference curve created specifically for automated unit tests.",
        "preamp_db": -2.2,
        "frequencies_hz": list(ISO_32_BANDS_HZ),
        "gains_db": gains,
    }
    payload.update(overrides)
    return payload


class TestPresetModels(unittest.TestCase):
    """Validate EqPreset dataclass invariants and repository preset integrity."""

    def test_all_repository_presets_are_valid(self) -> None:
        presets: tuple[EqPreset, ...] = load_presets(JSON_PRESETS_DIR)
        self.assertEqual(len(presets), 16)
        for preset in presets:
            self.assertEqual(len(preset.frequencies_hz), BAND_COUNT)
            self.assertEqual(len(preset.gains_db), BAND_COUNT)
            self.assertLessEqual(preset.preamp_db, 0.0)
            if preset.max_boost_db > 0.0:
                self.assertGreaterEqual(preset.headroom_margin_db, 0.2)

    def test_rejects_clipping_preamp(self) -> None:
        payload = _make_valid_payload(preamp_db=-1.0)
        with self.assertRaises(PresetValidationError) as ctx:
            EqPreset.from_mapping(payload, source="clipping.json")
        self.assertIn("digital clipping risk", str(ctx.exception))

    def test_rejects_positive_preamp(self) -> None:
        payload = _make_valid_payload(gains_db=[0.0] * BAND_COUNT, preamp_db=0.5)
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(payload, source="positive_preamp.json")

    def test_rejects_wrong_frequency_grid(self) -> None:
        bad_freqs = list(ISO_32_BANDS_HZ)
        bad_freqs[0] = 19.0
        payload = _make_valid_payload(frequencies_hz=bad_freqs)
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(payload, source="bad_freq.json")

    def test_rejects_out_of_range_gain(self) -> None:
        bad_gains = [0.0] * BAND_COUNT
        bad_gains[5] = 12.5
        payload = _make_valid_payload(gains_db=bad_gains, preamp_db=-12.0)
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(payload, source="high_gain.json")

    def test_rejects_non_finite_and_boolean_values(self) -> None:
        nan_gains = [0.0] * BAND_COUNT
        nan_gains[3] = float("nan")
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(_make_valid_payload(gains_db=nan_gains))

        bool_gains: list[Any] = [0.0] * BAND_COUNT
        bool_gains[1] = True
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(_make_valid_payload(gains_db=bool_gains))

        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(_make_valid_payload(preamp_db=False))

    def test_rejects_invalid_category_and_slug(self) -> None:
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(_make_valid_payload(category="invalid_cat"))
        with self.assertRaises(PresetValidationError):
            EqPreset.from_mapping(_make_valid_payload(id="Bad-Slug!"))

    def test_rejects_filename_stem_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path: Path = Path(tmp) / "different_name.json"
            bad_path.write_text(json.dumps(_make_valid_payload()), encoding="utf-8")
            with self.assertRaises(PresetValidationError) as ctx:
                EqPreset.from_json_file(bad_path)
            self.assertIn("must match filename stem", str(ctx.exception))


class TestExportersAndCli(unittest.TestCase):
    """Validate deterministic exports, ASCII rendering, and argparse CLI flows."""

    def test_single_preset_formatters(self) -> None:
        preset: EqPreset = EqPreset.from_mapping(_make_valid_payload())

        apo_text: str = format_equalizer_apo(preset)
        self.assertIn("Preamp: -2.2 dB\n", apo_text)
        self.assertIn("GraphicEQ: 20 0.0;", apo_text)

        autoeq_text: str = format_autoeq_graphiceq(preset)
        self.assertTrue(autoeq_text.startswith("GraphicEQ: 20 0.0;"))
        self.assertTrue(autoeq_text.endswith("\n"))

        ee_dict: dict[str, Any] = format_easyeffects_dict(preset)
        eq_node: dict[str, Any] = ee_dict["output"]["equalizer#0"]
        self.assertEqual(eq_node["num-bands"], BAND_COUNT)
        self.assertEqual(eq_node["input-gain"], -2.2)
        self.assertIsNot(eq_node["left"], eq_node["right"])
        self.assertIsNot(eq_node["left"]["band0"], eq_node["right"]["band0"])

        csv_text: str = format_csv(preset)
        rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertEqual(len(rows), BAND_COUNT + 1)
        self.assertEqual(rows[0], ["frequency_hz", "gain_db"])

        ascii_curve: str = render_ascii_curve(preset)
        self.assertIn("Unit Test Curve", ascii_curve)
        self.assertIn("20Hz", ascii_curve)
        self.assertIn("20.0k", ascii_curve)

        table: str = format_preset_table((preset,))
        self.assertIn("unit_test_curve", table)

    def test_export_all_to_temp_directory(self) -> None:
        presets: tuple[EqPreset, ...] = load_presets(JSON_PRESETS_DIR)
        with tempfile.TemporaryDirectory() as tmp:
            out_root: Path = Path(tmp)
            summary = export_all_presets(presets, out_root)
            self.assertEqual(summary.preset_count, 16)
            self.assertEqual(len(list(summary.equalizer_apo_dir.glob("*.txt"))), 16)
            self.assertEqual(len(list(summary.autoeq_dir.glob("*.txt"))), 16)
            self.assertEqual(len(list(summary.easyeffects_dir.glob("*.json"))), 16)
            self.assertEqual(len(list(summary.csv_dir.glob("*.csv"))), 16)

    def test_cli_subcommands_and_legacy_plot_flag(self) -> None:
        self.assertEqual(main(["-q", "validate", "--presets-dir", str(JSON_PRESETS_DIR)]), EXIT_OK)
        self.assertEqual(main(["--presets-dir", str(JSON_PRESETS_DIR), "-q", "validate"]), EXIT_OK)

        with tempfile.TemporaryDirectory() as tmp:
            code: int = main(
                [
                    "-q",
                    "export",
                    "--presets-dir",
                    str(JSON_PRESETS_DIR),
                    "--output-dir",
                    tmp,
                ]
            )
            self.assertEqual(code, EXIT_OK)
            self.assertTrue((Path(tmp) / "easyeffects" / "vocal_news_clarity.json").is_file())

        list_buf = io.StringIO()
        with redirect_stdout(list_buf):
            self.assertEqual(main(["-q", "list", "--presets-dir", str(JSON_PRESETS_DIR)]), EXIT_OK)
        self.assertIn("vocal_news_clarity", list_buf.getvalue())

        plot_buf = io.StringIO()
        with redirect_stdout(plot_buf):
            self.assertEqual(
                main(["-q", "plot", "vocal_news_clarity", "--presets-dir", str(JSON_PRESETS_DIR)]),
                EXIT_OK,
            )
        self.assertIn("Vocal & English Radio Clarity", plot_buf.getvalue())

        legacy_buf = io.StringIO()
        with redirect_stdout(legacy_buf):
            self.assertEqual(
                main(["-q", "--presets-dir", str(JSON_PRESETS_DIR), "--plot", "vocal_news_clarity"]),
                EXIT_OK,
            )
        self.assertIn("Vocal & English Radio Clarity", legacy_buf.getvalue())

        self.assertEqual(
            main(["-q", "plot", "does_not_exist", "--presets-dir", str(JSON_PRESETS_DIR)]),
            EXIT_ERROR,
        )


if __name__ == "__main__":
    unittest.main()
