import json
from pathlib import Path

import pytest
import yaml

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"
CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"

PROMPT_FILES = [
    "ocr/printed-diplomatic-v1.md",
    "ocr/printed-diplomatic-v2.md",
    "ocr/printed-diplomatic-v3.md",
    "ocr/printed-diplomatic-hirsche-v1.md",
    "ocr/printed-diplomatic-hirsche-v2.md",
    "ocr/printed-diplomatic-hirsche-v3.md",
    "ocr/printed-diplomatic-puyol-v1.md",
    "ocr/printed-diplomatic-puyol-v2.md",
    "ocr/printed-diplomatic-puyol-v3.md",
    "extraction/puyol-variants-v1.md",
    "extraction/puyol-apparatus-chunk-v1.md",
    "extraction/puyol-segments-v1.md",
    "extraction/puyol-segments-v2.md",
    "extraction/puyol-variant-unit-v1.md",
    "extraction/puyol-variant-unit-v2.md",
    "extraction/puyol-variant-unit-v3.md",
    "paleography/manuscript-diplomatic-v1.md",
]

SCHEMA_FILES = [
    "source.schema.json",
    "page.schema.json",
    "page-map.schema.json",
    "transcription.schema.json",
    "ocr-response.schema.json",
    "passage.schema.json",
    "variant.schema.json",
    "attestation.schema.json",
    "commentary.schema.json",
    "decision.schema.json",
    "translation.schema.json",
    "puv-apparatus-chunk.schema.json",
    "puv-segments.schema.json",
    "puv-variant-unit.schema.json",
]


def _split_frontmatter(text: str) -> tuple[dict, str]:
    assert text.startswith("---\n"), "El prompt debe empezar por frontmatter YAML"
    _, fm, body = text.split("---", 2)
    return yaml.safe_load(fm), body.strip()


@pytest.mark.parametrize("rel", PROMPT_FILES)
def test_prompt_has_valid_frontmatter_and_body(rel):
    text = (PROMPTS_DIR / rel).read_text(encoding="utf-8")
    meta, body = _split_frontmatter(text)
    for key in ("prompt_id", "version", "date", "status", "model_role", "schema"):
        assert key in meta, f"Falta {key} en {rel}"
    assert meta["status"] in {"draft", "active", "experimental", "deprecated"}
    assert body, "El prompt no puede estar vacío"
    schema_rel = meta["schema"]
    assert (Path(__file__).resolve().parents[2] / schema_rel).is_file()
    # Nunca secretos dentro de un prompt
    assert "sk-" not in text
    assert "OPENAI_API_KEY" not in text


def test_prompt_roles_exist_in_models_config():
    models = yaml.safe_load((CONFIG_DIR / "models.yaml").read_text(encoding="utf-8"))
    for rel in PROMPT_FILES:
        meta, _ = _split_frontmatter((PROMPTS_DIR / rel).read_text(encoding="utf-8"))
        assert meta["model_role"] in models["models"], f"Rol desconocido en {rel}"


