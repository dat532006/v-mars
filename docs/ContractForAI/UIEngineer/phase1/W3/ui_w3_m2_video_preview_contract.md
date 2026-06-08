# CONTRACT - UI W3 M2: Frame Detail Hooks + Video Preview

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuan:** W3
> **Nguon:** Task 3.7 + M1 v3.2
> **Nhanh:** `feature/W3-ui-video-preview-temporal`
> **Phien ban:** v3.2 - ReactPlayer-aligned revision
> **Trạng thái:** APPROVED — 2026-06-08 — Leader; real playback QA phu thuoc M1.G2

---

## 1. Muc tieu va quyet dinh kien truc

Tao ba don vi co trach nhiem tach biet:

1. `useFrameDetail(frameId)` - chi goi `/api/frame`, giu warnings/neighbors va chong stale.
2. `useVideoPreview(videoId, timestamp)` - resolve playable source qua API roi configured fallback.
3. `VideoPreview` - dieu khien ReactPlayer tai local; khong tu fetch API.

### 1.1 ReactPlayer dependency duoc approve boi TaskBrief

TaskBrief W3 yeu cau `ReactPlayer` cho play/pause, skip va timestamp preview. Vi
`frontend/package.json` hien chua co `react-player`, M2 duoc phep them dung dependency nay:

```text
react-player
```

Day la dependency frontend can thiet de bam sat TaskBrief, khong phai import lau. M2 khong duoc
them dependency nao khac.

Ly do tach:

- Preview can `video_id/timestamp` tu frame detail; fetch song song bang ID/timestamp cu de sai context.
- Frame detail failure va preview failure co semantics khac nhau.
- Tat ca API call van nam trong custom hook theo CodingStandard.
- Component media de test/QA doc lap, khong tron axios lifecycle vao UI controls.

---

## 2. Files va luat 200 dong

| File                                       | Action | Uoc luong | Tach nhiem vu                               |
| ------------------------------------------ | ------ | --------: | ------------------------------------------- |
| `frontend/src/hooks/useFrameDetail.ts`     | NEW    |      ~110 | Frame envelope, warnings, abort/stale guard |
| `frontend/src/hooks/useVideoPreview.ts`    | NEW    |      ~140 | API -> configured static -> unavailable     |
| `frontend/src/components/VideoPreview.tsx` | NEW    |      ~180 | Media controls + seek/scrub + fallback      |
| `frontend/src/utils/time.ts`               | NEW    |       ~35 | Clamp/format pure helpers neu can           |
| `frontend/package.json`                    | MODIFY |        ~1 | Them `react-player`                         |
| `frontend/package-lock.json`               | MODIFY | generated | Lock dependency `react-player`              |
| `frontend/.env.example`                    | NEW    |       ~10 | Template config, khong chua URL ca nhan     |
| `frontend/.gitignore`                      | MODIFY |        ~1 | Dam bao `.env` khong bi commit              |

Khong sua `FramePreview.tsx` trong M2; integration thuoc M5.

---

## 3. `useFrameDetail` contract

### 3.1 Signature va state

```ts
interface UseFrameDetailResult {
  frameDetail: FrameDetail | null;
  frameWarnings: string[];
  loading: boolean;
  error: string | null;
}

function useFrameDetail(frameId: string | null): UseFrameDetailResult;
```

### 3.2 Request

```text
GET /api/frame/{encodeURIComponent(frameId)}
Response: ApiEnvelope<FrameDetail>
```

Khong truyen `videoId/timestamp` tu parent. `/api/frame` la source-of-truth cho hai field nay.

### 3.3 Lifecycle bat buoc

- [ ] Khi `frameId` doi: abort request cu, clear `frameDetail`, `frameWarnings`, `error`, set loading.
- [ ] Moi request co `AbortController` rieng.
- [ ] Chi request moi nhat duoc set state; guard bang controller identity va `signal.aborted`.
- [ ] Abort khong set user-facing error.
- [ ] Response `success=false` du HTTP 200 van la error; khong set `frameDetail`.
- [ ] Parse warnings tu `response.data.meta.warnings ?? []`.
- [ ] Unmount abort request dang chay.
- [ ] Mock mode dung scenario selector deterministic tu M1, cung return shape voi API mode. Bắt buộc gọi `getMockFrameDetail(scenario, frameId)`.
- [ ] Bắt buộc đưa `frameId` vào dependency array hoặc cache key của hook để ngăn bug kẹt navigation.

Code sketch:

