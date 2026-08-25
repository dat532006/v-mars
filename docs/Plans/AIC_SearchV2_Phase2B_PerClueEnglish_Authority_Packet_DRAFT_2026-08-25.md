# AIC Search V2 Phase 2B — Per-Clue English Authority Packet — DRAFT

## Executive state

```text
AUTHORITY_BASE_SHA=c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb
HEAD_AT_START_EXACT=true
PHASE0B_LOCK_EXACT=true
PHASE2A_AUTHORITY_EXACT=true
ORIGINAL_BLOCKER=PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED
EXISTING_PER_CLUE_ENGLISH_AUTHORITY_PRESENT=false
TRANSLATOR_PINNABLE=true
TRANSLATOR_DETERMINISTIC=true
RECOMMENDED_TRANSLATOR_STRATEGY=REUSE_EXISTING_PINNED_TRANSLATOR
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_STATUS=AUTHORITY_DRAFT_NEEDS_REMEDIATION
PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED=true
READY_FOR_PHASE2B_ENGLISH_AUTHORITY_HUMAN_REVIEW=false
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_IMPLEMENTATION=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_IMPLEMENTATION_STARTED=false
HUMAN_APPROVAL_COMPLETE=false
AUTHORITY_LOCKED=false
TRANSLATION_QUALITY=NOT_EVALUATED
TRANSLATION_QUALITY_GATE=HUMAN_REVIEW_REQUIRED
BTC_Q16_TRAKE_AUTHORITY_AMENDMENT_STATUS=REQUIRED_NOT_IMPLEMENTED
NEXT_ACTION=APPLY_AND_LOCK_BTC_Q16_TRAKE_N_EVENTS_3_AUTHORITY_AMENDMENT
```

Draft này hoàn tất cấu trúc, identity và contract evidence. Theo lệnh dừng inference, không có candidate English nào được suy đoán hoặc tái sinh: 41/41 binding rows có mặt nhưng đều fail-closed với `CANDIDATE_TRANSLATION_NOT_CAPTURED`. Human review/freeze phải chờ amendment BTC q16 được áp dụng và lock, rồi chờ một remediation session riêng được authorize.

## Exact lineage and authority verification

- Worktree bắt đầu sạch tại `c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb`; đây là Phase0B lock SHA và direct child của `d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60`.
- Phase2A authority chain: `ae1af4def81c6d5170308312ec4c9eeefd5b8ab9` → `0847e57c29594faf1b85184a41b334bedd77ab38` → `613cf9c140973985d03c9801a12a0fd3922f737e`; profile `P2A-PROFILE-SAFE-CANDIDATE-V1` / `035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756`.
- Phase1B authority/implementation: `71d720601a2fda92433b31c7dafbe17feb2b426c` / `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f`.
- Rebuild từ 25 exact records trong frozen English companion/source package khớp 25/25 Phase2A `source_plan_digest`; phát 41/41 required semantic clues.

## Original blocker re-verification

`DEFAULT_ARMS` khóa arm1/arm2 `query_source=en` và arm3 `query_source=vi`. `SemanticClueV1` chỉ có `clue_text`, exact span/hash và semantic metadata; không có English field. `AicSearchService.run_arm` đưa `query_en` vào arm1/arm2 và `query_vi` vào arm3.

`AicSearchService.translate` hiện dùng RAM dict keyed chỉ bằng `query_vi.strip()`. Cache value không giữ model/revision/config/source-plan/clue provenance; hit trả source `cache` dù entry ban đầu là typed hay NMT. Miss chỉ dùng live `VinaiTranslator` khi `allow_nmt=true`. Vì vậy exact checkpoint không có per-clue English authority.

Frozen `data/eval/queries_p1_vi2en_vinai.jsonl` có 25 full-query rows và provenance chuỗi `btc_package_2026`; nó không bind 41 clue IDs/source-plan digests, không pin model revision/config và không thể bị split/align heuristically. q16 có event translations phục vụ legacy TRAKE nhưng vẫn không phải contract chung cho 41 Phase1B clues.

## Exact translator-stack audit

