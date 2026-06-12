# CONTRACT - UI W3 M5: FramePreview Integration, Regression Safety, Final QA

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuan:** W3
> **Nguon:** Task 3.7, M1-M4 v3
> **Nhanh:** `feature/W3-ui-video-preview-temporal`
> **Phien ban:** v3.2 - ReactPlayer-aligned revision
> **Trạng thái:** APPROVED — 2026-06-08 — Leader; W3 real E2E phu thuoc M1.G1/G2

---

## 1. Muc tieu va non-goals

M5 tich hop video, temporal va detail da kenh vao modal W2 ma khong regression:

- Bao toan click result, frame image, metadata, score/rank anchor, OCR, Esc/overlay close.
- Cho phep navigate neighbor ngoai search results.
- Dung `/api/frame` lam source-of-truth sau moi navigation.
- Dung dung warning source cua frame detail.

**Out of scope W3 TaskBrief:**

- Khong enable ASR/Object search toggles trong `FilterPanel`.
- Khong sua `useSearch` payload.
- Khong them stats bar ASR/Object ON/OFF.
- Khong them object bbox overlay, synchronized ASR highlight, search-similar, submit workflow.
- Cac feature tren can brief/contract rieng; khong scope creep.

---

## 2. Files va luat 200 dong

`FramePreview.tsx` hien da ~168 dong. Them toan bo W3 truc tiep se lam component kho review.

| File                                             | Action     | Uoc luong | Trach nhiem                                                  |
| ------------------------------------------------ | ---------- | --------: | ------------------------------------------------------------ |
| `frontend/src/components/FramePreview.tsx`       | MODIFY nhe |    ~30-50 | Modal shell, Esc/overlay, initial result                     |
| `frontend/src/components/FrameDetailContent.tsx` | NEW        |      ~180 | Current anchor/detail/video/temporal/panels                  |
| `frontend/src/App.tsx`                           | MODIFY     |     ~5-10 | Rename prop `result` -> `initialResult`, xoa `warnings` prop |
| `frontend/src/components/OcrEvidencePanel.tsx`   | MODIFY nhe |     ~5-10 | Warning source migration (xem Section 7.1)                   |

Khong sua FilterPanel/useSearch/stats trong M5.

---

## 3. Anchor model - giai phap bao toan W2 va navigate ngoai results

### 3.1 Props

```ts
interface FramePreviewProps {
  initialResult: SearchResult;
  onClose: () => void;
}
```

Khong bo `SearchResult`; no can cho first paint va W2 fallback.

### 3.2 Internal anchor

```ts
interface FrameAnchor {
  frame_id: string;
  video_id: string;
  timestamp: number;
  thumbnail_url: string;
  frame_url?: string;
}
```

Khoi tao anchor tu `initialResult`. Khi click neighbor, thay bang `NeighborFrame`.

```ts
const [anchor, setAnchor] = useState<FrameAnchor>(() =>
  fromSearchResult(initialResult),
);
const {
  frameDetail,
  frameWarnings,
  loading: detailLoading,
  error: detailError,
} = useFrameDetail(anchor.frame_id);

const effectiveVideoId = frameDetail?.video_id ?? anchor.video_id;
const effectiveTimestamp = frameDetail?.timestamp ?? anchor.timestamp;
const {
  videoSource,
  loading: previewLoading,
  error: previewError,
} = useVideoPreview(effectiveVideoId, effectiveTimestamp);
```

Khi `initialResult.frame_id` doi do parent thay selected ma modal khong unmount, reset anchor.

### 3.3 Source-of-truth precedence

| UI data            | Khi frameDetail loaded    | Khi initial loading     | Khi detail error                         |
| ------------------ | ------------------------- | ----------------------- | ---------------------------------------- |
| Frame image        | `frameDetail.frame_url`   | anchor/result image     | anchor/result image + error notice       |
| video_id/timestamp | frameDetail               | anchor                  | anchor, preview co the fallback          |
| OCR                | `frameDetail.ocr`         | initial result evidence | initial result evidence + detail error   |
| ASR/Object         | frameDetail               | loading state           | error/unavailable state, khong fabricate |
| Neighbors          | `frameDetail.neighbors`   | loading state           | empty/unavailable state                  |
| Warnings           | `frameWarnings`           | none                    | detail error                             |
| Rank/score         | chi initial search anchor | hien nhu initial        | khong gan rank/score cho neighbor        |

