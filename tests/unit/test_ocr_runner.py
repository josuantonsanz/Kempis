import json
import shutil
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml
from PIL import Image

from imitatio.api.base import ProviderError, ProviderResponse, VisionProvider, VisionRequest
from imitatio.core.hashing import sha256_file
from imitatio.core.pricing import PricingError, get_model_pricing
from imitatio.ocr.runner import (
    OcrRunError,
    build_plan,
    execute_plan,
    run_ocr,
)

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 28, 18, 30, 0, tzinfo=timezone.utc)


def sample_model_output() -> dict:
    text = "Oportet, a1 = Opta."
    return {
        "text": text,
        "reading_text": text,
        "marginalia": [],
        "footnotes": [],
        "lines": [
            {
                "line_id": "L1",
                "line_role": "body",
                "text": text,
                "char_start": 0,
                "char_end": len(text),
                "bbox": None,
                "uncertain": False,
            }
        ],
        "illegible": [],
        "abbreviations": [],
        "punctuation": {
            "policy": "modern_values_with_function_label",
            "text": text,
            "signs": [
                {
                    "char_start": 7,
                    "char_end": 8,
                    "visible": ",",
                    "modern": ",",
                    "function": "orthographic",
                    "confidence": "certain",
                    "review_required": False,
                    "note": None,
                },
                {
                    "char_start": 18,
                    "char_end": 19,
                    "visible": ".",
                    "modern": ".",
                    "function": "orthographic",
                    "confidence": "certain",
                    "review_required": False,
                    "note": None,
                },
            ],
        },
        "notes": [],
    }


def write_active_pricing(root: Path) -> None:
    (root / "config" / "pricing.yaml").write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "updated": "2026-12-28",
                "status": "active",
                "providers": {
                    "openai": {
                        "currency": "USD",
                        "unit_tokens": 1000000,
                        "models": {
                            "gpt-5.6-terra": {
                                "effective_date": "2026-12-28",
                                "source_url": "https://example.test/fake-pricing",
                                "input_per_million": 2.0,
                                "cached_input_per_million": 0.2,
                                "output_per_million": 12.0,
                            }
                        },
                    }
                },
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )


def write_pending_pricing(root: Path) -> None:
    (root / "config" / "pricing.yaml").write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "updated": "2026-12-28",
                "status": "pending_authorization",
                "providers": {
                    "openai": {
                        "currency": "USD",
                        "unit_tokens": 1000000,
                        "models": {
                            "gpt-5.6-terra": {
                                "effective_date": None,
                                "source_url": None,
                                "input_per_million": None,
                                "cached_input_per_million": None,
                                "output_per_million": None,
                            }
                        },
                    }
                },
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )


def make_project(
    tmp_path: Path, *, active_pricing: bool = True, pages: int = 1
) -> Path:
    (tmp_path / "config").mkdir(parents=True)
    shutil.copy(ROOT / "config" / "models.yaml", tmp_path / "config" / "models.yaml")
    ocr = yaml.safe_load((ROOT / "config" / "ocr.yaml").read_text(encoding="utf-8"))
    ocr["pilot"]["sources"] = ["PUA"]
    (tmp_path / "config" / "ocr.yaml").write_text(
        yaml.safe_dump(ocr, allow_unicode=True), encoding="utf-8"
    )
    if active_pricing:
        write_active_pricing(tmp_path)
    else:
        write_pending_pricing(tmp_path)
    shutil.copytree(ROOT / "prompts", tmp_path / "prompts")
    shutil.copytree(ROOT / "schemas", tmp_path / "schemas")

    image_dir = tmp_path / "data" / "images" / "PUA" / "300dpi"
    image_dir.mkdir(parents=True)
    image_manifest: dict[str, dict] = {}
    map_pages: list[dict] = []
    for offset in range(pages):
        pdf_page = 73 + offset
        image_path = image_dir / f"page-{pdf_page:04d}.png"
        Image.new("RGB", (1024, 1024), "white").save(image_path)
        image_manifest[str(pdf_page)] = {
            "pdf_page": pdf_page,
            "file": f"page-{pdf_page:04d}.png",
            "sha256": sha256_file(image_path),
        }
        map_pages.append(
            {
                "pdf_page": pdf_page,
                "printed_page": str(1 + offset),
                "chapters": [1],
                "in_pilot_scope": True,
            }
        )
    (image_dir / "manifest.json").write_text(
        json.dumps({"pages": image_manifest}),
        encoding="utf-8",
    )
    maps_dir = tmp_path / "manifests" / "page-maps"
    maps_dir.mkdir(parents=True)
    (maps_dir / "PUA.json").write_text(
        json.dumps(
            {
                "kind": "page_map",
                "source_id": "PUA",
                "file_id": "PUA-F001",
                "pages": map_pages,
                "summary": {
                    "pilot_transcription_pdf_pages": [p["pdf_page"] for p in map_pages]
                },
            }
        ),
        encoding="utf-8",
    )
    return tmp_path


