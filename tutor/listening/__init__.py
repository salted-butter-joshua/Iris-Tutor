"""听力语料与模式扩展。"""
from .corpus import get_corpus, list_corpus
from .grading import grade_dictation
from .repository import CorpusPassage, CorpusRepository

__all__ = [
    "get_corpus",
    "list_corpus",
    "grade_dictation",
    "CorpusPassage",
    "CorpusRepository",
]