Khong hien score/rank cua `initialResult` nhu the no thuoc neighbor da navigate.

---

## 4. FramePreview shell contract

- [ ] Giu `role="dialog"`, `aria-modal`, title, focus va Esc close.
- [ ] Overlay click close; inner click stop propagation.
- [ ] Modal `max-h-[90vh]` + `overflow-y-auto`; khong doi thanh overflow hidden.
- [ ] Video dung/pause khi modal unmount.
- [ ] `[` `]` do TemporalNav xu ly; Esc van do shell xu ly.
- [ ] Khong dong modal khi interact voi video/range/neighbor.
- [ ] **W2 migration:** Close button them `type="button"` (hien tai thieu trong W2 code).

Title:

- Initial anchor co the hien rank.
- Sau navigate neighbor, title hien frame ID/timestamp; khong claim rank search.

---

## 5. `FrameDetailContent` render order

Theo M12/TaskBrief va giu W2:

1. Frame image/fallback.
2. Detail error/warning compact neu co.
3. `VideoPreview`.
4. `TemporalNav`.
5. Metadata current frame.
6. `OcrEvidencePanel`.
7. `AsrPanel`.
8. `ObjectPanel`.
9. Keyboard hint.

Props de xuat:

```ts
interface FrameDetailContentProps {
  initialResult: SearchResult;
  anchor: FrameAnchor;
  onNavigate: (frame: NeighborFrame) => void;
}
```

Hoac component tu quan ly anchor neu van duoi 200 dong; khong tach abstraction vo nghia.

---

## 6. Navigation lifecycle

```ts
const handleNavigate = useCallback((frame: NeighborFrame) => {
  setAnchor({
    frame_id: frame.frame_id,
    video_id: frame.video_id,
    timestamp: frame.timestamp,
    thumbnail_url: frame.thumbnail_url,
  });
}, []);
```

Sau navigate:

- UI co anchor moi de cap nhat frame ID/timestamp ngay.
- `useFrameDetail` clear detail cu va fetch frame moi.
- `useVideoPreview` clear source cu khi effective anchor doi.
- TemporalNav disabled trong luc detail loading de tranh request storm.
- Response cu khong duoc ghi de response moi.
- Khong tim frame trong `results`.

---

## 7. Warning/error routing

| Warning/error              | Noi hien                                                        |
| -------------------------- | --------------------------------------------------------------- |
| Search-global warnings     | Main result area cua App; khong truyen lam frame detail warning |
| `frameWarnings`            | OCR/ASR/Object panel trong modal                                |
| Frame detail request error | Modal detail error notice                                       |
| Preview API/source error   | VideoPreview fallback rieng                                     |
| Neighbor context missing   | TemporalNav empty/unavailable state                             |

`OcrEvidencePanel` phai nhan `frameWarnings` khi frame detail loaded. Trong initial loading fallback,
co the render `initialResult.evidence.ocr_matches` nhung khong gan search warnings thanh frame warnings.

### 7.1 W2 warning migration (BAT BUOC)

**Bug hien tai W2:** `App.tsx` truyen `useSearch().warnings` (search-global) vao `FramePreview` ->
`OcrEvidencePanel`. Dieu nay sai semantics vi search warning `ocr_engine_not_available` ap dung toan
bo search, khong phai cho frame cu the. Ket qua: user thay "OCR KHONG SAN SANG" cho moi frame,
ke ca frame co OCR data.

**Migration steps:**

1. `App.tsx`: xoa `warnings={warnings}` khoi `<FramePreview>` call site. Chi truyen `initialResult` va `onClose`.
2. `FramePreview.tsx`: xoa `warnings` khoi `FramePreviewProps`. Rename `result` -> `initialResult`.
3. `FrameDetailContent.tsx`: OcrEvidencePanel nhan `warnings={frameWarnings}` tu `useFrameDetail()`, KHONG tu App.
4. Trong initial loading phase (frameDetail chua loaded): OcrEvidencePanel render
   `initialResult.evidence.ocr_matches` voi `warnings={[]}` (khong co frame-specific warning).
