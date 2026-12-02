from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile

from vi_text import normalize_text, split_sentences

PROFILE_FIELDS = {
    "name": "Tên",
    "location": "Nơi ở hiện tại",
    "profession": "Nghề nghiệp hiện tại",
    "response_style": "Style trả lời mong muốn",
    "interests": "Mối quan tâm kỹ thuật",
    "favorite_drink": "Đồ uống yêu thích",
    "favorite_food": "Món ăn yêu thích",
    "pet": "Thú cưng",
}

_FACT_PATTERNS = {
    "name": r"\b(?:(?:mình|tôi|em) tên|tên (?:của )?(?:mình|tôi|em)) là (.+)",
    "location": (
        r"\b(?:(?:mình|tôi|em) (?:vẫn |đang |hiện |hiện tại |giờ )*"
        r"(?:chuyển sang )?(?:sống |sinh sống |cư trú )?ở|hiện (?:đang )?ở|"
        r"(?:mình|tôi|em) (?:đã )?chuyển (?:đến|tới|về)|"
        r"nơi ở (?:hiện tại )?(?:của (?:mình|tôi|em) )?là|nơi ở đã cập nhật từ .+? sang) (.+)"
    ),
    "profession": (
        r"\b(?:(?:mình|tôi|em) (?:vẫn |đang |hiện |hiện tại )*làm(?: nghề)?|"
        r"đang làm|giờ (?:mình |tôi )?chuyển sang|"
        r"nghề(?: nghiệp)? (?:hiện tại )?(?:của (?:mình|tôi|em) )?(?:thì )?(?:vẫn )?là) (.+)"
    ),
    "response_style": (
        r"\b(?:(?:mình|tôi|em) (?:vẫn )?(?:muốn|thích) (?:bạn trả lời|câu trả lời theo dạng|kiểu trả lời)|"
        r"(?:mình|tôi|em) (?:vẫn )?muốn style trả lời|hãy trả lời|style trả lời .+?:) (.+)"
    ),
    "interests": r"\b(?:mình|tôi|em) (?:vẫn |đang )*(?:thích|quan tâm(?: nhiều)? đến) (.+)",
    "favorite_drink": r"\bđồ uống yêu thích(?: của (?:mình|tôi|em))? là (.+)",
    "favorite_food": r"\bmón ăn yêu thích(?: của (?:mình|tôi|em))? là (.+)",
    "pet": r"\b(?:mình|tôi|em) (?:đang )?nuôi (.+)",
}
_FIELD_QUERIES = {
    "name": r"\btên\b(?!\s+(?:dự án|file|tệp))",
    "location": r"\bnơi (?:ở|sống|(?:mình |tôi |em )?(?:đang )?sống)\b|\bở (?:đâu|hiện tại)\b|\b(?:đang|còn|sống) ở\b",
    "profession": r"\bnghề\b|\bcông việc(?: hiện tại)?\b|\blàm gì\b",
    "response_style": r"\b(?:style|kiểu|cách) trả lời\b|\btrả lời (?:mình thích|như thế nào)\b",
    "interests": r"\bmối quan tâm\b|\bsở thích\b|\bquan tâm (?:gì|đến gì)\b",
    "favorite_drink": r"\bđồ uống\b|\buống gì\b",
    "favorite_food": r"\bmón ăn\b|\băn gì\b",
    "pet": r"\bnuôi\b|\bthú cưng\b",
}
_QUESTION = re.compile(
    r"\?|^nếu |\b(?:nhắc lại|tóm tắt)(?: giúp)? (?:mình|tôi|em)\b|^(?:hãy )?(?:nhắc lại|tóm tắt)\b|"
    r"\b(?:là gì|tên gì|nghề gì|con gì|ở đâu|phải không|như thế nào)\b",
    re.IGNORECASE,
)
_VALUE_END = {
    "name": r",| và (?:mình |tôi |đang |hiện )",
    "location": r",| và | chứ | dù | nhưng | trong | vài | từ | để | nhé\b| mỗi ngày",
    "profession": r",| cho | tại | ở | chứ | nhưng | nữa\b| rồi\b| nhé\b",
    "interests": r"[,]?\s+và cách ",
}
_NOISE = re.compile(
    r"\b(?:câu đùa|mình đùa|tôi đùa|chỉ là ví dụ|chỉ là nơi|tạm thời cho|"
    r"đi công tác|đi họp|đi du lịch|bay ra họp)\b", re.IGNORECASE
)


def estimate_tokens(text: str) -> int:
    """Estimate one token per four Unicode characters, rounded up."""
    return (len(text.strip()) + 3) // 4


