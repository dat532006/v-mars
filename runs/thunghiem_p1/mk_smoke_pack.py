"""Build a smoke-test aic_ranked_csv for the 24-query round-1 rehearsal.

Purpose: exercise the upload FORMAT and PIPELINE end to end (packer,
--query-files gate, validator, the real BTC upload endpoint) before real
retrieval results exist. Frame ids are real (drawn from the reshot corpus,
so provenance checks pass); they are NOT retrieval answers. Not committed --
scratch for tonight's rehearsal only.
"""
import json, csv, pathlib, itertools

rows = [json.loads(l) for l in open("data/aic_corpus_so400m_reshot/rows.jsonl", encoding="utf-8")]
by_vid: dict[str, list[int]] = {}
for r in rows:
    by_vid.setdefault(r["video_id"], []).append(r["frame_idx"])
for v in by_vid:
    by_vid[v].sort()
vids = sorted(by_vid)
vid_cycle = itertools.cycle(vids)

manifest = [json.loads(l) for l in open("runs/thunghiem_p1/manifest.jsonl", encoding="utf-8")]

out = pathlib.Path("runs/thunghiem_p1/smoke_ranked.csv")
with out.open("w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
    qa_i = 0
    for entry in manifest:
        qid, qtype = entry["query_id"], entry["type"]
        if qtype == "trake":
            n = entry["n_events"]
            v = next(vid_cycle)
            frames = by_vid[v][:n] if len(by_vid[v]) >= n else (by_vid[v] * n)[:n]
            w.writerow([qid, 1, v, ",".join(str(f) for f in frames), ""])
        elif qtype == "qa":
            v = next(vid_cycle)
            f = by_vid[v][0]
            # Deliberately exercise the two trickiest CSV escaping cases.
            answers = [
                "Ba người, gồm nam và nữ",   # comma inside the answer
                'Anh ấy nói "Xin chào"',      # embedded double quotes
                "Chưa xác định",
            ]
            w.writerow([qid, 1, v, f, answers[qa_i % len(answers)]])
            qa_i += 1
        else:  # kis
            v1 = next(vid_cycle)
            v2 = next(vid_cycle)
            w.writerow([qid, 1, v1, by_vid[v1][0], ""])
            w.writerow([qid, 2, v2, by_vid[v2][0], ""])

print("wrote", out)