5. Sau khi frameDetail loaded: OcrEvidencePanel render `frameDetail.ocr` voi `warnings={frameWarnings}`.

---

## 8. Loading va stale-state UX

- Detail loading khong xoa toan bo modal/khong dong modal.
- Anchor image/metadata giu layout; panel detail hien skeleton/placeholder.
- Khong render ASR/object cua frame A khi anchor la B.
- Khong tiep tuc phat video A khi anchor la B.
- Khong hien neighbors A duoi current B.
- Detail failure khong crash; operator van co the dong modal.

---

## 9. App integration

App giu state hien tai:

```ts
const [selected, setSelected] = useState<SearchResult | null>(null);
```

Call site **SAU M5** (doi tu W2 hien tai):

```tsx
// W2 hien tai (CAN SUA):
// <FramePreview result={selected} warnings={warnings} onClose={...} />
//
// W3 sau M5 (DUNG):
{
  selected && (
    <FramePreview initialResult={selected} onClose={() => setSelected(null)} />
  );
}
// Luu y: xoa `warnings={warnings}` — warning routing chuyen sang useFrameDetail trong modal.
```

Khong can `onNavigate` App-level. Khong sua results/search state khi browse neighbor.

---

## 10. Full Acceptance Matrix

### W2 regression

- [ ] Click FrameCard mo modal.
- [ ] Initial image, frame/video ID, timestamp, rank/score anchor hien dung.
- [ ] OCR search evidence hien ngay trong initial/loading phase.
- [ ] Frame detail loaded thi OCR source chuyen sang canonical `/api/frame`.
- [ ] Esc va overlay click close.
- [ ] Search/filter/query batch workflow khong bi sua.
- [ ] **App.tsx call site:** `result=` doi thanh `initialResult=`; `warnings=` da xoa (Section 7.1).
- [ ] **Close button** co `type="button"` (W2 migration fix).

### Frame detail + evidence

- [ ] Full scenario hien OCR + ASR + Object.
- [ ] Empty scenario hien empty state dung cho tung kenh.
- [ ] Frame warning scenario phan biet data unavailable va table query failed.
- [ ] Search warning khong bi truyen nham vao frame panels.
- [ ] Frame detail error khong hien stale evidence cua frame truoc.
- [ ] **OcrEvidencePanel:** nhan `frameWarnings` tu `useFrameDetail`, KHONG tu `useSearch().warnings` (Section 7.1).
- [ ] **OcrEvidencePanel:** initial loading phase render `initialResult.evidence.ocr_matches` voi `warnings=[]`.

### Video

- [ ] Click initial frame -> preview resolve bang timestamp canonical.
- [ ] Play/pause, skip ±5s/10s, current timestamp, scrub dung.
- [ ] Preview unavailable/404 hien fallback, modal van dung.
- [ ] Navigate neighbor -> video cu dung/reset; source/timestamp moi duoc resolve.

### Temporal

- [ ] Full scenario render 5 before + current + 5 after.
- [ ] Click neighbor ngoai search results van navigate.
- [ ] `[` `]` navigate dung va khong xung dot input/range.
- [ ] Shot boundary marker dung.
- [ ] Edge-of-video it neighbor khong crash.
- [ ] Missing real neighbor source hien unavailable, khong fake PASS.

### Race/lifecycle

- [ ] Rapid A -> B -> C: chi C duoc render cuoi.
- [ ] Request A/B abort khong set error/stale.
- [ ] Close modal khi request pending: request abort, video dung, khong setState muon.
- [ ] Rapid key trong loading khong tao request storm.

### Layout/accessibility

- [ ] Modal scroll duoc va khong vuot viewport.
- [ ] Video/temporal/detail panels khong lam mat close button.
- [ ] **Tat ca** buttons co `type="button"` va `aria-label`; current temporal item co `aria-current`.
- [ ] Glassline flat, khong gradient.

