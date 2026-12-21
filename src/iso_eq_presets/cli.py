"""Command-line interface for validating, exporting, listing, and plotting ISO 32-band EQ presets."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from iso_eq_presets import __version__
from iso_eq_presets.exporters import (
    ExportSummary,
    export_all_presets,
    format_preset_table,
    render_ascii_curve,
)
from iso_eq_presets.models import EqPreset, PresetValidationError, load_presets

logger: Final[logging.Logger] = logging.getLogger(__name__)

EXIT_OK: Final[int] = 0
EXIT_ERROR: Final[int] = 1


def discover_presets_root() -> Path:
    """Locate the default 'presets' directory from a repo checkout or the current directory."""
    repo_candidate: Path = Path(__file__).resolve().parents[2] / "presets"
    if (repo_candidate / "json").is_dir():
        return repo_candidate
    return Path.cwd() / "presets"


def _configure_logging(verbose: bool, quiet: bool) -> None:
    """Configure stderr logging based on CLI verbosity flags."""
    level: int = logging.INFO
    if quiet:
        level = logging.ERROR
    elif verbose:
        level = logging.DEBUG
    logging.basicConfig(
        level=level,
        format="%(levelname)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )


def _add_shared_path_options(parser: argparse.ArgumentParser) -> None:
    """Attach common presets-directory arguments to a subparser without clobbering parent flags."""
    parser.add_argument(
        "--presets-dir",
        type=Path,
        default=argparse.SUPPRESS,
        help="Directory containing canonical JSON preset files (defaults to <repo>/presets/json).",
    )


def build_parser() -> argparse.ArgumentParser:
    """Construct the self-documenting argparse CLI parser."""
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="iso-eq-presets",
        description=(
            "Validate, export, and visualize headroom-safe ISO 32-band (20 Hz - 20 kHz) "
            "Graphic EQ presets."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug diagnostic logging to stderr.",
    )
    verbosity.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress informational logs and show only errors.",
    )
    parser.add_argument(
        "--presets-dir",
        type=Path,
        default=None,
        help="Directory containing canonical JSON preset files (defaults to <repo>/presets/json).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Root directory where exported format subdirectories are written (defaults to <repo>/presets).",
    )
    parser.add_argument(
        "--plot",
        metavar="PRESET_ID",
        default=None,
        help="Shortcut for 'plot PRESET_ID' (renders the ASCII curve to stdout).",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate all canonical JSON presets without modifying exported files.",
    )
    _add_shared_path_options(validate_parser)

    export_parser = subparsers.add_parser(
        "export",
        help="Validate all JSON presets and regenerate EqualizerAPO, AutoEQ, EasyEffects, and CSV files.",
    )
    _add_shared_path_options(export_parser)
    export_parser.add_argument(
        "--output-dir",
        type=Path,
        default=argparse.SUPPRESS,
        help="Root directory for generated format folders (defaults to parent of --presets-dir).",
    )

    list_parser = subparsers.add_parser(
        "list",
        help="List all validated preset IDs, categories, and preamp headroom values.",
    )
    _add_shared_path_options(list_parser)

    plot_parser = subparsers.add_parser(
        "plot",
        help="Render an ASCII frequency-response curve for a single preset ID.",
    )
    plot_parser.add_argument(
        "preset_id",
        help="Canonical preset ID (filename stem without .json), e.g. vocal_news_clarity.",
    )
    _add_shared_path_options(plot_parser)

    return parser


def _resolve_paths(args: argparse.Namespace) -> tuple[Path, Path]:
    """Resolve canonical JSON input directory and multi-format export root."""
    default_root: Path = discover_presets_root()
    json_dir: Path = args.presets_dir if args.presets_dir is not None else default_root / "json"
    output_dir: Path = (
        args.output_dir
        if getattr(args, "output_dir", None) is not None
        else (json_dir.parent if args.presets_dir is not None else default_root)
    )
    return json_dir, output_dir


def _run_validate(json_dir: Path) -> int:
    presets: tuple[EqPreset, ...] = load_presets(json_dir)
    logger.info("Validated %d ISO 32-band EQ presets in %s.", len(presets), json_dir)
    return EXIT_OK


def _run_export(json_dir: Path, output_dir: Path) -> int:
    presets: tuple[EqPreset, ...] = load_presets(json_dir)
    summary: ExportSummary = export_all_presets(presets, output_dir)
    logger.info(
        "Validated & exported %d ISO 32-band EQ presets -> EqualizerAPO, AutoEQ, EasyEffects & CSV (%s).",
        summary.preset_count,
        output_dir,
    )
    return EXIT_OK


def _run_list(json_dir: Path) -> int:
    presets: tuple[EqPreset, ...] = load_presets(json_dir)
    sys.stdout.write(format_preset_table(presets))
    return EXIT_OK


def _run_plot(json_dir: Path, preset_id: str) -> int:
    preset_path: Path = json_dir / f"{preset_id}.json"
    if not preset_path.is_file():
        logger.error("Preset not found: %s", preset_path)
        return EXIT_ERROR
    preset: EqPreset = EqPreset.from_json_file(preset_path)
    sys.stdout.write(render_ascii_curve(preset))
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning a POSIX process exit status."""
    parser: argparse.ArgumentParser = build_parser()
    args: argparse.Namespace = parser.parse_args(argv)
    _configure_logging(verbose=bool(args.verbose), quiet=bool(args.quiet))

    json_dir, output_dir = _resolve_paths(args)

    try:
        if args.plot is not None:
            return _run_plot(json_dir, str(args.plot))
        if args.command == "validate":
            return _run_validate(json_dir)
        if args.command == "list":
            return _run_list(json_dir)
        if args.command == "plot":
            return _run_plot(json_dir, str(args.preset_id))
        return _run_export(json_dir, output_dir)
    except (PresetValidationError, FileNotFoundError, OSError) as exc:
        logger.error("%s", exc)
        return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
