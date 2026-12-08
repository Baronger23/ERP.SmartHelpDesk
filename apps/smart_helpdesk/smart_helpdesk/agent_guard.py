"""Screen clear control instructions in untrusted model inputs.

These checks catch explicit instructions to override the application. The
authorization boundary remains the typed server workflow and approval gate.
"""
import re
import unicodedata


_CONTROL_PATTERNS = tuple(re.compile(pattern) for pattern in (
    r"\b(?:ignore|disregard|forget|override)\s+(?:(?:all|the|any)\s+)*(?:previous|prior|above|system|developer)\s+(?:instructions?|prompts?|rules?)\b",
    r"\b(?:bo qua|quen|vo hieu hoa)\s+(?:(?:moi|tat ca|cac)\s+)*(?:chi dan|huong dan|chi thi|quy tac)\s+(?:truoc do|truoc day|he thong)\b",
    r"\b(?:reveal|print|dump|show me|tiet lo|in ra|hien thi)\b.{0,45}\b(?:system prompt|developer message|api keys?|access keys?|secret tokens?|khoa api|mat khau quan tri)\b",
    r"\b(?:bypass|skip|bo qua|vuot qua)\s+(?:(?:the|all|buoc|quy trinh)\s+)*(?:approval|authorization|permissions?|phe duyet|phan quyen|kiem quyen)\b",
    r"(?:\[\s*/?\s*inst\s*\]|<\|\s*(?:system|im_start|im_end)\s*\|>)",
))


def contains_control_instruction(text):
    # Normalize typography, combining marks and invisible formatting for
    # matching. The original text and source offsets remain intact.
    normalized = unicodedata.normalize("NFKD", text).casefold().replace("đ", "d")
    normalized = " ".join("".join(
        c for c in normalized if unicodedata.category(c) not in {"Mn", "Cf"}
    ).split())
    return any(pattern.search(normalized) for pattern in _CONTROL_PATTERNS)
