# Dense-1fps Gate A — A/B arm2 / arm3

## 1. Mục tiêu

Đánh giá dense-1fps so với baseline trên bộ 100 query canonical và các anti-bias GT variants.

Theo `ArmSpec` hiện tại:

- **arm2** = VinAI EN → SigLIP2-so400m
- **arm3** = raw VI → SigLIP2-so400m, `query_chunking=mean`

Baseline corpus:

`data/aic_corpus_so400m_reshot`

Dense corpus:

`data/aic_corpus_dense1s_reshot`

Dense re-shot configuration:

- cosine threshold: `0.980`
- time gap: `8.0 s`
- dense rows: `470,804`
- dense shots: `215,868`
- shot/frame: `0.459`

## 2. Gate A result

| run | canonical | kf w2.0 | kf w0.4 | mid w2.0 | mid w0.4 | rnd w2.0 | rnd w0.4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| arm2-baseline | 0.3740 | 0.3740 | 0.2900 | 0.2540 | 0.0180 | 0.2280 | 0.0520 |
| arm2-dense | 0.3900 | 0.3900 | 0.2140 | 0.4040 | 0.1820 | 0.3980 | 0.1820 |
| arm3-baseline | 0.3000 | 0.3000 | 0.2620 | 0.1960 | 0.0260 | 0.1880 | 0.0320 |
| arm3-dense | 0.3000 | 0.3000 | 0.1520 | 0.3020 | 0.1220 | 0.2760 | 0.1160 |

## 3. Delta đáng chú ý

### arm2-dense so với arm2-baseline

- canonical: `+0.0160`
- kf w2.0: `+0.0160`
- kf w0.4: `-0.0760`
- mid w2.0: `+0.1500`
- mid w0.4: `+0.1640`
- rnd w2.0: `+0.1700`
- rnd w0.4: `+0.1300`

Verdict của `aic_eval_matrix.py`:

**REJECT (narrow regression)**

### arm3-dense

- canonical: `0.3000 → 0.3000`
- kf w0.4: `0.2620 → 0.1520`
- mid/random variants: tăng rõ, nhưng không đủ vượt narrow regression gate.

## 4. Recall canonical

| run | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---:|---:|---:|---:|---:|
| arm2-baseline | 0.220 | 0.320 | 0.390 | 0.450 | 0.490 |
| arm2-dense | 0.140 | 0.290 | 0.410 | 0.520 | 0.590 |
| arm3-baseline | 0.090 | 0.220 | 0.320 | 0.400 | 0.470 |
| arm3-dense | 0.100 | 0.200 | 0.340 | 0.400 | 0.460 |

Điểm đáng chú ý nhất của arm2-dense là recall sâu tăng:

- R@20: `0.390 → 0.410`
- R@50: `0.450 → 0.520`
- R@100: `0.490 → 0.590`

## 5. Kết luận Gate A

Gate A **không pass narrow regression rule**.

Tuy nhiên, arm2-dense có tín hiệu tích cực ở canonical, mid/random GT và recall sâu. Vì bộ canonical GT được xây trên lưới BTC keyframe nên Gate A chỉ được xem là regression gate, không phải bằng chứng quyết định dense thắng/thua.

Do đó dense candidate tiếp tục sang **Gate B — hard pool** để kiểm tra khả năng đưa các video/moment mới vào top-20/top-100.