| Field | Exact candidate value |
|---|---|
| TRANSLATOR_IMPLEMENTATION_SYMBOL | `backend.aic.translate.VinaiTranslator` called by `backend.aic.service.AicSearchService.translate` |
| TRANSLATOR_MODEL_ID | `vinai/vinai-translate-vi2en-v2` |
| TRANSLATOR_MODEL_REVISION | `ae7baa85da07dbe8e23ac26a9f5ef560c17e2138` |
| TRANSLATOR_LOCAL_SNAPSHOT_PATH | `D:\hf-cache\hub\models--vinai--vinai-translate-vi2en-v2\snapshots\ae7baa85da07dbe8e23ac26a9f5ef560c17e2138`; diagnostic path only, excluded from semantic digest |
| TRANSLATOR_SNAPSHOT_GIT_OR_TREE_DIGEST | `3aba0698089a748ac3762638594a54f54f88edbc4bcb8e13b4a932ced4ee378c` |
| TRANSLATOR_WEIGHT_SHA256 | `cd3762c85e4c09e84aac3eec2dabcbc2db9160f13ddd806f44ca283e5cb4acd8` |
| TOKENIZER_IDENTITY | `MBartTokenizer`; vi_VN=66770; en_XX=66750; sentencepiece SHA-256 `cdbd2277deee13a943b702c0131ea9034d00c2288f332ee0c5fea520b07ea936` |
| SOURCE_LANGUAGE_CONFIG | `vi_VN`; exact clue text; intrinsic `_sentences` only |
| TARGET_LANGUAGE_CONFIG | `en_XX`; decoder start token 66750 |
| DECODE_CONFIG | `do_sample=false; num_beams=5; early_stopping=true; max_length=512; length_penalty=1.0; forced_eos=2` |
| SAMPLING_ENABLED | `false` |
| NETWORK_REQUIRED | `false` under candidate resolver |
| LOCAL_FILES_ONLY_POSSIBLE | `true`; proven offline from exact snapshot |
| CURRENT_CACHE_PATH | `IN_MEMORY_PROCESS_ONLY` (`AicSearchService._translations`) |
| CURRENT_CACHE_KEY | `(query_vi or '').strip()` |
| CURRENT_CACHE_PROVENANCE | `UNRESOLVED`; typed/NMT origin and model identity are not stored in values |
| REPEAT_DETERMINISM | `PASS`, 100 resolutions over 6 representative current-year clues |

Current code is not itself pinned because `from_pretrained` omits `revision` and `local_files_only`. The existing underlying stack is genuinely pinnable because the complete exact local snapshot is present and loaded offline. Future implementation must use the locked revision/artifact and config; it may not call mutable `main` or network resolution.

### Snapshot artifacts

| Relative file | Bytes | SHA-256 | Semantic identity |
|---|---:|---|---|
| `.gitattributes` | 1519 | `11ad7efa24975ee4b0c3c3a38ed18737f0658a5f75a0a96787b576a78a023361` | snapshot tree only |
| `config.json` | 1411 | `6c54363338965c9372344013821c0d2cc225cd18cb7937d0867e27099bb643fe` | yes |
| `generation_config.json` | 200 | `94d7c8e64fbffa9466b0d95fa03f2b9d94e0761c91ce5b4cc9e666c2736c3f5a` | yes |
| `pytorch_model.bin` | 1693231033 | `cd3762c85e4c09e84aac3eec2dabcbc2db9160f13ddd806f44ca283e5cb4acd8` | yes |
| `README.md` | 1332 | `a86c785e84af5a3d9f2c93200fb82d361d2eb28344995f098c01dd75c38c290f` | snapshot tree only |
| `sentencepiece.bpe.model` | 1411795 | `cdbd2277deee13a943b702c0131ea9034d00c2288f332ee0c5fea520b07ea936` | yes |

`TRANSLATOR_IDENTITY_DIGEST=c7c8a7ee08eee6725197d306247f31181dcb8e65d20ef755020eacdc7fce9946`

`TRANSLATOR_CONFIG_DIGEST=8dd4ec4527e94a2e170f50868bcfa65133157f62e582187b0155f5cf09912e48`

Exact canonical resolver config:

