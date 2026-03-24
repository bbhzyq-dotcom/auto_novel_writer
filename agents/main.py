import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import uuid

from agents.writer.agent import WriterAgent
from agents.reviewer.agent import ReviewerAgent
from agents.memory.agent import MemoryAgent
from agents.common.types import Chapter, ChapterBrief, Outline, Character, WorldSettings
from agents.common.config import config


app = FastAPI(title="Novel Writing Agents API")

writer_agent = WriterAgent()
reviewer_agent = ReviewerAgent()
memory_agent = MemoryAgent()


class WriteRequest(BaseModel):
    request_id: str
    project_id: str
    chapters: List[Dict[str, str]]
    context: List[Dict[str, Any]]
    word_target: int = 4000


class RewriteRequest(BaseModel):
    request_id: str
    chapter: Dict[str, Any]
    feedback: str
    word_target: int = 4000


class ReviewRequest(BaseModel):
    request_id: str
    chapters: List[Dict[str, Any]]
    context: List[Dict[str, Any]]


class MemoryAddRequest(BaseModel):
    request_id: str
    project_id: str
    chapters: List[Dict[str, Any]]


class MemorySearchRequest(BaseModel):
    request_id: str
    project_id: str
    query: str
    top_k: int = 5


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/agent/write")
async def write_chapters(req: WriteRequest):
    try:
        chapters_to_write = [
            ChapterBrief(title=ch["title"], summary=ch.get("summary", ""))
            for ch in req.chapters
        ]

        from agents.common.types import SearchResult
        context = [
            SearchResult(
                chapter_num=ctx.get("chapter", 0),
                content=ctx.get("content", ""),
                similarity=ctx.get("similarity", 0.0)
            )
            for ctx in req.context
        ]

        outline = Outline(
            synopsis="",
            chapters=chapters_to_write,
            characters=[],
            world_settings=WorldSettings()
        )

        chapters = await writer_agent.write_chapters(
            outline=outline,
            chapters_to_write=chapters_to_write,
            context=context,
            word_target=req.word_target
        )

        return {
            "request_id": req.request_id,
            "success": True,
            "data": {
                "chapters": [
                    {
                        "number": ch.number,
                        "title": ch.title,
                        "content": ch.content,
                        "word_count": ch.word_count,
                        "version": ch.version
                    }
                    for ch in chapters
                ]
            }
        }

    except Exception as e:
        return {
            "request_id": req.request_id,
            "success": False,
            "error": str(e)
        }


@app.post("/agent/rewrite")
async def rewrite_chapter(req: RewriteRequest):
    try:
        chapter = Chapter(
            number=req.chapter["number"],
            title=req.chapter.get("title", ""),
            content=req.chapter.get("content", ""),
            version=req.chapter.get("version", 1)
        )

        new_chapter = await writer_agent.rewrite_chapter(
            chapter=chapter,
            feedback=req.feedback,
            word_target=req.word_target
        )

        return {
            "request_id": req.request_id,
            "success": True,
            "data": {
                "chapter": {
                    "number": new_chapter.number,
                    "title": new_chapter.title,
                    "content": new_chapter.content,
                    "word_count": new_chapter.word_count,
                    "version": new_chapter.version
                }
            }
        }

    except Exception as e:
        return {
            "request_id": req.request_id,
            "success": False,
            "error": str(e)
        }


@app.post("/agent/review")
async def review_chapters(req: ReviewRequest):
    try:
        chapters = [
            Chapter(
                number=ch["number"],
                title=ch.get("title", ""),
                content=ch.get("content", "")
            )
            for ch in req.chapters
        ]

        from agents.common.types import SearchResult
        context = [
            SearchResult(
                chapter_num=ctx.get("chapter", 0),
                content=ctx.get("content", ""),
                similarity=ctx.get("similarity", 0.0)
            )
            for ctx in req.context
        ]

        result = await reviewer_agent.review_chapters(
            chapters=chapters,
            context=context
        )

        return {
            "request_id": req.request_id,
            "success": True,
            "data": {
                "reviews": [
                    {
                        "chapter_num": r.chapter_num,
                        "style_score": r.style_score,
                        "logic_score": r.logic_score,
                        "detail_score": r.detail_score,
                        "overall": r.overall
                    }
                    for r in result.reviews
                ],
                "overall_score": result.overall_score,
                "need_rewrite": result.need_rewrite,
                "feedback": result.feedback,
                "logic_issues": [
                    {
                        "chapter": issue.chapter_num,
                        "location": issue.location,
                        "description": issue.description,
                        "severity": issue.severity
                    }
                    for issue in result.logic_issues
                ]
            }
        }

    except Exception as e:
        return {
            "request_id": req.request_id,
            "success": False,
            "error": str(e)
        }


@app.post("/agent/memory/add")
async def memory_add(req: MemoryAddRequest):
    try:
        chapters = [
            Chapter(
                number=ch["number"],
                title=ch.get("title", ""),
                content=ch["content"],
                summary=ch.get("summary", "")
            )
            for ch in req.chapters
        ]

        await memory_agent.add_chapters(
            project_id=req.project_id,
            chapters=chapters
        )

        return {
            "request_id": req.request_id,
            "success": True,
            "data": {"added": len(chapters)}
        }

    except Exception as e:
        return {
            "request_id": req.request_id,
            "success": False,
            "error": str(e)
        }


@app.post("/agent/memory/search")
async def memory_search(req: MemorySearchRequest):
    try:
        results = await memory_agent.search(
            project_id=req.project_id,
            query=req.query,
            top_k=req.top_k
        )

        return {
            "request_id": req.request_id,
            "success": True,
            "data": {
                "results": [
                    {
                        "chapter_num": r.chapter_num,
                        "content": r.content,
                        "similarity": r.similarity
                    }
                    for r in results
                ]
            }
        }

    except Exception as e:
        return {
            "request_id": req.request_id,
            "success": False,
            "error": str(e)
        }


@app.get("/agent/memory/summary/{project_id}")
async def memory_summary(project_id: str):
    try:
        summary = await memory_agent.get_summary(project_id)
        return {
            "success": True,
            "data": summary
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    host = config.python_agent.get("host", "0.0.0.0")
    port = config.python_agent.get("port", 8000)
    uvicorn.run(app, host=host, port=port)
