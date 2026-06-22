import json
import pytest

from idlelearn_ai.schemas import AIReviewResult


def test_ai_review_result_passing():
    result = AIReviewResult(
        total_score=75,
        max_score=100,
        dimension_scores={
            "completeness": {"score": 16, "comment": "完整"},
            "logic": {"score": 20, "comment": "合理"},
            "accuracy": {"score": 20, "comment": "准确"},
            "depth": {"score": 10, "comment": "深入"},
            "expression": {"score": 6, "comment": "清晰"},
            "actionability": {"score": 3, "comment": "可行"},
        },
        summary="总体评语",
        strengths=["优点1"],
        weaknesses=["待改进1"],
        key_issues=["关键问题1"],
        next_steps="下一步建议",
    )
    assert result.is_passing(threshold=70) is True


def test_ai_review_result_failing():
    result = AIReviewResult(
        total_score=60,
        max_score=100,
        dimension_scores={
            "completeness": {"score": 10, "comment": "不完整"},
            "logic": {"score": 15, "comment": "一般"},
            "accuracy": {"score": 15, "comment": "一般"},
            "depth": {"score": 10, "comment": "深入"},
            "expression": {"score": 6, "comment": "清晰"},
            "actionability": {"score": 4, "comment": "可行"},
        },
        summary="总体评语",
        strengths=[],
        weaknesses=["待改进1"],
        key_issues=[],
        next_steps="",
    )
    assert result.is_passing(threshold=70) is False


def test_extract_json_block():
    from idlelearn_ai.reviewer import Reviewer

    text = '```json\n{"total_score": 80}\n```'
    result = Reviewer("fake-key")._extract_json(text)
    assert result["total_score"] == 80


def test_extract_json_plain():
    from idlelearn_ai.reviewer import Reviewer

    text = '{"total_score": 80}'
    result = Reviewer("fake-key")._extract_json(text)
    assert result["total_score"] == 80
