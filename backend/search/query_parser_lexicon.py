"""Small lexicons for W3 regex QueryPlan fallback."""

COLOR_MAP = {
    "đỏ": "red",
    "do": "red",
    "xanh": "blue",
    "vàng": "yellow",
    "trắng": "white",
    "đen": "black",
    "cam": "orange",
    "tím": "purple",
    "red": "red",
    "blue": "blue",
    "yellow": "yellow",
    "white": "white",
    "black": "black",
}

# Object labels emitted by the current object index / COCO-backed DB.
# Keep OBJECT_MAP values inside this set so query_plan.objects can be safely
# passed to object_filter without producing impossible AND criteria.
COCO_EMITTED_OBJECT_LABELS = {"person", "car", "motorcycle"}
ABSTRACT_ALLOWED_OBJECT_LABELS: set[str] = set()

OBJECT_MAP = {
    "người": "person",
    "person": "person",
    "people": "person",
    "phụ nữ": "person",
    "woman": "person",
    "nam giới": "person",
    "man": "person",
    "xe máy": "motorcycle",
    "motorbike": "motorcycle",
    "motorcycle": "motorcycle",
    "ô tô": "car",
    "o to": "car",
    "xe hơi": "car",
    "vinfast": "car",
    "vf9": "car",
    "car": "car",
}

# These terms are intentionally NOT emitted into query_plan.objects yet because
# the current DB/object_filter gate only guarantees person/car/motorcycle.
# Keep them documented here for future Retrieval/Multimedia expansion instead
# of returning labels that would make object_filter return zero results.
LABELS_NOT_YET_EMITTED = {
    "bicycle": {"xe đạp", "bicycle"},
    "bus": {"xe buýt", "bus"},
    "boat": {"thuyền", "boat"},
    "ship": {"tàu", "ship"},
    "dog": {"chó", "dog"},
    "cat": {"mèo", "cat"},
    "sign": {"biển hiệu", "biển", "sign"},
    "logo": {"logo"},
    "vehicle": {"xe", "vehicle"},
}

NUMBER_WORDS = {
    "một": 1,
    "mot": 1,
    "hai": 2,
    "ba": 3,
    "bốn": 4,
    "bon": 4,
    "năm": 5,
    "nam": 5,
    "sáu": 6,
    "sau": 6,
    "bảy": 7,
    "bay": 7,
    "tám": 8,
    "tam": 8,
    "chín": 9,
    "chin": 9,
    "mười": 10,
    "muoi": 10,
}

RESIDUAL_VI_TOKENS = {
    "ban",
    "cac",
    "cho",
    "con",
    "giua",
    "mau",
    "mat",
    "meo",
    "nha",
    "nhanh",
    "nga",
    "o",
    "qua",
    "sat",
    "tai",
    "tang",
    "tin",
    "toa",
    "trong",
    "xe",
    "do",
    "chay",
    "cao",
    "tien",
    "bien",
    "hieu",
}

SCENE_PAIRS = [
    ("chợ", "market"),
    ("đường phố", "street"),
    ("đường", "road"),
    ("cửa hàng", "storefront"),
    ("mặt tiền", "storefront"),
    ("vịnh", "bay landscape"),
    ("biển", "sign or seaside"),
    ("núi", "mountain"),
    ("đèo", "mountain pass"),
    ("bản tin", "news broadcast"),
    ("lễ hội", "festival"),
    ("sự kiện", "event"),
]

ACTION_PAIRS = [
    ("đứng", "standing"),
    ("ngồi", "sitting"),
    ("đi", "walking or moving"),
    ("chạy", "running or riding"),
    ("di chuyển", "moving"),
    ("mua bán", "buying and selling"),
    ("phát biểu", "speaking"),
    ("nói", "speaking"),
    ("tụ tập", "gathering"),
    ("trưng bày", "displayed"),
]
