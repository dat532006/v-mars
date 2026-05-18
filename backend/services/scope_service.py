"""Scope resolution service."""

import json

from backend.config import settings
from backend.database.connection import get_connection


class ScopeService:
    @staticmethod
    def resolve_search_scope(filters) -> tuple[list[str] | None, list[str], str | None]:
        """Resolve scope_id/video_ids into a final video_id filter."""
        warnings: list[str] = []
        explicit_video_ids = filters.video_ids or []
        scope_id = filters.scope_id

        if not scope_id or scope_id == settings.default_scope_id:
            return (explicit_video_ids or None), warnings, None

        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT video_ids_json FROM data_scopes WHERE scope_id = ?",
                (scope_id,),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            return None, warnings, f"Unknown scope_id: {scope_id}"

        scope_video_ids = json.loads(row["video_ids_json"])
        if explicit_video_ids:
            scope_set = set(scope_video_ids)
            video_ids = [video_id for video_id in explicit_video_ids if video_id in scope_set]
            warnings.append("Applied intersection of scope_id and explicit video_ids")
        else:
            video_ids = scope_video_ids

        return video_ids, warnings, None
