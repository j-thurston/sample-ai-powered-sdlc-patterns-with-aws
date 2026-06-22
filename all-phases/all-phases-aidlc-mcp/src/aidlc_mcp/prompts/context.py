"""Build context for phase instruction template interpolation."""

from ..state.models import Manifest


def build_context(manifest: Manifest, blocks_available: bool = False) -> dict:
    return {
        "project_type": manifest.project_type,
        "languages": ", ".join(manifest.languages) or "unknown",
        "frameworks": ", ".join(manifest.frameworks) or "none",
        "scope": manifest.scope,
        "blocks_available": blocks_available,
        "feature_id": manifest.feature_id,
    }
