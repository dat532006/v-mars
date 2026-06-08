# CONTRACT - UI W3 M1: Canonical Types, Mock Scenarios, Dependency Gates

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuan:** W3 (2/6 -> 8/6/2026)
> **Nguon:** `docs/TaskBrief/UIEngineer/phase1/w3.md`, Task 3.7
> **Nhanh:** `feature/W3-ui-video-preview-temporal`
> **Phien ban:** v3.2 - ReactPlayer-aligned revision
> **Trạng thái:** APPROVED — 2026-06-08 — Leader; real temporal/preview QA bi gate boi Leader ACK tai Section 4

---

## 0. Tai lieu da doc va source-of-truth

| #   | Tai lieu                                        | Quy dinh ap dung                                                                                    |
| --- | ----------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| 1   | `docs/VibeCode.md`                              | No code truoc approve; moi lan sua file code <=200 dong; khong import lau                           |
| 2   | `docs/Guideline.md`                             | Single source of truth; Accuracy > Features                                                         |
| 3   | `docs/Conventions/Rule.md`                      | React/Vite/Tailwind; khong hallucinate feature/API; ton trong ownership                             |
| 4   | `docs/Conventions/WorkFlow.md`                  | Contract phai co checklist, risk, code sketch, dependency                                           |
| 5   | `docs/Conventions/CodingStandard.md`            | Moi API call boc trong custom hook; type-safe; API envelope thong nhat                              |
| 6   | `docs/Architecture/architecture_overview.md`    | M12 la UI human-in-the-loop; `/api/frame` va `/api/video/.../preview` la API boundary               |
| 7   | `docs/Architecture/api_contract.md`             | `/api/frame` co OCR/ASR/object + warnings trong `meta`; preview chi phu thuoc `video_url/start/end` |
| 8   | `docs/Architecture/database_schema.md`          | `frames` co `video_id`, `timestamp`, `shot_id`; co du du lieu de backend tinh neighbor              |
| 9   | `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | Preview, 5 neighbor moi phia, shot boundary, keyboard `[` `]`, scrub                                |
| 10  | `docs/TaskBrief/UIEngineer/phase1/w3.md`        | Scope UI W3 va fallback khi preview endpoint chua san sang                                          |
| 11  | `docs/TaskBrief/Leader/phase1/w3.md`            | Leader so huu `routes.py`, `api_contract.md`, schema/API integration                                |
| 12  | `design.md`                                     | Glassline, flat UI, khong gradient, tertiary la action accent                                       |

---

## 1. Danh gia nguyen nhan goc re

### RC1 - TaskBrief yeu cau temporal neighbor nhung API contract chua co neighbor source

- UI khong duoc tu dat `GET /api/frame/{frame_id}/neighbors` vi endpoint khong co trong
  `api_contract.md` va `routes.py` thuoc Leader.
- Mock-only neighbor khong dap ung DoD real/API mode.
- Database da co index `(video_id, timestamp)` va `shot_id`, nen backend la noi dung de tinh
  5 frame truoc/sau va shot boundary. Khong nen day SQL/metadata parsing sang UI.

**Quyet dinh:** de xuat Leader mo rong response data cua endpoint hien co
`GET /api/frame/{frame_id}` bang field optional `neighbors`. UI khong tao endpoint moi.

### RC2 - Preview API cho phep nhieu implementation nhung chua chot timeline semantics

- UI khong the doan `video_url` tro den full video hay clip cat.
- Cong thuc seek chi dung neu co invariant ro rang giua media time va absolute video time.
- Hard-code `/static/fixtures/...` vi pham tinh trung thuc neu backend khong mount path do.
- TaskBrief goi ten ReactPlayer; UI W3 phai dung ReactPlayer de bam sat TaskBrief tuyet doi.
  `react-player` la dependency frontend duoc approve trong pham vi M2, khong phai import lau.

**Quyet dinh:** invariant bat buoc:

```text
absolute_video_time = response.start + reactPlayer.getCurrentTime()
```

- Full-video URL: backend/fallback tra `start = 0`.
- Clip URL bat dau tai giay X cua video goc: tra `start = X`.
- `end` la absolute end time; UI khong dung `end` thay cho ReactPlayer duration.

### RC3 - W2 modal phu thuoc SearchResult; bo SearchResult gay regression

**Quyet dinh:** M5 van nhan `initialResult: SearchResult` de render ngay va bao toan W2.
Sau khi navigate, modal dung `NeighborFrame` lam anchor va `/api/frame` lam source-of-truth.

### RC4 - Mock ngau nhien va URL gia lam acceptance khong lap lai duoc

**Quyet dinh:** mock scenario chon bang ID/env ro rang, khong random. Khong commit raw video
hoac tao URL gia. Playback mock chi bat khi operator cau hinh local playable URL; neu khong,
UI phai hien fallback dung.

---

## 2. Quy tac 200 dong va pham vi M1

Quy tac 200 dong ap dung cho **code thay doi moi file moi lan**, khong ap dung cho contract.

| File code                          | Action | Uoc luong | Ghi chu                                               |
| ---------------------------------- | ------ | --------: | ----------------------------------------------------- |
| `frontend/src/types/index.ts`      | MODIFY |  ~70 dong | Them type canonical, khong refactor SearchResponse cu |
| `frontend/src/mocks/w3MockData.ts` | NEW    | ~150 dong | Tach scenario deterministic; duoi 200 dong            |

M1 chi tao types/mock. Khong sua component, hook, backend, schema, API contract.

---

## 3. Canonical UI types

### 3.1 Types da duoc API contract chot

```ts
export interface AsrSegment {
  transcript: string;
  normalized?: string | null;
  start_time: number;
  end_time: number;
  confidence?: number | null;
  language?: string | null;
}

