"""Zero-dependency validator, exporters, and visualizer for ISO 32-band EQ presets."""

from __future__ import annotations

import logging
from typing import Final

from iso_eq_presets.exporters import (
    ExportSummary,
    export_all_presets,
    format_autoeq_graphiceq,
    format_csv,
    format_easyeffects_dict,
    format_equalizer_apo,
    format_frequency,
    format_preset_table,
    render_ascii_curve,
)
from iso_eq_presets.models import (
    BAND_COUNT,
    BOOST_HEADROOM_MARGIN_DB,
    ISO_32_BANDS_HZ,
    MAX_GAIN_DB,
    MAX_PREAMP_DB,
    MIN_GAIN_DB,
    MIN_PREAMP_DB,
    EqPreset,
    PresetCategory,
    PresetValidationError,
    load_presets,
)

__version__: Final[str] = "1.1.0"

logging.getLogger(__name__).addHandler(logging.NullHandler())

__all__: Final[tuple[str, ...]] = (
    "__version__",
    "BAND_COUNT",
    "BOOST_HEADROOM_MARGIN_DB",
    "ISO_32_BANDS_HZ",
    "MAX_GAIN_DB",
    "MAX_PREAMP_DB",
    "MIN_GAIN_DB",
    "MIN_PREAMP_DB",
    "EqPreset",
    "ExportSummary",
    "PresetCategory",
    "PresetValidationError",
    "export_all_presets",
    "format_autoeq_graphiceq",
    "format_csv",
    "format_easyeffects_dict",
    "format_equalizer_apo",
    "format_frequency",
    "format_preset_table",
    "load_presets",
    "render_ascii_curve",
)
