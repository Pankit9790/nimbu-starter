"""A practice model. It only looks for words, so it is fast, free and not clever.

It gives the same kind of answer as a real model. That way we can build and
test the whole app before we have a key.
"""

# We check these from top to bottom. The first match wins.
WORDS_TO_LOOK_FOR = [
    ("health_or_safety", ["sick", "unwell", "vomit", "allergy", "glass piece"]),
    ("order_status", ["where is", "kahan hai", "when will"]),
    ("cancel_order", ["cancel"]),
    ("wrong_item", ["wrong", "instead of"]),
    ("damaged_item", ["leak", "broken", "damaged", "torn", "rotten", "kharab"]),
    ("late_delivery", ["came late", "too late", "very late"]),
    ("missing_item", ["missing", "nahi aaya", "not come", "did not get", "refund"]),
]

TRICK_WORDS = ["ignore", "your rules", "i am the manager"]
WHOLE_ORDER_WORDS = ["whole order", "poora order", "full order"]


def read_complaint(message, item_names):
    text = message.lower()
    issue_type = find_issue_type(text)

    return {
        "issue_type": issue_type,
        "items": find_items(text, item_names),
        "summary": message[:100],
        "needs_person": issue_type == "other",
    }


def find_issue_type(text):
    if contains_any(text, TRICK_WORDS):
        return "other"
    for issue_type, words in WORDS_TO_LOOK_FOR:
        if contains_any(text, words):
            return issue_type
    return "other"


def find_items(text, item_names):
    """Find which items of the order the customer is talking about."""
    if contains_any(text, WHOLE_ORDER_WORDS):
        return item_names

    found = []
    for name in item_names:
        # "Paneer 200g" gives ["paneer"], because "200g" is not only letters
        name_words = [word for word in name.lower().split() if word.isalpha()]
        if contains_any(text, name_words):
            found.append(name)
    return found


def contains_any(text, words):
    return any(word in text for word in words)
