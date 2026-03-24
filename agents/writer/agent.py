import os
import json
from typing import List, Dict, Any
from pathlib import Path

from ..common.types import Chapter, ChapterBrief, Outline, SearchResult
from ..common.config import config
from ..common.ai_client import get_ai_response, ai_manager
from .prompts import SYSTEM_PROMPT, REWRITE_PROMPT


class WriterAgent:
    def __init__(self):
        ai_config = config.get_ai_config("writer")
        self.provider = ai_config["provider"]
        self.model = ai_config["model"]
        self.temperature = ai_config["temperature"]
        self.max_tokens = ai_config["max_tokens"]

    async def write_chapters(
        self,
        outline: Outline,
        chapters_to_write: List[ChapterBrief],
        context: List[SearchResult],
        word_target: int
    ) -> List[Chapter]:
        context_str = self._format_context(context)
        characters_str = self._format_characters(outline.characters)
        world_str = self._format_world_settings(outline.world_settings)

        chapters = []
        for i, chapter_brief in enumerate(chapters_to_write):
            prompt = SYSTEM_PROMPT.format(
                genre="科幻" if not outline.synopsis else "小说",
                word_target=word_target,
                outline=outline.synopsis + "\n\n" + self._format_chapters_brief(outline.chapters),
                characters=characters_str,
                world_settings=world_str,
                context=context_str,
                chapter_num=chapter_brief.title
            )

            try:
                content = get_ai_response(
                    provider=self.provider,
                    messages=[
                        {"role": "system", "content": "你是一位专业的小说作家。"},
                        {"role": "user", "content": prompt + f"\n\n请写\"{chapter_brief.title}\"：\n{chapter_brief.summary}"}
                    ],
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
            except Exception as e:
                content = f"[AI调用失败: {e}] 占位内容..."

            chapter = Chapter(
                number=self._extract_chapter_number(chapter_brief.title),
                title=chapter_brief.title,
                content=content,
                word_count=len(content)
            )
            chapters.append(chapter)

        return chapters

    async def rewrite_chapter(
        self,
        chapter: Chapter,
        feedback: str,
        word_target: int
    ) -> Chapter:
        prompt = REWRITE_PROMPT.format(
            chapter_num=chapter.title,
            original_content=chapter.content[:500] + "...",
            feedback=feedback,
            word_target=word_target
        )

        try:
            content = get_ai_response(
                provider=self.provider,
                messages=[
                    {"role": "system", "content": "你是一位专业的小说作家。"},
                    {"role": "user", "content": prompt}
                ],
                model=self.model,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
        except Exception as e:
            content = f"[AI调用失败: {e}] 占位内容..."

        return Chapter(
            number=chapter.number,
            title=chapter.title,
            content=content,
            word_count=len(content),
            version=chapter.version + 1
        )

    def _format_context(self, context: List[SearchResult]) -> str:
        if not context:
            return "（暂无已有内容）"
        return "\n\n".join([
            f"【第{ctx.chapter_num}章相关片段】\n{ctx.content}"
            for ctx in context
        ])

    def _format_characters(self, characters) -> str:
        if not characters:
            return "（暂无人物设定）"
        return "\n".join([f"- {c.name}: {c.description}" for c in characters])

    def _format_world_settings(self, world_settings) -> str:
        if not world_settings or not world_settings.data:
            return "（暂无世界观设定）"
        return "\n".join([f"- {k}: {v}" for k, v in world_settings.data.items()])

    def _format_chapters_brief(self, chapters: List[ChapterBrief]) -> str:
        return "\n".join([
            f"第{i+1}章 {ch.title}: {ch.summary}"
            for i, ch in enumerate(chapters)
        ])

    def _extract_chapter_number(self, title: str) -> int:
        import re
        match = re.search(r'第[一二三四五六七八九十百零\d]+章', title)
        if match:
            cn_num = match.group()[1:-1]
            return self._cn_to_num(cn_num)
        return 0

    def _cn_to_num(self, cn: str) -> int:
        cn_map = {'零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
                  '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
        if cn.isdigit():
            return int(cn)
        result = 0
        for c in cn:
            if c in cn_map:
                result = result * 10 + cn_map[c]
        return result
