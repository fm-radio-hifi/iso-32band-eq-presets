"""Typed data models and schema validation for ISO 32-band EQ presets."""

from __future__ import annotations

import json
import logging
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Final

logger: Final[logging.Logger] = logging.getLogger(__name__)

ISO_32_BANDS_HZ: Final[tuple[float, ...]] = (
    20.0,
    25.0,
    31.5,
    40.0,
    50.0,
    63.0,
    80.0,
    100.0,
    125.0,
    160.0,
    200.0,
    250.0,
    315.0,
    400.0,
    500.0,
    630.0,
    800.0,
    1000.0,
    1250.0,
    1600.0,
    2000.0,
    2500.0,
    3150.0,
    4000.0,
    5000.0,
    6300.0,
    8000.0,
    10000.0,
    12500.0,
    16000.0,
    18000.0,
    20000.0,
)

BAND_COUNT: Final[int] = len(ISO_32_BANDS_HZ)
MIN_GAIN_DB: Final[float] = -12.0
MAX_GAIN_DB: Final[float] = 12.0
MIN_PREAMP_DB: Final[float] = -12.0
MAX_PREAMP_DB: Final[float] = 0.0
BOOST_HEADROOM_MARGIN_DB: Final[float] = 0.2
FLOAT_TOLERANCE: Final[float] = 1e-6

MIN_NAME_LENGTH: Final[int] = 2
MAX_NAME_LENGTH: Final[int] = 64
MIN_DESCRIPTION_LENGTH: Final[int] = 16
MAX_DESCRIPTION_LENGTH: Final[int] = 280
PRESET_ID_PATTERN: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9_]+$")

REQUIRED_FIELDS: Final[tuple[str, ...]] = (
    "id",
    "name",
    "category",
    "description",
    "preamp_db",
    "frequencies_hz",
    "gains_db",
)


class PresetCategory(str, Enum):
    """Canonical listening category defined by schema/eq-preset.schema.json."""

    REFERENCE = "reference"
    MUSIC = "music"
    SPEECH_RADIO = "speech_radio"
    ENVIRONMENT = "environment"
    HARDWARE_CLASS = "hardware_class"


class PresetValidationError(ValueError):
    """Raised when an EQ preset fails structural, type, or acoustic headroom validation."""

    def __init__(self, source: str, errors: Sequence[str]) -> None:
        self.source: str = source
        self.errors: tuple[str, ...] = tuple(errors)
        joined: str = "; ".join(self.errors)
        super().__init__(f"{source}: {joined}")


