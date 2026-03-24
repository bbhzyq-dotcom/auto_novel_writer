import json
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict


@dataclass
class ChapterVersion:
    content: str = ""
    word_count: int = 0
    score: float = 0.0
    scores: Dict[str, float] = None
    finalized_at: Optional[str] = None

    def __post_init__(self):
        if self.scores is None:
            self.scores = {"style": 0.0, "logic": 0.0, "detail": 0.0}


@dataclass
class LoopControlConfig:
    mode: str = "manual"
    auto_loop_count: int = 1
    current_loop: int = 1
    current_stage: str = "idle"
    batch_size: int = 3


@dataclass
class StageResult:
    stage: str = ""
    success: bool = False
    data: Any = None
    message: str = ""
    chapters: List[Any] = None
    scores: List[Dict[str, Any]] = None
    feedback: str = ""

    def __post_init__(self):
        if self.chapters is None:
            self.chapters = []
        if self.scores is None:
            self.scores = []


DEFAULT_WRITER_SYSTEM_PROMPT = """你是一位专业的小说作家，擅长创作引人入胜的长篇故事。

当前项目信息:
- 小说类型: {genre}
- 目标字数: {word_target}字/章

故事大纲:
{outline}

人物设定:
{characters}

世界观设定:
{world_settings}

已有上下文（来自RAG知识库）:
{context}

写作要求:
1. 严格按照大纲进行创作
2. 保持与已有上下文的一致性
3. 字数控制在{word_target}字左右（允许±10%偏差）
4. 风格要连贯统一
5. 章节之间要有自然的衔接

请创作第{chapter_num}章的内容。"""

DEFAULT_WRITER_USER_PROMPT = """请写"{chapter_title}"：
{chapter_summary}"""

DEFAULT_REVIEWER_SYSTEM_PROMPT = """你是一位专业的小说审稿编辑，拥有丰富的文学批评经验。

你的任务是审阅小说章节，从以下三个维度进行评分：

## 评分维度

1. **风格一致性（权重30%）**: 与已有章节文风的匹配程度
2. **前后逻辑（权重40%）**: 情节衔接是否自然流畅，有无逻辑矛盾
3. **细节准确性（权重30%）**: 人物设定，世界观是否前后一致

## 评分标准（每项0-10分）

- 9-10分：优秀，几乎无需修改
- 7-8分：良好，有小问题可以改进
- 5-6分：一般，有明显问题需要修改
- 3-4分：较差，有严重问题
- 1-2分：很差，需要大幅重写

## 审稿范围

需要审阅的章节:
{chapters_content}

已有上下文（来自RAG知识库）:
{context}

请对每个章节进行评分，并给出具体的修改意见。"""

DEFAULT_REVIEWER_USER_PROMPT = """请审阅第{chapter_num}章的内容：
{content}

评分维度：
1. 风格一致性（30%权重）
2. 前后逻辑（40%权重）
3. 细节准确性（30%权重）

请给出评分和修改意见。"""


@dataclass
class PromptTemplates:
    writer_system: str = DEFAULT_WRITER_SYSTEM_PROMPT
    writer_user: str = DEFAULT_WRITER_USER_PROMPT
    reviewer_system: str = DEFAULT_REVIEWER_SYSTEM_PROMPT
    reviewer_user: str = DEFAULT_REVIEWER_USER_PROMPT


@dataclass
class ChapterData:
    number: int
    title: str
    content: str = ""
    summary: str = ""
    word_count: int = 0
    status: str = "draft"
    score: float = 0.0
    scores: Dict[str, float] = None
    version: int = 1
    finalized_at: Optional[str] = None
    version_history: List[ChapterVersion] = None
    feedback: str = ""

    def __post_init__(self):
        if self.scores is None:
            self.scores = {"style": 0.0, "logic": 0.0, "detail": 0.0}
        if self.version_history is None:
            self.version_history = []


@dataclass
class ChapterBriefData:
    title: str
    summary: str = ""


@dataclass
class CharacterData:
    name: str
    description: str = ""


@dataclass
class OutlineData:
    synopsis: str = ""
    chapters: List[ChapterBriefData] = None
    characters: List[CharacterData] = None
    world_settings: Dict[str, str] = None

    def __post_init__(self):
        if self.chapters is None:
            self.chapters = []
        if self.characters is None:
            self.characters = []
        if self.world_settings is None:
            self.world_settings = {}


