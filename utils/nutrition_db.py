"""
Simple in-memory nutrition database used for deterministic diet recommendations.

Values are intentionally lightweight estimates (not medical-grade nutrition data).
"""

nutrition_db = {
    "egg": {"protein": 6, "carbs": 0.6, "fat": 5, "calories": 70, "nutrients": ["B12", "D", "Choline"]},
    "oats": {"protein": 13, "carbs": 66, "fat": 7, "calories": 389, "nutrients": ["Fiber", "Magnesium"]},
    "paneer": {"protein": 18, "carbs": 3, "fat": 20, "calories": 265, "nutrients": ["Calcium"]},
    "lentils": {"protein": 9, "carbs": 20, "fat": 0.4, "calories": 116, "nutrients": ["Iron"]},
    "almonds": {"protein": 6, "carbs": 6, "fat": 14, "calories": 160, "nutrients": ["Magnesium"]},
    "banana": {"protein": 1.3, "carbs": 27, "fat": 0.3, "calories": 105, "nutrients": ["Potassium"]},
    "milk": {"protein": 8, "carbs": 12, "fat": 5, "calories": 120, "nutrients": ["Calcium"]},
    "spinach": {"protein": 2.9, "carbs": 3.6, "fat": 0.4, "calories": 23, "nutrients": ["Iron"]},
    "quinoa": {"protein": 8, "carbs": 39, "fat": 3.6, "calories": 222, "nutrients": ["Fiber"]},
}

