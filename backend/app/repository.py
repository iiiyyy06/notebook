from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import sqlite3
from typing import Any

from .exercise_logic import (
    QuestionRecord,
    VALID_RESULTS,
    build_choice_questions,
    build_written_questions,
    summarize_section,
)


@dataclass
class Entity:
    id: int
    name: str


@dataclass
class Section:
    id: int
    workbook_id: int
    chapter_code: str
    start_page: str


class StudyRepository:
    BACKUP_TABLES = {
        "subjects": ["id", "name", "archived", "created_at", "updated_at"],
        "workbooks": ["id", "subject_id", "name", "archived", "created_at", "updated_at"],
        "sections": ["id", "workbook_id", "chapter_code", "start_page", "archived", "created_at", "updated_at"],
        "questions": [
            "id",
            "section_id",
            "question_type",
            "number",
            "answer",
            "latest_result",
            "note",
            "created_at",
            "updated_at",
        ],
        "attempts": ["id", "question_id", "result", "note", "created_at"],
    }

    def __init__(self, db_path: Path):
        self.db_path = db_path

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                create table if not exists subjects (
                    id integer primary key autoincrement,
                    name text not null,
                    archived integer not null default 0,
                    created_at text not null default current_timestamp,
                    updated_at text not null default current_timestamp
                );

                create table if not exists workbooks (
                    id integer primary key autoincrement,
                    subject_id integer not null references subjects(id),
                    name text not null,
                    archived integer not null default 0,
                    created_at text not null default current_timestamp,
                    updated_at text not null default current_timestamp
                );

                create table if not exists sections (
                    id integer primary key autoincrement,
                    workbook_id integer not null references workbooks(id),
                    chapter_code text not null,
                    start_page text not null,
                    archived integer not null default 0,
                    created_at text not null default current_timestamp,
                    updated_at text not null default current_timestamp
                );

                create table if not exists questions (
                    id integer primary key autoincrement,
                    section_id integer not null references sections(id),
                    question_type text not null,
                    number integer not null,
                    answer text,
                    latest_result text not null,
                    note text not null default '',
                    created_at text not null default current_timestamp,
                    updated_at text not null default current_timestamp,
                    unique(section_id, question_type, number)
                );

                create table if not exists attempts (
                    id integer primary key autoincrement,
                    question_id integer not null references questions(id),
                    result text not null,
                    note text not null default '',
                    created_at text not null default current_timestamp
                );
                """
            )

    def create_subject(self, name: str) -> Entity:
        with self._connect() as connection:
            cursor = connection.execute("insert into subjects (name) values (?)", (name,))
            return Entity(id=cursor.lastrowid, name=name)

    def update_subject(self, subject_id: int, name: str) -> Entity:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                update subjects
                set name = ?, updated_at = current_timestamp
                where id = ? and archived = 0
                """,
                (name, subject_id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Subject not found: {subject_id}")
            return Entity(id=subject_id, name=name)

    def archive_subject(self, subject_id: int) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                update subjects
                set archived = 1, updated_at = current_timestamp
                where id = ? and archived = 0
                """,
                (subject_id,),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Subject not found: {subject_id}")

    def create_workbook(self, subject_id: int, name: str) -> Entity:
        with self._connect() as connection:
            cursor = connection.execute(
                "insert into workbooks (subject_id, name) values (?, ?)",
                (subject_id, name),
            )
            return Entity(id=cursor.lastrowid, name=name)

    def update_workbook(self, workbook_id: int, name: str) -> Entity:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                update workbooks
                set name = ?, updated_at = current_timestamp
                where id = ? and archived = 0
                """,
                (name, workbook_id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Workbook not found: {workbook_id}")
            return Entity(id=workbook_id, name=name)

    def archive_workbook(self, workbook_id: int) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                update workbooks
                set archived = 1, updated_at = current_timestamp
                where id = ? and archived = 0
                """,
                (workbook_id,),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Workbook not found: {workbook_id}")

    def create_section(self, workbook_id: int, chapter_code: str, start_page: str) -> Section:
        with self._connect() as connection:
            cursor = connection.execute(
                "insert into sections (workbook_id, chapter_code, start_page) values (?, ?, ?)",
                (workbook_id, chapter_code, start_page),
            )
            return Section(
                id=cursor.lastrowid,
                workbook_id=workbook_id,
                chapter_code=chapter_code,
                start_page=start_page,
            )

    def add_choice_group(
        self,
        section_id: int,
        question_range: str,
        answer_text: str,
        wrong_marks: str = "",
    ) -> list[dict[str, Any]]:
        questions = build_choice_questions(question_range, answer_text, wrong_marks)
        return self._save_questions(section_id, questions)

    def add_written_group(self, section_id: int, question_range: str) -> list[dict[str, Any]]:
        questions = build_written_questions(question_range)
        return self._save_questions(section_id, questions)

    def update_question_result(self, question_id: int, result: str, note: str | None = None) -> dict[str, Any]:
        if result not in VALID_RESULTS:
            raise ValueError(f"Invalid result: {result}")

        with self._connect() as connection:
            existing = connection.execute(
                "select id, note from questions where id = ?",
                (question_id,),
            ).fetchone()
            if existing is None:
                raise ValueError(f"Question not found: {question_id}")

            next_note = existing["note"] if note is None else note
            connection.execute(
                """
                update questions
                set latest_result = ?, note = ?, updated_at = current_timestamp
                where id = ?
                """,
                (result, next_note, question_id),
            )
            if result != "unattempted":
                connection.execute(
                    "insert into attempts (question_id, result, note) values (?, ?, ?)",
                    (question_id, result, next_note),
                )
            row = self._get_question(connection, question_id)
            if row is None:
                raise ValueError(f"Question not found: {question_id}")
            return asdict(row)

    def get_workbook_snapshot(self, workbook_id: int) -> dict[str, Any]:
        with self._connect() as connection:
            workbook = connection.execute(
                """
                select workbooks.id, workbooks.name, subjects.id as subject_id, subjects.name as subject_name
                from workbooks
                join subjects on subjects.id = workbooks.subject_id
                where workbooks.id = ? and workbooks.archived = 0 and subjects.archived = 0
                """,
                (workbook_id,),
            ).fetchone()
            if workbook is None:
                raise ValueError(f"Workbook not found: {workbook_id}")

            section_rows = connection.execute(
                """
                select id, chapter_code, start_page
                from sections
                where workbook_id = ? and archived = 0
                order by id
                """,
                (workbook_id,),
            ).fetchall()

            sections = []
            for section in section_rows:
                questions = self._get_section_questions(connection, section["id"])
                summary = summarize_section(questions)
                sections.append(
                    {
                        "id": section["id"],
                        "chapter_code": section["chapter_code"],
                        "start_page": section["start_page"],
                        "questions": [asdict(question) for question in questions],
                        "summary": asdict(summary),
                    }
                )

        return {
            "subject": {"id": workbook["subject_id"], "name": workbook["subject_name"]},
            "workbook": {"id": workbook["id"], "name": workbook["name"]},
            "sections": sections,
        }

    def list_subjects(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                select
                    subjects.id,
                    subjects.name,
                    workbooks.id as workbook_id,
                    workbooks.name as workbook_name,
                    count(sections.id) as section_count
                from subjects
                left join workbooks on workbooks.subject_id = subjects.id and workbooks.archived = 0
                left join sections on sections.workbook_id = workbooks.id and sections.archived = 0
                where subjects.archived = 0
                group by subjects.id, subjects.name, workbooks.id, workbooks.name
                order by subjects.id, workbooks.id
                """
            ).fetchall()

        subjects: dict[int, dict[str, Any]] = {}
        for row in rows:
            subject = subjects.setdefault(row["id"], {"id": row["id"], "name": row["name"], "workbooks": []})
            if row["workbook_id"]:
                subject["workbooks"].append(
                    {"id": row["workbook_id"], "name": row["workbook_name"], "sections": row["section_count"]}
                )
        return list(subjects.values())

    def export_backup(self) -> dict[str, Any]:
        with self._connect() as connection:
            backup: dict[str, Any] = {"version": 1}
            for table, columns in self.BACKUP_TABLES.items():
                rows = connection.execute(
                    f"select {', '.join(columns)} from {table} order by id"
                ).fetchall()
                backup[table] = [dict(row) for row in rows]
        return backup

    def import_backup(self, backup: dict[str, Any]) -> None:
        if backup.get("version") != 1:
            raise ValueError("Unsupported backup version")

        with self._connect() as connection:
            connection.execute("delete from attempts")
            connection.execute("delete from questions")
            connection.execute("delete from sections")
            connection.execute("delete from workbooks")
            connection.execute("delete from subjects")

            for table, columns in self.BACKUP_TABLES.items():
                rows = backup.get(table, [])
                if not isinstance(rows, list):
                    raise ValueError(f"Invalid backup table: {table}")
                for row in rows:
                    if not isinstance(row, dict):
                        raise ValueError(f"Invalid backup row in {table}")
                    values = [row.get(column) for column in columns]
                    placeholders = ", ".join("?" for _ in columns)
                    connection.execute(
                        f"insert into {table} ({', '.join(columns)}) values ({placeholders})",
                        values,
                    )

            for table in self.BACKUP_TABLES:
                connection.execute("delete from sqlite_sequence where name = ?", (table,))
                max_id = connection.execute(f"select max(id) as max_id from {table}").fetchone()["max_id"] or 0
                connection.execute("insert into sqlite_sequence (name, seq) values (?, ?)", (table, max_id))

    def _save_questions(self, section_id: int, questions: list[QuestionRecord]) -> list[dict[str, Any]]:
        saved: list[dict[str, Any]] = []
        with self._connect() as connection:
            for question in questions:
                cursor = connection.execute(
                    """
                    insert into questions (section_id, question_type, number, answer, latest_result, note)
                    values (?, ?, ?, ?, ?, ?)
                    on conflict(section_id, question_type, number) do update set
                        answer = excluded.answer,
                        latest_result = excluded.latest_result,
                        note = excluded.note,
                        updated_at = current_timestamp
                    """,
                    (
                        section_id,
                        question.question_type,
                        question.number,
                        question.answer,
                        question.latest_result,
                        question.note,
                    ),
                )
                row = connection.execute(
                    """
                    select id from questions
                    where section_id = ? and question_type = ? and number = ?
                    """,
                    (section_id, question.question_type, question.number),
                ).fetchone()
                question_id = row["id"] if row else cursor.lastrowid
                question.id = question_id
                if question.latest_result != "unattempted":
                    connection.execute(
                        "insert into attempts (question_id, result, note) values (?, ?, ?)",
                        (question_id, question.latest_result, question.note),
                    )
                saved.append(asdict(question))
        return saved

    def _get_section_questions(self, connection: sqlite3.Connection, section_id: int) -> list[QuestionRecord]:
        rows = connection.execute(
            """
            select id, number, question_type, answer, latest_result, note
            from questions
            where section_id = ?
            order by question_type, number
            """,
            (section_id,),
        ).fetchall()
        return [
            self._question_from_row(connection, row)
            for row in rows
        ]

    def _get_question(self, connection: sqlite3.Connection, question_id: int) -> QuestionRecord | None:
        row = connection.execute(
            """
            select id, number, question_type, answer, latest_result, note
            from questions
            where id = ?
            """,
            (question_id,),
        ).fetchone()
        return self._question_from_row(connection, row) if row else None

    def _question_from_row(self, connection: sqlite3.Connection, row: sqlite3.Row) -> QuestionRecord:
        attempts = connection.execute(
            """
            select result
            from attempts
            where question_id = ?
            order by id
            """,
            (row["id"],),
        ).fetchall()
        attempt_results = [attempt["result"] for attempt in attempts]
        return QuestionRecord(
            id=row["id"],
            number=row["number"],
            question_type=row["question_type"],
            answer=row["answer"],
            latest_result=row["latest_result"],
            note=row["note"],
            attempts=attempt_results,
            ever_wrong="wrong" in attempt_results,
        )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection
