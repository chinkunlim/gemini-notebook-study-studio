"""Study content parsed from Gemini Notebook outputs: quiz questions and choices, flashcards and mind map
nodes.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Choice:
    """A single multiple-choice answer option.

    Attributes:
        text: The option description.
        is_correct: Whether this choice is the correct answer.
        rationale: Pedagogical explanation of why this choice is right or wrong.
    """

    text: str
    is_correct: bool
    rationale: str = ""


@dataclass(frozen=True)
class Question:
    """A quiz question with multiple choices and learning context.

    Attributes:
        id: Unique identifier for the question (e.g. BIO101-03-Q2-001).
        question: The main question stem text.
        choices: List of 4 multiple-choice options.
        answer_index: Index (0-based) of the correct choice in `choices`.
        explanation: Detailed answer explanation for study review.
        source: Citation to lecture page or paragraph (e.g. p.12).
        hint: Optional contextual hint.
    """

    id: str
    question: str
    choices: list[Choice]
    answer_index: int
    explanation: str = ""
    source: str = ""
    hint: str = ""


@dataclass(frozen=True)
class Quiz:
    """A collection of questions forming a complete quiz variant.

    Attributes:
        course_code: Course identifier (e.g. BIO101).
        lecture_no: Lecture sequence number (e.g. 3).
        variant: Variant label (e.g. 1-基礎, 2-理解, 3-模擬考).
        title: Title of the quiz.
        source_pdf: Name of the original source PDF.
        prompt_version: Version identifier of the prompt used.
        questions: List of parsed questions (target: 30 questions).
    """

    course_code: str
    lecture_no: int
    variant: str
    title: str
    source_pdf: str
    prompt_version: str
    questions: list[Question] = field(default_factory=list)


@dataclass(frozen=True)
class Flashcard:
    """A study flashcard with front prompt and back answer.

    Attributes:
        front: The front text (concept, term, or question).
        back: The back text (definition, explanation, or answer).
        source: Optional source page citation.
    """

    front: str
    back: str
    source: str = ""


@dataclass(frozen=True)
class MindMapNode:
    """A node in a hierarchical mind map tree.

    Attributes:
        title: The topic or node heading.
        children: Subordinate concept nodes.
    """

    title: str
    children: list[MindMapNode] = field(default_factory=list)