### Build/gates

- [ ] `cd frontend && npm run lint` pass.
- [ ] `cd frontend && npm run build` pass.
- [ ] `git diff --check` pass.
- [ ] Moi file code <=200 dong thay doi/lach commit.
- [ ] Khong dependency moi.
- [ ] Code dung branch `feature/W3-ui-video-preview-temporal`.

---

## 11. W3 Definition of Done va honesty gates

| DoD TaskBrief                          | PASS khi                                                                                     |
| -------------------------------------- | -------------------------------------------------------------------------------------------- |
| Click frame -> video dung timestamp    | Co playable source + invariant M1.G2 verified                                                |
| 5 neighbor truoc/sau + click + `[` `]` | M1.G1 real source verified; mock-only khong du claim real PASS                               |
| Detail OCR+ASR+object                  | `/api/frame` full/empty/warning states verified                                              |
| Fallback khi preview chua san          | API 404/no config khong crash                                                                |
| Lint/build/200 dong                    | Commands pass, numstat theo tung commit                                                      |
| Contract approve truoc code            | Header status updated truoc commit code dau tien                                             |
| ReactPlayer trong TaskBrief            | PASS khi `VideoPreview.tsx` dung ReactPlayer va `react-player` duoc lock trong package files |

Khong danh dau W3 Done neu chi mock pass ma G1/G2 chua xong. Bao cao dung:

- `UI component/mock QA: PASS`
- `Real preview E2E: BLOCKED/PASS`
- `Real temporal E2E: BLOCKED/PASS`

---

## 12. Dependencies va cross-role handoff

| Gate                                    | Owner  | Yeu cau                                          | Anh huong neu chua xong |
| --------------------------------------- | ------ | ------------------------------------------------ | ----------------------- |
| M1.G1 temporal context canonical        | Leader | Update `api_contract.md` + backend response/test | Real temporal blocked   |
| M1.G2 preview timeline semantics/source | Leader | Clarify contract + endpoint/static source        | Real playback blocked   |
| ASR/object detail                       | Leader | Da co `/api/frame`; verify sample                | M4 real data QA         |
| UI M1-M4                                | UI     | Component/hook/mock                              | M5 integration          |

UI khong sua `routes.py`, schema hoac `api_contract.md` trong branch nay. Neu Leader khong nhan G1/G2
trong W3, UI ship graceful blocked state va bao cao DoD partial trung thuc.

---

## 13. Risk Assessment

| Risk                                           | Muc | Xu ly                                                       |
| ---------------------------------------------- | --- | ----------------------------------------------------------- |
| Contract mock pass che real API blocked        | P0  | Honesty gates Section 11                                    |
| Regression W2 do bo SearchResult               | P0  | Giu `initialResult`, source precedence Section 3            |
| Stale detail/video/neighbor khi navigate nhanh | P0  | Hook abort + clear + identity guard + disable during load   |
| Warning routing sai                            | P1  | Bang Section 7                                              |
| Modal qua lon                                  | P1  | Tach `FrameDetailContent`, details/max-height, modal scroll |
| Scope creep filter/stats                       | P2  | Explicit non-goals                                          |

---

## 14. Thu tu thuc hien va Push Protocol

```text
M1 types/mock + Leader dependency ACK
  -> M2 useFrameDetail
  -> M2 useVideoPreview
  -> M2 VideoPreview
  -> M3 TemporalNav
  -> M4 AsrPanel
  -> M4 ObjectPanel
  -> M5 FramePreview/FrameDetailContent integration
  -> Full QA matrix
```

Moi micro-task:

1. Code <=200 dong/file/lach commit.
2. Lint/build sau nhom logic.
3. Commit convention:
   - `feat(ui): add W3 frame detail and preview hooks`
   - `feat(ui): add video preview controls and graceful fallback`
   - `feat(ui): add keyboard-first temporal navigation`
   - `feat(ui): add ASR and grouped object detail panels`
   - `feat(ui): integrate W3 detail workflow without W2 regressions`
4. Final report tach mock/component PASS va real E2E PASS/BLOCKED.
