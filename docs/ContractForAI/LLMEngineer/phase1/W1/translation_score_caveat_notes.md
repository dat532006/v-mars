# Translation Strategy + Public/Private Score + Q&A Caveat — W1 Review Fix

> Scope: LLM/Agent Engineer W1 research artifact. No production code or DB schema change is included.

## 1. Translation Strategy

- Primary translation method for W2/W3 runtime: Gemini API or ChatGPT/OpenAI API, depending on team-approved credentials.
- Local Qwen is not required for this W1 review fix.
- Fallback without model call: use a small phrase dictionary for common object/color/location/scene terms, then manually verify risky queries.
- Keep OCR keywords exactly as they may appear on screen, especially Vietnamese text, brand names, and title strings.
- Do not translate away proper nouns: `VTV World`, `VinFast`, `Hà Nội`, `Hội An`, `Mũi Né`, `Ha Giang`, `Saigon`.
- For visual search, translate the natural scene description to English for CLIP/SigLIP retrieval while keeping named entities as aliases.
- For ASR search, preserve both Vietnamese and English terms when either may appear in transcript.

## 2. Manual VI→EN Test Set

| query_id | query_vi | query_en_expected_or_manual | method | quality | notes |
|---|---|---|---|---|---|
| q001 | cảnh tư liệu hoặc phỏng vấn trong video về Chiến tranh Việt Nam | archival footage or interview scene in a video about the Vietnam War | manual | good | Preserve Vietnam War phrase for visual retrieval. |
| q004 | cảnh xe máy chạy trên cung đường đèo Hà Giang | motorbikes riding on the Ha Giang mountain pass | manual | good | Keep Ha Giang proper noun. |
| q005 | cảnh biển hoặc vịnh có thuyền du lịch | bay or sea scenery with tourist boats | manual | good | Visual phrase for CLIP. |
| q008 | giao thông Sài Gòn nhìn từ sau xe máy | Saigon traffic viewed from the back of a motorbike | manual | good | Keep Saigon and scooter perspective. |
| q012 | cảnh người mua bán trong chợ truyền thống Việt Nam | people buying and selling in a Vietnamese traditional market | manual | good | Market scene. |
| q015 | cảnh làng chài hoặc đồi cát ở Mũi Né | fishing village or sand dunes in Mui Ne | manual | good | Keep Mui Ne proper noun. |
| q016 | Tìm khung hình có chữ The Vietnam War hoặc PBS | Find a frame containing the text The Vietnam War or PBS | manual | good | Do not translate OCR terms. |
| q019 | Tìm khung hình có logo hoặc chữ VTV World | Find a frame containing the VTV World logo or text | manual | good | Do not translate VTV World. |
| q021 | Tìm khung hình có chữ VinFast hoặc SUV | Find a frame containing the text VinFast or SUV | manual | good | Brand preserved. |
| q022 | Tìm biển hiệu trong chợ truyền thống | Find a sign in the traditional market | manual | good | Generic OCR phrase. |
| q026 | Tìm đoạn âm thanh nói về Chiến tranh Việt Nam | Find the audio segment talking about the Vietnam War | manual | good | ASR target. |
| q029 | Tìm đoạn giới thiệu về VinFast SUV | Find the segment introducing a VinFast SUV | manual | good | Brand preserved. |
| q031 | Tìm cảnh có nhiều xe máy trên đường | Find a scene with many motorbikes on the road | manual | good | Object count implied. |
| q036 | Tìm cảnh có nhiều sạp hàng và người đi chợ | Find a scene with many stalls and market visitors | manual | good | Object/stall scene. |
| q041 | Tìm đoạn bản tin có hình ảnh và lời thuyết minh về Việt Nam | Find a news segment with visuals and narration about Vietnam | manual | good | Mixed ASR/visual. |
| q046 | Tìm đoạn giao thông Sài Gòn nhìn từ sau xe máy | Find a Saigon traffic segment viewed from the back of a motorbike | manual | good | Mixed visual/object/context. |
| q051 | Trong khung hình, biển hiệu hoặc tiêu đề cho biết video đang nói về chủ đề nào? | In the frame, what topic is indicated by the sign or title? | manual | good | Q&A, answer_text needed. |
| q053 | Tên thương hiệu xe hơi nào xuất hiện hoặc được nhắc đến trong video công nghệ? | What car brand appears or is mentioned in the technology video? | manual | good | Q&A with VinFast evidence. |
| q056 | Tìm đoạn sau khi người thuyết minh nhắc đến biến đổi khí hậu | Find the segment after the narrator mentions climate change | manual | good | Temporal expansion. |
| q060 | Tìm đoạn vừa có cảnh du lịch miền Trung vừa có lời thuyết minh hoặc chữ giới thiệu địa điểm | Find the segment that shows Central Vietnam travel scenery together with narration or text introducing the location | manual | good | Temporal mixed. |

## 3. Q&A and Public/Private Score Caveat

- Public score may use partial ground truth; do not tune all prompt/fusion decisions only from a small public score change.
- Private score is the final evaluation target, so keep query logs and retrieval config reproducible.
- Q&A may not show live score in the same way as frame retrieval; do not assume a Q&A change failed only because public score does not move.
- Q&A output must include `answer_text` plus evidence frame/segment after OCR/ASR/caption alignment exists.
- Temporal output must include `start_time` and `end_time` after ASR/frame alignment exists.

## 4. Field Proposal for W2+ Query/Submission Log

| field | allowed/example values | purpose |
|---|---|---|
| `score_visibility` | `public`, `private_only`, `unknown` | Track whether a query contributes to visible leaderboard feedback. |
| `answer_mode` | `frame`, `text`, `segment` | Distinguish KIS/frame, Q&A, and temporal retrieval output. |
| `evidence_required` | `true`, `false` | Mark whether answer must include support frame/segment. |
| `evidence_frame_id` | frame id or null | Evidence for Q&A/OCR/visual answer. |
| `evidence_segment` | `{start_time,end_time}` or null | Evidence for temporal/Q&A segment answer. |
| `public_score` | number or null | Visible score when available. |
| `private_score_if_available` | number or null | Private score after final evaluation. |
| `validator_status` | `valid`, `invalid`, `pending` | Track submission formatting and evidence status. |
