# CONTRACT - UI W3 M3: Temporal Navigation + Keyboard-First Browse

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuan:** W3
> **Nguon:** Task 3.7, Tier 0 T0.2, M1 v3
> **Nhanh:** `feature/W3-ui-video-preview-temporal`
> **Phien ban:** v3 - root-cause revision
> **Trạng thái:** APPROVED — 2026-06-08 — Leader; API-mode bi gate boi M1.G1

---

## 1. Quyet dinh kien truc

M3 chi tao component thuan `TemporalNav.tsx`. **Khong tao `useNeighborFrames` va khong goi API rieng.**

Ly do:

- `useFrameDetail` da la source-of-truth cho current frame.
- Neighbor context phai atomic voi frame detail de tranh current frame B nhung neighbor cua A.
- UI khong duoc tu phat minh endpoint.
- Click neighbor chi doi anchor; M5 se goi lai `useFrameDetail` cho anchor moi.

Data flow:

```text
useFrameDetail(currentFrameId)
  -> FrameDetail.neighbors
  -> TemporalNav(context, onNavigate)
  -> click / [ / ]
  -> M5 updates current anchor
  -> useFrameDetail(newFrameId)
```

---

## 2. File va pham vi

| File                                      | Action | Uoc luong |
| ----------------------------------------- | ------ | --------: |
| `frontend/src/components/TemporalNav.tsx` | NEW    | ~180 dong |

Khong sua backend, `api_contract.md`, App, FramePreview trong M3.

---

## 3. Component contract

### 3.1 Props

```ts
interface TemporalNavProps {
  context?: TemporalNeighborContext;
  loading: boolean;
  disabled?: boolean;
  onNavigate: (frame: NeighborFrame) => void;
}
```

`current` nam trong context rieng, khong can tim bang `findIndex` tren danh sach khong chac co anchor.

### 3.2 Display list

```ts
const frames = context
  ? [...context.before, context.current, ...context.after]
  : [];
const currentIndex = context ? context.before.length : -1;
```

Invariants duoc validate defensive:

- Neu `context.current` thieu/invalid -> empty/error state, disable shortcut.
- Neu duplicate frame ID -> render mot lan, log/QA fail; khong crash.
- Neu item sai `video_id` -> khong navigate item do.
- Dau/cuoi video co it hon 5 neighbor la hop le.

### 3.3 Render

- [ ] Horizontal strip theo thu tu timestamp tang dan.
- [ ] Toi da 11 item: 5 before + current + 5 after.
- [ ] Current highlight bang tertiary border va `aria-current="true"`.
- [ ] Moi thumbnail la `button type="button"` voi aria-label gom frame ID/timestamp.
- [ ] Timestamp label duoi thumbnail.
- [ ] Dung `ImageWithFallback` + `getImageUrl`.
- [ ] Item co `is_shot_boundary_before=true` hien divider truoc item, khong dung mau do nhu action.
- [ ] Loading skeleton co cung footprint, khong layout jump.
- [ ] Missing context/empty state: "Chua co du lieu frame lan can".

### 3.4 Click navigation

- Click current: no-op.
- Click neighbor: `onNavigate(frame)` dung mot lan.
- Trong luc parent dang load frame moi, `disabled=true`; khong phat nhieu navigation stale.
- Khong tim neighbor trong search results.

### 3.5 Keyboard `[` `]`

- [ ] `[` navigate `frames[currentIndex - 1]` neu co.
- [ ] `]` navigate `frames[currentIndex + 1]` neu co.
- [ ] Khong trigger khi target la `INPUT`, `TEXTAREA`, `SELECT`, `BUTTON`, range input,
      hoac element `contentEditable`.
- [ ] Khong trigger khi `disabled/loading/context missing`.
- [ ] `preventDefault()` chi khi shortcut thuc su navigate.
- [ ] Listener duoc cleanup khi unmount.
- [ ] Callback/dependencies khong stale.

### 3.6 Dinh nghia T0.2 "scrub muot"

W3 co hai thao tac browse, khong danh dong:

1. **Video scrub:** range input trong M2; seek local media lien tuc, khong request moi.
2. **Temporal browse:** strip co `overflow-x:auto`, `scrollBehavior:smooth`; click/keyboard moi doi
   frame va tao toi da mot detail request.

M3 khong bat buoc drag-to-scroll custom neu native horizontal scroll da dung. Khong them dependency
virtualization cho toi da 11 item.

Tieu chi "muot":

- Scroll strip khong fetch API.
- Keyboard/click khong double-fire.
- Thay anchor khong render neighbor stale.
- Thumbnail co kich thuoc co dinh va preload/lazy strategy hop ly.

---

## 4. Shot boundary semantics

UI khong tu suy ra boundary tu frame ID. Backend/source set
`is_shot_boundary_before=true` khi shot cua item khac item lien truoc.

Vi du:

```text
before: [A0, A1, A2]
current: B0 (is_shot_boundary_before=true)
after: [B1, C0 (is_shot_boundary_before=true)]
```

UI hien divider truoc B0 va C0.

Neu `shot_id`/boundary missing, UI van navigate; khong fabricate marker.

---

## 5. Accessibility va event ownership

- Modal M5 van so huu Esc close.
- TemporalNav chi so huu `[` `]`.
- Video range/input so huu keyboard cua chinh no.
- Khong dung global shortcut khi focus editable/control.
- Header co hint `[ ] nhay frame lan can`.
- Current frame co visual + semantic state.

---

## 6. Acceptance Criteria M3

### Data/render

- [ ] Full scenario render 5 before + current + 5 after.
- [ ] Current dung o index 5 va highlight.
- [ ] Edge scenario render it neighbor ma khong crash.
- [ ] Boundary marker dung vi tri.
- [ ] Loading/empty states co footprint on dinh.

### Interaction

- [ ] Click neighbor goi callback dung frame.
- [ ] Click current khong goi callback.
- [ ] `[`/`]` nhay dung frame gan nhat.
- [ ] O dau/cuoi, shortcut khong crash/khong wrap ngam.
- [ ] Shortcut khong trigger trong search input, textarea, select, button, video seek bar.
- [ ] Rapid key khi loading khong tao request storm.

### Smoothness

- [ ] Horizontal scroll khong goi API.
- [ ] Moi click/key accepted tao toi da mot navigation.
- [ ] Khong render current B voi neighbor context A.

### Gate

- [ ] Mock/component QA pass.
- [ ] API-mode chi PASS sau M1.G1 va `api_contract.md` co neighbor context canonical.
- [ ] `npm run lint`, `npm run build`, `git diff --check` pass.
- [ ] `TemporalNav.tsx` <=200 dong thay doi.

---

## 7. Risk Assessment

| Risk                              | Muc | Xu ly                                                |
| --------------------------------- | --- | ---------------------------------------------------- |
| Source neighbor chua co           | P0  | M1.G1; khong fake endpoint                           |
| Boundary semantics drift          | P1  | `is_shot_boundary_before` canonical                  |
| Global shortcut xung dot controls | P1  | Editable/control guard day du                        |
| Rapid navigation stale            | P1  | Parent disable khi loading + M2 abort/identity guard |
| Dau/cuoi video it neighbor        | P2  | Chap nhan, khong fabricate                           |

---

## 8. Push Protocol

1. M1 approved va G1 ACK/blocker duoc ghi ro.
2. Commit rieng `feat(ui): add keyboard-first temporal navigation`.
3. QA full + edge + empty scenario.
4. Khong claim real temporal E2E neu source neighbor chua co.