```json
{
  "cache_policy": "exact_binding_key_only_with_full_provenance_validation",
  "decoding": {
    "decoder_start_token": "en_XX",
    "decoder_start_token_id": 66750,
    "do_sample": false,
    "early_stopping": true,
    "forced_eos_token_id": 2,
    "length_penalty": 1.0,
    "max_length": 512,
    "num_beams": 5,
    "num_return_sequences": 1,
    "skip_special_tokens": true
  },
  "failure_policy": "required_clue_fail_closed_atomic_visual_v1",
  "model_id": "vinai/vinai-translate-vi2en-v2",
  "model_revision": "ae7baa85da07dbe8e23ac26a9f5ef560c17e2138",
  "output_serialization": {
    "additional_strip": false,
    "semantic_post_edit": "none",
    "sentence_joiner": "U+0020",
    "unicode_normalization": "none"
  },
  "preprocessing": {
    "empty_sentence_drop": true,
    "input": "exact_validated_clue_text",
    "outer_strip": true,
    "semantic_normalization": "none",
    "sentence_split_regex": "(?<=[.!?])\\s+",
    "sentence_strip": true
  },
  "resolver_version": "per-clue-english-resolver-v1",
  "runtime": {
    "device": "cpu",
    "local_files_only": true,
    "model_eval": true,
    "network_allowed": false,
    "package_versions": {
      "huggingface-hub": "1.15.0",
      "protobuf": "7.35.1",
      "safetensors": "0.8.0",
      "sentencepiece": "0.2.2",
      "tokenizers": "0.22.2",
      "torch": "2.12.0",
      "transformers": "5.14.1"
    },
    "python": "3.14.2",
    "torch_deterministic_algorithms": true,
    "torch_interop_threads": 14,
    "torch_intraop_threads": 14,
    "torch_no_grad": true
  },
  "schema_version": 1,
  "source_language": "vi_VN",
  "target_language": "en_XX",
  "tokenizer": {
    "artifact": "sentencepiece.bpe.model",
    "artifact_sha256": "cdbd2277deee13a943b702c0131ea9034d00c2288f332ee0c5fea520b07ea936",
    "class": "transformers.models.mbart.tokenization_mbart.MBartTokenizer",
    "max_length": 512,
    "padding": true,
    "return_tensors": "pt",
    "src_lang": "vi_VN",
    "src_lang_id": 66770,
    "truncation": true
  }
}
```

## PerClueEnglishBindingV1 closed contract

Exact fields (unknown/missing fields reject):

```text
schema_version, binding_schema_version, query_id, source_plan_digest, source_sha256, clue_id, clue_text_vi, clue_source_span, clue_excerpt_sha256, source_language, target_language, resolver_version, resolution_source, override_authority_digest, translator_model_id, translator_model_revision, translator_artifact_digest, translator_config_digest, translator_identity_digest, status, query_en, query_en_sha256, stop_reason, canonical_digest
```

`status` registry: `resolved|failed`. For `resolved`, `query_en` is a non-empty exact string, SHA matches, and `stop_reason=null`. For `failed`, `query_en=null`, `query_en_sha256=null`, and one stable stop reason is required. `resolution_source` is `frozen_override|pinned_translator`; no best-effort status exists.

Canonicalization is UTF-8, sorted keys, compact separators, `ensure_ascii=false`, `allow_nan=false`, no trailing newline, and self-excluding `canonical_digest`. No latency, timestamp, absolute path or mutable cache location participates.

## PerClueEnglishEnvelopeV1

Exact fields (unknown/missing fields reject):

```text
schema_version, envelope_schema_version, source_plan_digest, resolver_version, translator_identity_digest, override_authority_digest, status, bindings, warnings, canonical_digest
```

`status=complete` iff every selected clue resolves. `partial` iff every required selected clue resolves and at least one optional selected clue fails. `failed` iff at least one required selected clue fails. Bindings retain exact source-clue order; warnings use a closed registry `SOURCE_PLAN_PARTIAL_COVERAGE|OPTIONAL_CLUE_BINDING_FAILED`.

## Exact binding, provenance and invalidation

```text
BINDING_KEY=(source_plan_digest, clue_id, clue_excerpt_sha256)
FUZZY_CACHE_ALLOWED=false
```

Before lookup/translation, resolver validates the full Phase1B plan canonical digest, source SHA, clue ID, exact span/text and excerpt SHA. Cache hit never bypasses validation. Changes to source plan/clue identity, resolver version, model revision/artifacts, tokenizer/preprocessing, decode config or approved override table invalidate affected authority.

## Fail-closed and atomic visual semantics

- Resolve every required selected clue before any structured Phase2B visual dispatch.
- If one required binding fails: envelope `failed`, `SUPPLEMENTAL_VISUAL_EXECUTION_AUTHORIZED=false`, `ACTUAL_SUPPLEMENTAL_VISUAL_CALLS=0` for that envelope. Legacy raw full-query baseline survives exactly once; no required clue is dropped and arm3-only is forbidden.
- If an optional clue fails: execute no arm1/arm2/arm3 for that clue, keep other required/authorized clues, envelope `partial`, and preserve per-clue atomicity.

