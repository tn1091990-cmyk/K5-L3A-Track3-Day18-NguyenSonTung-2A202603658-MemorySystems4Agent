from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from config import LabConfig, load_config
from memory_store import (
    CompactMemoryManager,
    UserProfileStore,
    answer_from_facts,
    estimate_tokens,
    extract_profile_updates,
    profile_facts,
    update_profile,
)


@dataclass
class AgentContext:
    user_id: str
    memory_path: str


class AdvancedAgent:
    """Combine a per-user profile with recent turns and a per-thread summary."""

    def __init__(self, config: LabConfig | None = None, force_offline: bool = False) -> None:
        self.config = config or load_config()
        self.force_offline = force_offline
        self.profile_store = UserProfileStore(self.config.state_dir / "profiles")
        self.compact_memory = CompactMemoryManager(
            threshold_tokens=self.config.compact_threshold_tokens,
            keep_messages=self.config.compact_keep_messages,
        )
        self.thread_tokens: dict[str, int] = {}
        self.thread_prompt_tokens: dict[str, int] = {}
        self._thread_keys: dict[str, set[str]] = {}

    def reply(self, user_id: str, thread_id: str, message: str) -> dict[str, Any]:
        key = repr((user_id, thread_id))
        result = self._reply_offline(user_id, key, message)
        self._thread_keys.setdefault(thread_id, set()).add(key)
        return result

    def token_usage(self, thread_id: str) -> int:
        return sum(self.thread_tokens[key] for key in self._thread_keys.get(thread_id, ()))

    def prompt_token_usage(self, thread_id: str) -> int:
        return sum(self.thread_prompt_tokens[key] for key in self._thread_keys.get(thread_id, ()))

    def memory_file_size(self, user_id: str) -> int:
        return self.profile_store.file_size(user_id)

    def compaction_count(self, thread_id: str) -> int:
        return sum(self.compact_memory.compaction_count(key) for key in self._thread_keys.get(thread_id, ()))

    def _reply_offline(self, user_id: str, thread_id: str, message: str) -> dict[str, Any]:
        old_profile = self.profile_store.read_text(user_id)
        updates = extract_profile_updates(message)
        old_facts = profile_facts(old_profile)
        if any(old_facts.get(key) != value for key, value in updates.items()):
            self.profile_store.write_text(user_id, update_profile(old_profile, updates))

        self.compact_memory.append(thread_id, "user", message)
        prompt_tokens = self._estimate_prompt_context_tokens(user_id, thread_id)
        if not self.compact_memory.context(thread_id)["messages"]:
            prompt_tokens += estimate_tokens(message)
        response = self._offline_response(user_id, thread_id, message)
        self.compact_memory.append(thread_id, "assistant", response)
        self.thread_tokens[thread_id] = (
            self.thread_tokens.get(thread_id, 0) + estimate_tokens(message) + estimate_tokens(response)
        )
        self.thread_prompt_tokens[thread_id] = self.thread_prompt_tokens.get(thread_id, 0) + prompt_tokens
        return {"response": response, "prompt_tokens": prompt_tokens, "mode": "offline"}

    def _estimate_prompt_context_tokens(self, user_id: str, thread_id: str) -> int:
        context = self.compact_memory.context(thread_id)
        return (
            estimate_tokens(self.profile_store.read_text(user_id))
            + estimate_tokens(context["summary"])
            + sum(estimate_tokens(turn["content"]) for turn in context["messages"])
        )

    def _offline_response(self, user_id: str, thread_id: str, message: str) -> str:
        context = self.compact_memory.context(thread_id)
        facts = profile_facts(context["summary"])
        for turn in context["messages"]:
            if turn["role"] == "user":
                facts.update(extract_profile_updates(turn["content"]))
        facts.update(profile_facts(self.profile_store.read_text(user_id)))
        return answer_from_facts(message, facts)

    def _maybe_build_langchain_agent(self):
        raise NotImplementedError("Live mode is optional.")