class FakeVisionProvider(VisionProvider):
    name = "fake"

    def __init__(
        self,
        *,
        output: dict | None = None,
        input_tokens: int = 1000,
        output_tokens: int = 200,
        status: str = "completed",
        error: str | None = None,
    ):
        self.output = output if output is not None else sample_model_output()
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.status = status
        self.error = error
        self.calls = 0
        self.requests: list[VisionRequest] = []

    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        self.calls += 1
        self.requests.append(request)
        return ProviderResponse(
            provider="fake",
            requested_model=request.model,
            response_model=request.model,
            response_id=f"fake-{self.calls}",
            status=self.status,
            output_text=json.dumps(self.output, ensure_ascii=False),
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
            cached_tokens=0,
            raw={"id": f"fake-{self.calls}", "status": self.status, "model": request.model},
            attempts=1,
            elapsed_ms=5,
            error=self.error,
        )


class ConcurrentFakeProvider(VisionProvider):
    name = "fake-concurrent"

    def __init__(self, *, delay: float = 0.05, fail: bool = False):
        self.output = sample_model_output()
        self.delay = delay
        self.fail = fail
        self.calls = 0
        self.active = 0
        self.max_active = 0
        self.requests: list[VisionRequest] = []
        self._lock = threading.Lock()

    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        with self._lock:
            self.calls += 1
            call_id = self.calls
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.requests.append(request)
        time.sleep(self.delay)
        with self._lock:
            self.active -= 1
        status = "incomplete" if self.fail else "completed"
        return ProviderResponse(
            provider=self.name,
            requested_model=request.model,
            response_model=request.model,
            response_id=f"fake-{call_id}",
            status=status,
            output_text=json.dumps(self.output, ensure_ascii=False),
            input_tokens=1000,
            output_tokens=200,
            cached_tokens=0,
            raw={"id": f"fake-{call_id}", "status": status, "model": request.model},
            attempts=1,
            elapsed_ms=int(self.delay * 1000),
            error="Respuesta incompleta: max_output_tokens" if self.fail else None,
        )


