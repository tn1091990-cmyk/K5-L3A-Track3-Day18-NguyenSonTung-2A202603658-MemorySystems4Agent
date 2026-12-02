from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from agent_advanced import AdvancedAgent
from agent_baseline import BaselineAgent
from config import load_config
from memory_store import CompactMemoryManager, UserProfileStore


def make_config(tmp_path: Path):
    return replace(
        load_config(), state_dir=tmp_path,
        compact_threshold_tokens=150, compact_keep_messages=2,
    )


def test_user_markdown_read_write_edit(tmp_path: Path) -> None:
    store = UserProfileStore(tmp_path)
    assert store.read_text("Mai") == ""
    assert store.write_text("Mai", "Kon Tum; Kon Tum").name == "User.md"
    store.write_text("mai", "Hội An")
    assert store.edit_text("Mai", "Kon Tum", "Pleiku")
    assert not store.edit_text("Mai", "Huế", "Đà Lạt")
    assert UserProfileStore(tmp_path).read_text("Mai") == "Pleiku; Kon Tum"
    assert store.read_text("mai") == "Hội An"
    assert store.file_size("mai") == len("Hội An".encode("utf-8"))
    with pytest.raises(ValueError):
        store.write_text("../outside", "invalid")


def test_compact_trigger(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    memory = CompactMemoryManager(config.compact_threshold_tokens, config.compact_keep_messages)
    memory.append("long", "user", "Tôi tên là An Nhiên.")
    for index in range(10):
        memory.append("long", "user", f"Ghi chú {index} " * 80)
    memory.append("short", "user", "Xin chào")
    context = memory.context("long")
    assert context["compactions"] >= 2
    assert "An Nhiên" in context["summary"]
    assert context["messages"] == [
        {"role": "user", "content": f"Ghi chú {index} " * 80} for index in (8, 9)
    ]
    assert memory.context("short")["compactions"] == 0


def test_cross_session_recall(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    baseline = BaselineAgent(config, force_offline=True)
    advanced = AdvancedAgent(config, force_offline=True)
    for agent in (baseline, advanced):
        agent.reply("lan", "learn", "Tôi tên là Lan Chi. Tôi sống ở Pleiku.")
        agent.reply("lan", "learn", "Tôi không còn ở Pleiku, giờ tôi chuyển sang sống ở Kon Tum.")
        agent.reply("lan", "learn", "Tôi đang sống ở Pleiku phải không?")
        agent.reply("other", "learn", "Tôi tên là Hạ Vy. Tôi sống ở Hội An.")
        own = agent.reply("lan", "learn", "Tên tôi và nơi tôi đang sống là gì?")["response"]
        assert "Lan Chi" in own and "Kon Tum" in own
        assert "Pleiku" not in own and "Hạ Vy" not in own

    question = "Tên tôi và nơi tôi đang sống là gì?"
    assert "Lan Chi" not in baseline.reply("lan", "fresh", question)["response"]
    restarted = AdvancedAgent(config, force_offline=True)
    answer = restarted.reply("lan", "fresh", question)["response"]
    assert "Lan Chi" in answer and "Kon Tum" in answer
    assert "Pleiku" not in answer and "Hội An" not in answer


def test_compact_reduces_prompt_load_on_long_thread(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    baseline = BaselineAgent(config, force_offline=True)
    advanced = AdvancedAgent(config, force_offline=True)
    for index in range(20):
        turn = f"Nhật ký kiểm thử {index}. " + "So sánh hai thiết kế hàng đợi. " * 40
        baseline.reply("reader", "long", turn)
        advanced.reply("reader", "long", turn)
    assert advanced.compaction_count("long") > 0
    assert baseline.compaction_count("long") == 0
    assert advanced.token_usage("long") == baseline.token_usage("long")
    assert 0 < advanced.prompt_token_usage("long") < baseline.prompt_token_usage("long")