## Override and unseen-query strategy

1. Validate exact source plan and clue identity.
2. Exact lookup in frozen approved override table by binding key.
3. On exact hit, return the exact approved English and override authority digest.
4. On miss, use the exact pinned local translator/config for future R2/R3 clues.
5. Never fuzzy-match. If translator/artifact/config is unavailable or mismatched, fail closed as above.

The draft contains all 41 exact binding identities (`EXACT_OVERRIDE_COUNT=0`, `TRANSLATOR_FALLBACK_COUNT=0`). Candidate English was not captured before inference was stopped, so every row is explicitly failed/null. A later separately authorized remediation may populate candidates; only human-approved/modified strings can become frozen exact overrides.

## Current-year generation

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_CLUE_COUNT=41
CURRENT_YEAR_REQUIRED_CLUE_COUNT=41
CURRENT_YEAR_BINDING_ROW_COUNT=41
CURRENT_YEAR_BINDING_RESOLVED_COUNT=0
CURRENT_YEAR_BINDING_FAILED_COUNT=41
CURRENT_YEAR_UNRESOLVED_COUNT=41
EXACT_OVERRIDE_COUNT=0
TRANSLATOR_FALLBACK_COUNT=0
CURRENT_YEAR_FIXTURE_REVIEW_STATUS=PENDING
TRANSLATION_QUALITY=NOT_EVALUATED
TRANSLATION_QUALITY_GATE=HUMAN_REVIEW_REQUIRED
```

q12 has exactly one binding for actual `sem-001`; no suffix clue was invented. q22 keeps its actual clue identity; ASR remains requested-unavailable and was not executed. q8/q14 and all other duplicate/equal texts retain separate source identities and rows. Không row nào có candidate English trong draft này.

## BTC q16 TRAKE amendment gate (record-only; not implemented)

```text
BTC_Q16_TRAKE_N_EVENTS=3
BTC_Q16_TRAKE_SUBMISSION_FRAME_ID_COUNT=3
BTC_Q16_TRAKE_AUTHORITY_AMENDMENT_STATUS=REQUIRED_NOT_IMPLEMENTED
Q16_PHASE1B_SEMANTIC_CLUE_COUNT=3
Q16_TRANSLATION_BINDING_CHANGED=false
PHASE1B_CHANGED=false
PHASE1C_CHANGED=false
PHASE2A_CHANGED=false
NEXT_ACTION=APPLY_AND_LOCK_BTC_Q16_TRAKE_N_EVENTS_3_AUTHORITY_AMENDMENT
```

Clarification này chỉ thiết lập gate kế tiếp. Nó không regenerate translation, không thêm/bớt semantic clue, không đổi q16 binding và không sửa authority cũ trong session này.

## Candidate translations requiring explicit human attention

Các row dưới đây là ví dụ identity cần human attention sau remediation; Candidate English hiện để trống có chủ ý:

| query/clue | Vietnamese | Candidate English | Attention |
|---|---|---|---|
| `query-p1-4-kis/sem-001` | Một đàn sư tử đang nghỉ ngơi và leo trèo trên các bục gỗ trong khu nuôi dưỡng, phía trước có bảng thông tin của London Zoo phục vụ công tác theo dõi và bảo tồn động vật.. |  | Candidate not captured; later review must preserve London Zoo context. |
| `query-p1-12-kis/sem-001` | Có thể thấy trong cảnh quay có 4 tài xế xe ôm công nghệ trong trạm xăng, trong đó 3 người đứng đợi còn 1 người lái xe từ trái sang phải khung hình. |  | Candidate not captured; later review must preserve `xe ôm công nghệ` meaning. |
| `query-p1-15-qa/sem-002` | Không tính bảng chú giải, có bao nhiêu vị trí ghi nhận động đất cấp độ 4? |  | Candidate not captured; later review must verify negation and earthquake-level meaning. |
| `query-p1-16-trake/sem-003` | E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân. |  | Candidate not captured; q16 translation binding is unchanged in this session. |
| `query-p1-23-kis/sem-001` | Hình ảnh giáo viên nam mặc sơ mi trắng, thắt cà vạt tối màu, nổi bật trên phông nền xanh dương đậm có hoa văn mờ.<br><br>Slide bài giảng Nền trắng với khung viền màu hồng tím, phía trên có thanh tiêu đề xanh dương chứa họa tiết địa cầu và mũi tên vàng/xanh ngọc. Bên dưới là sơ đồ 3 tầng được liên kết bởi các mũi tên xanh ngọc trỏ xuống:<br><br>Tầng 1: 2 khối hộp được bao bởi 1 khối hộp cam.<br><br>Tầng 2: 1 khối hộp lớn màu xanh dương đậm ở chính giữa.<br><br>Tầng 3: 2 khối hộp được bao bởi 1 khối hộp xanh lá cây. |  | Candidate not captured; later review must preserve all numbers and spatial relations. |

`TRANSLATION_QUALITY=NOT_EVALUATED` and `TRANSLATION_QUALITY_GATE=HUMAN_REVIEW_REQUIRED`. The decision sheet contains the full untruncated 41-row table; no row is human-approved.

## Synthetic contract coverage

24 cases: simple visual, multiple clauses, temporal phrase, count, comparison, negation, named person, place, brand, numbers, units, mixed Vietnamese/English, quoted text, punctuation, parentheses, hyphen/slash, Vietnamese Unicode accents, repeated identical text under distinct clue IDs, same clue ID under a different plan digest, empty input, tampered hash, unknown field and unknown schema version. They are contract evidence, not translation GT.

## Determinism evidence

```text
REPEAT_DETERMINISM_EXECUTIONS=100
REPRESENTATIVE_GROUPS=6
GROUPS=short_visual,long_multiclause_ocr_numbers,numbers_relation,named_entity_ocr,negation_count_ocr,mixed_quoted_asr
UNIQUE_DECODED_OUTPUTS_PER_GROUP=1
REPEAT_DETERMINISM=PASS
OFFLINE_EXACT_SNAPSHOT=true
TORCH_DETERMINISTIC_ALGORITHMS=true
```

This establishes repeat stability on the pinned CPU/runtime only; it does not establish semantic quality or a universal cross-device performance/bitwise claim.

## Performance scope

`PER_CLUE_TRANSLATION_INCREMENTAL_PERFORMANCE_AUTHORITY=NOT_ESTABLISHED`. Diagnostic translation work in this authority session does not change Phase0B ceilings: P95 `2812 ms`, peak RSS `4891 MiB`. Later Phase2B benchmark must include actual resolver cost.

## Findings and scope ledger

```text
BLOCKER_COUNT=2
BLOCKER_1=BTC_Q16_TRAKE_N_EVENTS_3_AUTHORITY_AMENDMENT_NOT_LOCKED
BLOCKER_2=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PHASE2B_CODE_CHANGED=false
LEGACY_TRANSLATION_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
GITATTRIBUTES_CHANGED=false
POST_CLARIFICATION_TRANSLATION_INFERENCE_EXECUTED=false
RETRIEVAL_EXECUTED=false
OCR_EXECUTED=false
ASR_EXECUTED=false
```

Known P2 is preserved. Candidate JSON/JSONL are written as exact LF UTF-8 bytes and pinned by content/Git-blob hashes; `.gitattributes` remains unchanged. The two blockers are explicit authority gates, not claims of runtime defects.

## Candidate artifact identities

- Fixture: `docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Fixtures_CANDIDATE_2026-08-25.jsonl`; SHA-256 `bb2a6d41188be8e2ba947aa73056b03d202eccd19c9a4aefa8acb6c35c60094a`; Git blob `98b6b00d60dec31546094ae106ded135acbd8b97`; 66 records.
- Manifest: `docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_CANDIDATE_2026-08-25.json`; SHA-256 `35f99f1c730ed71ec31564fc78818ba9e20e7f2b8eed1c0e0603dc9e6ef09656`; canonical digest `fcd96669e6d1c07a0aa9e05cf85d4172d198659a120ebc383ee0a94937b097a3`.
- Decision sheet: `docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Human_Decision_Sheet_DRAFT_2026-08-25.md`; 20 decisions and 41-row review table; all `PENDING`.

## Human gate and next action

First apply and lock the BTC q16 TRAKE `n_events=3` / exactly-three-frame-IDs amendment in a separate authorized session. Only afterward may a separately authorized remediation populate the 41 missing candidates, followed by human review of all rows and P2B-EN-D001..D020. This draft cannot be frozen and Phase2B implementation must not restart from it.