def test_concurrent_run_processes_pages_and_respects_limit(tmp_path):
    root = make_project(tmp_path, pages=4)
    provider = ConcurrentFakeProvider(delay=0.05)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="concurrent-001",
        authorized_by="responsable de prueba",
        max_tokens=100000,
        max_usd=1.0,
        concurrency=3,
        now=NOW,
    )
    assert manifest["status"] == "completed"
    assert manifest["concurrency"] == 3
    assert manifest["summary"]["completed"] == 4
    assert manifest["summary"]["failed"] == 0
    assert manifest["usage"]["total_tokens"] == 4800
    assert provider.calls == 4
    assert 2 <= provider.max_active <= 3
    assert [p["pdf_page"] for p in manifest["pages"]] == [73, 74, 75, 76]
    for page in manifest["pages"]:
        assert (root / page["artifact"]).is_file()
    entries = [
        json.loads(line)
        for line in (root / "logs" / "api_usage.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(entries) == 4
    assert sum(e["total_tokens"] for e in entries) == 4800
    assert not manifest["errors"]


def test_concurrent_run_continues_after_page_failures(tmp_path):
    root = make_project(tmp_path, pages=4)
    provider = ConcurrentFakeProvider(delay=0.02, fail=True)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="concurrent-fail-001",
        authorized_by="responsable de prueba",
        max_tokens=100000,
        max_usd=1.0,
        concurrency=2,
        page_retries=0,
        retry_pause_seconds=0,
        max_consecutive_page_errors=10,
        now=NOW,
    )
    assert manifest["status"] == "completed_with_errors"
    assert manifest["summary"]["failed"] == 4
    assert manifest["summary"]["not_processed"] == 0
    assert provider.calls == 4
    statuses = [p["status"] for p in manifest["pages"]]
    assert statuses.count("incomplete") == 4
    entries = [
        json.loads(line)
        for line in (root / "logs" / "api_usage.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(entries) == 4


def test_consecutive_page_errors_stop_run_without_processing_rest(tmp_path):
    root = make_project(tmp_path, pages=4)
    provider = ConcurrentFakeProvider(delay=0.01, fail=True)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="consecutive-fail-001",
        authorized_by="responsable de prueba",
        max_tokens=100000,
        max_usd=1.0,
        concurrency=1,
        page_retries=0,
        retry_pause_seconds=0,
        max_consecutive_page_errors=2,
        now=NOW,
    )
    assert manifest["status"] == "stopped_on_error"
    assert manifest["summary"]["failed"] == 2
    assert manifest["summary"]["not_processed"] == 2
    assert provider.calls == 2
    statuses = [p["status"] for p in manifest["pages"]]
    assert statuses.count("incomplete") == 2
    assert statuses.count("not_processed") == 2


class FlakyVisionProvider(VisionProvider):
    name = "fake-flaky"

    def __init__(self, *, fail_calls: int):
        self.fail_calls = fail_calls
        self.calls = 0
        self.requests: list[VisionRequest] = []

    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        self.calls += 1
        self.requests.append(request)
        if self.calls <= self.fail_calls:
            raise ProviderError("Error de red: Remote end closed connection without response", attempts=4)
        output = sample_model_output()
        return ProviderResponse(
            provider="fake-flaky",
            requested_model=request.model,
            response_model=request.model,
            response_id=f"fake-{self.calls}",
            status="completed",
            output_text=json.dumps(output, ensure_ascii=False),
            input_tokens=1000,
            output_tokens=200,
            cached_tokens=0,
            raw={"id": f"fake-{self.calls}", "status": "completed", "model": request.model},
            attempts=1,
            elapsed_ms=5,
        )


def test_failed_pages_are_retried_after_pause(tmp_path, monkeypatch):
    root = make_project(tmp_path, pages=2)
    sleeps: list[float] = []
    monkeypatch.setattr("imitatio.ocr.runner.time.sleep", sleeps.append)
    provider = FlakyVisionProvider(fail_calls=2)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="retry-pause-001",
        authorized_by="responsable de prueba",
        max_tokens=100000,
        max_usd=1.0,
        concurrency=1,
        page_retries=1,
        retry_pause_seconds=12.5,
        now=NOW,
    )
    assert manifest["status"] == "completed"
    assert manifest["summary"]["completed"] == 2
    assert manifest["summary"]["failed"] == 0
    assert manifest["summary"]["not_processed"] == 0
    assert provider.calls == 4
    assert sleeps == [12.5]
    assert manifest["retry_policy"]["page_retries"] == 1
    assert [p["attempt_round"] for p in manifest["pages"]] == [2, 2]
    errors_dir = root / "data" / "ocr-runs" / "retry-pause-001" / "errors"
    assert not list(errors_dir.glob("*.json"))


def test_concurrency_validation_and_cli_dry_run(tmp_path):
    from typer.testing import CliRunner

    from imitatio.cli.main import app

    root = make_project(tmp_path)
    with pytest.raises(OcrRunError, match="concurrency"):
        run_ocr(root, simulated=True, concurrency=0, now=NOW)
    with pytest.raises(OcrRunError, match="máximo"):
        run_ocr(root, simulated=True, concurrency=9, now=NOW)
    result = CliRunner().invoke(
        app,
        ["--root", str(root), "ocr", "run", "--concurrency", "2", "--json"],
    )
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["mode"] == "dry_run"


def test_build_plan_dry_run_has_no_side_effects(tmp_path):
    root = make_project(tmp_path)
    result = run_ocr(root, now=NOW)
    assert result["mode"] == "dry_run"
    assert result["write_side_effects"] is False
    assert result["api_calls_made"] == 0
    assert result["totals"]["pages"] == 1
    assert result["totals"]["cache_hits"] == 0
    assert result["totals"]["pending_calls"] == 1
    assert result["totals"]["worst_case_cost_usd"] is not None
    assert not (root / "data" / "ocr-runs").exists()
    assert not (root / "data" / "ocr-cache").exists()
    assert not (root / "logs" / "api_usage.jsonl").exists()


def test_simulated_run_writes_artifacts_and_never_touches_ledger(tmp_path):
    root = make_project(tmp_path)
    manifest = run_ocr(
        root, simulated=True, run_id="sim-test-001", now=NOW
    )
    assert manifest["mode"] == "simulated"
    assert manifest["status"] == "completed"
    assert manifest["usage"]["total_tokens"] == 0
    assert manifest["usage"]["cost_usd"] is None
    assert manifest["summary"]["completed"] == 1
    run_dir = root / "data" / "ocr-runs" / "sim-test-001"
    assert (run_dir / "run.json").is_file()
    assert (run_dir / "requests" / "PUA-P0073.json").is_file()
    assert (run_dir / "responses" / "PUA-P0073.json").is_file()
    page_path = run_dir / "pages" / "PUA-P0073.json"
    transcription = json.loads(page_path.read_text(encoding="utf-8"))
    assert transcription["transcription_id"] == "TR-PUA-P0073-v1-sim-test-001"
    assert transcription["review_status"] == "unprocessed"
    assert transcription["text"] == ""
    assert any("simulado" in note.lower() for note in transcription["notes"])
    assert transcription["engine"]["model"] == "simulated"
    assert not (root / "logs" / "api_usage.jsonl").exists()
    assert not (root / "data" / "ocr-cache").exists()
    # Repetir el mismo run no sobrescribe resultados.
    with pytest.raises(OcrRunError, match="Ya existe el run"):
        execute_plan(
            root,
            build_plan(root, now=NOW),
            mode="simulated",
            run_id="sim-test-001",
            now=NOW,
        )


def test_real_run_records_usage_cost_and_cache_is_reused(tmp_path):
    root = make_project(tmp_path)
    provider = FakeVisionProvider(input_tokens=1000, output_tokens=200)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-test-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert provider.calls == 1
    assert manifest["status"] == "completed"
    assert manifest["summary"]["completed"] == 1
    assert manifest["usage"]["input_tokens"] == 1000
    assert manifest["usage"]["output_tokens"] == 200
    assert manifest["usage"]["total_tokens"] == 1200
    assert manifest["usage"]["cost_usd"] == pytest.approx(0.0044)
    assert manifest["limits"] == {"max_tokens": 20000, "max_usd": 0.5}
    ledger = (root / "logs" / "api_usage.jsonl").read_text(encoding="utf-8")
    entries = [json.loads(line) for line in ledger.splitlines() if line.strip()]
    assert len(entries) == 1
    assert entries[0]["total_tokens"] == 1200
    assert entries[0]["run_id"] == "real-test-001"
    assert entries[0]["authorized_by"] == "responsable de prueba"

    run_dir = root / "data" / "ocr-runs" / "real-test-001"
    transcription = json.loads(
        (run_dir / "pages" / "PUA-P0073.json").read_text(encoding="utf-8")
    )
    assert transcription["review_status"] == "machine_processed"
    assert transcription["text"] == "Oportet, a1 = Opta."
    assert transcription["transcription_id"] == "TR-PUA-P0073-v1-real-test-001"
    request = json.loads(
        (run_dir / "requests" / "PUA-P0073.json").read_text(encoding="utf-8")
    )
    assert isinstance(request["image_size_bytes"], int)
    assert "image_base64" not in request
    assert request["image_sha256"]
    assert list((root / "data" / "ocr-cache").glob("*.json"))

    # Segunda ejecución: la caché evita la llamada y no consume cupo.
    provider2 = FakeVisionProvider()
    provider2.transcribe_vision = lambda request: (_ for _ in ()).throw(  # type: ignore[method-assign]
        AssertionError("no debería llamarse a la API en un acierto de caché")
    )
    manifest2 = run_ocr(
        root,
        real=True,
        provider=provider2,
        run_id="real-test-002",
        authorized_by="responsable de prueba",
        max_tokens=1,
        max_usd=0.000001,
        now=NOW,
    )
    assert manifest2["status"] == "completed"
    assert manifest2["summary"]["cached"] == 1
    assert manifest2["usage"]["total_tokens"] == 0
    assert manifest2["usage"]["cost_usd"] == 0.0
    entries2 = [
        json.loads(line)
        for line in ledger.splitlines()
        if line.strip()
    ]
    assert len(entries2) == 1
    transcription2 = json.loads(
        (
            root / "data" / "ocr-runs" / "real-test-002" / "pages" / "PUA-P0073.json"
        ).read_text(encoding="utf-8")
    )
    assert transcription2["transcription_id"] == "TR-PUA-P0073-v1-real-test-002"
    assert transcription2["text"] == "Oportet, a1 = Opta."


def test_simulated_run_ignores_real_cache(tmp_path):
    root = make_project(tmp_path)
    run_ocr(
        root,
        real=True,
        provider=FakeVisionProvider(),
        run_id="real-cache-001",
        authorized_by="owner",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    manifest = run_ocr(root, simulated=True, run_id="sim-after-real-001", now=NOW)
    assert manifest["summary"]["cached"] == 0
    assert manifest["summary"]["completed"] == 1
    assert manifest["usage"]["total_tokens"] == 0
    transcription = json.loads(
        (
            root / "data" / "ocr-runs" / "sim-after-real-001" / "pages" / "PUA-P0073.json"
        ).read_text(encoding="utf-8")
    )
    assert transcription["text"] == ""
    assert transcription["review_status"] == "unprocessed"


def test_real_run_requires_explicit_authorization_limits_and_active_pricing(tmp_path):
    root = make_project(tmp_path, active_pricing=False)
    with pytest.raises(OcrRunError, match="authorized-by"):
        run_ocr(
            root,
            real=True,
            provider=FakeVisionProvider(),
            max_tokens=20000,
            max_usd=0.5,
            now=NOW,
        )
    with pytest.raises(PricingError, match="no están autorizadas"):
        run_ocr(
            root,
            real=True,
            provider=FakeVisionProvider(),
            authorized_by="owner",
            max_tokens=20000,
            max_usd=0.5,
            now=NOW,
        )
    root2 = make_project(tmp_path / "active", active_pricing=True)
    with pytest.raises(OcrRunError, match="max-tokens"):
        run_ocr(
            root2,
            real=True,
            provider=FakeVisionProvider(),
            authorized_by="owner",
            max_usd=0.5,
            now=NOW,
        )
    with pytest.raises(OcrRunError, match="presupuesto autorizado.*techo estimado"):
        run_ocr(
            root2,
            real=True,
            provider=FakeVisionProvider(),
            authorized_by="owner",
            max_tokens=20000,
            max_usd=0.01,
            now=NOW,
        )
    with pytest.raises(OcrRunError, match="presupuesto autorizado.*tokens"):
        run_ocr(
            root2,
            real=True,
            provider=FakeVisionProvider(),
            authorized_by="owner",
            max_tokens=100,
            max_usd=0.5,
            now=NOW,
        )


def test_invalid_model_output_stops_run_and_does_not_cache(tmp_path):
    root = make_project(tmp_path)
    bad = sample_model_output()
    bad["punctuation"]["signs"][0]["function"] = "inventada"
    provider = FakeVisionProvider(output=bad)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-bad-001",
        authorized_by="owner",
        max_tokens=20000,
        max_usd=0.5,
        page_retries=0,
        now=NOW,
    )
    assert manifest["status"] == "completed_with_errors"
    assert manifest["summary"]["failed"] == 1
    assert manifest["pages"][0]["status"] == "response_schema_failed"
    assert provider.calls == 1
    assert not (root / "data" / "ocr-cache").exists()
    # El consumo real de la llamada fallida sí queda contabilizado.
    entries = (root / "logs" / "api_usage.jsonl").read_text(encoding="utf-8")
    assert len([l for l in entries.splitlines() if l.strip()]) == 1


def test_incomplete_response_records_usage_and_stops(tmp_path):
    root = make_project(tmp_path)
    provider = FakeVisionProvider(status="incomplete", error="Respuesta incompleta: max_output_tokens")
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-inc-001",
        authorized_by="owner",
        max_tokens=20000,
        max_usd=0.5,
        page_retries=0,
        now=NOW,
    )
    assert manifest["status"] == "completed_with_errors"
    assert manifest["pages"][0]["status"] == "incomplete"
    assert manifest["usage"]["total_tokens"] == 1200
    assert manifest["usage"]["cost_usd"] == pytest.approx(0.0044)