def _coerce_finite_float(value: Any, field_name: str, errors: list[str]) -> float | None:
    """Convert a JSON number into a finite float while rejecting booleans and strings."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        errors.append(f"field '{field_name}' must be a finite number, got {type(value).__name__}")
        return None
    numeric: float = float(value)
    if not math.isfinite(numeric):
        errors.append(f"field '{field_name}' must be finite, got {value!r}")
        return None
    return numeric


def _coerce_float_tuple(
    raw: Any,
    field_name: str,
    errors: list[str],
) -> tuple[float, ...]:
    """Validate and coerce a JSON array of numbers into an immutable tuple of finite floats."""
    if not isinstance(raw, list):
        errors.append(f"field '{field_name}' must be a list of numbers, got {type(raw).__name__}")
        return ()
    result: list[float] = []
    for idx, item in enumerate(raw):
        parsed: float | None = _coerce_finite_float(item, f"{field_name}[{idx}]", errors)
        if parsed is not None:
            result.append(parsed)
    return tuple(result)


@dataclass(frozen=True, slots=True)
class EqPreset:
    """Immutable, self-validating ISO 32-band 1/3-octave Graphic EQ preset."""

    id: str
    name: str
    category: PresetCategory
    description: str
    preamp_db: float
    frequencies_hz: tuple[float, ...]
    gains_db: tuple[float, ...]
    target_use: str = "General"

    def __post_init__(self) -> None:
        errors: list[str] = []

        if not isinstance(self.id, str) or not PRESET_ID_PATTERN.fullmatch(self.id):
            errors.append(f"id must match {PRESET_ID_PATTERN.pattern!r}, got {self.id!r}")

        if not isinstance(self.name, str) or not (
            MIN_NAME_LENGTH <= len(self.name) <= MAX_NAME_LENGTH
        ):
            errors.append(
                f"name length must be between {MIN_NAME_LENGTH} and {MAX_NAME_LENGTH} characters"
            )

        if not isinstance(self.category, PresetCategory):
            errors.append(f"category must be a PresetCategory, got {self.category!r}")

        if not isinstance(self.description, str) or not (
            MIN_DESCRIPTION_LENGTH <= len(self.description) <= MAX_DESCRIPTION_LENGTH
        ):
            errors.append(
                "description length must be between "
                f"{MIN_DESCRIPTION_LENGTH} and {MAX_DESCRIPTION_LENGTH} characters"
            )

        if not isinstance(self.target_use, str) or not self.target_use.strip():
            errors.append("target_use must be a non-empty string")

        if (
            isinstance(self.preamp_db, bool)
            or not isinstance(self.preamp_db, (int, float))
            or not math.isfinite(self.preamp_db)
        ):
            errors.append(f"preamp_db must be a finite number, got {self.preamp_db!r}")
        elif not (MIN_PREAMP_DB - FLOAT_TOLERANCE <= self.preamp_db <= MAX_PREAMP_DB + FLOAT_TOLERANCE):
            errors.append(
                f"preamp_db must be within [{MIN_PREAMP_DB:.1f}, {MAX_PREAMP_DB:.1f}] dB, "
                f"got {self.preamp_db:.2f} dB"
            )

        if len(self.frequencies_hz) != BAND_COUNT:
            errors.append(
                f"frequencies_hz must have exactly {BAND_COUNT} bands, "
                f"got {len(self.frequencies_hz)}"
            )
        elif any(
            not math.isfinite(actual) or not math.isclose(actual, expected, abs_tol=FLOAT_TOLERANCE)
            for actual, expected in zip(self.frequencies_hz, ISO_32_BANDS_HZ, strict=True)
        ):
            errors.append("frequencies_hz does not match the IEC 61260 ISO_32_BANDS_HZ grid")

        if len(self.gains_db) != BAND_COUNT:
            errors.append(
                f"gains_db must have exactly {BAND_COUNT} bands, got {len(self.gains_db)}"
            )
        else:
            invalid_gains: list[str] = []
            for idx, gain in enumerate(self.gains_db):
                if (
                    isinstance(gain, bool)
                    or not isinstance(gain, (int, float))
                    or not math.isfinite(gain)
                ):
                    invalid_gains.append(f"band {idx} ({gain!r} is not finite)")
                elif not (MIN_GAIN_DB - FLOAT_TOLERANCE <= gain <= MAX_GAIN_DB + FLOAT_TOLERANCE):
                    invalid_gains.append(f"band {idx} ({gain:+.2f} dB)")
            if invalid_gains:
                errors.append(
                    f"gains_db outside [{MIN_GAIN_DB:.1f}, +{MAX_GAIN_DB:.1f}] dB: "
                    + ", ".join(invalid_gains)
                )
            elif isinstance(self.preamp_db, (int, float)) and not isinstance(self.preamp_db, bool) and math.isfinite(self.preamp_db):
                max_boost: float = max(0.0, max(self.gains_db))
                required_preamp: float = (
                    -max_boost - BOOST_HEADROOM_MARGIN_DB if max_boost > FLOAT_TOLERANCE else 0.0
                )
                if self.preamp_db > required_preamp + FLOAT_TOLERANCE:
                    errors.append(
                        f"digital clipping risk: max_boost=+{max_boost:.1f} dB requires "
                        f"preamp_db <= {required_preamp:.1f} dB (got {self.preamp_db:.1f} dB)"
                    )

        if errors:
            source_label: str = self.id if isinstance(self.id, str) and self.id else "<EqPreset>"
            raise PresetValidationError(source_label, errors)

    @property
    def max_boost_db(self) -> float:
        """Maximum positive band gain in decibels (0.0 if all bands are flat or cut)."""
        return max(0.0, max(self.gains_db))

    @property
    def headroom_margin_db(self) -> float:
        """Additional safety headroom in decibels beyond full boost compensation."""
        return round(-self.max_boost_db - self.preamp_db, 2)

    @classmethod
    def from_mapping(
        cls,
        payload: Mapping[str, Any],
        *,
        source: str = "<memory>",
    ) -> EqPreset:
        """Parse and validate a JSON object mapping into an immutable EqPreset."""
        if not isinstance(payload, Mapping):
            raise PresetValidationError(
                source,
                [f"preset payload must be a JSON object, got {type(payload).__name__}"],
            )

        errors: list[str] = []
        missing: list[str] = [field for field in REQUIRED_FIELDS if field not in payload]
        if missing:
            errors.append(f"missing required field(s): {', '.join(missing)}")
            raise PresetValidationError(source, errors)

        raw_id: Any = payload["id"]
        raw_name: Any = payload["name"]
        raw_category: Any = payload["category"]
        raw_description: Any = payload["description"]
        raw_target_use: Any = payload.get("target_use", "General")

        if not isinstance(raw_id, str):
            errors.append(f"field 'id' must be a string, got {type(raw_id).__name__}")
        if not isinstance(raw_name, str):
            errors.append(f"field 'name' must be a string, got {type(raw_name).__name__}")
        if not isinstance(raw_description, str):
            errors.append(
                f"field 'description' must be a string, got {type(raw_description).__name__}"
            )
        if not isinstance(raw_target_use, str):
            errors.append(
                f"field 'target_use' must be a string, got {type(raw_target_use).__name__}"
            )

        category: PresetCategory | None = None
        if not isinstance(raw_category, str):
            errors.append(f"field 'category' must be a string, got {type(raw_category).__name__}")
        else:
            try:
                category = PresetCategory(raw_category)
            except ValueError:
                allowed: str = ", ".join(item.value for item in PresetCategory)
                errors.append(
                    f"field 'category' must be one of [{allowed}], got {raw_category!r}"
                )

        preamp_db: float | None = _coerce_finite_float(payload["preamp_db"], "preamp_db", errors)
        frequencies_hz: tuple[float, ...] = _coerce_float_tuple(
            payload["frequencies_hz"],
            "frequencies_hz",
            errors,
        )
        gains_db: tuple[float, ...] = _coerce_float_tuple(
            payload["gains_db"],
            "gains_db",
            errors,
        )

        if errors or category is None or preamp_db is None:
            raise PresetValidationError(source, errors)

        try:
            return cls(
                id=raw_id,
                name=raw_name,
                category=category,
                description=raw_description,
                preamp_db=preamp_db,
                frequencies_hz=frequencies_hz,
                gains_db=gains_db,
                target_use=raw_target_use,
            )
        except PresetValidationError as exc:
            raise PresetValidationError(source, exc.errors) from None

    @classmethod
    def from_json_file(cls, path: Path) -> EqPreset:
        """Read, parse, and validate a canonical JSON preset file from disk."""
        resolved: Path = path.resolve()
        try:
            raw_text: str = resolved.read_text(encoding="utf-8")
        except OSError as exc:
            raise PresetValidationError(path.name, [f"unable to read file: {exc}"]) from exc

        try:
            payload: Any = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise PresetValidationError(
                path.name,
                [f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"],
            ) from exc

        preset: EqPreset = cls.from_mapping(payload, source=path.name)
        if preset.id != path.stem:
            raise PresetValidationError(
                path.name,
                [f"preset id {preset.id!r} must match filename stem {path.stem!r}"],
            )
        return preset


def load_presets(json_dir: Path) -> tuple[EqPreset, ...]:
    """Load and validate every canonical JSON preset file in json_dir."""
    if not json_dir.is_dir():
        raise FileNotFoundError(f"Preset JSON directory does not exist: {json_dir}")

    json_files: list[Path] = sorted(json_dir.glob("*.json"))
    if not json_files:
        raise FileNotFoundError(f"No JSON preset files found in: {json_dir}")

    presets: list[EqPreset] = []
    validation_failures: list[PresetValidationError] = []

    for preset_path in json_files:
        try:
            preset: EqPreset = EqPreset.from_json_file(preset_path)
            presets.append(preset)
            logger.debug(
                "Validated preset '%s' (max_boost=%+.1f dB, preamp=%+.1f dB)",
                preset.id,
                preset.max_boost_db,
                preset.preamp_db,
            )
        except PresetValidationError as exc:
            validation_failures.append(exc)

    if validation_failures:
        combined: list[str] = [str(err) for err in validation_failures]
        raise PresetValidationError(str(json_dir), combined)

    return tuple(presets)