export interface ObjectInstance {
  label: string;
  bbox?: BBoxXYWH;
  confidence?: number | null;
  color_primary?: string | null;
  area_ratio?: number | null;
  position?: string | null;
}

export interface SearchObjectEvidence {
  label: string;
  count: number;
}

export interface VideoPreviewResponse {
  video_url: string;
  start: number;
  end: number;
}
```

Quy dinh:

- `ObjectInstance` chi dung cho `/api/frame`.
- `SearchObjectEvidence` chi dung cho `SearchResult.evidence.objects`.
- `SearchResult.evidence.asr_matches` **giu `unknown[]`** cho den khi Leader/Retrieval chot
  shape search evidence. Khong ep no thanh `AsrSegment[]` tu shape cua `/api/frame`.

### 3.2 API response envelope cho frame/preview

Khong refactor `SearchResponse` trong M1 de tranh scope creep. Them type toi thieu:

```ts
export interface ApiMeta {
  query_time_ms: number;
  request_id?: string;
  models_used?: string[];
  warnings?: string[];
}

export interface ApiEnvelope<T> {
  success: boolean;
  data: T | null;
  message: string;
  meta: ApiMeta;
}

export type FrameDetailResponse = ApiEnvelope<FrameDetail>;
export type VideoPreviewApiResponse = ApiEnvelope<VideoPreviewResponse>;
```

### 3.3 Temporal context - proposal can Leader ACK

Type nay la UI proposal dua tren du lieu canonical `frames`. Chi duoc xem la real API type sau
khi Leader cap nhat `docs/Architecture/api_contract.md`.

```ts
export interface NeighborFrame {
  frame_id: string;
  video_id: string;
  timestamp: number;
  thumbnail_url: string;
  shot_id?: string | null;
  is_shot_boundary_before?: boolean;
}

export interface TemporalNeighborContext {
  before: NeighborFrame[]; // toi da 5, tang dan theo timestamp
  current: NeighborFrame;
  after: NeighborFrame[]; // toi da 5, tang dan theo timestamp
}

