"""Experimento de anclaje de variantes PUV no ancladas con gpt-5.6-terra.

Lee las variantes PUV convertidas de un libro, localiza las que la edición
marca como no ancladas (`unanchored`) y construye para cada una un contexto de
versículos PUA (capítulo asignado y capítulos vecinos) para pedir al modelo una
propuesta de anclaje (capítulo, versículo, passage_id y cita literal).

Salvaguardas:
- dry-run por defecto; `--real` exige `--authorized-by`, `--max-tokens` y
  `--max-usd`;
- caché por hash de prompt/esquema/modelo/parámetros/texto de usuario;
- cupo diario duro y registro en `logs/api_usage.jsonl`;
- no modifica los datos originales; las propuestas son solo experimentales y
  requieren verificación humana.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from imitatio.alignment.apparatus import build_pua_verse_index  # noqa: E402
from imitatio.api.base import ProviderError, VisionRequest  # noqa: E402
from imitatio.api.openai_responses import (  # noqa: E402
    DEFAULT_BASE_URL,
    OpenAIResponsesProvider,
    resolve_api_key,
)
from imitatio.core.books import (  # noqa: E402
    book_chapters,
    book_slug,
    chapter_count,
    normalize_book,
)
from imitatio.core.config import load_models_config  # noqa: E402
from imitatio.core.hashing import sha256_text  # noqa: E402
from imitatio.core.pricing import get_model_pricing  # noqa: E402
from imitatio.core.quota import check_quota, record_usage  # noqa: E402
from imitatio.extraction.variants import load_converted_variants  # noqa: E402
from imitatio.ocr.prompting import (  # noqa: E402
    api_response_schema,
    canonical_json,
    split_frontmatter,
)
from imitatio.review.edition import build_edition  # noqa: E402

PROMPT_PATH = ROOT / "prompts" / "extraction" / "puyol-variant-anchor-v2.md"
SCHEMA_PATH = ROOT / "schemas" / "puv-variant-anchor.schema.json"
DEFAULT_RUN_ID = "variant-anchor-experiment-01"


def _json_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _schema_errors(instance: Any, schema: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for error in Draft202012Validator(schema).iter_errors(instance):
        path = "/".join(str(part) for part in error.absolute_path) or "<root>"
        out.append(f"{path}: {error.message}")
    return sorted(out)


def _cache_path(root: Path, key: str) -> Path:
    return root / "data" / "ocr-cache" / "anchors" / f"{key}.json"


def _read_cache(root: Path, key: str) -> dict[str, Any] | None:
    path = _cache_path(root, key)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) and data.get("cache_key") == key else None


def _write_cache(root: Path, key: str, payload: dict[str, Any]) -> None:
    _json_write(_cache_path(root, key), {"cache_key": key, **payload})


def _parse_excluded_pages(raw: str | None) -> set[int]:
    excluded: set[int] = set()
    if not raw:
        return excluded
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = [int(x.strip()) for x in part.split("-", 1)]
            excluded.update(range(start, end + 1))
        elif part.isdigit():
            excluded.add(int(part))
    return excluded


def load_unanchored(
    root: Path,
    book: int,
    *,
    excluded_pages: set[int] | None = None,
    only_ids: set[str] | None = None,
    limit: int | None = None,
    max_per_chapter: int | None = None,
) -> list[dict[str, Any]]:
    slug = book_slug(book)
    bundle = load_converted_variants(root / "data" / "variants" / slug)
    by_id = {
        str(variant.get("variant_id")): variant
        for variant in bundle.get("variants") or []
        if variant.get("variant_id")
    }
    commentaries = bundle.get("commentaries") or {}
    excluded = excluded_pages or set()
    out: list[dict[str, Any]] = []
    per_chapter: dict[int, int] = {}
    for chapter in book_chapters(book):
        edition = build_edition(root, chapter, book=book)
        if edition is None:
            continue
        for entry in edition.get("unanchored") or []:
            variant_id = str(entry.get("variant_id") or entry.get("id") or "")
            if not variant_id or variant_id not in by_id:
                continue
            if only_ids and variant_id not in only_ids:
                continue
            variant = by_id[variant_id]
            locator = variant.get("apparatus_locator") or {}
            page = int(locator.get("pdf_page") or 0)
            if page and page in excluded:
                continue
            if max_per_chapter is not None and per_chapter.get(chapter, 0) >= max_per_chapter:
                continue
            per_chapter[chapter] = per_chapter.get(chapter, 0) + 1
            commentary_texts = []
            for cid in variant.get("commentary_ids") or []:
                c = commentaries.get(cid)
                if isinstance(c, dict) and c.get("text"):
                    commentary_texts.append(str(c["text"]))
            out.append(
                {
                    "chapter": chapter,
                    "variant": variant,
                    "unanchored_entry": entry,
                    "commentary_texts": commentary_texts,
                }
            )
            if limit is not None and len(out) >= limit:
                return out
    return out


def _hir_sections_for_chapter(root: Path, book: int, chapter: int) -> list[dict[str, Any]]:
    base = root / "data" / "structured" / book_slug(book)
    fine_path = base / "fine" / f"chapter-{int(chapter):03d}.json"
    sections: list[dict[str, Any]] = []
    if fine_path.is_file():
        try:
            data = json.loads(fine_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = {}
        for section in data.get("sections") or []:
            if not isinstance(section, dict):
                continue
            text = str(section.get("hir_text") or "")
            if not text.strip():
                continue
            sections.append(
                {
                    "passage_id": section.get("passage_id"),
                    "section_marker": section.get("section_marker"),
                    "pages": section.get("hir_pages") or [],
                    "text": text,
                }
            )
        return sections
    frag_path = base / "fragments" / "HIR" / f"chapter-{int(chapter):03d}.jsonl"
    if frag_path.is_file():
        for line in frag_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = str(row.get("base_text") or "")
            if not text.strip():
                continue
            marker = None
            for note in row.get("notes") or []:
                if isinstance(note, str) and note.startswith("section_marker="):
                    marker = note.split("=", 1)[1]
            sections.append(
                {
                    "passage_id": row.get("passage_id"),
                    "section_marker": marker,
                    "pages": [],
                    "text": text,
                }
            )
    return sections


def build_context_chapters(
    root: Path, book: int, chapter: int, *, neighbor_count: int = 1
) -> list[dict[str, Any]]:
    max_chapters = chapter_count(book)
    chapters = [
        ch
        for ch in range(max(1, chapter - neighbor_count), min(max_chapters, chapter + neighbor_count) + 1)
    ]
    contexts: list[dict[str, Any]] = []
    for ch in chapters:
        index = build_pua_verse_index(root, ch, book=book)
        verses = []
        for verse in index.get("verses") or []:
            text = str(verse.get("text") or "")
            if not text.strip():
                continue
            verses.append(
                {
                    "verse": int(verse["verse"]),
                    "passage_id": verse.get("aligned_passage_id"),
                    "text": text,
                }
            )
        contexts.append(
            {
                "chapter": ch,
                "title": index.get("title"),
                "verses": verses,
                "hir_sections": _hir_sections_for_chapter(root, book, ch),
            }
        )
    return contexts


def build_user_payload(
    root: Path,
    book: int,
    item: dict[str, Any],
    *,
    neighbor_count: int = 1,
) -> dict[str, Any]:
    variant = item["variant"]
    chapter = int(item["chapter"])
    locator = variant.get("apparatus_locator") or {}
    variant_payload = {
        "variant_id": variant.get("variant_id"),
        "passage_id": variant.get("passage_id"),
        "base_text": variant.get("base_text"),
        "base_reading": variant.get("base_reading"),
        "readings": [
            {
                "reading_id": reading.get("reading_id"),
                "text": reading.get("text"),
                "is_base_reading": bool(reading.get("is_base_reading")),
            }
            for reading in variant.get("readings") or []
        ],
        "commentary": item.get("commentary_texts") or [],
        "apparatus_reference": variant.get("apparatus_reference"),
        "apparatus_locator": {
            "pdf_page": locator.get("pdf_page"),
            "printed_page": locator.get("printed_page"),
            "entry_number": locator.get("entry_number"),
        },
        "automated_anchor_status": item["unanchored_entry"].get("anchor_status"),
        "automated_anchor_note": item["unanchored_entry"].get("anchor_note"),
    }
    return {
        "task": (
            "Propón el anclaje de esta variante PUV no anclada dentro de los "
            "versículos PUA suministrados. La referencia mecánica puede ser "
            "aproximada; usa lema, lecturas y contexto. Cita literalmente el "
            "texto del versículo elegido."
        ),
        "variant": variant_payload,
        "context": {
            "book": book,
            "assigned_chapter": chapter,
            "chapters": build_context_chapters(
                root, book, chapter, neighbor_count=neighbor_count
            ),
        },
        "output_contract": (
            "Devuelve JSON conforme a schemas/puv-variant-anchor.schema.json: "
            "variant_id, status located|ambiguous|not_found, proposed_chapter, "
            "proposed_verse, proposed_passage_id, matched_text (cita literal de "
            "un versículo PUA suministrado), evidence, confidence, alternatives, "
            "notes. Usa hir_sections para contrastar el lema base de Hirsche."
        ),
    }


def _literal_quote_check(parsed: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    chapter = parsed.get("proposed_chapter")
    verse = parsed.get("proposed_verse")
    matched = str(parsed.get("matched_text") or "")
    verse_entry = None
    for ctx_chapter in payload.get("context", {}).get("chapters") or []:
        if chapter is not None and int(ctx_chapter.get("chapter") or 0) != int(chapter):
            continue
        for candidate in ctx_chapter.get("verses") or []:
            if verse is not None and int(candidate.get("verse") or 0) == int(verse):
                verse_entry = candidate
                break
        if verse_entry:
            break
    verse_text = str((verse_entry or {}).get("text") or "")
    quote = matched.strip()
    literal = bool(quote) and quote in verse_text
    quote_norm = _norm(quote)
    text_norm = _norm(verse_text)
    quoted_terms = [t for t in quote_norm.split() if len(t) >= 3]
    variant = payload.get("variant") or {}
    variant_texts = [
        str(variant.get("base_text") or ""),
        str((variant.get("base_reading") or {}).get("text") or ""),
    ] + [str(r.get("text") or "") for r in variant.get("readings") or []]
    variant_terms = set(_norm(" ".join(variant_texts)).split())
    overlap = sorted(set(quoted_terms) & variant_terms)
    hir_sections: list[str] = []
    for ctx_chapter in payload.get("context", {}).get("chapters") or []:
        for section in ctx_chapter.get("hir_sections") or []:
            if isinstance(section, dict) and section.get("text"):
                hir_sections.append(str(section["text"]))
    hir_literal = bool(quote) and any(quote in section for section in hir_sections)
    hir_norm = bool(quote_norm) and any(
        quote_norm in _norm(section) for section in hir_sections
    )
    return {
        "verse_found": verse_entry is not None,
        "proposed_passage_matches_context": bool(
            verse_entry
            and parsed.get("proposed_passage_id") == verse_entry.get("passage_id")
        ),
        "matched_text_literal_in_verse": literal,
        "matched_text_in_verse_normalized": bool(quote_norm) and quote_norm in text_norm,
        "matched_text_literal_in_hir": hir_literal,
        "matched_text_in_hir_normalized": hir_norm,
        "overlap_with_variant_terms": overlap,
    }


def _norm(text: str) -> str:
    import unicodedata

    value = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-z0-9]+", " ", value.lower())
    return " ".join(value.split())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--book", type=int, default=2)
    parser.add_argument("--variant-id", action="append", default=None)
    parser.add_argument("--exclude-pages", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-per-chapter", type=int, default=None)
    parser.add_argument("--neighbor-chapters", type=int, default=1)
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--model-role", default="variant_anchor")
    parser.add_argument("--max-output-tokens", type=int, default=3000)
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--authorized-by", default=None)
    parser.add_argument("--max-tokens", type=int, default=None)
    parser.add_argument("--max-usd", type=float, default=None)
    args = parser.parse_args()

    book = normalize_book(args.book)
    only_ids = set(args.variant_id) if args.variant_id else None
    excluded_pages = _parse_excluded_pages(args.exclude_pages)
    items = load_unanchored(
        ROOT,
        book,
        excluded_pages=excluded_pages,
        only_ids=only_ids,
        limit=args.limit,
        max_per_chapter=args.max_per_chapter,
    )
    if not items:
        raise SystemExit("No hay variantes no ancladas que coincidan con el filtro.")

    meta, system_prompt = split_frontmatter(PROMPT_PATH.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    api_schema = api_response_schema(schema)
    models_cfg = load_models_config(ROOT)
    role = (models_cfg.get("models") or {})[args.model_role]
    model_name = str(role["model"])
    provider_name = str(role["provider"])
    reasoning_effort = role.get("reasoning_effort")
    pricing = get_model_pricing(ROOT, provider_name, model_name)

    calls: list[dict[str, Any]] = []
    for item in items:
        payload = build_user_payload(
            ROOT,
            book,
            item,
            neighbor_count=args.neighbor_chapters,
        )
        user_text = json.dumps(payload, ensure_ascii=False, indent=2)
        input_est = len(system_prompt) // 3 + len(user_text) // 3 + 200
        cache_payload = {
            "kind": "variant_anchor",
            "book": book,
            "variant_id": item["variant"]["variant_id"],
            "prompt_id": meta.get("prompt_id"),
            "prompt_version": meta.get("version"),
            "prompt_sha256": sha256_text(system_prompt),
            "schema_sha256": sha256_text(canonical_json(schema)),
            "model": model_name,
            "reasoning_effort": reasoning_effort,
            "max_output_tokens": args.max_output_tokens,
            "user_text_sha256": sha256_text(user_text),
        }
        cache_key = sha256_text(canonical_json(cache_payload))
        cached = _read_cache(ROOT, cache_key)
        worst_cost = pricing.estimate_cost(
            input_tokens=input_est,
            output_tokens=args.max_output_tokens,
        )
        calls.append(
            {
                "item": item,
                "payload": payload,
                "user_text": user_text,
                "cache_key": cache_key,
                "cache_hit": cached is not None,
                "cached_output": cached.get("output") if cached else None,
                "input_tokens_est": input_est,
                "worst_cost_usd": worst_cost,
            }
        )

    worst_tokens = sum(
        0 if c["cache_hit"] else c["input_tokens_est"] + args.max_output_tokens
        for c in calls
    )
    worst_cost = sum(0 if c["cache_hit"] else c["worst_cost_usd"] for c in calls)
    print(
        f"Anclaje PUV Libro {book}: {len(calls)} llamada(s), "
        f"{sum(c['cache_hit'] for c in calls)} en caché; techo "
        f"{worst_tokens:,} tokens / ${worst_cost:.6f}"
    )
    for c in calls[:20]:
        v = c["item"]["variant"]
        loc = v.get("apparatus_locator") or {}
        print(
            f"  {v.get('variant_id')} (cap. {c['item']['chapter']}, "
            f"PUV PDF {loc.get('pdf_page')}): ~{c['input_tokens_est']:,} tok, "
            f"techo ${c['worst_cost_usd']:.6f}"
            + (" [caché]" if c["cache_hit"] else "")
        )
    if not args.real:
        print("Dry-run: no se llama a la API ni se escribe nada.")
        return
    if not args.authorized_by or not args.authorized_by.strip():
        raise SystemExit("--real exige --authorized-by")
    if not args.max_tokens or args.max_tokens <= 0:
        raise SystemExit("--real exige --max-tokens positivo")
    if args.max_usd is None or args.max_usd <= 0:
        raise SystemExit("--real exige --max-usd positivo")
    if worst_tokens > args.max_tokens:
        raise SystemExit(f"El techo ({worst_tokens:,}) supera --max-tokens {args.max_tokens:,}")
    if worst_cost > args.max_usd + 1e-9:
        raise SystemExit(f"El techo (${worst_cost:.6f}) supera --max-usd {args.max_usd:.2f}")
    check_quota(ROOT, worst_tokens, provider=provider_name)
    api_key = resolve_api_key(ROOT, "OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("Falta OPENAI_API_KEY")

    execution = models_cfg.get("execution_policy") or {}
    provider = OpenAIResponsesProvider(
        api_key,
        base_url=str(execution.get("api_base_url") or DEFAULT_BASE_URL),
        max_retries=int(execution.get("max_retries", 3)),
        backoff_base=float(execution.get("retry_backoff_base_seconds", 2.0)),
        timeout=float(execution.get("request_timeout_seconds", 300)),
        stream=bool(execution.get("stream", True)),
    )
    run_dir = ROOT / "data" / "ocr-experiments" / args.run_id
    if run_dir.exists():
        raise SystemExit(f"Ya existe el directorio de run: {run_dir}")
    run_dir.mkdir(parents=True)
    manifest: dict[str, Any] = {
        "kind": "variant_anchor_experiment",
        "run_id": args.run_id,
        "book": book,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "finished_at": None,
        "status": "running",
        "authorized_by": args.authorized_by,
        "limits": {"max_tokens": args.max_tokens, "max_usd": args.max_usd},
        "model": {
            "provider": provider_name,
            "model": model_name,
            "role": args.model_role,
            "reasoning_effort": reasoning_effort,
        },
        "prompt": {
            "path": PROMPT_PATH.relative_to(ROOT).as_posix(),
            "version": meta.get("version"),
            "prompt_id": meta.get("prompt_id"),
        },
        "schema": SCHEMA_PATH.relative_to(ROOT).as_posix(),
        "calls": [],
        "usage": {
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
        },
        "results": [],
    }
    _json_write(run_dir / "manifest.json", manifest)

    spent_tokens = 0
    spent_cost = 0.0

    def run_call(call: dict[str, Any]) -> dict[str, Any]:
        item = call["item"]
        variant = item["variant"]
        variant_id = str(variant.get("variant_id"))
        record: dict[str, Any] = {
            "variant_id": variant_id,
            "chapter": item["chapter"],
            "cache_key": call["cache_key"],
            "cache_hit": call["cache_hit"],
            "status": None,
            "usage": None,
            "parsed": None,
            "schema_errors": [],
            "validation": None,
        }
        if call["cache_hit"]:
            parsed = call["cached_output"]
            record["status"] = "cached"
            record["parsed"] = parsed
            record["schema_errors"] = _schema_errors(parsed, schema)
            record["validation"] = _literal_quote_check(parsed, call["payload"])
            _json_write(run_dir / "anchors" / f"{variant_id}.json", parsed)
            return record

        request = VisionRequest(
            model=model_name,
            system_prompt=system_prompt,
            user_text=call["user_text"],
            image_bytes=b"",
            image_mime_type="image/png",
            image_sha256=sha256_text(call["user_text"]),
            response_schema=api_schema,
            schema_name="puv_variant_anchor",
            detail="original",
            max_output_tokens=args.max_output_tokens,
            reasoning_effort=reasoning_effort,
            store=False,
            include_image=False,
        )
        _json_write(
            run_dir / "requests" / f"{variant_id}.json",
            {
                "variant_id": variant_id,
                "payload": call["payload"],
                "model": model_name,
                "prompt": manifest["prompt"],
                "schema": manifest["schema"],
            },
        )
        result = provider.transcribe_vision(request)
        cost = pricing.estimate_cost(
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            cached_input_tokens=result.cached_tokens,
        )
        if result.total_tokens > 0:
            record_usage(
                ROOT,
                model=model_name,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                run_id=args.run_id,
                provider=provider_name,
                extra={
                    "experiment": "variant-anchor",
                    "variant_id": variant_id,
                    "book": book,
                    "cached_tokens": result.cached_tokens,
                    "response_id": result.response_id,
                    "prompt_id": meta.get("prompt_id"),
                    "prompt_version": meta.get("version"),
                },
            )
        record["status"] = result.status
        record["usage"] = {
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
            "cached_tokens": result.cached_tokens,
            "total_tokens": result.total_tokens,
        }
        record["cost_usd"] = round(cost, 6)
        _json_write(
            run_dir / "responses" / f"{variant_id}.json",
            {
                "status": result.status,
                "response_id": result.response_id,
                "model": result.response_model,
                "usage": result.raw.get("usage") if isinstance(result.raw, dict) else None,
                "raw": result.raw,
            },
        )
        if result.status != "completed" or not result.output_text:
            record["schema_errors"] = [f"{result.status}: {result.error}"]
            return record
        try:
            parsed = json.loads(result.output_text)
        except json.JSONDecodeError as exc:
            record["schema_errors"] = [f"JSON inválido: {exc}"]
            return record
        errors = _schema_errors(parsed, schema)
        record["parsed"] = parsed
        record["schema_errors"] = errors
        if not errors:
            _json_write(run_dir / "anchors" / f"{variant_id}.json", parsed)
            _write_cache(
                ROOT,
                call["cache_key"],
                {
                    "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "model": model_name,
                    "variant_id": variant_id,
                    "output": parsed,
                },
            )
            record["validation"] = _literal_quote_check(parsed, call["payload"])
        return record

    try:
        max_workers = max(1, min(int(args.concurrency), 8))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {}
            for call in calls:
                if not call["cache_hit"]:
                    call_tokens = call["input_tokens_est"] + args.max_output_tokens
                    if spent_tokens + call_tokens > args.max_tokens:
                        raise SystemExit(
                            f"Límite de tokens alcanzado antes de {call['item']['variant']['variant_id']}"
                        )
                    if spent_cost + call["worst_cost_usd"] > args.max_usd + 1e-9:
                        raise SystemExit(
                            f"Límite de USD alcanzado antes de {call['item']['variant']['variant_id']}"
                        )
                    check_quota(ROOT, call_tokens, provider=provider_name)
                    call["reserved_tokens"] = call_tokens
                    spent_tokens += call_tokens
                    spent_cost += call["worst_cost_usd"]
                futures[pool.submit(run_call, call)] = call
            for future in as_completed(futures):
                call = futures[future]
                try:
                    record = future.result()
                except (ProviderError, Exception) as exc:  # noqa: BLE001
                    record = {
                        "variant_id": call["item"]["variant"]["variant_id"],
                        "chapter": call["item"]["chapter"],
                        "status": "provider_error",
                        "error": str(exc),
                        "schema_errors": [],
                    }
                if not call["cache_hit"]:
                    spent_tokens -= call.get("reserved_tokens", 0)
                    spent_cost -= call.get("worst_cost_usd", 0.0)
                usage = record.get("usage") or {}
                if usage.get("total_tokens"):
                    manifest["usage"]["input_tokens"] += usage.get("input_tokens", 0)
                    manifest["usage"]["output_tokens"] += usage.get("output_tokens", 0)
                    manifest["usage"]["cached_tokens"] += usage.get("cached_tokens", 0)
                    manifest["usage"]["total_tokens"] += usage.get("total_tokens", 0)
                cost = record.get("cost_usd") or 0.0
                manifest["usage"]["cost_usd"] = round(
                    float(manifest["usage"]["cost_usd"]) + float(cost), 6
                )
                manifest["calls"].append(
                    {k: v for k, v in record.items() if k != "parsed"}
                )
                manifest["results"].append(
                    {
                        "variant_id": record.get("variant_id"),
                        "chapter": record.get("chapter"),
                        "status": record.get("status"),
                        "parsed": record.get("parsed"),
                        "validation": record.get("validation"),
                        "schema_errors": record.get("schema_errors") or [],
                    }
                )
                _json_write(run_dir / "manifest.json", manifest)
                parsed = record.get("parsed") or {}
                validation = record.get("validation") or {}
                print(
                    f"  {record.get('variant_id')}: {record.get('status')}"
                    + (
                        f" -> {parsed.get('status')} cap.{parsed.get('proposed_chapter')} "
                        f"v.{parsed.get('proposed_verse')} ({parsed.get('confidence')}) "
                        f"cita_literal={validation.get('matched_text_literal_in_verse')}"
                        if parsed
                        else ""
                    )
                    + (f" errores={record.get('schema_errors')}" if record.get("schema_errors") else "")
                )
        manifest["status"] = "completed"
    finally:
        manifest["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        _json_write(run_dir / "manifest.json", manifest)
    print(
        f"Fin: {manifest['status']} — {manifest['usage']['total_tokens']:,} tokens, "
        f"${manifest['usage']['cost_usd']:.6f}; directorio {run_dir}"
    )


if __name__ == "__main__":
    main()
