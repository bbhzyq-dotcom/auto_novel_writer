from dataclasses import dataclass, field
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
import uuid


@dataclass
class ChapterBrief:
    title: str
    summary: str


@dataclass
class Character:
    name: str
    description: str


@dataclass
class WorldSettings:
    data: Dict[str, str] = field(default_factory=dict)


@dataclass
class Outline:
    synopsis: str
    chapters: List[ChapterBrief]
    characters: List[Character] = field(default_factory=list)
    world_settings: WorldSettings = field(default_factory=WorldSettings)


@dataclass
class Chapter:
    number: int
    title: str
    content: str = ""
    word_count: int = 0
    version: int = 1
    status: Literal["draft", "reviewing", "finalized"] = "draft"
    created_at: datetime = field(default_factory=datetime.now)
    finalized_at: Optional[datetime] = None


@dataclass
class Project:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    outline: Optional[Outline] = None
    total_words_target: int = 200000
    words_per_chapter: int = 4000
    status: Literal["idle", "writing", "reviewing", "completed"] = "idle"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ChapterScore:
    chapter_num: int
    style_score: float
    logic_score: float
    detail_score: float
    overall: float


@dataclass
class LogicIssue:
    chapter_num: int
    location: str
    description: str
    severity: Literal["high", "medium", "low"]


@dataclass
class ReviewResult:
    reviews: List[ChapterScore]
    overall_score: float
    need_rewrite: bool
    feedback: str
    logic_issues: List[LogicIssue] = field(default_factory=list)


@dataclass
class SearchResult:
    chapter_num: int
    content: str
    similarity: float


@dataclass
class AgentRequest:
    request_id: str
    agent: Literal["writer", "reviewer", "memory"]
    action: str
    payload: Dict[str, Any]


@dataclass
class AgentResponse:
    request_id: str
    success: bool
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
