"""CLI entry point (no PySide6 import)."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from ..config.settings import Settings
from ..infrastructure.logging_config import setup_logging
from ..versioning.metadata import get_version
from .batch_command import run_batch_validate
from .mapping_config import load_field_mapping

logger = logging.getLogger(__name__)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pynpi-batch",
        description="Validate provider CSV/Excel files against the NPPES NPI Registry (no GUI).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {get_version()}",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    validate = sub.add_parser(
        "validate",
        help="Read a file, validate each row, write Summary / Needs attention / Mismatch detail",
    )
    validate.add_argument(
        "-i",
        "--input",
        type=Path,
        required=True,
        help="Input CSV or Excel path",
    )
    validate.add_argument(
        "-o",
        "--output",
        type=Path,
        required=True,
        help="Output path (.xlsx enrollment workbook or .csv summary)",
    )
    validate.add_argument(
        "-m",
        "--mapping",
        type=Path,
        default=None,
        help="JSON mapping: canonical field -> column name (default: 1:1 names)",
    )
    validate.add_argument(
        "--input-sheet",
        default=None,
        metavar="NAME",
        help="Excel sheet to read (default: first sheet)",
    )
    validate.add_argument(
        "--no-mismatch-detail",
        action="store_true",
        help="Omit Mismatch detail sheet (Excel only)",
    )
    validate.add_argument(
        "--no-freeze-header",
        action="store_true",
        help="Do not freeze the header row (Excel only)",
    )
    validate.add_argument(
        "--fail-on",
        choices=("never", "error", "any"),
        default="never",
        help="Exit 2 after a successful run if rows violate policy (default: never)",
    )
    validate.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    validate.add_argument(
        "--log-file",
        default=None,
        help="Optional log file path (default: log to console only)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for console script."""
    args = _build_parser().parse_args(argv)

    setup_logging(
        log_level=args.log_level,
        log_file=args.log_file,
    )

    try:
        field_mapping = load_field_mapping(args.mapping)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        logger.error("Invalid mapping: %s", e)
        return 1

    settings = Settings.default()
    settings.log_level = args.log_level
    if args.log_file:
        settings.log_file = args.log_file

    try:
        run, policy_exit = run_batch_validate(
            settings,
            input_path=args.input,
            output_path=args.output,
            field_mapping=field_mapping,
            excel_sheet_name=args.input_sheet,
            include_mismatch_detail=not args.no_mismatch_detail,
            freeze_header_row=not args.no_freeze_header,
            fail_on=args.fail_on,
        )
    except FileNotFoundError as e:
        logger.error("%s", e)
        return 1
    except ValueError as e:
        logger.error("%s", e)
        return 1
    except Exception:
        logger.exception("Batch validation failed")
        return 1

    counts = run.status_counts
    print(
        "Done. Wrote",
        run.output_path,
        "| rows:",
        len(run.results),
        "| by status:",
        ", ".join(f"{k}={v}" for k, v in sorted(counts.items())),
        file=sys.stderr,
    )
    return policy_exit
