"""Servidor local mínimo de la interfaz de revisión (prototipo de escritorio).

Usa solo la biblioteca estándar de Python (`http.server`): no añade Node ni
dependencias externas. Sirve una página local en 127.0.0.1, expone las páginas
del piloto y las imágenes renderizadas de los PDFs originales, y no modifica
ningún dato ni llama a la API.
"""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse
import webbrowser

from imitatio.review.library import (
    get_book1_chapter,
    get_book_chapter,
    get_msk_info,
    get_page,
    list_book1_chapters,
    list_book_chapters,
    list_books,
    list_pages,
    page_image_path,
    render_msk_page_png,
    resolve_runs,
)
from imitatio.review.anchors import list_anchor_proposals, record_anchor_decision
from imitatio.review.edition import build_edition
from imitatio.review.workbench import (
    build_workbench_chapter,
    list_witness_catalog,
    list_workbench_events,
    record_workbench_event,
)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ALLOWED_ASSETS = {"index.html": "text/html; charset=utf-8", "app.css": "text/css; charset=utf-8", "app.js": "application/javascript; charset=utf-8"}
BOOK_ROUTE = re.compile(r"^/api/books/([1-4])/chapters(?:/(\d+))?$")
WORKBENCH_ROUTE = re.compile(
    r"^/api/workbench/book([1-4])/(witnesses|events|anchors|edition/(\d+)|chapters/(\d+))$"
)
WORKBENCH_EVENTS_ROUTE = re.compile(r"^/api/workbench/book([1-4])/events$")
ANCHOR_DECISION_ROUTE = re.compile(
    r"^/api/workbench/book([1-4])/anchors/([^/]+)/decision$"
)


