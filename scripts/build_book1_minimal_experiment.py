"""Genera la página experimental minimalista «Hirsche en verso» (Libro I).

Uso:
    uv run python scripts/build_book1_minimal_experiment.py
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.publication.book1_verse import (  # noqa: E402
    build_verse_data,
    render_verse_page,
)

DEFAULT_OUTPUT = "publication/web/experimentos/hirsche-verso.html"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"Ruta de salida relativa a la raíz (por defecto: {DEFAULT_OUTPUT}).",
    )
    args = parser.parse_args()
    data = build_verse_data(ROOT)
    html = render_verse_page(data)
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8", newline="\n")
    totals = data["totals"]
    print(f"Página escrita en {output}")
    print(
        f"{totals['chapters']} capítulos · {totals['stanzas']} estancias · "
        f"{totals['lines']} líneas · {totals['aron_notes']} notas Aron. · "
        f"{totals['adv_notes']} notas Adv. ({totals['adv_approx_notes']} anclaje aproximado)"
    )
    print(
        "Descartes mecánicos: "
        f"unión/corte {totals['aron_join_skipped']}, "
        f"duplicado PUA {totals['aron_duplicate_skipped']}, "
        f"paratexto {totals['aron_paratext_skipped']}; "
        f"Adv. igual al lema {totals['adv_same_as_lemma_skipped']}, "
        f"Adv. sin anclaje fino {totals['adv_section_fallback']}"
    )


if __name__ == "__main__":
    main()