def test_cli_ocr_run_dry_run_json_has_serializable_pricing(tmp_path):
    from typer.testing import CliRunner

    from imitatio.cli.main import app

    root = make_project(tmp_path)
    result = CliRunner().invoke(
        app, ["--root", str(root), "ocr", "run", "--sample", "1", "--json"]
    )
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["mode"] == "dry_run"
    assert data["pricing"]["status"] == "active"
    assert data["pricing"]["effective_date"] == "2026-12-28"
    assert data["totals"]["pending_worst_case_cost_usd"] is not None
    assert data["api_calls_made"] == 0
    assert not (root / "data" / "ocr-runs").exists()


def test_text_without_lines_is_flagged_for_review(tmp_path):
    root = make_project(tmp_path)
    output = sample_model_output()
    output["lines"] = []
    provider = FakeVisionProvider(output=output)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-no-lines-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert manifest["status"] == "completed"
    assert manifest["summary"]["needs_review"] == 1
    assert manifest["summary"]["completed"] == 0
    page = manifest["pages"][0]
    assert page["status"] == "needs_review"
    assert any("lines vacío" in warning for warning in page["warnings"])
    artifact = json.loads(
        (root / "data" / "ocr-runs" / "real-no-lines-001" / "pages" / "PUA-P0073.json").read_text(
            encoding="utf-8"
        )
    )
    assert artifact["review_status"] == "needs_review"
    assert artifact["text"] == "Oportet, a1 = Opta."


