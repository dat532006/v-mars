"""Split the merged rehearsal query pack into the two STANDALONE layouts the
0.5240 lineage actually ran on.

The merged file (``queries_pack.jsonl``) carries ``query_en`` *and* ``query_vi``
on the same entry. ``backend/aic/query_lang.query_texts`` then routes the
lexical channel to Vietnamese for every arm, including the two English arms --
which is not the configuration that was ever scored (see the rehearsal report
B2). The scored lineage used two separate files:

    data/eval/queries_btc_vi2en_vinai.jsonl   -> only query_en  (lexical = en)
    data/eval/queries_btc_vi.jsonl            -> only query_vi  (lexical = vi)

This reproduces that layout for the 81-query rehearsal set without touching the
source pack.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / "a1_rehearsal" / "queries_pack.jsonl"
EN_OUT = ROOT / "queries_en_standalone.jsonl"
VI_OUT = ROOT / "queries_vi_standalone.jsonl"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    entries = [
        json.loads(line)
        for line in SRC.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    en_lines, vi_lines = [], []
    for entry in entries:
        en = (entry.get("query_en") or "").strip()
        vi = (entry.get("query_vi") or "").strip()
        if not en or not vi:
            raise SystemExit(f"{entry['id']}: needs both columns, got en={bool(en)} vi={bool(vi)}")
        en_lines.append(json.dumps({"id": entry["id"], "type": entry["type"], "query_en": en},
                                   ensure_ascii=False))
        vi_lines.append(json.dumps({"id": entry["id"], "type": entry["type"], "query_vi": vi},
                                   ensure_ascii=False))

    EN_OUT.write_text("\n".join(en_lines) + "\n", encoding="utf-8")
    VI_OUT.write_text("\n".join(vi_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "source": str(SRC).replace("\\", "/"),
        "source_sha256": sha256(SRC),
        "queries": len(entries),
        "en_path": str(EN_OUT).replace("\\", "/"),
        "en_sha256": sha256(EN_OUT),
        "vi_path": str(VI_OUT).replace("\\", "/"),
        "vi_sha256": sha256(VI_OUT),
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