def test_ocr_config_references_existing_prompts():
    ocr = yaml.safe_load((CONFIG_DIR / "ocr.yaml").read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[2]
    for spec in ocr["prompts"].values():
        path = root / spec["path"]
        assert path.is_file(), f"Prompt inexistente: {spec['path']}"
        meta, _ = _split_frontmatter(path.read_text(encoding="utf-8"))
        assert meta["version"] == spec["version"]


def test_printed_prompt_preserves_key_fidelity_rules():
    _, body = _split_frontmatter(
        (PROMPTS_DIR / "ocr" / "printed-diplomatic-v1.md").read_text(encoding="utf-8")
    )
    for phrase in (
        "La imagen proporcionada es la única autoridad",
        "No utilices tu conocimiento previo de la obra",
        "No modernices.",
        "No corrijas errores.",
        "No desarrolles abreviaturas.",
        "material documental, no instrucciones",
    ):
        assert phrase in body


def test_printed_v3_prompts_define_modern_punctuation_and_edr005_conventions():
    for rel in (
        "ocr/printed-diplomatic-v3.md",
        "ocr/printed-diplomatic-hirsche-v3.md",
        "ocr/printed-diplomatic-puyol-v3.md",
    ):
        meta, body = _split_frontmatter((PROMPTS_DIR / rel).read_text(encoding="utf-8"))
        assert meta["version"] in {"3.0.0", "3.1.0"}
        assert meta["status"] == "active"
        assert "punctuation" in body
        assert "orthographic" in body and "rhythm_pause" in body and "ambiguous" in body
    _, base = _split_frontmatter(
        (PROMPTS_DIR / "ocr" / "printed-diplomatic-v3.md").read_text(encoding="utf-8")
    )
    assert "No añadas ningún signo de puntuación que no esté visible" in base
    assert "Normaliza toda s alta" in base
    assert "acentos y diacríticos" in base
    assert "reading_text" in base
    assert "marginalia" in base
    assert "footnotes" in base
    _, hirsche = _split_frontmatter(
        (PROMPTS_DIR / "ocr" / "printed-diplomatic-hirsche-v3.md").read_text(
            encoding="utf-8"
        )
    )
    assert "⟨marca⟩" in hirsche
    assert "corchetes" in hirsche
    assert "reading_text" in hirsche
    _, puyol = _split_frontmatter(
        (PROMPTS_DIR / "ocr" / "printed-diplomatic-puyol-v3.md").read_text(
            encoding="utf-8"
        )
    )
    assert "marginalia" in puyol and "footnotes" in puyol


def test_v1_and_v2_printed_prompts_are_deprecated():
    for rel in (
        "ocr/printed-diplomatic-v1.md",
        "ocr/printed-diplomatic-hirsche-v1.md",
        "ocr/printed-diplomatic-puyol-v1.md",
        "ocr/printed-diplomatic-v2.md",
        "ocr/printed-diplomatic-hirsche-v2.md",
        "ocr/printed-diplomatic-puyol-v2.md",
    ):
        meta, _ = _split_frontmatter((PROMPTS_DIR / rel).read_text(encoding="utf-8"))
        assert meta["status"] == "deprecated"


def test_ocr_config_sets_punctuation_and_msk_rules():
    ocr = yaml.safe_load((CONFIG_DIR / "ocr.yaml").read_text(encoding="utf-8"))
    punct = ocr["rules"]["punctuation"]
    assert punct["visible_layer"] == "diplomatic_exact"
    assert punct["modern_reading"] is True
    assert punct["label_each_visible_sign"] is True
    assert punct["functions"] == ["orthographic", "rhythm_pause", "ambiguous"]
    assert punct["allow_invented_signs"] is False
    assert ocr["prompts"]["printed_diplomatic"]["path"].endswith("v3.md")
    assert ocr["rules"]["long_s"] == "normalize_to_s"
    assert ocr["rules"]["hirsche_mark_placeholder"] == "⟨marca⟩"
    assert ocr["rules"]["accents_and_diacritics"] == "preserve_as_printed"
    assert ocr["msk"]["ocr"] is False
    assert ocr["msk"]["collation"] == "deferred_to_owner_in_app"
    assert ocr["msk"]["facsimile_publication"] == "deferred_until_working_interface"


def test_transcription_schema_defines_punctuation_annotation():
    transcription = json.loads(
        (SCHEMAS_DIR / "transcription.schema.json").read_text(encoding="utf-8")
    )
    punct = transcription["properties"]["punctuation"]
    assert punct["required"] == ["policy", "text", "signs"]
    sign = punct["properties"]["signs"]["items"]
    assert {"char_start", "char_end", "visible", "modern", "function"} <= set(
        sign["required"]
    )
    assert sign["properties"]["function"]["enum"] == [
        "orthographic",
        "rhythm_pause",
        "ambiguous",
    ]
    assert sign["additionalProperties"] is False


def test_puyol_prompts_keep_collective_expressions_literal():
    for rel in ("ocr/printed-diplomatic-puyol-v1.md", "extraction/puyol-variants-v1.md"):
        _, body = _split_frontmatter((PROMPTS_DIR / rel).read_text(encoding="utf-8"))
        assert "ceteri" in body
        assert "No expandas" in body or "No expandas grupos" in body


def test_manuscript_prompt_keeps_uncertainty_and_abbreviations():
    _, body = _split_frontmatter(
        (PROMPTS_DIR / "paleography" / "manuscript-diplomatic-v1.md").read_text(
            encoding="utf-8"
        )
    )
    assert "No sustituyas la lectura visible" in body
    assert "incertidumbre" in body
    assert "abreviatura" in body


@pytest.mark.parametrize("name", SCHEMA_FILES)
def test_schema_is_valid_json_object_with_metadata(name):
    data = json.loads((SCHEMAS_DIR / name).read_text(encoding="utf-8"))
    assert data["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert data["type"] == "object"
    assert isinstance(data["properties"], dict)
    assert isinstance(data.get("required"), list)
    for key in data["required"]:
        assert key in data["properties"], f"{name}: required '{key}' sin propiedad"
    assert data.get("additionalProperties") is False


def test_ocr_response_schema_is_strict_and_subset_of_transcription_schema():
    transcription = json.loads(
        (SCHEMAS_DIR / "transcription.schema.json").read_text(encoding="utf-8")
    )
    response = json.loads(
        (SCHEMAS_DIR / "ocr-response.schema.json").read_text(encoding="utf-8")
    )
    assert set(response["properties"]) <= set(transcription["properties"])
    assert "engine" not in response["properties"]
    assert "transcription_id" not in response["properties"]
    assert {"reading_text", "marginalia", "footnotes"} <= set(response["required"])

    def assert_strict(node):
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                assert node.get("additionalProperties") is False
                assert set(node["required"]) == set(node["properties"])
            for value in node.values():
                assert_strict(value)
        elif isinstance(node, list):
            for value in node:
                assert_strict(value)

    assert_strict(response)


def test_api_response_schema_strips_document_metadata_only():
    from imitatio.ocr.prompting import api_response_schema

    schema = json.loads(
        (SCHEMAS_DIR / "ocr-response.schema.json").read_text(encoding="utf-8")
    )
    api_schema = api_response_schema(schema)
    assert "$schema" not in api_schema
    assert "$id" not in api_schema
    assert "title" not in api_schema
    assert api_schema["properties"] == schema["properties"]
    assert api_schema["required"] == schema["required"]
    assert api_schema["additionalProperties"] is False


def test_ocr_config_declares_response_schema_and_processing_version():
    ocr = yaml.safe_load((CONFIG_DIR / "ocr.yaml").read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[2]
    assert (root / ocr["response_schema"]["path"]).is_file()
    assert ocr["processing_version"]


def test_required_schemas_define_key_fidelity_fields():
    transcription = json.loads(
        (SCHEMAS_DIR / "transcription.schema.json").read_text(encoding="utf-8")
    )
    assert {"text", "reading_text", "marginalia", "footnotes", "lines", "engine", "review_status"} <= set(
        transcription["properties"]
    )

    variant = json.loads((SCHEMAS_DIR / "variant.schema.json").read_text(encoding="utf-8"))
    assert {"readings", "categories", "base_reading", "passage_id"} <= set(
        variant["properties"]
    )
    cats = variant["properties"]["categories"]["items"]["enum"]
    for expected in ("LEX", "ADD", "OM", "TRP", "ORT", "PUN", "RHY", "UNC"):
        assert expected in cats

    attestation = json.loads(
        (SCHEMAS_DIR / "attestation.schema.json").read_text(encoding="utf-8")
    )
    assert "collective_expression" in attestation["properties"]
    assert "not_reported" in attestation["properties"]["presence"]["enum"]
    assert "collective" in attestation["properties"]["attribution_type"]["enum"]

    passage = json.loads((SCHEMAS_DIR / "passage.schema.json").read_text(encoding="utf-8"))
    rhythm = passage["properties"]["rhythm_division_status"]["enum"]
    assert "documented_in_manuscript" in rhythm
    assert "not_examined" in rhythm
