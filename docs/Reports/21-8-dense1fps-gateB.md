## 5. Manual verdict

Manual review được thực hiện trên 5 candidate mới ưu tiên bằng nearest BTC keyframe.

| query | arm | candidate | verdict |
|---|---|---|---|
| r1q25 | arm2 | L21_V013 | exact |
| r1q25 | arm3 | L23_V001 | plausible |
| r1q25 | arm3 | L23_V004 | exact |
| r3q29 | arm2 | L22_V002 | wrong |
| r3q29 | arm2 | L21_V031 | wrong |

## 6. Kết luận Gate B

Gate B cung cấp bằng chứng tích cực cho dense-1fps.

Đặc biệt, ở `r1q25`, dense đưa các candidate mới vào top-20 và manual review xác nhận:
- `L21_V013` là exact match;
- `L23_V004` là exact match;
- `L23_V001` là plausible match.

Điều này cho thấy dense corpus có khả năng khôi phục các moment/video mà baseline keyframe corpus bỏ sót.

Ở `r3q29`, hai candidate ưu tiên được review đều sai, nên không có cải thiện xác nhận được ở case này.

Verdict hiện tại:

**KEEP DENSE CANDIDATE — POSITIVE GATE B EVIDENCE**

Không xem đây là bằng chứng thắng tuyệt đối vì mới review một subset nhỏ của candidate pool. Tuy nhiên, Gate B đã xác nhận được ít nhất hai exact new hits, trong khi Gate A cho thấy dense vẫn duy trì hoặc cải thiện recall sâu đáng kể.