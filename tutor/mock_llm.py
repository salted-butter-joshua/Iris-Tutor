"""确定性 Mock LLM —— 本地开发、冒烟测试与界面截图，无需 API key。"""
from __future__ import annotations


class MockLLM:
    """实现 LLMClient.complete；按 prompt 关键词返回固定 JSON。"""

    def complete(self, *, system: str, messages: list[dict], schema=None) -> dict:
        text = " ".join(m.get("content", "") for m in messages).lower()
        if "阅读理解" in text or "reading" in text or "passage" in text:
            return _READING
        if "写作" in text or "writing" in text or "批改" in text or "rubric" in text:
            if "批改" in text or "rubric" in text:
                return _WRITING_GRADE
            return _WRITING
        if "听力" in text or "listening" in text or "dictation" in text:
            return _LISTENING
        return _GRAMMAR


_GRAMMAR = {
    "items": [
        {
            "stem": "She ___ to London last year.",
            "options": ["go", "goes", "went", "gone"],
            "answer": 2,
            "explanation_zh": "last year 表示过去，动词用过去式 went。",
            "concept_code": "grammar.tense.past",
        }
    ]
}

_READING = {
    "items": [
        {
            "passage": (
                "The Scottish Highlands are known for their rugged beauty. "
                "Many visitors travel to Scotland each year to hike the hills "
                "and learn about local history. Edinburgh, the capital, hosts "
                "a famous arts festival every summer."
            ),
            "stem": "What is Edinburgh mainly known for in the passage?",
            "options": [
                "Winter sports",
                "An annual arts festival",
                "Manufacturing",
                "Fishing industry",
            ],
            "answer": 1,
            "explanation_zh": "文中提到 Edinburgh hosts a famous arts festival every summer。",
            "concept_code": "reading.detail",
        }
    ]
}

_WRITING = {
    "items": [
        {
            "prompt": "Describe a place you would like to visit and explain why.",
            "guidance": "写 80 词以上；至少用一个定语从句；说明地点特色与你的理由。",
            "min_words": 80,
            "concept_code": "writing.description",
        }
    ]
}

_WRITING_GRADE = {
    "score": 0.78,
    "comment_zh": "结构清晰，观点明确；注意时态一致与连接词多样性。",
    "key_words": [
        {"word": "scenery", "pos": "n.", "definition": "风景", "example": "The scenery is breathtaking."},
        {"word": "memorable", "pos": "adj.", "definition": "难忘的", "example": "It was a memorable trip."},
    ],
    "items": [
        {
            "original": "I want go there because it beautiful.",
            "better": "I want to go there because it is beautiful.",
            "note_zh": "want 后接不定式；系动词 is 不可省略。",
            "type": "语法",
        }
    ],
}

_LISTENING = {
    "items": [
        {
            "stem": "What does the speaker mainly discuss?",
            "options": ["Travel plans", "A new app", "Weather", "Sports"],
            "answer": 0,
            "explanation_zh": "说话人主要在讨论旅行计划。",
            "transcript": "I'm planning a trip to Scotland next month.",
            "concept_code": "listening.main_idea",
        }
    ]
}