export interface FrameDetail {
  frame_id: string;
  video_id: string;
  timestamp: number;
  frame_url: string;
  thumbnail_url: string;
  ocr: OcrMatch[];
  asr: AsrSegment[];
  objects: ObjectInstance[];
  caption?: string | null;
  neighbors?: TemporalNeighborContext;
}
```

Invariants:

- `current.frame_id === FrameDetail.frame_id`.
- Tat ca item cung `video_id`.
- `before.length <= 5`, `after.length <= 5`.
- `before` va `after` deu sap xep timestamp tang dan.
- `before.at(-1)` la frame gan current nhat ben trai.
- `after[0]` la frame gan current nhat ben phai.
- `is_shot_boundary_before=true` neu boundary nam giua item do va item lien truoc trong strip.
- Dau/cuoi video duoc phep co it hon 5 item; UI khong fabricate frame.

### 3.4 Resolved video source - type noi bo UI

Type nay tach API payload khoi fallback config:

```ts
export interface ResolvedVideoSource {
  video_url: string;
  start: number;
  end: number | null;
  source: "api" | "configured-static" | "mock-configured";
}
```

Invariant timeline:

```text
absolute_video_time = source.start + media.currentTime
media_seek_time = clamp(target_absolute_time - source.start, 0, media.duration)
```

---

## 4. Dependency gates bat buoc

### G1 - Leader ACK temporal context

Leader can chot mot trong hai lua chon, UI khong tu quyet:

1. **Khuyen nghi:** mo rong `GET /api/frame/{frame_id}` data voi `neighbors`.
2. Endpoint khac neu Leader thay can thiet, nhung phai duoc ghi vao `api_contract.md` truoc khi
   UI hard-code URL.

Response proposal cho lua chon khuyen nghi:

```json
{
  "success": true,
  "data": {
    "frame_id": "video_006_f0006",
    "video_id": "video_006",
    "timestamp": 10.0,
    "frame_url": "/frames/video_006/frame_0006_10.000s.jpg",
    "thumbnail_url": "/thumbnails/video_006/thumb_0006.jpg",
    "ocr": [],
    "asr": [],
    "objects": [],
    "caption": null,
    "neighbors": {
      "before": [],
      "current": {
        "frame_id": "video_006_f0006",
        "video_id": "video_006",
        "timestamp": 10.0,
        "thumbnail_url": "/thumbnails/video_006/thumb_0006.jpg",
        "shot_id": "shot_000"
      },
      "after": []
    }
  },
  "message": "",
  "meta": { "query_time_ms": 0, "warnings": [] }
}
```

De xuat SQL backend:

```sql
-- before
SELECT ... FROM frames
WHERE video_id = ? AND timestamp < ?
ORDER BY timestamp DESC LIMIT 5;