```ts
useEffect(() => {
  if (!frameId) {
    setFrameDetail(null);
    setFrameWarnings([]);
    setError(null);
    setLoading(false);
    return;
  }

  const controller = new AbortController();
  activeRef.current?.abort();
  activeRef.current = controller;

  setFrameDetail(null);
  setFrameWarnings([]);
  setError(null);
  setLoading(true);

  void loadFrame(frameId, controller.signal)
    .then((response) => {
      if (activeRef.current !== controller || controller.signal.aborted) return;
      if (!response.success || !response.data) {
        throw new Error(response.message || "Frame detail failed");
      }
      setFrameDetail(response.data);
      setFrameWarnings(response.meta.warnings ?? []);
    })
    .catch((error) => {
      if (controller.signal.aborted || activeRef.current !== controller) return;
      setError(normalizeError(error));
    })
    .finally(() => {
      if (activeRef.current === controller) {
        setLoading(false);
        activeRef.current = null;
      }
    });

  return () => controller.abort();
}, [frameId]);
```

---

## 4. `useVideoPreview` contract

### 4.1 Signature

```ts
interface UseVideoPreviewResult {
  videoSource: ResolvedVideoSource | null;
  loading: boolean;
  error: string | null;
  sourceWarning: string | null;
}

function useVideoPreview(
  videoId: string | null,
  timestamp: number | null,
): UseVideoPreviewResult;
```

### 4.2 Resolution order

```text
1. Neu videoId/timestamp null -> unavailable, khong request.
2. Mock mode:
   - Neu VITE_MOCK_VIDEO_URL co gia tri -> source mock-configured, start=0.
   - Neu khong -> source null; fallback UI la expected.
3. API mode:
   GET /api/video/{videoId}/preview?t={timestamp}&range=10
4. API fulfilled + success + video_url non-empty -> source='api'.
5. API fail/404/invalid -> thu configured static fallback.
6. VITE_VIDEO_URL_TEMPLATE co gia tri va co placeholder `{video_id}`:
   video_url = template.replace('{video_id}', encodeURIComponent(videoId))
   start=0, end=null, source='configured-static'
7. Khong co fallback config -> source=null + sourceWarning; khong crash.
```

Khong hard-code localhost, `/static`, `/videos`, release ID, extension hoac filename path trong hook.
Template cho phep deployment adapter chot URL thuc te ma UI khong can biet filesystem layout.

### 4.3 Config rules

Vi `.env` that khong duoc commit, contract chi cho phep tao/cap nhat `.env.example` lam template.
Khong tu commit URL may ca nhan hoac duong dan video local.

**Luu y:** Workspace hien co `frontend/.env` local nhung file nay khong nam trong `git ls-files`.
Can tao `frontend/.env.example` lam template va dam bao `.env` nam trong `.gitignore` de tranh
commit gia tri local ca nhan trong tuong lai.

```env
# .env.example — template, KHONG commit gia tri that
VITE_API_BASE_URL=http://localhost:8000

# Optional. Full-video URL template; must contain {video_id}.
# Value is deployment-specific; do not commit a personal host.
VITE_VIDEO_URL_TEMPLATE=

# Optional local QA URL. Must point to an operator-provided playable local asset.
VITE_MOCK_VIDEO_URL=

# Existing pattern.
VITE_USE_MOCK=false
VITE_W3_MOCK_SCENARIO=full
```

### 4.4 Race/error semantics

- [ ] Abort preview request khi `videoId/timestamp` doi.
- [ ] Clear source cu ngay khi doi anchor; khong phat video cu trong luc frame moi loading.
- [ ] Khong set global/frame error khi preview fail; preview co fallback/error rieng.
- [ ] `sourceWarning` noi ro `preview_api_unavailable`, `preview_static_not_configured`,
      hoac invalid payload.
- [ ] URL/config moi reset media error trong component.

---

## 5. `VideoPreview` component contract

### 5.1 Props

```ts
interface VideoPreviewProps {
  source: ResolvedVideoSource | null;
  targetTimestamp: number | null;
  loading: boolean;
  error?: string | null;
  onTimestampChange?: (absoluteTime: number) => void;
}
```

### 5.2 State

```ts
// Sử dụng HTMLVideoElement cho ReactPlayer v3.4 (giả định video source tĩnh như MP4)
const playerRef = useRef<HTMLVideoElement>(null);
const [playing, setPlaying] = useState(false);
const [duration, setDuration] = useState(0);
const [playerTime, setPlayerTime] = useState(0);
const [playerError, setPlayerError] = useState(false);
```

Khong dung `playerRef.current?.currentTime` truc tiep lam controlled range `value`, vi ref
thay doi khong trigger render. `playerTime` chi cap nhat qua event native `onTimeUpdate` va scrub handlers.

### 5.3 Timeline invariant va seek

```ts
function toPlayerTime(
  absoluteTime: number,
  start: number,
  duration: number,
): number {
  return clamp(absoluteTime - start, 0, duration);
}

function toAbsoluteTime(playerTime: number, start: number): number {
  return start + playerTime;
}
```

