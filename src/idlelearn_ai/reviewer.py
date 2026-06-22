from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

from idlelearn_ai.schemas import AIReviewResult, AIReviewRecord


class Reviewer:
    """
    DeepSeek AI 点评器。

    支持从本地提供的 prompt 模板文件加载，
    替换占位符后发送给 DeepSeek API，
    并解析为结构化的 AIReviewResult。
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com/v1",
        model: str = "deepseek-chat",
        prompts_dir: str | Path | None = None,
        timeout: float = 120.0,
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.prompts_dir = Path(prompts_dir) if prompts_dir else Path(__file__).parent.parent / "prompts" / "review"
        self.client = httpx.Client(base_url=self.base_url, timeout=self.timeout)

    def _load_prompt(self, name: str) -> str:
        """加载指定名称的 prompt 文件。"""
        prompt_path = self.prompts_dir / f"{name}-v1.md"
        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt not found: {prompt_path}")
        return prompt_path.read_text(encoding="utf-8")

    def _render_prompt(self, template: str, variables: dict[str, Any]) -> str:
        """简单的占位符替换（支持 {{var}} 语法）。"""
        result = template
        for key, value in variables.items():
            placeholder = f"{{{{{key}}}}}"
            result = result.replace(placeholder, str(value))
        return result

    def _extract_json(self, text: str) -> dict[str, Any]:
        """从 LLM 返回中提取 JSON 块。"""
        # 先尝试整体解析
        text = text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        # 提取 markdown 代码块
        code_block_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if code_block_match:
            return json.loads(code_block_match.group(1).strip())

        # 提取第一个 JSON 对象
        brace_match = re.search(r"\{[\s\S]*\}", text)
        if brace_match:
            return json.loads(brace_match.group(0))

        raise ValueError("Could not extract valid JSON from model response")

    def review_project(
        self,
        project_title: str,
        project_requirements: str,
        rubric: dict[str, Any],
        student_submission: str,
        domain: str = "investment",
    ) -> AIReviewRecord:
        """对项目提交物进行 AI 点评。"""
        template = self._load_prompt(f"{domain}-project")
        prompt = self._render_prompt(
            template,
            {
                "project_title": project_title,
                "project_requirements": project_requirements,
                "rubric_json": json.dumps(rubric, ensure_ascii=False, indent=2),
                "student_submission": student_submission,
            },
        )
        return self._call_api(prompt, template_name=f"{domain}-project-v1")

    def review_open_ended(
        self,
        question_content: str,
        question_type: str,
        question_score: int,
        reference_points: str,
        student_answer: str,
    ) -> AIReviewRecord:
        """对开放题/案例分析题进行 AI 点评。"""
        template = self._load_prompt("open-ended")
        prompt = self._render_prompt(
            template,
            {
                "question_content": question_content,
                "question_type": question_type,
                "question_score": str(question_score),
                "reference_points": reference_points,
                "student_answer": student_answer,
            },
        )
        return self._call_api(prompt, template_name="open-ended-v1")

    def _call_api(self, prompt: str, template_name: str) -> AIReviewRecord:
        """调用 DeepSeek API并解析结果。"""
        request_body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "你是 IdleLearn 智学谷的专业学习内容评审专家。请严格按照用户指定的 JSON 格式返回结果。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 4000,
        }

        start = time.perf_counter()
        raw_response_text = ""
        try:
            response = self.client.post(
                "/chat/completions",
                json=request_body,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            response.raise_for_status()
            data = response.json()
            raw_response_text = data["choices"][0]["message"]["content"]
            parsed = self._extract_json(raw_response_text)
            result = AIReviewResult.model_validate(parsed)
            status = "success"
            error_message = None
        except Exception as exc:  # noqa: BLE001
            result = None
            status = "failed"
            error_message = str(exc)
            data = {"raw_text": raw_response_text} if raw_response_text else {}

        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if result:
            return AIReviewRecord(
                provider="deepseek",
                model=self.model,
                prompt_version=template_name,
                total_score=result.total_score,
                max_score=result.max_score,
                dimension_scores=result.dimension_scores.model_dump(),
                summary=result.summary,
                strengths=result.strengths,
                weaknesses=result.weaknesses,
                key_issues=result.key_issues,
                next_steps=result.next_steps,
                raw_request=request_body,
                raw_response={"text": raw_response_text, "parsed": result.model_dump()},
                processing_time_ms=elapsed_ms,
                status=status,
                error_message=error_message,
            )

        return AIReviewRecord(
            provider="deepseek",
            model=self.model,
            prompt_version=template_name,
            total_score=0,
            max_score=100,
            dimension_scores={},
            summary="",
            strengths=[],
            weaknesses=[],
            key_issues=[],
            next_steps="",
            raw_request=request_body,
            raw_response=data,
            processing_time_ms=elapsed_ms,
            status=status,
            error_message=error_message,
        )

    def close(self) -> None:
        self.client.close()
