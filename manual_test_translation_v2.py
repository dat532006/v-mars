"""Manual smoke test for W2 query expansion review v2."""

import sys

from backend.utils.translation import (
    extract_ocr_keywords,
    generate_query_variants,
    translate_vi_to_en,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

QUERIES = [
    "các con chó mèo",
    "biển hiệu UBND phường 5 màu đỏ",
    "xe máy chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn",
    "ô tô quan sát mặt tiền nhà",
    "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
    "khung hình có chữ Mũi Né hoặc Mui Ne",
    "khung hình có chữ Hội An hoặc Hoi An",
    "khung hình có chữ Hanoi hoặc Hà Nội",
    "xe đỏ chạy nhanh",
    "xe máy đỏ",
    "đường đèo Hà Giang với núi đá và xe máy đang đi trên đường",
    "3 người mặc áo xanh",
    "xe do chay nhanh giua cac toa nha cao tang tai Sai Gon",
    "bien hieu UBND phuong 5 mau do",
    "o to quan sat mat tien nha",
    "một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà",
]
BAD_PATTERNS = ["con ch m o", "ph ng", "t a nh", "m t ti n nh", "quan s t"]

for query in QUERIES:
    en = translate_vi_to_en(query)
    variants = generate_query_variants(query, en)
    ocr = extract_ocr_keywords(query)
    print("\nVI:", query)
    print("EN:", en)
    print("VARIANTS:", variants, "len=", len(variants))
    print("OCR:", ocr)
    assert 3 <= len(variants) <= 5, variants
    assert not any(pattern in en for pattern in BAD_PATTERNS), en

assert extract_ocr_keywords("khung hình có chữ Vietnam hoặc Vietnamese trong bản tin") == [
    "Vietnam",
    "Vietnamese",
]
assert translate_vi_to_en("khung hình có chữ Mũi Né hoặc Mui Ne") == "frame containing text Mui Ne"
assert translate_vi_to_en("khung hình có chữ Hội An hoặc Hoi An") == "frame containing text Hoi An"
assert translate_vi_to_en("khung hình có chữ Saigon hoặc Sài Gòn") == "frame containing text Saigon"
assert translate_vi_to_en("xe do chay nhanh giua cac toa nha cao tang tai Sai Gon") == (
    "red vehicle riding fast among high-rise buildings in Saigon"
)
assert translate_vi_to_en("bien hieu UBND phuong 5 mau do") == "red UBND ward 5 sign"
assert translate_vi_to_en("o to quan sat mat tien nha") == "car near house facade"
print("\n=== V2 REVIEW SMOKE PASS ===")
