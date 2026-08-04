"""
Utility functions for Object Detection Pipeline
"""

COLORS = {
    "red": (0, 0, 255),
    "green": (0, 255, 0),
    "blue": (255, 0, 0),
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "gray": (128, 128, 128),
    "yellow": (0, 255, 255),
    "cyan": (255, 255, 0),
    "magenta": (255, 0, 255),
    "orange": (0, 165, 255),
    "brown": (42, 42, 165),
}


def get_closest_color(bgr_tuple):
    """Tìm màu cơ bản gần nhất dựa trên khoảng cách Euclidean."""
    if bgr_tuple is None:
        return "unknown"
    min_dist = float("inf")
    closest_name = "unknown"
    for name, c_bgr in COLORS.items():
        # Euclidean distance
        dist = sum((bgr_tuple[i] - c_bgr[i]) ** 2 for i in range(3))
        if dist < min_dist:
            min_dist = dist
            closest_name = name
    return closest_name


def extract_dominant_color(image, bbox):
    """Lấy màu chủ đạo bằng cách lấy pixel trung tâm (cho tốc độ cao)."""
    x, y, w, h = bbox
    cx = int(x + w / 2)
    cy = int(y + h / 2)

    img_h, img_w = image.shape[:2]
    if 0 <= cx < img_w and 0 <= cy < img_h:
        bgr = image[cy, cx]
        return get_closest_color(bgr)
    return "unknown"


def get_position(bbox, img_w):
    """Xác định vị trí theo chiều ngang (left/center/right)."""
    x, y, w, h = bbox
    cx = x + w / 2
    if cx < img_w * 0.33:
        return "left"
    elif cx > img_w * 0.67:
        return "right"
    return "center"
