"""Knowledge retrieval for Petal & Pixel."""

import json
import re
from pathlib import Path


# ==========================================
# KNOWLEDGE BASE LOCATION
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

KNOWLEDGE_FILE = ROOT / "knowledge" / "library.json"

MAX_RESULTS = 3


# ==========================================
# COMMON WORDS
# ==========================================

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "be", "been", "being", "of", "to", "in",
    "on", "at", "for", "with", "from", "by",
    "and", "or", "but", "as", "it", "its",
    "this", "that", "these", "those",
    "i", "me", "my", "you", "your",
    "we", "our", "they", "their",
    "what", "which", "who", "where",
    "when", "why", "how",
    "can", "could", "would", "should",
    "do", "does", "did", "have", "has",
    "tell", "explain", "please", "about",
    "some", "any", "more", "know"
}


# ==========================================
# LOAD KNOWLEDGE BASE
# ==========================================

def load_knowledge():
    """Read the project's local JSON dataset."""

    with KNOWLEDGE_FILE.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


# ==========================================
# TEXT PREPROCESSING
# ==========================================

def normalize(text):
    """Convert text to lowercase searchable words."""

    return " ".join(
        re.findall(
            r"\w+",
            str(text).casefold()
        )
    )


def tokenize(text):
    """Remove common words from searchable text."""

    return {
        word
        for word in normalize(text).split()
        if word not in STOP_WORDS
    }


# ==========================================
# RELEVANCE SCORING
# ==========================================

def calculate_score(query, entry):
    """Measure how relevant an entry is to a query."""

    query_text = normalize(query)
    query_words = tokenize(query)

    if not query_words:
        return 0

    title = normalize(
        entry.get("title", "")
    )

    title_words = tokenize(title)

    keywords = entry.get("keywords", [])

    keyword_words = tokenize(
        " ".join(keywords)
    )

    content_words = tokenize(
        entry.get("content", "")
    )

    score = 0

    # Strong priority for title matches.

    score += len(
        query_words & title_words
    ) * 5

    # Give keywords a higher priority
    # than ordinary content.

    score += len(
        query_words & keyword_words
    ) * 3

    # Include matching words in the passage.

    score += len(
        query_words & content_words
    )

    # Bonus for an exact title phrase.

    if title and title in query_text:
        score += 10

    # Bonus for matching keyword phrases.

    for keyword in keywords:
        phrase = normalize(keyword)

        if phrase and f" {phrase} " in f" {query_text} ":
            score += 4

    return score


# ==========================================
# MAIN RETRIEVAL FUNCTION
# ==========================================

def search(query: str) -> list:
    """
    Search the Petal & Pixel knowledge base.

    Return up to three relevant passages
    with source information.

    Return an empty list when no useful
    match is found.
    """

    if not query or not query.strip():
        return []

    knowledge = load_knowledge()

    matches = []

    for entry in knowledge:

        score = calculate_score(
            query,
            entry
        )

        # Exclude weak or irrelevant matches.

        if score >= 3:

            matches.append({
                "id": entry["id"],
                "category": entry["category"],
                "title": entry["title"],
                "content": entry["content"],
                "data_type": entry["data_type"],
                "source": entry["source"],
                "url": entry.get("url"),
                "relevance_score": score
            })

    # Highest relevance score first.

    matches.sort(
        key=lambda item: item["relevance_score"],
        reverse=True
    )

    # Keep tool results small.

    return matches[:MAX_RESULTS]