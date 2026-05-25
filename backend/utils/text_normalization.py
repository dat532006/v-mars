import re
import unicodedata


def normalize_vietnamese(text: str) -> tuple[str, str]:
    """
    Chuẩn hóa văn bản Tiếng Việt:
    1. Trả về text_normalized: NFC, lowercase, bỏ khoảng trắng thừa.
    2. Trả về text_unaccent: loại bỏ dấu tiếng Việt (để tìm kiếm không dấu).

    Args:
        text (str): Văn bản gốc cần chuẩn hóa.

    Returns:
        tuple[str, str]: (text_normalized, text_unaccent)
    """
    if not text:
        return "", ""

    # Chuẩn hóa Unicode NFC và đưa về chữ thường
    text_nfc = unicodedata.normalize("NFC", text)
    text_normalized = text_nfc.lower().strip()
    # Loại bỏ nhiều khoảng trắng liên tiếp
    text_normalized = re.sub(r"\s+", " ", text_normalized)

    # Tạo bản không dấu (unaccent)
    # Tách các ký tự tổ hợp (NFD)
    text_nfd = unicodedata.normalize("NFD", text_normalized)
    # Loại bỏ các dấu (ký tự thuộc nhóm Mark, Nonspacing - Mn)
    text_unaccent = "".join(c for c in text_nfd if unicodedata.category(c) != "Mn")
    # Xử lý riêng chữ đ/Đ
    text_unaccent = text_unaccent.replace("đ", "d").replace("Đ", "d")
    # Đảm bảo trả về NFC sau khi đã xóa dấu
    text_unaccent = unicodedata.normalize("NFC", text_unaccent)

    return text_normalized, text_unaccent
