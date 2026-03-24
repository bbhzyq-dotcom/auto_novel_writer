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
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self):
        if self.outline is None:
            self.outline = OutlineData()
        if self.chapters is None:
            self.chapters = []
        if self.rewrite_counts is None:
            self.rewrite_counts = {}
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
        
        return ProjectData(
            id=data["id"],
            title=data.get("title", ""),
            outline=outline,
            chapters=chapters,
            status=data.get("status", "idle"),
            total_words_target=data.get("total_words_target", 200000),
            words_per_chapter=data.get("words_per_chapter", 4000),
            rewrite_counts=data.get("rewrite_counts", {}),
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
            "created_at": project.created_at,
            "updated_at": project.updated_at,
        }