def test_text_with_punctuation_and_no_signs_is_flagged_for_review(tmp_path):
    root = make_project(tmp_path)
    output = sample_model_output()
    output["punctuation"]["signs"] = []
    provider = FakeVisionProvider(output=output)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-no-signs-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert manifest["summary"]["needs_review"] == 1
    page = manifest["pages"][0]
    assert page["status"] == "needs_review"
    assert any("punctuation.signs vacío" in warning for warning in page["warnings"])


def test_long_s_in_text_is_flagged_for_review(tmp_path):
    root = make_project(tmp_path)
    output = sample_model_output()
    output["text"] = "ſequitur"
    output["reading_text"] = "sequitur"
    output["lines"] = []
    output["punctuation"] = {
        "policy": "modern_values_with_function_label",
        "text": "sequitur",
        "signs": [],
    }
    provider = FakeVisionProvider(output=output)
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="real-long-s-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert manifest["summary"]["needs_review"] == 1
    page = manifest["pages"][0]
    assert any("s larga sin normalizar en text" in warning for warning in page["warnings"])


def test_previous_run_sends_context_and_uses_distinct_cache_key(tmp_path):
    root = make_project(tmp_path)
    first_provider = FakeVisionProvider()
    first = run_ocr(
        root,
        real=True,
        provider=first_provider,
        run_id="first-pass-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert first["status"] == "completed"
    first_key = first["pages"][0]["cache_key"]

    second_provider = FakeVisionProvider()
    second = run_ocr(
        root,
        real=True,
        provider=second_provider,
        run_id="second-pass-001",
        previous_run="first-pass-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert second["status"] == "completed"
    assert second["previous_run"] == "first-pass-001"
    assert second["selection"]["pass"] == "correction"
    assert second["summary"]["cached"] == 0
    assert second_provider.calls == 1
    request = second_provider.requests[0]
    assert "Transcripción previa de esta misma página" in request.user_text
    assert "Oportet, a1 = Opta." in request.user_text
    first_page = first["pages"][0]
    second_page = second["pages"][0]
    assert second_page["previous_run"] == "first-pass-001"
    assert second_page["previous_artifact"].endswith("PUA-P0073.json")
    assert second_page["cache_key"] != first_key
    run_meta = json.loads(
        (root / "data" / "ocr-runs" / "second-pass-001" / "requests" / "PUA-P0073.json").read_text(
            encoding="utf-8"
        )
    )
    assert run_meta["previous_run"] == "first-pass-001"
    assert run_meta["previous_artifact"].endswith("PUA-P0073.json")


def test_previous_run_text_only_omits_image_and_reduces_budget(tmp_path):
    root = make_project(tmp_path)
    first = run_ocr(
        root,
        real=True,
        provider=FakeVisionProvider(),
        run_id="text-only-first-001",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert first["status"] == "completed"
    with pytest.raises(OcrRunError, match="--text-only exige --previous-run"):
        build_plan(root, text_only=True, now=NOW)
    plan_vision = build_plan(root, previous_run="text-only-first-001", now=NOW)
    plan_text = build_plan(
        root, previous_run="text-only-first-001", text_only=True, now=NOW
    )
    vision_page = plan_vision["pages"][0]
    text_page = plan_text["pages"][0]
    assert vision_page["image_tokens"] > 0
    assert text_page["image_tokens"] == 0
    assert text_page["input_tokens"] < vision_page["input_tokens"]
    assert text_page["total_token_cap"] < vision_page["total_token_cap"]
    assert text_page["image_included"] is False

    provider = FakeVisionProvider()
    manifest = run_ocr(
        root,
        real=True,
        provider=provider,
        run_id="text-only-second-001",
        previous_run="text-only-first-001",
        text_only=True,
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert manifest["status"] == "completed"
    assert manifest["text_only"] is True
    assert manifest["selection"]["text_only"] is True
    assert provider.calls == 1
    request = provider.requests[0]
    assert request.include_image is False
    assert request.image_bytes == b""
    assert "Oportet, a1 = Opta." in request.user_text
    request_meta = json.loads(
        (
            root
            / "data"
            / "ocr-runs"
            / "text-only-second-001"
            / "requests"
            / "PUA-P0073.json"
        ).read_text(encoding="utf-8")
    )
    assert request_meta["image_included"] is False
    assert request_meta["image_size_bytes"] == 0
    assert (
        manifest["pages"][0]["cache_key"] != first["pages"][0]["cache_key"]
    )


def test_previous_run_requires_existing_artifacts(tmp_path):
    root = make_project(tmp_path)
    with pytest.raises(OcrRunError, match="No existe el run anterior"):
        run_ocr(root, previous_run="missing-run-001", now=NOW)
    first = run_ocr(
        root,
        real=True,
        provider=FakeVisionProvider(),
        run_id="first-pass-002",
        authorized_by="responsable de prueba",
        max_tokens=20000,
        max_usd=0.5,
        now=NOW,
    )
    assert first["status"] == "completed"
    artifact = root / "data" / "ocr-runs" / "first-pass-002" / "pages" / "PUA-P0073.json"
    artifact.unlink()
    with pytest.raises(OcrRunError, match="Falta la transcripción previa"):
        run_ocr(root, previous_run="first-pass-002", now=NOW)


def test_pricing_formula_handles_cached_tokens(tmp_path):
    root = make_project(tmp_path)
    pricing = get_model_pricing(root, "openai", "gpt-5.6-terra")
    # 1M entrada no cacheada ($2) + 1M cacheada ($0.2) + 1M salida ($12)
    cost = pricing.estimate_cost(
        input_tokens=2_000_000,
        cached_input_tokens=1_000_000,
        output_tokens=1_000_000,
    )
    assert cost == pytest.approx(14.2)
    with pytest.raises(PricingError):
        pricing.estimate_cost(input_tokens=10, cached_input_tokens=11, output_tokens=0)