-- after
SELECT ... FROM frames
WHERE video_id = ? AND timestamp > ?
ORDER BY timestamp ASC LIMIT 5;
```

Backend reverse `before` ve timestamp tang dan va suy ra boundary bang `shot_id`.

**Gate:** M3 mock/component co the code sau approve; M3 API-mode va W3 real E2E khong duoc claim
PASS truoc khi G1 xong.

### G2 - Leader ACK preview timeline semantics

Leader cap nhat `api_contract.md` voi invariant:

```text
GET /api/video/{video_id}/preview tra ApiEnvelope<VideoPreviewResponse> JSON metadata.
Neu backend can serve stream/file, URL stream/file nam trong data.video_url.
video_url la playable URL.
start la absolute timestamp tuong ung media time 0.
end la absolute timestamp ket thuc source.
```

Khong dung cung mot response vua la binary stream vua la JSON metadata. UI can JSON de biet
`start/end`; `<video>` se load binary tu `video_url`.

**Gate:** UI co the implement fallback/error state; real playback-at-timestamp khong duoc claim
PASS truoc khi endpoint hoac configured static source playable.

### G3 - Khong commit raw video / khong fake static path

- Tuan thu `docs/Data/data_pipeline.md`: khong commit raw video.
- Khong them `frontend/public/*.mp4`.
- Khong dung URL ma repo/server khong serve.
- Static fallback chi active khi `VITE_VIDEO_URL_TEMPLATE` duoc cau hinh ro; neu khong, tra `null`.

---

## 5. Deterministic mock scenarios

**File:** `frontend/src/mocks/w3MockData.ts`

Khong random. Mock selector:

```ts
export type W3MockScenario =
  | "full"
  | "empty"
  | "frame-warning"
  | "frame-error"
  | "preview-unavailable"
  | "edge-of-video";
```

Scenario bat buoc:

| Scenario              | Frame detail         | Neighbor                                  | Preview                                   | Muc dich                           |
| --------------------- | -------------------- | ----------------------------------------- | ----------------------------------------- | ---------------------------------- |
| `full`                | OCR+ASR+objects      | 5 before + current + 5 after, co boundary | Chi playable neu co `VITE_MOCK_VIDEO_URL` | Happy path                         |
| `empty`               | `ocr/asr/objects=[]` | day du                                    | nhu tren                                  | Empty states                       |
| `frame-warning`       | arrays rong          | day du                                    | null                                      | `meta.warnings` data/table failure |
| `frame-error`         | API reject           | none                                      | null                                      | Error/fallback, stale-data guard   |
| `preview-unavailable` | full detail          | day du                                    | null                                      | Endpoint/static missing            |
| `edge-of-video`       | full detail          | 0-2 before, 5 after                       | optional                                  | Boundary dau/cuoi video            |

Mock video resolver:

```ts
export function getMockVideoPreview(
  configuredUrl?: string,
): VideoPreviewResponse | null {
  if (!configuredUrl) return null;
  return { video_url: configuredUrl, start: 0, end: 39 };
}
```

Khong ghi URL localhost/static gia trong mock data.

---

## 6. Acceptance Criteria M1

### Type/schema

- [ ] `ObjectInstance` va `SearchObjectEvidence` la hai type rieng.
- [ ] `SearchResult.evidence.objects?: SearchObjectEvidence[]`.
- [ ] `SearchResult.evidence.asr_matches` khong bi ep shape khi API search chua chot.
- [ ] `FrameDetail` match `/api/frame` hien tai; `neighbors` la optional cho den G1.
- [ ] API envelope giu du `success/data/message/meta`, khong bo `meta.warnings`.
- [ ] `ResolvedVideoSource` phan biet source va cho phep `end=null` o configured static fallback.
- [ ] **Regression guard:** `grep -rn 'evidence.objects' frontend/src/` xac nhan khong co consumer nao bi break boi type narrow `unknown[]` -> `SearchObjectEvidence[]`.

### Mock

- [ ] Mock scenario deterministic, khong `Math.random()`.
- [ ] `full` co chinh xac 5 before + current + 5 after.
- [ ] `edge-of-video` chung minh it hon 5 neighbor la hop le.
- [ ] Co scenario empty, warning, frame error, preview unavailable.
- [ ] Khong mock URL ma server khong serve.
- [ ] Khong commit/copy/sua raw video.

### Quality gates

- [ ] `cd frontend && npm run lint` pass.
- [ ] `cd frontend && npm run build` pass.
- [ ] `git diff --check` pass.
- [ ] `git diff --numstat` xac nhan moi file code thay doi <=200 dong/lach commit.

---

## 7. Risk Assessment

| Risk                             | Muc | Xu ly                                                      |
| -------------------------------- | --- | ---------------------------------------------------------- |
| Leader khong ACK neighbor shape  | P0  | M3 API-mode blocked; khong fake endpoint                   |
| Preview endpoint van planned     | P0  | Configured static neu co; khong co thi fallback trung thuc |
| Search ASR evidence drift        | P1  | Giu `unknown[]` cho den khi canonical                      |
| Mock pass nhung real source fail | P1  | Tach mock/API QA; khong claim real E2E tu mock             |
| Raw video bi dua vao Git         | P0  | Cam fixture mp4 trong frontend; dung config/local source   |

---

## 8. Push Protocol

1. Contract v3 duoc approve/Leader ACK dependency gate truoc khi code.
2. Commit M1 rieng: `feat(ui): add canonical W3 detail temporal types and deterministic mocks`.
3. Chay lint/build/diff-check/numstat.
4. Khong sua file Leader-owned trong branch UI.
