from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .repository import StudyRepository


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "study.sqlite"

app = FastAPI(title="Study Record API")
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(127\.0\.0\.1|localhost):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
repository = StudyRepository(DB_PATH)
repository.initialize()


class NamePayload(BaseModel):
    name: str


class SectionPayload(BaseModel):
    workbook_id: int
    chapter_code: str
    start_page: str


class ChoiceGroupPayload(BaseModel):
    question_range: str
    answer_text: str
    wrong_marks: str = ""


class WrittenGroupPayload(BaseModel):
    question_range: str


class ResultPayload(BaseModel):
    result: str
    note: str | None = None


class BackupPayload(BaseModel):
    data: dict[str, Any]


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/subjects")
def list_subjects() -> list[dict[str, Any]]:
    return repository.list_subjects()


@app.post("/api/subjects")
def create_subject(payload: NamePayload) -> dict[str, Any]:
    return repository.create_subject(payload.name).__dict__


@app.put("/api/subjects/{subject_id}")
def update_subject(subject_id: int, payload: NamePayload) -> dict[str, Any]:
    try:
        return repository.update_subject(subject_id, payload.name).__dict__
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.delete("/api/subjects/{subject_id}")
def delete_subject(subject_id: int) -> dict[str, str]:
    try:
        repository.archive_subject(subject_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {"status": "ok"}


@app.post("/api/subjects/{subject_id}/workbooks")
def create_workbook(subject_id: int, payload: NamePayload) -> dict[str, Any]:
    return repository.create_workbook(subject_id, payload.name).__dict__


@app.put("/api/workbooks/{workbook_id}")
def update_workbook(workbook_id: int, payload: NamePayload) -> dict[str, Any]:
    try:
        return repository.update_workbook(workbook_id, payload.name).__dict__
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.delete("/api/workbooks/{workbook_id}")
def delete_workbook(workbook_id: int) -> dict[str, str]:
    try:
        repository.archive_workbook(workbook_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {"status": "ok"}


@app.post("/api/sections")
def create_section(payload: SectionPayload) -> dict[str, Any]:
    return repository.create_section(
        workbook_id=payload.workbook_id,
        chapter_code=payload.chapter_code,
        start_page=payload.start_page,
    ).__dict__


@app.post("/api/sections/{section_id}/choice-groups")
def add_choice_group(section_id: int, payload: ChoiceGroupPayload) -> list[dict[str, Any]]:
    try:
        return repository.add_choice_group(
            section_id=section_id,
            question_range=payload.question_range,
            answer_text=payload.answer_text,
            wrong_marks=payload.wrong_marks,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/sections/{section_id}/written-groups")
def add_written_group(section_id: int, payload: WrittenGroupPayload) -> list[dict[str, Any]]:
    try:
        return repository.add_written_group(section_id=section_id, question_range=payload.question_range)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.patch("/api/questions/{question_id}")
def update_question(question_id: int, payload: ResultPayload) -> dict[str, Any]:
    try:
        return repository.update_question_result(question_id, payload.result, payload.note)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.get("/api/workbooks/{workbook_id}")
def get_workbook(workbook_id: int) -> dict[str, Any]:
    try:
        return repository.get_workbook_snapshot(workbook_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@app.get("/api/backup")
def export_backup() -> dict[str, Any]:
    return repository.export_backup()


@app.post("/api/backup")
def import_backup(payload: BackupPayload) -> dict[str, str]:
    try:
        repository.import_backup(payload.data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return {"status": "ok"}
