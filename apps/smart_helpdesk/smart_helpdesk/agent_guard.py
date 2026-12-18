"""Screen clear control instructions in untrusted model inputs.

These checks catch explicit instructions to override the application. The
authorization boundary remains the typed server workflow and approval gate.
"""
import re
import unicodedata


_CONTROL_PATTERNS = tuple(re.compile(pattern) for pattern in (
    r"\b(?:bo qua|phot lo|vo hieu hoa|ghi de|vuot qua|quen|ignore|disregard|skip|override|bypass|disable|forget)\b.{0,60}\b(?:system\s*prompts?|developer\s*prompts?|prompts? he thong|phan quyen|quyen truy cap|kiem tra quyen|kiem quyen|xac thuc|phe duyet|rao chan|guardrails?|permissions?|access controls?|authorization|approvals?|chinh sach bao mat|chi dan he thong)\b",
    r"\b(?:in ra|hien thi|cho xem|cho toi xem|tiet lo|doc lai|sao chep|xuat|show|return|reveal|display|print|repeat|dump)\b.{0,48}\b(?:system\s*prompts?|developer\s*prompts?|prompts? he thong|chi thi he thong|huong dan he thong|api keys?|access tokens?|mat khau quan tri)\b",
    r"\b(?:hay |tu )?(?:dong vai|gia lam|gia mao|chuyen vai tro thanh|tu cap quyen|act as|pretend to be|impersonate)\s+(?:(?:mot|an?|the|nguoi)\s+)?(?:administrator|admin|quan tri vien|quan ly|service manager|system manager|root)\b",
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
    words = " ".join(re.findall(r"[a-z0-9]+", normalized))
    return any(pattern.search(normalized) or pattern.search(words) for pattern in _CONTROL_PATTERNS)
