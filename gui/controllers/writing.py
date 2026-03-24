import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agents"))

import asyncio
from typing import Optional, Callable, List, Dict, Any
from datetime import datetime

from typing import TYPE_CHECKING
from .project import ProjectController, ChapterData, ChapterVersion, LoopControlConfig, StageResult
from .config import config_manager

if TYPE_CHECKING:
    from agents.common.types import Chapter, SearchResult


class WritingController:
    def __init__(self, project_controller: ProjectController, 
                 progress_callback: Callable[[str], None] = None,
                 error_callback: Callable[[str], None] = None):
        self.project_controller = project_controller
        self.progress_callback = progress_callback or (lambda x: None)
        self.error_callback = error_callback or (lambda x: None)
        self._is_running = False
        self._is_paused = False
        
        self.stage_confirm_callback: Optional[Callable[[StageResult], str]] = None
        self._user_decision: str = "confirm"
        self._decision_event: Optional[asyncio.Event] = None

    @property
    def is_running(self) -> bool:
        return self._is_running

    def stop(self):
        self._is_running = False
        self._is_paused = False
        self._user_decision = "stop"
        if self._decision_event:
            self._decision_event.set()

    def pause(self):
        self._is_paused = True

    def resume(self):
        self._is_paused = False

    def set_decision(self, decision: str):
        self._user_decision = decision
        if self._decision_event:
            self._decision_event.set()

    async def start_writing(self, project_id: str, mode: str = "manual", auto_count: int = 1, auto_complete: bool = False):
        self._is_running = True
        self._is_paused = False
        self._user_decision = "confirm"
        self._decision_event = asyncio.Event()

        project = self.project_controller.load_project(project_id)
        if not project:
            self.error_callback(f"项目不存在: {project_id}")
            return

        mode_desc = "自动完成" if auto_complete else ("自动" if mode == "auto" else "手动")
        self.progress_callback(f"开始写作: {project.title} (模式: {mode_desc})")

        writer_config = config_manager.get_writer_ai_config()
        reviewer_config = config_manager.get_reviewer_ai_config()
        writing_config = config_manager.config.writing_config

        from agents.writer.agent import WriterAgent
        from agents.reviewer.agent import ReviewerAgent
        from agents.memory.agent import MemoryAgent
        from agents.common.types import ChapterBrief, Outline, Chapter, SearchResult, WorldSettings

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
            world_settings=WorldSettings()
        )

        batch_size = project.loop_config.batch_size if project.loop_config else writing_config.batch_size
        max_rewrite = writing_config.max_rewrite_count
        pass_score = writing_config.pass_score_threshold
        word_target = writing_config.words_per_chapter

        if project.loop_config:
            project.loop_config.batch_size = batch_size
            project.loop_config.current_stage = "idle"
            project.loop_config.current_loop = 1

        rewrite_counts: Dict[str, int] = {}
        for ch in project.chapters:
            key = str(ch.number)
            if ch.version > 1:
                rewrite_counts[key] = ch.version - 1

        existing_data = {ch.number: ch for ch in project.chapters}
        start_chapter = max(existing_data.keys()) + 1 if existing_data else 1

        total_loops = 0
        current_loop = 0

        for i in range(start_chapter - 1, len(outline.chapters), batch_size):
            if not self._is_running:
                self.progress_callback("写作已停止")
                return

            total_loops += 1
            current_loop += 1
            
            if mode == "auto" and not auto_complete and current_loop > auto_count:
                self.progress_callback(f"已达到自动循环次数 ({auto_count})，停止")
                break

            while self._is_paused:
                await asyncio.sleep(0.5)
                if not self._is_running:
                    self.progress_callback("写作已停止")
                    return

            batch_chapters = outline.chapters[i:i + batch_size]
            self.progress_callback(f"第{current_loop}轮循环: 写作第{batch_chapters[0].title}...")

            written: List[Chapter] = []

            stage = "writing"
            self._update_project_stage(project, "writing", current_loop)

            while self._is_running and not self._is_paused:
                stage_result = await self._execute_writing_stage(
                    batch_chapters, outline, memory_agent, writer_agent,
                    project_id, word_target, existing_data
                )

                if mode == "manual" and self.stage_confirm_callback:
                    decision = self.stage_confirm_callback(stage_result)
                    self.set_decision(decision)

                await self._wait_for_decision()

                if self._user_decision == "redo":
                    rewrite_key = str(batch_chapters[0].title)
                    current_rewrites = rewrite_counts.get(rewrite_key, 0)
                    if current_rewrites >= max_rewrite:
                        self.progress_callback(f"已达到最大重做次数 ({max_rewrite})，继续下一阶段")
                        self._user_decision = "confirm"
                    else:
                        self._user_decision = "confirm"
                        self.progress_callback("重新执行写作阶段...")
                        rewrite_counts[rewrite_key] = current_rewrites + 1
                        continue
                elif self._user_decision == "skip":
                    self._user_decision = "confirm"
                    self.progress_callback("跳过写作阶段")
                    written = []
                    break
                else:
                    written = stage_result.chapters if stage_result.chapters else []
                    break

            if not written:
                continue

            stage = "review"
            self._update_project_stage(project, "review", current_loop)

            review_result_data = await self._execute_review_stage(
                written, memory_agent, reviewer_agent, project_id
            )

            if mode == "manual" and self.stage_confirm_callback:
                decision = self.stage_confirm_callback(review_result_data)
                self.set_decision(decision)

            await self._wait_for_decision()

            if self._user_decision == "redo":
                self._user_decision = "confirm"
                self.progress_callback("重新执行审稿阶段...")
                for j, ch in enumerate(written):
                    try:
                        ch_to_redo = await writer_agent.rewrite_chapter(
                            chapter=ch,
                            feedback=review_result_data.feedback,
                            word_target=word_target
                        )
                        written[j] = ch_to_redo
                    except Exception as e:
                        self.error_callback(f"重写失败: {e}")
                review_result_data = await self._execute_review_stage(
                    written, memory_agent, reviewer_agent, project_id
                )
                if self.stage_confirm_callback:
                    decision = self.stage_confirm_callback(review_result_data)
                    self.set_decision(decision)
                await self._wait_for_decision()
                if self._user_decision == "skip":
                    self._user_decision = "confirm"
                    self.progress_callback("跳过审稿阶段")
                    continue
                elif self._user_decision == "redo":
                    self.progress_callback("已达到审稿重做限制，继续下一阶段")

            chapter_scores = review_result_data.scores
            review_feedbacks = {ch.number: review_result_data.feedback for ch in written}
            all_pass = True

            for j, ch in enumerate(written):
                score_info = chapter_scores[j] if j < len(chapter_scores) else {}
                if score_info.get("overall", 0) >= pass_score:
                    ch.status = "finalized"
                    ch.finalized_at = datetime.now()
                else:
                    all_pass = False

            for ch in written:
                old_ch = existing_data.get(ch.number)
                feedback = review_feedbacks.get(ch.number, "")
                existing_data[ch.number] = self._chapter_to_data(ch, old_ch, feedback)

            self._save_project_chapters(project, existing_data, rewrite_counts)

            stage = "memorizing"
            self._update_project_stage(project, "memorizing", current_loop)

            memory_result = await self._execute_memorizing_stage(written, memory_agent, project_id)

            if mode == "manual" and self.stage_confirm_callback:
                decision = self.stage_confirm_callback(memory_result)
                self.set_decision(decision)

            await self._wait_for_decision()

            if self._user_decision == "skip":
                self._user_decision = "confirm"
                self.progress_callback("跳过记忆阶段")
            elif self._user_decision == "redo":
                self._user_decision = "confirm"
                self.progress_callback("重新执行记忆阶段...")
                finalized = [ch for ch in written if ch.status == "finalized"]
                if finalized:
                    await memory_agent.add_chapters(project_id, finalized)

        self._update_project_stage(project, "idle")
        self._is_running = False
        self.progress_callback("写作完成!")

    async def _execute_writing_stage(self, batch_chapters, outline, memory_agent, writer_agent, project_id, word_target, existing_data) -> StageResult:
        self.progress_callback(f"正在写作第{batch_chapters[0].title}...")

        try:
            context = await memory_agent.search(project_id, "", top_k=5)
        except Exception as e:
            self.error_callback(f"检索上下文失败: {e}，将使用空上下文")
            context = []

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
            return StageResult(stage="writing", success=False, message=f"写作失败: {e}")

        for ch in written:
            key = str(ch.number)
            if key in existing_data:
                old_ch = existing_data[key]
                ch.version = old_ch.version + 1
                ch.word_count = len(ch.content)

        return StageResult(
            stage="writing",
            success=True,
            message=f"写作完成，生成{len(written)}章",
            chapters=written
        )

    async def _execute_review_stage(self, chapters, memory_agent, reviewer_agent, project_id) -> StageResult:
        self.progress_callback(f"正在审稿...")

        context = await memory_agent.search(project_id, "", top_k=5)
        context_results = [
            SearchResult(
                chapter_num=r.chapter_num,
                content=r.content,
                similarity=r.similarity
            ) for r in context
        ]

        try:
            review_result = await reviewer_agent.review_chapters(
                chapters=chapters,
                context=context_results
            )
        except Exception as e:
            self.error_callback(f"审稿失败: {e}")
            return StageResult(stage="review", success=False, message=f"审稿失败: {e}")

        scores = [
            {
                "style": r.style_score,
                "logic": r.logic_score,
                "detail": r.detail_score,
                "overall": r.overall
            }
            for r in review_result.reviews
        ]

        return StageResult(
            stage="review",
            success=True,
            message=review_result.feedback or "审稿完成",
            chapters=chapters,
            scores=scores,
            feedback=review_result.feedback
        )

    async def _execute_memorizing_stage(self, chapters, memory_agent, project_id) -> StageResult:
        self.progress_callback(f"正在存储记忆...")

        try:
            finalized = [ch for ch in chapters if ch.status == "finalized"]
            if finalized:
                await memory_agent.add_chapters(project_id, finalized)
            return StageResult(
                stage="memorizing",
                success=True,
                message=f"记忆完成，已存储{len(finalized)}章"
            )
        except Exception as e:
            self.error_callback(f"存储记忆失败: {e}")
            return StageResult(stage="memorizing", success=False, message=f"存储记忆失败: {e}")

    async def _wait_for_decision(self):
        if not self._decision_event:
            return
        
        while self._is_running:
            if self._decision_event.is_set():
                return
            
            if self._is_paused:
                await asyncio.sleep(0.1)
                continue
            
            await asyncio.sleep(0.1)
        
        self._decision_event.set()

    def _update_project_stage(self, project, stage: str, loop: int = None):
        if project.loop_config:
            project.loop_config.current_stage = stage
            if loop is not None:
                project.loop_config.current_loop = loop
        self.project_controller.save_project(project)

    def _chapter_to_data(self, ch: 'Chapter', old_chapter: Optional['ChapterData'] = None, feedback: str = "") -> ChapterData:
        if old_chapter and old_chapter.version > 0:
            old_version = ChapterVersion(
                content=old_chapter.content,
                word_count=old_chapter.word_count,
                score=old_chapter.score,
                scores=old_chapter.scores,
                finalized_at=old_chapter.finalized_at,
            )
            version_history = old_chapter.version_history + [old_version]
        else:
            version_history = []

        return ChapterData(
            number=ch.number,
            title=ch.title,
            content=ch.content,
            word_count=ch.word_count,
            status=ch.status,
            score=0.0,
            scores={"style": 0.0, "logic": 0.0, "detail": 0.0},
            version=ch.version,
            finalized_at=ch.finalized_at.isoformat() if ch.finalized_at else None,
            version_history=version_history,
            feedback=feedback,
        )

    def _save_project_chapters(self, project, existing_data: Dict[int, ChapterData], rewrite_counts: Dict[str, int]):
        project.chapters = list(existing_data.values())
        project.rewrite_counts = rewrite_counts
        self.project_controller.save_project(project)

    def get_progress(self, project_id: str) -> Dict[str, Any]:
        project = self.project_controller.load_project(project_id)
        if not project:
            return {}

        total = len(project.outline.chapters)
        completed = len([ch for ch in project.chapters if ch.status == "finalized"])

        return {
            "total": total,
            "completed": completed,
            "in_progress": len(project.chapters) - completed,
            "percentage": int(completed / total * 100) if total > 0 else 0,
            "current_stage": project.loop_config.current_stage if project.loop_config else "idle",
            "current_loop": project.loop_config.current_loop if project.loop_config else 1
        }
