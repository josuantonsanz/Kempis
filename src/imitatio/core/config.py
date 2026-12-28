"""Carga de configuración y localización de la raíz del proyecto."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ENV_ROOT = "IMITATIO_ROOT"


class ConfigError(RuntimeError):
    """Error de configuración del proyecto."""


def find_project_root(start: Path | None = None) -> Path:
    """Localiza la raíz del proyecto (carpeta con config/project.yaml).

    Orden: variable de entorno IMITATIO_ROOT, `start` y sus ancestros, cwd y
    sus ancestros.
    """
    env = os.environ.get(ENV_ROOT)
    if env:
        root = Path(env).expanduser().resolve()
        if (root / "config" / "project.yaml").is_file():
            return root
        raise ConfigError(f"{ENV_ROOT}={env!r} no contiene config/project.yaml")

    candidates: list[Path] = []
    if start is not None:
        candidates.extend([Path(start).resolve(), *Path(start).resolve().parents])
    cwd = Path.cwd().resolve()
    candidates.extend([cwd, *cwd.parents])

    for candidate in candidates:
        if (candidate / "config" / "project.yaml").is_file():
            return candidate
    raise ConfigError(
        "No se encuentra la raíz del proyecto (config/project.yaml). "
        f"Ejecuta desde el repositorio o define {ENV_ROOT}."
    )


def load_yaml(path: Path) -> Any:
    if not path.is_file():
        raise ConfigError(f"No existe el archivo de configuración: {path}")
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_config(root: Path, relative_path: str) -> Any:
    return load_yaml(root / relative_path)


def load_project_config(root: Path) -> dict[str, Any]:
    data = load_yaml(root / "config" / "project.yaml")
    if not isinstance(data, dict):
        raise ConfigError("config/project.yaml debe contener un mapeo YAML")
    return data


def load_models_config(root: Path) -> dict[str, Any]:
    data = load_yaml(root / "config" / "models.yaml")
    if not isinstance(data, dict):
        raise ConfigError("config/models.yaml debe contener un mapeo YAML")
    return data