@dataclass
class UserProfileStore:
    """Keep one UTF-8 Markdown file per user."""

    root_dir: Path

    def path_for(self, user_id: str) -> Path:
        if not user_id or not all(char.isalnum() or char in "_-." for char in user_id):
            raise ValueError("Invalid user ID")
        if user_id in {".", ".."}:
            raise ValueError("Invalid user ID")
        # Hex preserves distinct IDs even on case-insensitive filesystems.
        directory = "u-" + user_id.encode("utf-8").hex()
        if len(directory) > 255:
            raise ValueError("User ID is too long")
        path = self.root_dir / directory / "User.md"
        if path.resolve() != self.root_dir.resolve() / directory / "User.md":
            raise ValueError("Profile path points outside its own directory")
        return path

    def read_text(self, user_id: str) -> str:
        try:
            return self.path_for(user_id).read_bytes().decode("utf-8")
        except FileNotFoundError:
            return ""

    def write_text(self, user_id: str, content: str) -> Path:
        path = self.path_for(user_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = NamedTemporaryFile(dir=path.parent, delete=False)
        pending = Path(temporary.name)
        try:
            with temporary:
                temporary.write(content.encode("utf-8"))
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
        return path

    def edit_text(self, user_id: str, search_text: str, replacement: str) -> bool:
        content = self.read_text(user_id)
        if not search_text or search_text not in content:
            return False
        self.write_text(user_id, content.replace(search_text, replacement, 1))
        return True

    def file_size(self, user_id: str) -> int:
        try:
            return self.path_for(user_id).stat().st_size
        except FileNotFoundError:
            return 0


def extract_profile_updates(message: str) -> dict[str, str]:
    """Extract explicit first-person statements and positive corrections."""
    updates = {}
    for sentence in split_sentences(message):
        if _QUESTION.search(sentence):
            continue
        for field_name, pattern in _FACT_PATTERNS.items():
            for match in re.finditer(pattern, sentence, re.IGNORECASE):
                prefix = sentence[:match.start()].casefold()
                if _NOISE.search(sentence) or re.search(r"\b(?:không|đừng|đã từng|lúc đầu)\b[^,]*$", prefix):
                    continue
                value = re.split(
                    _VALUE_END.get(field_name, r" chứ | nhưng | nhé\b"),
                    match[1], maxsplit=1, flags=re.IGNORECASE,
                )[0].strip(" .!,;:")
                if field_name == "profession" and re.match(r"(?:sống|sinh sống|cư trú)\b", value, re.I):
                    continue
                if field_name == "response_style" and re.search(r"\bbullet ngắn\b", value, re.I):
                    value = re.sub(r"\bbullet ngắn(?! gọn)\b", "bullet ngắn gọn", value, flags=re.I)
                if field_name == "interests" and re.search(
                    r"^(?:cách|kiểu|hơn là|so sánh|tin này)\b|\bvì\b", value, re.IGNORECASE
                ):
                    continue
                if value and len(value) <= 180 and not _QUESTION.search(value):
                    updates[field_name] = value
    return updates


def profile_facts(text: str) -> dict[str, str]:
    facts = {}
    for line in text.splitlines():
        label, separator, value = line.partition(": ")
        if separator and label.startswith("- ") and label[2:] in PROFILE_FIELDS:
            facts[label[2:]] = value
    return facts


def update_profile(text: str, updates: dict[str, str]) -> str:
    lines = text.splitlines() if text else ["# User"]
    lines = [
        line for line in lines
        if not (line.startswith("- ") and line[2:].partition(": ")[0] in updates)
    ]
    lines.extend(f"- {key}: {value}" for key, value in updates.items())
    return "\n".join(lines) + "\n"


def answer_from_facts(message: str, facts: dict[str, str]) -> str:
    query = normalize_text(message).casefold()
    requested = [key for key, pattern in _FIELD_QUERIES.items() if re.search(pattern, query)]
    if _QUESTION.search(query):
        answers = [f"{PROFILE_FIELDS[key]}: {facts[key]}" for key in requested if key in facts]
        if answers:
            return "\n".join(answers)
        if requested:
            return "Mình chưa có thông tin đó."
    return "Mình đã đọc."


def summarize_messages(messages: list[dict[str, str]], max_items: int = 6) -> str:
    """Carry structured facts forward and keep bounded excerpts of other user turns."""
    facts: dict[str, str] = {}
    notes: list[str] = []
    for message in messages:
        content = message["content"]
        if message["role"] == "summary":
            facts.update(profile_facts(content))
            notes.extend(line[2:] for line in content.splitlines() if line.startswith("> "))
        elif message["role"] == "user":
            updates = extract_profile_updates(content)
            facts.update(updates)
            excerpt = normalize_text(content)
            if not updates and excerpt:
                note = excerpt[:96].rstrip()
                if len(excerpt) > 96:
                    note += "…"
                if note not in notes:
                    notes.append(note)
    # Keep facts across compactions while bounding the unstructured portion.
    recent_notes = notes[-max_items:] if max_items > 0 else []
    return "\n".join(
        [f"- {key}: {value}" for key, value in facts.items()]
        + [f"> {note}" for note in recent_notes]
    )


@dataclass
class CompactMemoryManager:
    threshold_tokens: int
    keep_messages: int
    state: dict[str, dict[str, object]] = field(default_factory=dict)

    def append(self, thread_id: str, role: str, content: str) -> None:
        state = self.state.setdefault(thread_id, self.context(thread_id))
        messages = state["messages"]
        messages.append({"role": role, "content": content})
        keep = max(0, self.keep_messages)
        if len(messages) <= keep:
            return
        token_count = estimate_tokens(state["summary"]) + sum(
            estimate_tokens(message["content"]) for message in messages
        )
        if token_count <= self.threshold_tokens:
            return
        split = len(messages) - keep
        state["summary"] = summarize_messages(
            [{"role": "summary", "content": state["summary"]}] + messages[:split]
        )
        state["messages"] = messages[split:]
        state["compactions"] += 1

    def context(self, thread_id: str) -> dict[str, object]:
        return self.state.get(thread_id, {"messages": [], "summary": "", "compactions": 0})

    def compaction_count(self, thread_id: str) -> int:
        return self.context(thread_id)["compactions"]
