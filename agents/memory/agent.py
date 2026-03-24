import sqlite3
import os
from typing import List, Optional
from pathlib import Path

from ..common.types import Chapter, SearchResult
from ..common.config import config


class MemoryAgent:
    def __init__(self):
        self.db_path = config.rag.get("database", "storage/rag/novel.db")
        self.top_k = config.rag.get("top_k", 5)
        self.chunk_size = config.rag.get("chunk_size", 500)
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                chapter_num INTEGER NOT NULL,
                content TEXT NOT NULL,
                summary TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS characters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                first_appearance_chapter INTEGER
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS world_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT,
                chapter_added INTEGER
            )
        """)

        try:
            cursor.execute("SELECT 1 FROM chapters_vss")
        except sqlite3.OperationalError:
            try:
                import sqlite_vss
                cursor.execute("""
                    CREATE VIRTUAL TABLE chapters_vss USING sqlite-vss(
                        embedding(384)
                    )
                """)
            except ImportError:
                pass

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_chapters_project
            ON chapters(project_id, chapter_num)
        """)

        conn.commit()
        conn.close()

    async def add_chapters(self, project_id: str, chapters: List[Chapter]) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            for chapter in chapters:
                summary = self._generate_summary(chapter.content)

                cursor.execute("""
                    INSERT INTO chapters (project_id, chapter_num, content, summary)
                    VALUES (?, ?, ?, ?)
                """, (project_id, chapter.number, chapter.content, summary))

            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    async def search(
        self,
        project_id: str,
        query: str,
        top_k: Optional[int] = None
    ) -> List[SearchResult]:
        if top_k is None:
            top_k = self.top_k

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT chapter_num, content, summary
            FROM chapters
            WHERE project_id = ?
            ORDER BY chapter_num
        """, (project_id,))

        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows[:top_k]:
            content = row[2] if row[2] else row[1]
            results.append(SearchResult(
                chapter_num=row[0],
                content=content[:500],
                similarity=0.8
            ))

        return results

    async def get_context(
        self,
        project_id: str,
        current_chapter: int,
        window: int = 1
    ) -> List[SearchResult]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT chapter_num, content, summary
            FROM chapters
            WHERE project_id = ?
            AND chapter_num BETWEEN ? AND ?
            ORDER BY chapter_num
        """, (project_id, max(1, current_chapter - window), current_chapter + window))

        rows = cursor.fetchall()
        conn.close()

        return [
            SearchResult(
                chapter_num=row[0],
                content=row[2] if row[2] else row[1],
                similarity=1.0
            )
            for row in rows
        ]

    async def get_summary(self, project_id: str) -> dict:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT chapter_num, summary
            FROM chapters
            WHERE project_id = ?
            ORDER BY chapter_num
        """, (project_id,))

        rows = cursor.fetchall()

        cursor.execute("""
            SELECT name, description, first_appearance_chapter
            FROM characters
            WHERE project_id = ?
        """, (project_id,))

        characters = cursor.fetchall()

        cursor.execute("""
            SELECT key, value
            FROM world_settings
            WHERE project_id = ?
        """, (project_id,))

        settings = cursor.fetchall()
        conn.close()

        return {
            "indexed_chapters": len(rows),
            "chapters_summary": [{"chapter": r[0], "summary": r[1]} for r in rows],
            "characters": [
                {"name": c[0], "description": c[1], "first_appearance": c[2]}
                for c in characters
            ],
            "world_settings": {s[0]: s[1] for s in settings}
        }

    def _generate_summary(self, content: str) -> str:
        sentences = content.replace('\n', ' ').split('。')
        if len(sentences) <= 3:
            return content[:200]

        key_sentences = sentences[:3] + sentences[-2:]
        return '。'.join(key_sentences) + '。'

    async def get_all_entries(self, project_id: str) -> List[dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, chapter_num, content, summary, created_at
            FROM chapters
            WHERE project_id = ?
            ORDER BY chapter_num
        """, (project_id,))

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "id": row[0],
                "chapter_num": row[1],
                "content": row[2],
                "summary": row[3],
                "created_at": row[4],
                "type": "chapter"
            }
            for row in rows
        ]

    async def add_entry(self, project_id: str, chapter_num: int, content: str, summary: str = None) -> int:
        if summary is None:
            summary = self._generate_summary(content)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO chapters (project_id, chapter_num, content, summary)
                VALUES (?, ?, ?, ?)
            """, (project_id, chapter_num, content, summary))

            entry_id = cursor.lastrowid
            conn.commit()
            return entry_id if entry_id is not None else 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    async def update_entry(self, entry_id: int, content: str = None, summary: str = None) -> bool:
        if content is None and summary is None:
            return False
            
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            if content is not None:
                if summary is None:
                    summary = self._generate_summary(content)
                cursor.execute("""
                    UPDATE chapters SET content = ?, summary = ?
                    WHERE id = ?
                """, (content, summary, entry_id))
            elif summary is not None:
                cursor.execute("""
                    UPDATE chapters SET summary = ?
                    WHERE id = ?
                """, (summary, entry_id))

            affected = cursor.rowcount
            conn.commit()
            return affected > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    async def delete_entry(self, entry_id: int) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("DELETE FROM chapters WHERE id = ?", (entry_id,))
            affected = cursor.rowcount
            conn.commit()
            return affected > 0
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    async def search_entries(self, project_id: str, keyword: str) -> List[dict]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, chapter_num, content, summary, created_at
            FROM chapters
            WHERE project_id = ? AND (content LIKE ? OR summary LIKE ?)
            ORDER BY chapter_num
        """, (project_id, f"%{keyword}%", f"%{keyword}%"))

        rows = cursor.fetchall()
        conn.close()

        return [
            {
                "id": row[0],
                "chapter_num": row[1],
                "content": row[2],
                "summary": row[3],
                "created_at": row[4],
                "type": "chapter"
            }
            for row in rows
        ]
