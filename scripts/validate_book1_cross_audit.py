"""Genera la auditoría cruzada HIR↔PUA↔PUV del Libro I (sin API ni coste).

Uso:
    uv run python scripts/validate_book1_cross_audit.py
    uv run python scripts/validate_book1_cross_audit.py \
        --output manifests/audits/book-01-hir-pua-puv-cross-audit.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.validation.cross_audit import build_cross_audit  # noqa: E402

DEFAULT_OUTPUT = "manifests/audits/book-01-hir-pua-puv-cross-audit.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument(
        "--output",
        default=None,
        help=f"Ruta de salida relativa a la raíz (por defecto: {DEFAULT_OUTPUT} para el Libro I).",
    )
    args = parser.parse_args()
    if args.output is None:
        args.output = (
            f"manifests/audits/book-{args.book:02d}-hir-pua-puv-cross-audit.json"
        )
    report = build_cross_audit(ROOT, book=args.book)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    counts = report["case_type_counts"]
    coverage = report["coverage"]
    print(f"Informe escrito en {output}")
    print(
        "Casos: "
        + ", ".join(f"{key}={value}" for key, value in counts.items() if value)
    )
    print(
        f"Total {coverage['cases_total']} · PUV activo {coverage['puv_mapped_cases']} "
        f"(ambos lados {coverage['puv_both_sides_cases']}, HIR {coverage['puv_hir_side_only_cases']}, "
        f"PUA {coverage['puv_pua_side_only_cases']}) · "
        f"pendientes candidatos {coverage['pending_puv_candidate_cases']} · "
        f"no reportadas {coverage['unreported_variant_cases']} · "
        f"mecánicas {coverage['mechanical_cases']}"
    )
    print(
        f"Ruido ignorado: marcadores romanos HIR {report['noise_ignored']['hir_roman_marker_tokens']}, "
        f"PUA {report['noise_ignored']['pua_roman_marker_tokens']}; "
        f"letras de nota PUA {report['noise_ignored']['pua_footnote_letter_tokens']}; "
        f"encabezados corridos PUA {report['noise_ignored']['pua_running_header_lines']}"
    )


if __name__ == "__main__":
    main()