@dataclass
class ProjectData:
    id: str
    title: str
    outline: OutlineData = None
    chapters: List[ChapterData] = None
    status: str = "idle"
    total_words_target: int = 200000
    words_per_chapter: int = 4000
    rewrite_counts: Dict[str, int] = None
    loop_config: LoopControlConfig = None
    prompt_templates: PromptTemplates = None
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        if self.outline is None:
            self.outline = OutlineData()
        if self.chapters is None:
            self.chapters = []
        if self.rewrite_counts is None:
            self.rewrite_counts = {}
        if self.loop_config is None:
            self.loop_config = LoopControlConfig()
        if self.prompt_templates is None:
            self.prompt_templates = PromptTemplates()
        if not self.created_at:
            from datetime import datetime
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            from datetime import datetime
            self.updated_at = datetime.now().isoformat()


class ProjectController:
    def __init__(self, storage_path: str = None):
        if storage_path is None:
            base_dir = Path(__file__).parent.parent.parent
            self.storage_path = base_dir / "storage" / "projects"
        else:
            self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def create_project(self, title: str, synopsis: str, chapters: List[Dict], 
                       total_words: int = 200000, words_per_chapter: int = 4000) -> ProjectData:
        project = ProjectData(
            id=str(uuid.uuid4()),
            title=title,
            outline=OutlineData(
                synopsis=synopsis,
                chapters=[ChapterBriefData(title=ch.get("title", ""), summary=ch.get("summary", "")) 
                          for ch in chapters],
            ),
            total_words_target=total_words,
            words_per_chapter=words_per_chapter,
        )
        self.save_project(project)
        return project

    def load_projects(self) -> List[ProjectData]:
        projects = []
        for f in self.storage_path.glob("*.json"):
            try:
                with open(f, 'r', encoding='utf-8') as fp:
                    data = json.load(fp)
                project = self._from_dict(data)
                projects.append(project)
            except Exception:
                continue
        return sorted(projects, key=lambda p: p.created_at, reverse=True)

    def load_project(self, project_id: str) -> Optional[ProjectData]:
        path = self.storage_path / f"{project_id}.json"
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return self._from_dict(data)
        return None

    def save_project(self, project: ProjectData):
        path = self.storage_path / f"{project.id}.json"
        data = self._to_dict(project)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def delete_project(self, project_id: str):
        path = self.storage_path / f"{project_id}.json"
        if path.exists():
            path.unlink()

    def update_chapter(self, project_id: str, chapter_data: ChapterData):
        project = self.load_project(project_id)
        if project:
            for i, ch in enumerate(project.chapters):
                if ch.number == chapter_data.number:
                    project.chapters[i] = chapter_data
                    break
            else:
                project.chapters.append(chapter_data)
            self.save_project(project)

    def export_novel(self, project_id: str) -> str:
        project = self.load_project(project_id)
        if not project:
            return ""
        
        lines = [f"# {project.title}\n\n"]
        if project.outline.synopsis:
            lines.append(f"## 简介\n{project.outline.synopsis}\n\n")
        
        sorted_chapters = sorted(project.chapters, key=lambda c: c.number)
        for ch in sorted_chapters:
            if ch.status == "finalized":
                lines.append(f"## {ch.title}\n\n{ch.content}\n\n")
        
        return "\n".join(lines)

    def export_project(self, project_id: str, file_path: str) -> bool:
        project = self.load_project(project_id)
        if not project:
            return False
        try:
            data = self._to_dict(project)
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def import_project(self, file_path: str) -> Optional[ProjectData]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            project = self._from_dict(data)
            project.id = str(uuid.uuid4())
            self.save_project(project)
            return project
        except Exception:
            return None

    def _from_dict(self, data: dict) -> ProjectData:
        outline_data = data.get("outline", {})
        outline = OutlineData(
            synopsis=outline_data.get("synopsis", ""),
            chapters=[ChapterBriefData(**ch) for ch in outline_data.get("chapters", [])],
            characters=[CharacterData(**c) for c in outline_data.get("characters", [])],
            world_settings=outline_data.get("world_settings", {}),
        )
        
        chapters = []
        for ch in data.get("chapters", []):
            scores = ch.get("scores", {"style": 0.0, "logic": 0.0, "detail": 0.0})
            version_history = []
            for v in ch.get("version_history", []):
                v_scores = v.get("scores", {"style": 0.0, "logic": 0.0, "detail": 0.0})
                version_history.append(ChapterVersion(
                    content=v.get("content", ""),
                    word_count=v.get("word_count", 0),
                    score=v.get("score", 0.0),
                    scores=v_scores,
                    finalized_at=v.get("finalized_at"),
                ))
            chapters.append(ChapterData(
                number=ch["number"],
                title=ch.get("title", ""),
                content=ch.get("content", ""),
                summary=ch.get("summary", ""),
                word_count=ch.get("word_count", 0),
                status=ch.get("status", "draft"),
                score=ch.get("score", 0.0),
                scores=scores,
                version=ch.get("version", 1),
                finalized_at=ch.get("finalized_at"),
                version_history=version_history,
                feedback=ch.get("feedback", ""),
            ))
        
        loop_data = data.get("loop_config", {})
        loop_config = LoopControlConfig(
            mode=loop_data.get("mode", "manual"),
            auto_loop_count=loop_data.get("auto_loop_count", 1),
            current_loop=loop_data.get("current_loop", 1),
            current_stage=loop_data.get("current_stage", "idle"),
            batch_size=loop_data.get("batch_size", 3),
        )

        prompt_data = data.get("prompt_templates", {})
        prompt_templates = PromptTemplates(
            writer_system=prompt_data.get("writer_system", DEFAULT_WRITER_SYSTEM_PROMPT),
            writer_user=prompt_data.get("writer_user", DEFAULT_WRITER_USER_PROMPT),
            reviewer_system=prompt_data.get("reviewer_system", DEFAULT_REVIEWER_SYSTEM_PROMPT),
            reviewer_user=prompt_data.get("reviewer_user", DEFAULT_REVIEWER_USER_PROMPT),
        )

        return ProjectData(
            id=data["id"],
            title=data.get("title", ""),
            outline=outline,
            chapters=chapters,
            status=data.get("status", "idle"),
            total_words_target=data.get("total_words_target", 200000),
            words_per_chapter=data.get("words_per_chapter", 4000),
            rewrite_counts=data.get("rewrite_counts", {}),
            loop_config=loop_config,
            prompt_templates=prompt_templates,
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
        )

    def _to_dict(self, project: ProjectData) -> dict:
        return {
            "id": project.id,
            "title": project.title,
            "outline": {
                "synopsis": project.outline.synopsis,
                "chapters": [
                    {"title": ch.title, "summary": ch.summary}
                    for ch in project.outline.chapters
                ],
                "characters": [
                    {"name": c.name, "description": c.description}
                    for c in project.outline.characters
                ],
                "world_settings": project.outline.world_settings,
            },
            "chapters": [
                {
                    "number": ch.number,
                    "title": ch.title,
                    "content": ch.content,
                    "summary": ch.summary,
                    "word_count": ch.word_count,
                    "status": ch.status,
                    "score": ch.score,
                    "scores": ch.scores,
                    "version": ch.version,
                    "finalized_at": ch.finalized_at,
                    "version_history": [
                        {
                            "content": v.content,
                            "word_count": v.word_count,
                            "score": v.score,
                            "scores": v.scores,
                            "finalized_at": v.finalized_at,
                        }
                        for v in ch.version_history
                    ],
                    "feedback": ch.feedback,
                }
                for ch in project.chapters
            ],
            "status": project.status,
            "total_words_target": project.total_words_target,
            "words_per_chapter": project.words_per_chapter,
            "rewrite_counts": project.rewrite_counts,
            "loop_config": {
                "mode": project.loop_config.mode,
                "auto_loop_count": project.loop_config.auto_loop_count,
                "current_loop": project.loop_config.current_loop,
                "current_stage": project.loop_config.current_stage,
                "batch_size": project.loop_config.batch_size,
            } if project.loop_config else None,
            "prompt_templates": {
                "writer_system": project.prompt_templates.writer_system if project.prompt_templates else DEFAULT_WRITER_SYSTEM_PROMPT,
                "writer_user": project.prompt_templates.writer_user if project.prompt_templates else DEFAULT_WRITER_USER_PROMPT,
                "reviewer_system": project.prompt_templates.reviewer_system if project.prompt_templates else DEFAULT_REVIEWER_SYSTEM_PROMPT,
                "reviewer_user": project.prompt_templates.reviewer_user if project.prompt_templates else DEFAULT_REVIEWER_USER_PROMPT,
            },
            "created_at": project.created_at,
            "updated_at": project.updated_at,
        }
