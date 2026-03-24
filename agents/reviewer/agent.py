import os
import json
from typing import List, Dict, Any

from ..common.types import Chapter, ReviewResult, ChapterScore, LogicIssue, SearchResult
from ..common.config import config
from ..common.ai_client import get_ai_response
from .prompts import SYSTEM_PROMPT


class ReviewerAgent:
    def __init__(self):
        ai_config = config.get_ai_config("reviewer")
        self.provider = ai_config["provider"]
        self.model = ai_config["model"]
        self.temperature = 0.3
        self.max_tokens = ai_config["max_tokens"]
        self.weights = config.review.get("weights", {"style": 0.3, "logic": 0.4, "detail": 0.3})

    async def review_chapters(
        self,
        chapters: List[Chapter],
        context: List[SearchResult]
    ) -> ReviewResult:
        chapters_content = self._format_chapters(chapters)
        context_str = self._format_context(context)

        prompt = SYSTEM_PROMPT.format(
            chapters_content=chapters_content,
            context=context_str
        )

        try:
            result_text = get_ai_response(
                provider=self.provider,
                messages=[
                    {"role": "system", "content": "你是一位专业的小说审稿编辑。"},
                    {"role": "user", "content": prompt}
                ],
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            return self._parse_review_result(result_text, chapters)

        except Exception as e:
            return self._generate_dummy_review(chapters, str(e))

    def _format_chapters(self, chapters: List[Chapter]) -> str:
        return "\n\n".join([
            f"【第{ch.number}章 \"{ch.title}\"】\n{ch.content}"
            for ch in chapters
        ])

    def _format_context(self, context: List[SearchResult]) -> str:
        if not context:
            return "（暂无已有内容）"
        return "\n\n".join([
            f"【第{ctx.chapter_num}章相关】\n{ctx.content}"
            for ctx in context
        ])

    def _parse_review_result(self, result_text: str, chapters: List[Chapter]) -> ReviewResult:
        try:
            json_str = result_text
            if "```json" in result_text:
                json_str = result_text.split("```json")[1].split("```")[0]
            elif "```" in result_text:
                json_str = result_text.split("```")[1].split("```")[0]

            data = json.loads(json_str.strip())

            reviews = [
                ChapterScore(
                    chapter_num=r["chapter_num"],
                    style_score=r["style_score"],
                    logic_score=r["logic_score"],
                    detail_score=r["detail_score"],
                    overall=r["overall"]
                )
                for r in data.get("reviews", [])
            ]

            logic_issues = [
                LogicIssue(
                    chapter_num=issue["chapter"],
                    location=issue.get("location", ""),
                    description=issue["description"],
                    severity=issue.get("severity", "medium")
                )
                for issue in data.get("logic_issues", [])
            ]

            return ReviewResult(
                reviews=reviews,
                overall_score=data.get("overall_score", 0),
                need_rewrite=data.get("need_rewrite", False),
                feedback=data.get("feedback", ""),
                logic_issues=logic_issues
            )

        except Exception:
            return self._generate_dummy_review(chapters, "解析失败")

    def _generate_dummy_review(self, chapters: List[Chapter], error: str = None) -> ReviewResult:
        reviews = []

        for i, ch in enumerate(chapters):
            style_score = 7.5 + (i * 0.2)
            logic_score = 7.0 + (i * 0.3)
            detail_score = 8.0 - (i * 0.1)

            overall = (
                style_score * self.weights["style"] +
                logic_score * self.weights["logic"] +
                detail_score * self.weights["detail"]
            )

            reviews.append(ChapterScore(
                chapter_num=ch.number,
                style_score=style_score,
                logic_score=logic_score,
                detail_score=detail_score,
                overall=round(overall, 2)
            ))

        overall_score = sum(r.overall for r in reviews) / len(reviews)
        need_rewrite = overall_score < config.writing.get("pass_score_threshold", 8.0)

        if error:
            feedback = f"（模拟评分）{error}"
        else:
            feedback = "（模拟评分）在配置好AI API后，将生成真实的审稿意见。"

        return ReviewResult(
            reviews=reviews,
            overall_score=round(overall_score, 2),
            need_rewrite=need_rewrite,
            feedback=feedback,
            logic_issues=[]
        )
