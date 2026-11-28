"""
Task 1: FAQ Knowledge Base Foundation
--------------------------------------
This module holds the static FAQ knowledge base (stored in plain Python,
no database needed for this project) and implements simple keyword-based
search utilities over that knowledge base.

Functions:
    search_by_keyword(faqs, query)      -> keyword-ranked list of FAQs
    get_faq_by_id(faqs, faq_id)         -> single FAQ dict or None
    get_faqs_by_category(faqs, category)-> list of FAQs in a category
"""
import re
# ---------------------------------------------------------------------------
# The FAQ knowledge base
# ---------------------------------------------------------------------------
# Each FAQ entry is a plain dictionary with a fixed schema:
#   id       -> unique string identifier (e.g. "faq-001")
#   category -> broad topic bucket used for grouping/browsing
#   question -> the canonical question text
#   answer   -> the official, authoritative answer (this is what the LLM
#               is allowed to use when generating a natural response)
#   keywords -> list of words/phrases that should trigger a match
FAQS = [
    {
        "id": "faq-001",
        "category": "Account",
        "question": "How do I reset my password?",
        "answer": (
            "Click 'Forgot Password' on the login page and enter your "
            "registered email address. We will send you a password reset "
            "link that is valid for 24 hours."
        ),
        "keywords": ["password", "reset", "forgot", "login", "account", "credentials"],
    },
    {
        "id": "faq-002",
        "category": "Billing",
        "question": "What is your refund policy?",
        "answer": (
            "You can request a refund within 30 days of purchase if you are "
            "not satisfied. Refunds are processed to the original payment "
            "method and typically appear within 5-7 business days."
        ),
        "keywords": ["refund", "money back", "return", "cancel", "billing", "policy"],
    },
    {
        "id": "faq-003",
        "category": "Account",
        "question": "How do I change my email address?",
        "answer": (
            "Go to Account Settings > Profile, click 'Edit Email', enter "
            "your new email address, and confirm the change using the "
            "verification link sent to your new inbox."
        ),
        "keywords": ["email", "change email", "update email", "account", "profile"],
    },
    {
        "id": "faq-004",
        "category": "Billing",
        "question": "How do I update my payment method?",
        "answer": (
            "Navigate to Account Settings > Billing > Payment Methods. "
            "Click 'Add New Card' or 'Edit' next to an existing card, "
            "enter the new details, and save your changes."
        ),
        "keywords": ["payment", "card", "billing", "update payment", "credit card"],
    },
    {
        "id": "faq-005",
        "category": "Technical Support",
        "question": "The application is not working, what should I do?",
        "answer": (
            "First, try refreshing the page or restarting the app. Clear "
            "your browser cache or update to the latest app version. If the "
            "issue continues, please contact support with a description of "
            "the problem and any error messages you see."
        ),
        "keywords": ["not working", "broken", "error", "crash", "bug","technical", "issue", "support", "contact", "help"],
    },
    {
        "id": "faq-006",
        "category": "Account",
        "question": "How do I delete my account?",
        "answer": (
            "Go to Account Settings > Privacy > Delete Account. Confirm "
            "your identity by entering your password, then click 'Permanently "
            "Delete Account'. This action cannot be undone."
        ),
        "keywords": ["delete account", "remove account", "close account", "deactivate"],
    },
    {
        "id": "faq-007",
        "category": "Shipping",
        "question": "How long does shipping and delivery take?",
        "answer": (
            "Standard shipping takes 3-5 business days within the country. "
            "Express shipping takes 1-2 business days. International orders "
            "typically take 7-14 business days depending on customs."
        ),
        "keywords": ["shipping", "delivery", "package", "arrive", "how long", "order status"],
    },
]


# A small set of very common "filler" words that we ignore during keyword
# matching. Without this, a query like "What are your office hours in
# Tokyo?" would falsely match many FAQs just because words like "what"
# or "your" also appear in their questions, even though the query is
# completely unrelated to any FAQ topic.
STOP_WORDS = {
    "a", "an", "the", "is", "are", "am", "was", "were", "be", "been",
    "do", "does", "did", "how", "what", "when", "where", "why", "who",
    "your", "you", "my", "i", "me", "in", "on", "at", "to", "of", "for",
    "and", "or", "it", "this", "that", "with", "can", "will", "would",
}


def search_by_keyword(faqs, query):
    """
    Search FAQs using simple, case-insensitive keyword matching.

    The query is split into individual words. Each FAQ is scored by how
    many query words appear in its keywords, question text, or category.
    Results are returned sorted from the highest number of matches to the
    lowest. FAQs with zero matches are excluded.

    Args:
        faqs (list[dict]): the FAQ knowledge base.
        query (str): the raw user question.

    Returns:
        list[dict]: FAQ dictionaries ranked by keyword match count
        (highest first).
    """
    if not query or not query.strip():
        return []

    # Normalize the query: lowercase and split into individual words.
    query_words = re.findall(r"\b\w+\b", query.lower())

    scored_results = []
    for faq in faqs:
        score = 0

        # Build a single lowercase "searchable text" blob for this FAQ,
        # combining keywords, question, and category.
        searchable_keywords = [kw.lower() for kw in faq["keywords"]]
        searchable_question = faq["question"].lower()
        searchable_category = faq["category"].lower()

        for word in query_words:
            # Skip very common filler words so they don't cause false
            # matches with unrelated FAQs (see STOP_WORDS above).
            if word in STOP_WORDS:
                continue

            # A keyword match counts if the query word appears inside
            # any keyword phrase (handles multi-word keywords too).
            if any(word in kw for kw in searchable_keywords):
                score += 1
            # A match inside the question text also counts.
            if word in searchable_question:
                score += 1
            # A match against the category counts as well.
            if word in searchable_category:
                score += 1

        if score > 0:
            scored_results.append((faq, score))

    # Sort by score descending (highest match count first).
    scored_results.sort(key=lambda pair: pair[1], reverse=True)

    # Return only the FAQ dictionaries, in ranked order.
    return [faq for faq, _score in scored_results]


def get_faq_by_id(faqs, faq_id):
    """
    Look up a single FAQ by its unique id.

    Args:
        faqs (list[dict]): the FAQ knowledge base.
        faq_id (str): the id to search for, e.g. "faq-001".

    Returns:
        dict | None: the matching FAQ dictionary, or None if not found.
    """
    for faq in faqs:
        if faq["id"] == faq_id:
            return faq
    return None


def get_faqs_by_category(faqs, category):
    """
    Return all FAQs belonging to a given category (case-insensitive).

    Args:
        faqs (list[dict]): the FAQ knowledge base.
        category (str): category name, e.g. "Account".

    Returns:
        list[dict]: FAQs whose category matches (case-insensitive).
    """
    if not category:
        return []
    category_lower = category.lower()
    return [faq for faq in faqs if faq["category"].lower() == category_lower]
