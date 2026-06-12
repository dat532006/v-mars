# CONTRACT - UI W3 M4: ASR + Object Detail Panels

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuan:** W3
> **Nguon:** Task 3.7, `/api/frame` canonical detail
> **Nhanh:** `feature/W3-ui-video-preview-temporal`
> **Phien ban:** v3 - root-cause revision
> **Trạng thái:** APPROVED — 2026-06-08 — Leader

---

## 1. Muc tieu va boundary

Tao hai component presentational:

- `AsrPanel.tsx`: render segment ASR phu timestamp frame.
- `ObjectPanel.tsx`: render object per-instance, grouped theo label.

Component khong fetch API, khong dung search-global warnings, khong tu parse schema khac.
Source data/warnings den tu `useFrameDetail` trong M2/M5.

---

## 2. Files va luat 200 dong

| File                                      | Action      |             Uoc luong |
| ----------------------------------------- | ----------- | --------------------: |
| `frontend/src/components/AsrPanel.tsx`    | NEW         |             ~140 dong |
| `frontend/src/components/ObjectPanel.tsx` | NEW         |             ~170 dong |
| `frontend/src/utils/evidence.ts`          | NEW neu can | ~60 dong pure helpers |

Khong sua `OcrEvidencePanel` trong M4; M5 chi doi source warnings/data.

---

## 3. Warning semantics

Warning phai phan biet **khong co data** va **query failure**:

| Channel | Data missing                | Query failed                 |
| ------- | --------------------------- | ---------------------------- |
| ASR     | `asr_data_not_available`    | `asr_table_query_failed`     |
| Object  | `object_data_not_available` | `objects_table_query_failed` |

Quy tac uu tien render moi panel:

1. Co data -> render data; warning neu co van co the hien note nho, khong che data.
2. Khong data + query failed -> error state.
3. Khong data + data unavailable -> warning state.
4. Khong data + khong warning -> empty state hop le.

Khong hien "khong phat hien" neu query table da fail.

---

## 4. `AsrPanel` contract

### 4.1 Props

```ts
interface AsrPanelProps {
  segments?: AsrSegment[];
  warnings?: string[];
}
```

### 4.2 Data state

Moi segment render:

- Transcript raw.
- Absolute `start_time -> end_time`, format `m:ss.s`.
- Confidence neu co; ho tro scale `0..1` va `0..100` nhu W2.
- Language tag uppercase neu co, vi du `VI`, `EN`.
- Stable key: uu tien `${start_time}-${end_time}-${index}`; khong dung transcript lam key.

Segments sap theo `start_time` tang dan o view de defensive; khong mutate props.

### 4.3 Empty/warning/error state

- `[]` + no warning: "Khung hinh nay khong co loi thoai phu timestamp".
- `asr_data_not_available`: "ASR chua san sang cho video nay".
- `asr_table_query_failed`: "Khong the tai ASR do loi du lieu".
- State co `role="status"` cho warning, `role="alert"` cho query failure.

### 4.4 Layout

- Bọc trong `<details open>`.
- Header `ASR TRANSCRIPT (N)`.
- `max-height` + scroll khi nhieu segment.
- Glassline flat; khong emoji bat buoc, khong gradient.

---

## 5. `ObjectPanel` contract

### 5.1 Props

```ts
interface ObjectPanelProps {
  objects?: ObjectInstance[];
  warnings?: string[];
}
```

### 5.2 Grouping

Group theo normalized label de tranh `Person` va `person` thanh hai group:

```ts
function normalizeLabel(label: string): string {
  return label.trim().toLowerCase() || "unknown";
}
```

Khong mutate props. Group va sort label alphabetically; trong group giu thu tu input.

Moi group render:

- Label + count suy ra tu so instance.
- Moi instance render confidence neu co.
- Color primary neu co: text + dot; dot phai co accessible text, khong chi dung mau.
- Position neu co.
- BBox/area ratio la optional metadata compact; khong bat buoc ve overlay trong W3.

### 5.3 Empty/warning/error state

- `[]` + no warning: "Khong phat hien doi tuong trong frame".
- `object_data_not_available`: "Object data chua san sang cho frame".
- `objects_table_query_failed`: "Khong the tai object do loi du lieu".

### 5.4 Layout

- Bọc trong `<details open>`.
- Header `OBJECTS (N instances / G groups)`.
- Group nested ro rang; khong vua claim grouped vua render flat.
- `max-height` + scroll; layout khong vo khi label dai.

---

## 6. Shared presentation rules

- [ ] Confidence null -> `N/A`, khong hien `NaN%`.
- [ ] Confidence >=80% semantic green; <80% semantic amber, giong W2.
- [ ] User-facing text tieng Viet; code comments tieng Anh.
- [ ] Khong render raw HTML tu transcript/label.
- [ ] Khong crash khi props `undefined`, empty, null optional fields, label rong.
- [ ] Khong import thu vien groupBy/format moi.

---

## 7. Acceptance Criteria M4

### ASR

- [ ] Full data hien transcript, time range, confidence, language.
- [ ] Silent frame co `asr=[]` va no warning hien empty hop le.
- [ ] `asr_data_not_available` va `asr_table_query_failed` cho hai message khac nhau.
- [ ] Nhieu segment scroll, khong phinh modal vo han.

### Object

- [ ] Per-instance data duoc group that theo normalized label.
- [ ] Count bang so instance trong group.
- [ ] Color co text accessible; position/confidence optional khong vo row.
- [ ] Data missing va table failure cho message khac nhau.
- [ ] Nhieu object scroll, khong phinh modal vo han.

### Quality

- [ ] Mock `full`, `empty`, `frame-warning` cover day du states.
- [ ] `npm run lint`, `npm run build`, `git diff --check` pass.
- [ ] Moi file code <=200 dong thay doi.
- [ ] Khong them dependency moi.

---

## 8. Risk Assessment

| Risk                                  | Muc | Xu ly                                                         |
| ------------------------------------- | --- | ------------------------------------------------------------- |
| Warnings lay nham tu `/api/search`    | P1  | M5 chi truyen `frameWarnings`                                 |
| Empty ASR bi hieu sai la missing data | P1  | Theo semantics `/api/frame`: no warning = silent frame hop le |
| Object group sai do casing/space      | P2  | Normalize label                                               |
| Mau object khong accessible           | P2  | Luon render color text                                        |
| Panel qua dai                         | P2  | `<details>` + max-height + scroll                             |

---

## 9. Push Protocol

1. M1/M2 type + warning source approved.
2. Commit AsrPanel va ObjectPanel tach rieng.
3. QA state matrix truoc integration M5.