- [ ] Cấm dùng type-cast `as unknown as React.ElementType`. Sử dụng đúng type từ `react-player@3.4.0`.
- [ ] Truyền source qua prop `src={source.video_url}`, không dùng `url`.
- [ ] ReactPlayer `onReady`/`onDurationChange`: set duration từ `event.currentTarget.duration` (cần guard `NaN`, `Infinity`, `<=0`), seek den target timestamp.
- [ ] ReactPlayer `onTimeUpdate`: set `playerTime` từ `event.currentTarget.currentTime` va callback absolute timestamp.
- [ ] Target/source doi: reset `playerError`, pause old source, seek source moi sau player ready.
- [ ] Helper `seekTo` thống nhất: gán `playerRef.current.currentTime = nextTime`, bắt buộc clamp trong `[0, duration]`, guard ref null.
- [ ] Skip `-10/-5/+5/+10` clamp trong `[0, duration]` qua `seekTo`.
- [ ] Seek bar `min=0`, `max=duration`, `value=playerTime`.
- [ ] `onInput`/`onChange` scrub qua helper `seekTo`, khong goi API moi. Xóa toàn bộ `.seekTo()` cũ của v2.
- [ ] Current timestamp hien absolute `m:ss.s`.
- [ ] ReactPlayer `onEnded`, `onPlay`, `onPause` dong bo `playing`.
- [ ] ReactPlayer `onError` set fallback rieng (đọc từ `event.currentTarget.error`), khong crash modal.

### 5.4 Render states

Thu tu uu tien:

1. Loading va chua co source -> skeleton compact.
2. Source null -> "Video preview chua san sang"; frame/detail van dung duoc.
3. Player 404/decode error -> "Video khong kha dung"; co nut retry neu source khong doi.
4. Source playable -> ReactPlayer + controls.

Khong render native video controls mac dinh; controls cua UI tu quan ly play/pause/skip/scrub.
Khong crash modal khi ReactPlayer error.

### 5.5 Accessibility va design

- [ ] Tat ca button `type="button"` va co `aria-label`.
- [ ] Seek range co `aria-label="Video timeline"` va `aria-valuetext` absolute timestamp.
- [ ] Controls dung Glassline; khong gradient; tertiary chi cho play/action chinh.
- [ ] Keyboard cua range/ReactPlayer wrapper khong bi shortcut `[` `]` temporal chiem.

---

## 6. Acceptance Criteria M2

### Hook correctness

- [ ] Chuyen A -> B nhanh: response A khong ghi de B.
- [ ] Khi B loading, detail/video A khong con render nhu B.
- [ ] `/api/frame` warnings duoc giu rieng trong `frameWarnings`.
- [ ] Preview fail khong lam frame detail fail.
- [ ] Abort/unmount khong set state muon.

### Playback

- [ ] Full video source `start=0`: target 32.5 seek player time 32.5.
- [ ] Clip source `start=27.5`: target 32.5 seek player time 5.0.
- [ ] Skip va scrub cap nhat absolute timestamp dung.
- [ ] Seek clamp tai dau/cuoi source.
- [ ] URL 404/decode fail hien fallback, khong vo layout.
- [ ] Source URL doi reset media error va load source moi.
- [ ] Play/pause/skip ±5s/10s/current timestamp dap ung TaskBrief.

### QA modes

- [ ] Mock `preview-unavailable`: fallback dung.
- [ ] Mock co `VITE_MOCK_VIDEO_URL`: playback + seek dung.
- [ ] API endpoint 404 + khong config static: fallback dung.
- [ ] API endpoint 404 + configured static full video: start=0, seek absolute dung.
- [ ] Real API/URL playable: click frame -> video ready trong target M12 <1s tren sample local.

### Gates

- [ ] `npm run lint`, `npm run build`, `git diff --check` pass.
- [ ] Moi file code <=200 dong thay doi/lach commit.
- [ ] Chi them dependency `react-player`; khong them dependency nao khac.
- [ ] Khong claim real playback PASS neu M1.G2/source playable chua co.
- [ ] Tao `frontend/.env.example` neu chua co; dam bao `.env` co trong `.gitignore`.
- [ ] `react-player` co trong `package.json` va `package-lock.json`; build pass sau khi install.

---

## 7. Risk Assessment

| Risk                                    | Muc | Xu ly                                                              |
| --------------------------------------- | --- | ------------------------------------------------------------------ |
| Backend tra full URL nhung `start != 0` | P0  | G2 invariant; reject invalid integration                           |
| Static fallback URL mapping thay doi    | P1  | Dung configurable `{video_id}` template; khong doan extension/path |
| Browser autoplay bi chan                | P2  | Khong autoplay bat buoc; user bam Play                             |
| Seek truoc player ready/duration        | P1  | Chi seek sau ReactPlayer `onReady`/`onDuration`                    |
| Source cu tiep tuc phat                 | P1  | Pause/reset khi source doi va unmount                              |

---

## 8. Push Protocol

1. M1 approved va G2 duoc Leader ACK/ghi blocker ro.
2. Commit hook frame, hook preview, component video thanh cac commit nho.
3. Manual QA theo Section 6, ghi PASS/FAIL trung thuc.
4. Khong sua backend/API docs trong branch UI.
