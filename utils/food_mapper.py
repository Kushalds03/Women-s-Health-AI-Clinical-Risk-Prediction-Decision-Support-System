from __future__ import annotations

LABEL_MAP = {
    "lays": "chips",
    "lay's": "chips",
    "layz": "chips",
    "kurkure": "chips",
    "pepsi": "soft_drink",
}


def map_food(label: str) -> str:
    """
    Map raw YOLO labels (possibly brand-specific) to generic food categories.
    """

    if label is None:
        return ""
    l = str(label).strip().lower()
    if l in LABEL_MAP:
        return LABEL_MAP[l]

    # Snacks / chips
    if l in ["chips", "chip", "snack", "crisps", "lays", "lay's", "layz"]:
        return "chips"

    # Sodas / soft drinks
    if l in ["soft_drink", "soda", "drink", "coke", "cola", "pepsi", "fanta", "sprite"]:
        return "soft_drink"

    # Common prepared meals (if your dataset has these classes)
    if l in ["burger"]:
        return "burger"
    if l in ["pizza"]:
        return "pizza"

    # Salads / bowls
    if l in ["salad"]:
        return "salad"

    # Generic starch/carbs
    if l in ["rice"]:
        return "rice"

    # Default: keep as-is
    return l

