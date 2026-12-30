"""Convierte un run experimental de variantes PUV a los esquemas definitivos.

Lee `data/ocr-experiments/<run-id>/variants/*.json` (salida de la pasada 2) y
escribe en `data/variants/book-01/<run-id>/`:

- `variants.jsonl` (variant.schema.json)
- `attestations.jsonl` (attestation.schema.json)
- `commentaries.jsonl` (commentary.schema.json)
- `pending.jsonl` (entradas sin mapeo seguro de lema a passage_id)
- `manifest.json`

No llama a la API ni modifica los artefactos de origen.

Uso:
    uv run python scripts/convert_puv_variants.py
    uv run python scripts/convert_puv_variants.py \
        --run-id puv-variants-2pass-20261229-03
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.alignment.apparatus import (  # noqa: E402
    discover_run_ids,
    resolve_puv_apparatus,
)
from imitatio.extraction.variants import (  # noqa: E402
    convert_boundary_run,
    convert_experiment_run,
)


def _convert_one(run_id: str, args: argparse.Namespace, output, context) -> dict:
    exp_dir = ROOT / "data" / "ocr-experiments" / run_id
    if (exp_dir / "boundary_units.json").is_file():
        return convert_boundary_run(
            ROOT,
            run_id,
            output_dir=output,
            ocr_run=args.ocr_run,
            mapping_threshold=args.mapping_threshold,
            apparatus_context=context,
            book=args.book,
        )
    return convert_experiment_run(
        ROOT,
        run_id,
        output_dir=output,
        ocr_run=args.ocr_run,
        mapping_threshold=args.mapping_threshold,
        apparatus_context=context,
        book=args.book,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=1, help="Libro 1-4 (por defecto 1).")
    parser.add_argument("--run-id", default="puv-variants-2pass-20261229-03")
    parser.add_argument("--all", action="store_true", help="Reconvierte todos los runs convertidos del libro")
    parser.add_argument("--ocr-run", default="20261228-book1-ocr-v1-01")
    parser.add_argument("--output", default=None)
    parser.add_argument("--mapping-threshold", type=float, default=0.55)
    args = parser.parse_args()
    if args.all:
        run_ids = discover_run_ids(ROOT, book=args.book)
        context = resolve_puv_apparatus(
            ROOT, run_ids, ocr_run=args.ocr_run, book=args.book
        )
        for run_id in run_ids:
            summary = _convert_one(run_id, args, None, context)
            counts = summary["counts"]
            print(
                f"Conversión {run_id}: {counts['variants']} variante(s), "
                f"{counts['readings']} lectura(s), {counts['attestations']} atestación(es), "
                f"{counts['commentaries']} comentario(s), {counts['pending']} pendiente(s)"
            )
        return
    output = Path(args.output) if args.output else None
    run_ids = discover_run_ids(ROOT, include=args.run_id, book=args.book)
    context = resolve_puv_apparatus(
        ROOT, run_ids, ocr_run=args.ocr_run, book=args.book
    )
    summary = _convert_one(args.run_id, args, output, context)
    counts = summary["counts"]
    print(
        f"Conversión {args.run_id}: {counts['variants']} variante(s), "
        f"{counts['readings']} lectura(s), {counts['attestations']} atestación(es), "
        f"{counts['commentaries']} comentario(s), {counts['pending']} pendiente(s)"
    )
    print(f"Salida: {summary['output_dir']}")


if __name__ == "__main__":
    main()
