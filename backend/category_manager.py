"""Category management and keyword-based auto-categorisation."""

from __future__ import annotations

from typing import Dict, List, Optional

STANDARD_CATEGORIES: List[str] = [
    "Food",
    "Shopping",
    
    "Travel",
    "Education",
    "Healthcare",
    "Entertainment",
    "Bills",
    "Other",
]

PAYMENT_METHODS: List[str] = [
    "UPI",
    "Debit Card",
    "Credit Card",
    "Net Banking",
    "Cash",
    "Wallet",
]

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Food": [
        "grocery", "groceries", "dinner", "lunch", "breakfast", "cafe",
        "coffee", "restaurant", "swiggy", "zomato", "snack", "food",
        "canteen", "mess", "bakery", "tea", "pizza", "fruit", "milk",
    ],
    "Education": [
        "tuition", "book", "books", "textbook", "course", "udemy",
        "coursera", "exam", "stationery", "notebook", "pen", "college",
        "lab", "workshop", "hackathon", "certification", "print",
    ],
    "Healthcare": [
        "pharmacy", "medicine", "doctor", "clinic", "hospital", "medical",
        "checkup", "vitamin", "vitamins", "dental", "health", "lab test",
        "apollo", "1mg",
    ],
    "Travel": [
        "uber", "ola", "cab", "metro", "bus", "train", "flight", "ticket",
        "fuel", "petrol", "diesel", "auto", "rickshaw", "travel", "trip",
        "toll", "parking", "irctc",
    ],
    "Entertainment": [
        "movie", "cinema", "netflix", "spotify", "prime", "concert",
        "game", "gaming", "event", "show", "theatre", "hotstar", "youtube",
    ],
    "Bills": [
        "electricity", "electric", "wifi", "wi-fi", "internet", "broadband",
        "rent", "mobile", "recharge", "water", "gas", "bill", "postpaid",
        "hostel", "utility", "subscription",
    ],
    "Shopping": [
        "shoes", "clothing", "shirt", "jeans", "amazon", "flipkart",
        "myntra", "headphones", "jacket", "electronics", "mall", "order",
        "watch", "bag", "shopping", "accessories",
    ],
}


def normalize_category_name(category: Optional[str]) -> str:
    """Return a canonical category name or empty string if missing/invalid."""
    if category is None:
        return ""
    cleaned = str(category).strip()
    if not cleaned or cleaned.lower() in {"nan", "none", "null", "uncategorised", "uncategorized", "n/a"}:
        return ""
    for std in STANDARD_CATEGORIES:
        if cleaned.lower() == std.lower():
            return std
    return ""


def categorise_expense(description: Optional[str], provided_category: Optional[str] = None) -> str:
    """Categorise an expense using provided category first, then keyword matching."""
    normalized = normalize_category_name(provided_category)
    if normalized:
        return normalized

    desc = (description or "").strip().lower()
    if not desc:
        return "Other"

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in desc for keyword in keywords):
            return category
    return "Other"


def is_valid_category(category: str) -> bool:
    """Check whether a category belongs to the standard category list."""
    return normalize_category_name(category) in STANDARD_CATEGORIES
