"""Proveedor simulado para probar el pipeline sin red ni coste.

No genera texto latino: devuelve una respuesta estructuralmente válida con
`text` vacío y una nota explícita de simulación. Sus artefactos se marcan como
simulados y nunca deben promoverse a transcripción editorial.
"""

from __future__ import annotations

import json

from imitatio.api.base import ProviderResponse, VisionProvider, VisionRequest


def simulated_output() -> dict:
    return {
        "text": "",
        "reading_text": "",
        "lines": [],
        "marginalia": [],
        "footnotes": [],
        "illegible": [],
        "abbreviations": [],
        "punctuation": {
            "policy": "modern_values_with_function_label",
            "text": "",
            "signs": [],
        },
        "notes": ["Proveedor simulado: sin transcripción real."],
    }


class SimulatedProvider(VisionProvider):
    name = "simulated"

    def transcribe_vision(self, request: VisionRequest) -> ProviderResponse:
        output = simulated_output()
        return ProviderResponse(
            provider=self.name,
            requested_model=request.model,
            response_model="simulated",
            response_id=f"sim-{request.image_sha256[:12]}",
            status="completed",
            output_text=json.dumps(output, ensure_ascii=False),
            input_tokens=0,
            output_tokens=0,
            cached_tokens=0,
            raw={
                "id": f"sim-{request.image_sha256[:12]}",
                "status": "completed",
                "model": "simulated",
                "simulated": True,
            },
            attempts=1,
            elapsed_ms=0,
        )
