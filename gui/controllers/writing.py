import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

import asyncio
from typing import Optional, Callable, List, Dict, Any
from datetime import datetime

from .project import ProjectController, ChapterData
from .config import config_manager


class WritingController:
    def __init__(self, project_controller: ProjectController, 
                 progress_callback: Callable[[str], None] = None,
                 error_callback: Callable[[str], None] = None):
        self.project_controller = project_controller
        self.progress_callback = progress_callback or (lambda x: None)
        self.error_callback = error_callback or (lambda x: None)
        self._is_running = False
        self._is_paused = False

    @property
    def is_running(self) -> bool:
        return self._is_running

    def stop(self):
        self._is_running = False
        self._is_paused = False

    def pause(self):
        self._is_paused = True

    def resume(self):
        self._is_paused = False

    async def start_writing(self, project_id: str):
        self._is_running = True
        self._is_paused = False

        project = self.project_controller.load_project(project_id)
        if not project:
            self.error_callback(f"项目不存在: {project_id}")
            return

        self.progress_callback(f"开始写作: {project.title}")

        writer_config = config_manager.get_writer_ai_config()
        reviewer_config = config_manager.get_reviewer_ai_config()
        writing_config = config_manager.config.writing_config

        from agents.writer.agent import WriterAgent
        from agents.reviewer.agent import ReviewerAgent
        from agents.memory.agent import MemoryAgent
        from agents.common.types import ChapterBrief, Outline, Chapter, SearchResult

        writer_agent = WriterAgent()
        reviewer_agent = ReviewerAgent()
        memory_agent = MemoryAgent()

        writer_agent.provider = writer_config["provider"]
        writer_agent.model = writer_config["model"]
        writer_agent.temperature = writer_config["temperature"]
        writer_agent.max_tokens = writer_config["max_tokens"]

        reviewer_agent.provider = reviewer_config["provider"]
        reviewer_agent.model = reviewer_config["model"]
        reviewer_agent.temperature = reviewer_config["temperature"]
        reviewer_agent.max_tokens = reviewer_config["max_tokens"]

        outline = Outline(
            synopsis=project.outline.synopsis,
            chapters=[ChapterBrief(title=ch.title, summary=ch.summary) for ch in project.outline.chapters],
            characters=[],
            world_settings=None
        )

        batch_size = writing_config.batch_size
        max_rewrite = writing_config.max_rewrite_count
        pass_score = writing_config.pass_score_threshold
        word_target = writing_config.words_per_chapter

        existing_chapters = {ch.number: ch for ch in project.chapters}
        start_chapter = max(existing_chapters.keys()) + 1 if existing_chapters else 1

        for i in range(start_chapter - 1, len(outline.chapters), batch_size):
            if not self._is_running:
                self.progress_callback("写作已停止")
                return

            while self._is_paused:
                await asyncio.sleep(0.5)
                if not self._is_running:
                    self.progress_callback("写作已停止")
                    return

            batch_chapters = outline.chapters[i:i + batch_size]

            while self._is_running and not self._is_paused:
                self.progress_callback(f"正在写作第{batch_chapters[0].title}...")

                context = await memory_agent.search(project_id, "", top_k=5)
                context_results = [
                    SearchResult(
                        chapter_num=r.chapter_num,
                        content=r.content,
                        similarity=r.similarity
                    ) for r in context
                ]

                try:
                    written = await writer_agent.write_chapters(
                        outline=outline,
                        chapters_to_write=batch_chapters,
                        context=context_results,
                        word_target=word_target
                    )
                except Exception as e:
                    self.error_callback(f"写作失败: {e}")
                    written = []

                for ch in written:
                    existing = existing_chapters.get(ch.number)
                    if existing:
                        ch.version = existing.version + 1
                        ch.scores = existing.scores
                        ch.rewrite_counts = existing.rewrite_counts.get(str(ch.number), 0) + 1

                self.progress_callback(f"正在审稿...")

                review_result = None
                try:
                    review_result = await reviewer_agent.review_chapters(
                        chapters=written,
                        context=context_results
                    )
                except Exception as e:
                    self.error_callback(f"审稿失败: {e}")

                all_pass = True
                if review_result:
                    for j, review in enumerate(review_result.reviews):
                        ch = written[j]
                        ch.scores = {
                            "style": review.style_score,
                            "logic": review.logic_score,
                            "detail": review.detail_score
                        }
                        ch.score = review.overall

                        if review.need_rewrite:
                            rewrite_key = str(ch.number)
                            current_rewrites = project.rewrite_counts.get(rewrite_key, 0)
                            if current_rewrites < max_rewrite:
                                all_pass = False
                                self.progress_callback(f"第{ch.number}章需重写 (第{current_rewrites + 1}次)")
                                project.rewrite_counts[rewrite_key] = current_rewrites + 1
                                try:
                                    new_ch = await writer_agent.rewrite_chapter(ch, review.feedback, word_target)
                                    written[j] = new_ch
                                    continue
                                except Exception as e:
                                    self.error_callback(f"重写失败: {e}")

                        if ch.score >= pass_score:
                            ch.status = "finalized"
                            ch.finalized_at = datetime.now().isoformat()
                        else:
                            all_pass = False

                for ch in written:
                    existing_chapters[ch.number] = ch

                project.chapters = list(existing_chapters.values())
                self.project_controller.save_project(project)

                if all_pass or not review_result:
                    break

            if self._is_running and not self._is_paused:
                self.progress_callback(f"正在存储记忆...")
                try:
                    finalized = [ch for ch in written if ch.status == "finalized"]
                    if finalized:
                        await memory_agent.add_chapters(project_id, finalized)
                except Exception as e:
                    self.error_callback(f"存储记忆失败: {e}")

        self._is_running = False
        self.progress_callback("写作完成!")

    def get_progress(self, project_id: str) -> Dict[str, Any]:
        project = self.project_controller.load_project(project_id)
        if not project:
            return {}

        total = len(project.outline.chapters)
        completed = len([ch for ch in project.chapters if ch.status == "finalized"])
        in_progress = len([ch for ch in project.chapters if ch.status == "reviewing"])

        return {
            "total": total,
            "completed": completed,
            "in_progress": in_progress,
            "percentage": int(completed / total * 100) if total > 0 else 0
        }
