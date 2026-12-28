"""Pinned, restartable weight downloads. Downloaded repositories are never executed."""

import json
from datetime import datetime, timezone
from pathlib import Path

from huggingface_hub import HfApi, snapshot_download

from .config import file_hash, model_root, write_json

REGISTRY = {
    "timestral_28m": {"repo_id": "mistralai/Timestral-28M", "license": "Modified MIT"},
    "timestral_209m": {"repo_id": "mistralai/Timestral-209M", "license": "Modified MIT"},
    "timesfm_3": {
        "repo_id": "google/timesfm-3.0-pytorch",
        "license": "timesfm-non-commercial-license-v1.0",
    },
    "chronos_2": {"repo_id": "amazon/chronos-2", "license": "Apache-2.0"},
}
PATTERNS = [
    "*.json",
    "*.safetensors",
    "*.safetensors.index.json",
    "*.md",
    "LICENSE*",
    "license*",
    "*.txt",
    "*.yaml",
    "*.yml",
    "*.model",
]


def download_models(model_ids, root=None, *, refresh=False):
    root = Path(root) if root is not None else model_root()
    path = root / "model_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"models": {}}
    failures = []
    for model_id in model_ids:
        spec = REGISTRY[model_id]
        previous = manifest["models"].get(model_id, {})
        revision = previous.get("revision") if not refresh else None
        try:
            if not revision:
                revision = HfApi().model_info(spec["repo_id"]).sha
            destination = root / model_id / revision
            print(f"Download {model_id} @ {revision}", flush=True)
            snapshot_download(
                spec["repo_id"],
                revision=revision,
                local_dir=destination,
                allow_patterns=PATTERNS,
                max_workers=2,
            )
            files = {
                str(p.relative_to(destination)).replace("\\", "/"): file_hash(p)
                for p in sorted(destination.rglob("*"))
                if p.is_file() and ".cache" not in p.parts
            }
            if not any(name.endswith(".safetensors") for name in files):
                raise ValueError("Nessun peso safetensors nel checkpoint: verificare il formato")
            manifest["models"][model_id] = {
                **spec,
                "revision": revision,
                "status": "downloaded",
                "path": destination.as_posix(),
                "files": files,
                "size_bytes": sum((destination / f).stat().st_size for f in files),
                "downloaded_at": datetime.now(timezone.utc).isoformat(),
                "license_review": "noncommercial_only"
                if model_id == "timesfm_3"
                else "terms_recorded_not_legal_approval",
            }
        except Exception as exc:
            manifest["models"][model_id] = {
                **spec,
                "revision": revision,
                "status": "failed",
                "error": str(exc),
            }
            failures.append(model_id)
            print(f"ERRORE {model_id}: {exc}", flush=True)
        write_json(path, manifest)
    if failures:
        raise RuntimeError(f"Download incompleti: {', '.join(failures)}; rieseguire per riprendere")
    return manifest


def verified_model(model_id, root=None):
    root = Path(root) if root is not None else model_root()
    manifest = json.loads((root / "model_manifest.json").read_text(encoding="utf-8"))
    entry = manifest["models"][model_id]
    if entry["status"] != "downloaded":
        raise ValueError(f"Checkpoint non disponibile: {model_id}")
    folder = root / model_id / entry["revision"]
    for file, expected in entry["files"].items():
        if file_hash(folder / file) != expected:
            raise ValueError(f"Hash checkpoint non valido: {model_id}/{file}")
    return folder, entry
