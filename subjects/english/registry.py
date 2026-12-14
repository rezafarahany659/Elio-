"""English (Vision) registry — 3 textbooks, all tracks, grades 10–12.

English is a shared subject across all three نظری tracks.
Each book (Vision 1/2/3) contains 3-4 lessons, each organised around:
  Get Ready → Conversation → New Words & Expressions → Reading →
  Vocabulary Development → Grammar → Listening & Speaking → Writing

The diagnostic focuses on vocabulary, grammar, and reading comprehension.
"""

from __future__ import annotations

from subjects import common as _common
from subjects.taxonomy import accessible_grades

GRADE_LABELS: dict[str, str] = {"10": "دهم", "11": "یازدهم", "12": "دوازدهم"}

TRACK_LABELS: dict[str, str] = {
    "experimental": "علوم تجربی",
    "math_physics": "ریاضی‌فیزیک",
    "humanities": "علوم انسانی",
}

TRACK_ACTIVE: set[str] = {"experimental", "math_physics", "humanities"}

BOOKS: list[dict] = [
    # ── English 10 ──────────────────────────────────────────────────
    {
        "book_id": "E01",
        "book_code": "110230",
        "title": "Vision 1 — English for Schools",
        "grade": "10",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "Lesson 1: Saving Nature",
                "lessons": [
                    "Vocabulary: environmental terms, collocations with save/protect",
                    "Grammar: present perfect vs. simple past; passive voice basics",
                    "Reading: nature conservation texts, endangered species",
                ],
            },
            {
                "chapter": "Lesson 2: Wonders of Creation",
                "lessons": [
                    "Vocabulary: descriptive adjectives, scientific terms",
                    "Grammar: comparative & superlative adjectives; relative clauses (who/which/that)",
                    "Reading: natural wonders, human body facts, scientific descriptions",
                ],
            },
            {
                "chapter": "Lesson 3: The Value of Knowledge",
                "lessons": [
                    "Vocabulary: education and learning terms",
                    "Grammar: future tenses (will, going to); first conditional",
                    "Reading: success stories, importance of education, study skills",
                ],
            },
            {
                "chapter": "Lesson 4: Traveling the World",
                "lessons": [
                    "Vocabulary: travel, tourism, directions, cultural terms",
                    "Grammar: modals (can, should, must, have to); prepositions of place/movement",
                    "Reading: travelogues, country/culture descriptions",
                ],
            },
        ],
    },
    # ── English 11 ──────────────────────────────────────────────────
    {
        "book_id": "E02",
        "book_code": "111230",
        "title": "Vision 2 — English for Schools",
        "grade": "11",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "Lesson 1: Understanding People",
                "lessons": [
                    "Vocabulary: personality traits, emotions, communication",
                    "Grammar: present perfect continuous; question tags",
                    "Reading: interpersonal communication, empathy, character descriptions",
                ],
            },
            {
                "chapter": "Lesson 2: A Healthy Lifestyle",
                "lessons": [
                    "Vocabulary: health, nutrition, exercise, habits",
                    "Grammar: conditional sentences (type 1 & 2); gerunds vs. infinitives",
                    "Reading: healthy eating, disease prevention, lifestyle advice",
                ],
            },
            {
                "chapter": "Lesson 3: Art and Culture",
                "lessons": [
                    "Vocabulary: art, music, cinema, cultural heritage",
                    "Grammar: passive voice (all tenses); reported speech (statements)",
                    "Reading: famous artists, cultural traditions, art reviews",
                ],
            },
        ],
    },
    # ── English 12 ──────────────────────────────────────────────────
    {
        "book_id": "E03",
        "book_code": "112230",
        "title": "Vision 3 — English for Schools",
        "grade": "12",
        "tracks": sorted(TRACK_ACTIVE),
        "outline": [
            {
                "chapter": "Lesson 1: Sense of Appreciation",
                "lessons": [
                    "Vocabulary: gratitude, appreciation, social values, collocations",
                    "Grammar: tag questions (review); conditional sentences type 2 (review)",
                    "Reading: respecting parents, social responsibility, thankfulness narratives",
                ],
            },
            {
                "chapter": "Lesson 2: Look it Up!",
                "lessons": [
                    "Vocabulary: research, dictionary skills, technology terms",
                    "Grammar: conditional sentences type 2 (full); word families and derivatives",
                    "Reading: research skills, how to use references, digital literacy",
                ],
            },
            {
                "chapter": "Lesson 3: Renewable Energy",
                "lessons": [
                    "Vocabulary: energy, environment, sustainability, technical terms",
                    "Grammar: future perfect; mixed conditionals; passive with modals",
                    "Reading: renewable vs. non-renewable energy, climate change, innovation",
                ],
            },
        ],
    },
]


def eligible_books(grade: str, track: str) -> list[dict]:
    return [
        book
        for book in BOOKS
        if book["grade"] in accessible_grades(grade) and track in book["tracks"]
    ]


def all_books() -> list[dict]:
    return list(BOOKS)


def get_course(book_id: str, grade: str, track: str) -> dict | None:
    for book in BOOKS:
        if book["book_id"] == book_id and book["grade"] in accessible_grades(grade) and track in book["tracks"]:
            return dict(book)
    return None


def get_any_course(book_id: str) -> dict | None:
    for book in BOOKS:
        if book["book_id"] == book_id:
            return dict(book)
    return None


def book_outline_text(book_id: str) -> str:
    """Compact chapter -> lessons outline, used only as a coverage hint.

    Delegates to the shared renderer so lesson `concepts` reach the model.
    """
    row = next((r for r in BOOKS if r["book_id"] == book_id), None)
    return _common.render_outline(row["outline"]) if row else ""


def get_catalog_stats() -> dict:
    return {"books": len(BOOKS)}