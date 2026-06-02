"""
Smart Waste Classification System
Maps YOLO class names to practical waste categories, target bin,
recyclability, and user guidance.
"""

import re
from copy import deepcopy

DEFAULT_CLASSIFICATION = {
    "bin": "Thùng rác vô cơ",
    "bin_code": "inorganic",
    "recyclable": False,
    "color": "White",
    "color_vi": "Trắng/Xám",
    "icon": "🗑️",
    "type": "Rác vô cơ",
    "risk_level": "Thấp",
    "recommendation": "Bỏ vào thùng rác vô cơ. Không trộn với rác tái chế nếu vật phẩm bị bẩn hoặc không xác định rõ vật liệu.",
}

CATEGORY_DEFAULTS = {
    "organic": {
        "bin": "Thùng rác hữu cơ",
        "bin_code": "organic",
        "recyclable": True,
        "color": "Green",
        "color_vi": "Xanh lá",
        "icon": "🍃",
        "type": "Rác hữu cơ",
        "risk_level": "Thấp",
        "recommendation": "Tách riêng để ủ phân compost hoặc xử lý sinh học. Tránh để lẫn nhựa, kim loại và pin.",
    },
    "inorganic": {
        **DEFAULT_CLASSIFICATION,
    },
    "recyclable_plastic": {
        "bin": "Thùng tái chế nhựa/kim loại/giấy",
        "bin_code": "recyclable",
        "recyclable": True,
        "color": "Yellow",
        "color_vi": "Vàng",
        "icon": "♻️",
        "type": "Rác nhựa",
        "risk_level": "Thấp",
        "recommendation": "Làm sạch, để ráo và ép gọn nếu có thể trước khi bỏ vào thùng tái chế.",
    },
    "recyclable_paper": {
        "bin": "Thùng tái chế nhựa/kim loại/giấy",
        "bin_code": "recyclable",
        "recyclable": True,
        "color": "Yellow",
        "color_vi": "Vàng",
        "icon": "📄",
        "type": "Rác giấy",
        "risk_level": "Thấp",
        "recommendation": "Giữ giấy khô, không dính dầu mỡ. Gấp gọn trước khi bỏ vào thùng tái chế.",
    },
    "recyclable_metal": {
        "bin": "Thùng tái chế nhựa/kim loại/giấy",
        "bin_code": "recyclable",
        "recyclable": True,
        "color": "Yellow",
        "color_vi": "Vàng",
        "icon": "🥫",
        "type": "Rác kim loại",
        "risk_level": "Thấp",
        "recommendation": "Làm sạch lon/hộp kim loại và bỏ vào thùng tái chế. Cẩn thận với cạnh sắc.",
    },
    "hazardous": {
        "bin": "Điểm thu gom rác nguy hại",
        "bin_code": "hazardous",
        "recyclable": False,
        "color": "Red",
        "color_vi": "Đỏ",
        "icon": "⚠️",
        "type": "Rác nguy hại",
        "risk_level": "Cao",
        "recommendation": "Không bỏ chung với rác sinh hoạt. Cần đóng gói riêng và mang đến điểm thu gom rác nguy hại.",
    },
}

# Keywords are normalized before matching, so one rule can cover names like
# "plastic bottle", "plastic-bottle", "chai_nhua".
KEYWORD_RULES = [
    ("hazardous", [
        "rac nguy hai", "hazardous", "battery", "pin", "chemical", "hoa chat",
        "electronic", "dien tu", "medical", "syringe", "needle", "paint", "oil"
    ]),
    ("organic", [
        "rac huu co", "organic", "food", "thuc an", "banana", "banana peel",
        "vo trai cay", "vegetable", "rau cu", "fruit", "apple", "leaf", "leaves"
    ]),
    ("recyclable_paper", [
        "paper", "giay", "cardboard", "carton", "bia carton", "newspaper", "book"
    ]),
    ("recyclable_metal", [
        "metal", "kim loai", "can", "lon", "aluminium", "aluminum", "tin",
        "lon nuoc giai khat bang kim loai", "lon kim loai"
    ]),
    ("recyclable_plastic", [
        "plastic", "nhua", "chai nhua", "plastic bottle", "bottle", "tui nhua",
        "bag", "cup", "straw", "container"
    ]),
    ("inorganic", [
        "rac vo co", "foam", "xop", "rubber", "cao su", "ceramic", "gom su", "glass", "fabric"
    ]),
]

BIN_PRIORITY = {
    "hazardous": 5,
    "organic": 4,
    "recyclable": 3,
    "inorganic": 2,
}


def normalize_class_name(class_name: str) -> str:
    """Normalize model label for stable exact and partial matching."""
    text = str(class_name or "").lower().strip()
    text = text.replace("_", " ").replace("-", " ")
    text = re.sub(r"[^a-z0-9À-ỹ\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def classify_waste(class_name: str) -> dict:
    """Classify waste based on the YOLO class name."""
    normalized = normalize_class_name(class_name)
    for category_key, keywords in KEYWORD_RULES:
        for keyword in keywords:
            normalized_keyword = normalize_class_name(keyword)
            if normalized_keyword == normalized or normalized_keyword in normalized:
                result = deepcopy(CATEGORY_DEFAULTS[category_key])
                result["matched_keyword"] = keyword
                return result

    result = deepcopy(DEFAULT_CLASSIFICATION)
    result["matched_keyword"] = None
    return result


def summarize_classifications(detected_items: list) -> dict:
    """Create a stable summary from all detected objects."""
    if not detected_items:
        return {
            **deepcopy(DEFAULT_CLASSIFICATION),
            "detected_label": None,
            "confidence": 0,
            "total_objects": 0,
            "summary_text": "Không phát hiện được vật thể rác rõ ràng trong ảnh/video.",
        }

    best_item = max(detected_items, key=lambda item: item.get("confidence", 0))
    best_info = deepcopy(best_item.get("classification", DEFAULT_CLASSIFICATION))

    # If any hazardous item exists, prioritize warning in the summary.
    sorted_by_priority = sorted(
        detected_items,
        key=lambda item: (
            BIN_PRIORITY.get(item.get("classification", {}).get("bin_code"), 0),
            item.get("confidence", 0),
        ),
        reverse=True,
    )
    priority_item = sorted_by_priority[0]
    priority_info = deepcopy(priority_item.get("classification", best_info))

    type_counts = {}
    for item in detected_items:
        waste_type = item.get("classification", {}).get("type", "Chưa xác định")
        type_counts[waste_type] = type_counts.get(waste_type, 0) + 1

    priority_info.update({
        "detected_label": best_item.get("class_name"),
        "confidence": best_item.get("confidence", 0),
        "total_objects": len(detected_items),
        "type_counts": type_counts,
        "summary_text": build_summary_text(priority_item, detected_items, type_counts),
    })
    return priority_info


def build_summary_text(priority_item: dict, detected_items: list, type_counts: dict) -> str:
    label = priority_item.get("class_name", "vật thể")
    info = priority_item.get("classification", DEFAULT_CLASSIFICATION)
    if info.get("bin_code") == "hazardous":
        return f"Phát hiện {label} thuộc nhóm rác nguy hại. Cần tách riêng và không bỏ chung với rác sinh hoạt."
    if len(type_counts) > 1:
        types = ", ".join(type_counts.keys())
        return f"Ảnh/video có nhiều nhóm rác: {types}. Nên tách từng loại trước khi bỏ vào đúng thùng."
    return f"Phát hiện chủ yếu là {info.get('type', 'rác')}. Đề xuất bỏ vào {info.get('bin', 'thùng phù hợp')}."
