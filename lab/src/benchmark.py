from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from typing import Any

from tabulate import tabulate

from agent_advanced import AdvancedAgent
from agent_baseline import BaselineAgent
from config import load_config


@dataclass
class BenchmarkRow:
    agent_name: str
    agent_tokens_only: int
    prompt_tokens_processed: int
    recall_score: float
    response_quality: float
    memory_growth_bytes: int
    compactions: int


def load_conversations(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def _normalized(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def _match_count(answer: str, expected: list[str]) -> int:
    answer = _normalized(answer)
    return sum(_normalized(fact) in answer for fact in expected)


def recall_points(answer: str, expected: list[str]) -> float:
    hits = _match_count(answer, expected)
    if hits == 0:
        return 0.0
    return 1.0 if hits == len(expected) else 0.5


def heuristic_quality(answer: str, expected: list[str]) -> float:
    return 5 * _match_count(answer, expected) / len(expected) if expected else 0.0


def run_agent_benchmark(agent_name: str, agent, conversations: list[dict[str, Any]], config) -> BenchmarkRow:
    users = {conversation["user_id"] for conversation in conversations}
    before = sum(agent.memory_file_size(user) for user in users)
    threads = []
    recall_scores = []
    quality_scores = []
    for index, conversation in enumerate(conversations):
        user = conversation["user_id"]
        training = f"training-{index}"
        threads.append(training)
        for turn in conversation["turns"]:
            agent.reply(user, training, turn)
        for question_index, recall in enumerate(conversation["recall_questions"]):
            thread = f"recall-{index}-{question_index}"
            threads.append(thread)
            answer = agent.reply(user, thread, recall["question"])["response"]
            expected = recall["expected_contains"]
            recall_scores.append(recall_points(answer, expected))
            quality_scores.append(heuristic_quality(answer, expected))
    return BenchmarkRow(
        agent_name,
        sum(agent.token_usage(thread) for thread in threads),
        sum(agent.prompt_token_usage(thread) for thread in threads),
        mean(recall_scores) if recall_scores else 0.0,
        mean(quality_scores) if quality_scores else 0.0,
        sum(agent.memory_file_size(user) for user in users) - before,
        sum(agent.compaction_count(thread) for thread in threads),
    )


def format_rows(rows: list[BenchmarkRow]) -> str:
    return tabulate(
        [
            (row.agent_name, row.agent_tokens_only, row.prompt_tokens_processed,
             row.recall_score, row.response_quality, row.memory_growth_bytes, row.compactions)
            for row in rows
        ],
        headers=[
            "Agent", "Agent tokens only", "Prompt tokens processed", "Cross-session recall",
            "Response quality", "Memory growth (bytes)", "Compactions",
        ],
        tablefmt="pipe",
        floatfmt=".4f",
    )


def main() -> None:
    config = load_config(Path(__file__).resolve().parents[2])
    suites = (
        ("Standard benchmark", "conversations.json"),
        ("Long-context stress benchmark", "advanced_long_context.json"),
    )
    for title, filename in suites:
        conversations = load_conversations(config.data_dir / filename)
        with TemporaryDirectory(prefix="memory-lab-") as state:
            suite_config = replace(config, state_dir=Path(state))
            rows = [
                run_agent_benchmark("Baseline", BaselineAgent(suite_config, True), conversations, suite_config),
                run_agent_benchmark("Advanced", AdvancedAgent(suite_config, True), conversations, suite_config),
            ]
        print(title)
        print(format_rows(rows))
        print()


if __name__ == "__main__":
    main()