class ReviewRequestHandler(BaseHTTPRequestHandler):
    """Manejador HTTP con acceso de solo lectura al proyecto local."""

    server_version = "ImitatioReview/0.1"

    @property
    def project_root(self) -> Path:
        return self.server.project_root  # type: ignore[attr-defined]

    @property
    def run_ids(self) -> list[str] | None:
        return self.server.run_ids  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        # Silencio en consola para no ensuciar la sesión de trabajo.
        return

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _send_text(self, status: int, message: str) -> None:
        self._send_bytes(status, message.encode("utf-8"), "text/plain; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        if path in {"", "/"}:
            path = "/assets/index.html"
        if path.startswith("/assets/"):
            name = path[len("/assets/") :]
            if name in ALLOWED_ASSETS:
                asset = ASSETS_DIR / name
                if asset.is_file():
                    self._send_bytes(200, asset.read_bytes(), ALLOWED_ASSETS[name])
                    return
            self._send_text(404, "Asset no encontrado")
            return
        if path == "/api/pages":
            try:
                pages = list_pages(self.project_root, self.run_ids)
            except FileNotFoundError as exc:
                self._send_json(500, {"error": str(exc)})
                return
            self._send_json(200, {"pages": pages})
            return
        if path.startswith("/api/page/"):
            parts = path[len("/api/page/") :].split("/")
            if len(parts) == 2 and parts[1].isdigit():
                try:
                    page = get_page(
                        self.project_root, parts[0], int(parts[1]), self.run_ids
                    )
                except FileNotFoundError as exc:
                    self._send_json(500, {"error": str(exc)})
                    return
                if page is not None:
                    self._send_json(200, page)
                else:
                    self._send_json(404, {"error": "Página no encontrada"})
                return
            self._send_text(404, "Ruta de página inválida")
            return
        if path == "/api/book1/chapters":
            self._send_json(200, {"chapters": list_book1_chapters(self.project_root)})
            return
        if path.startswith("/api/book1/chapters/"):
            raw = path[len("/api/book1/chapters/") :].strip("/")
            if raw.isdigit():
                chapter = get_book1_chapter(self.project_root, int(raw))
                if chapter is not None:
                    self._send_json(200, chapter)
                else:
                    self._send_json(404, {"error": "Capítulo sin fragmentos estructurados"})
                return
            self._send_text(404, "Capítulo inválido")
            return
        if path == "/api/books":
            self._send_json(200, {"books": list_books(self.project_root)})
            return
        book_match = BOOK_ROUTE.match(path)
        if book_match:
            book = int(book_match.group(1))
            raw_chapter = book_match.group(2)
            if raw_chapter is None:
                self._send_json(
                    200, {"chapters": list_book_chapters(self.project_root, book)}
                )
                return
            chapter = get_book_chapter(self.project_root, book, int(raw_chapter))
            if chapter is not None:
                self._send_json(200, chapter)
            else:
                self._send_json(404, {"error": "Capítulo sin fragmentos estructurados"})
            return
        workbench_match = WORKBENCH_ROUTE.match(path)
        if workbench_match:
            book = int(workbench_match.group(1))
            action = workbench_match.group(2)
            if action == "witnesses":
                self._send_json(
                    200, {"witnesses": list_witness_catalog(self.project_root)}
                )
                return
            if action == "anchors":
                self._send_json(
                    200,
                    {
                        "book": book,
                        "proposals": list_anchor_proposals(self.project_root, book),
                    },
                )
                return
            if action == "events":
                query = parse_qs(urlparse(self.path).query)
                raw_chapter = (query.get("chapter") or [None])[0]
                chapter_filter = None
                if raw_chapter:
                    if not str(raw_chapter).isdigit():
                        self._send_text(400, "Capítulo inválido")
                        return
                    chapter_filter = int(raw_chapter)
                self._send_json(
                    200,
                    {
                        "events": list_workbench_events(
                            self.project_root, chapter_filter, book=book
                        )
                    },
                )
                return
            if action.startswith("edition/"):
                chapter_number = int(workbench_match.group(3))
                query = parse_qs(urlparse(self.path).query)
                source = (query.get("source") or ["PUA"])[0]
                try:
                    edition = build_edition(
                        self.project_root,
                        chapter_number,
                        source=source,
                        run_ids=self.run_ids,
                        book=book,
                    )
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                if edition is not None:
                    self._send_json(200, edition)
                else:
                    self._send_json(404, {"error": "Capítulo sin fragmentos estructurados"})
                return
            if action.startswith("chapters/"):
                chapter_number = int(workbench_match.group(4))
                chapter = build_workbench_chapter(
                    self.project_root, chapter_number, self.run_ids, book=book
                )
                if chapter is not None:
                    self._send_json(200, chapter)
                else:
                    self._send_json(404, {"error": "Capítulo sin fragmentos estructurados"})
                return
        if path.startswith("/media/page/"):
            parts = path[len("/media/page/") :].split("/")
            if len(parts) == 2 and parts[1].isdigit():
                image = page_image_path(self.project_root, parts[0], int(parts[1]))
                if image is not None and image.is_file():
                    mimetype = mimetypes.guess_type(image.name)[0] or "image/png"
                    self._send_bytes(200, image.read_bytes(), mimetype)
                else:
                    self._send_text(404, "Imagen no encontrada")
                return
            self._send_text(404, "Ruta de imagen inválida")
            return
        if path == "/api/msk":
            self._send_json(200, get_msk_info(self.project_root))
            return
        if path.startswith("/media/msk/"):
            raw = path[len("/media/msk/") :].strip("/")
            if raw.isdigit():
                image = render_msk_page_png(self.project_root, int(raw))
                if image is not None:
                    self._send_bytes(200, image, "image/png")
                else:
                    self._send_text(404, "Página MSK no encontrada")
                return
            self._send_text(404, "Ruta MSK inválida")
            return
        if path == "/api/health":
            self._send_json(200, {"status": "ok", "root": str(self.project_root)})
            return
        self._send_text(404, "No encontrado")

    def do_POST(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        events_match = WORKBENCH_EVENTS_ROUTE.match(path)
        decision_match = ANCHOR_DECISION_ROUTE.match(path)
        if not events_match and not decision_match:
            self._send_text(404, "No encontrado")
            return
        book = int((events_match or decision_match).group(1))
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 250_000:
            self._send_json(400, {"error": "Cuerpo de evento vacío o demasiado grande"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": f"JSON inválido: {exc}"})
            return
        try:
            if decision_match:
                decision = record_anchor_decision(
                    self.project_root, book, decision_match.group(2), payload
                )
                self._send_json(200, {"ok": True, "decision": decision})
                return
            event = record_workbench_event(self.project_root, payload, book=book)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except Exception as exc:  # pragma: no cover - defensa local
            self._send_json(500, {"error": f"No se pudo guardar el evento: {exc}"})
            return
        self._send_json(200, {"ok": True, "event": event})


def make_server(
    root: Path,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
    run_ids: list[str] | None = None,
) -> ThreadingHTTPServer:
    root = Path(root).resolve()
    resolved_runs = resolve_runs(root, run_ids)
    server = ThreadingHTTPServer((host, port), ReviewRequestHandler)
    server.project_root = root  # type: ignore[attr-defined]
    server.run_ids = resolved_runs  # type: ignore[attr-defined]
    return server


def serve_review(
    root: Path,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
    run_ids: list[str] | None = None,
) -> None:
    server = make_server(root, host=host, port=port, run_ids=run_ids)
    actual_host, actual_port = server.server_address[:2]
    url = f"http://{actual_host}:{actual_port}/"
    print(f"Interfaz local de revisión: {url}")
    print("Pulsa Ctrl+C para cerrar.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nCerrando interfaz local…")
    finally:
        server.server_close()
