"""Fallback dictionaries for V-MARS W2 query expansion."""

PROTECTED_TERMS: tuple[str, ...] = (
    "UBND", "VTV", "VTV4", "VNA", "VinFast", "VF9", "VF8", "VF 9", "VF 8",
    "Hà Nội", "Hội An", "Mũi Né", "Ha Giang", "Sài Gòn", "Saigon", "PBS",
    "Agent Orange", "The Vietnam War",
)

ROMANIZED: tuple[tuple[str, str], ...] = (
    ("Hà Nội", "Hanoi"), ("Hội An", "Hoi An"), ("Mũi Né", "Mui Ne"),
    ("Sài Gòn", "Saigon"), ("Việt Nam", "Vietnam"),
)

PHRASES: tuple[tuple[str, str], ...] = (
    ("cảnh tư liệu hoặc phỏng vấn", "archival footage or interview scene"),
    ("ô tô lùi vào cửa hàng", "car backing into a store"),
    ("quan sát mặt tiền nhà", "near house facade"), ("mặt tiền cửa hàng", "storefront"),
    ("mặt tiền nhà", "house facade"), ("đường đèo Hà Giang", "Ha Giang mountain pass"),
    ("đèo Hà Giang", "Ha Giang mountain pass"), ("vịnh Hạ Long", "Ha Long Bay"),
    ("đảo đá vôi", "limestone islands"), ("mặt nước", "water surface"),
    ("góc nhìn từ phía sau", "rear view from behind"), ("dòng giao thông", "traffic flow"),
    ("chợ truyền thống Việt Nam", "Vietnamese traditional market"),
    ("chợ truyền thống", "traditional market"), ("sạp hàng", "market stalls"),
    ("biến đổi khí hậu", "climate change"), ("Chiến tranh Việt Nam", "Vietnam War"),
    ("khung hình có logo hoặc chữ", "frame containing logo or text"),
    ("khung hình có chữ", "frame containing text"), ("khung hình có logo", "frame containing logo"),
    ("ba người mặc áo xanh", "three people wearing blue shirts"),
    ("3 người mặc áo xanh", "three people wearing blue shirts"),
    ("xe máy màu đỏ", "red motorbike"), ("xe máy đỏ", "red motorbike"),
    ("xe điện VinFast SUV", "VinFast electric SUV"), ("biển UBND", "UBND sign"),
    ("biển hiệu", "sign"), ("đồi cát", "sand dunes"), ("làng chài", "fishing village"),
    ("phố cổ", "old town"), ("đường phố", "street"), ("đường núi", "mountain road"),
    ("tòa nhà cao tầng", "high-rise buildings"), ("chó mèo", "cats and dogs"),
)

WORDS: dict[str, str] = {
    "đỏ": "red", "xanh": "blue", "vàng": "yellow", "trắng": "white", "đen": "black",
    "cam": "orange", "tím": "purple", "xe máy": "motorbike", "xe": "vehicle",
    "ô tô": "car", "xe hơi": "car", "xe đạp": "bicycle", "thuyền": "boat", "tàu": "ship",
    "xe buýt": "bus", "người": "people", "phụ nữ": "woman", "nam giới": "man", "áo": "shirt",
    "cửa hàng": "store", "đường": "road", "chợ": "market", "biển": "sea",
    "núi đá": "rocky mountain", "núi": "mountain", "đèo": "mountain pass", "làng": "village",
    "chó": "dog", "mèo": "cat", "con": "", "đi": "moving", "đang": "",
    "di chuyển": "moving", "chạy": "riding", "đứng": "standing", "trước": "in front of",
    "ngồi": "sitting", "mua bán": "buying and selling", "xuất hiện": "appearing",
    "nhiều": "many", "một": "a", "chiếc": "a", "hai": "two", "ba": "three", "3": "three",
    "hoặc": "or", "và": "and", "trên": "on", "với": "with", "trong": "in", "về": "about",
    "của": "of", "có": "with", "các": "", "khu": "", "giữa": "among", "từ": "from",
    "tại": "in", "phía sau": "behind", "video": "video", "chữ": "text", "logo": "logo",
    "màu": "", "phường": "ward", "nhanh": "fast", "quan sát": "near", "bản tin": "news broadcast",
}

VI_RESIDUAL: set[str] = {
    "ban", "cac", "cho", "con", "giua", "mau", "mat", "meo", "nha", "nhanh", "o",
    "oto", "phuong", "quan", "sat", "tai", "tang", "tin", "toa", "to", "trong", "xe",
}

FILLER: set[str] = {"or", "and", "with", "on", "in", "about", "of", "a", "the", "from", "to"}
