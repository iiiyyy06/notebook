from __future__ import annotations

from dataclasses import dataclass, field
import re


VALID_RESULTS = {"correct", "wrong", "unattempted"}


@dataclass
class QuestionRecord:
    number: int
    question_type: str
    id: int | None = None
    answer: str | None = None
    latest_result: str = "unattempted"
    note: str = ""
    attempts: list[str] = field(default_factory=list)
    ever_wrong: bool = False


@dataclass
class SectionSummary:
    total: int
    correct: int
    wrong: int
    unattempted: int
    accuracy: int
    wrong_numbers: dict[str, list[int]]


def parse_question_range(question_range: str) -> list[int]:
    value = question_range.strip()
    if not value:
        return []

    numbers: list[int] = []
    for part in re.split(r"[,，\s]+", value):
        if not part:
            continue
        if "-" in part:
            start_text, end_text = part.split("-", 1)
            start = int(start_text)
            end = int(end_text)
            if end < start:
                raise ValueError(f"Invalid question range: {part}")
            numbers.extend(range(start, end + 1))
        else:
            numbers.append(int(part))
    return numbers


def parse_answer_text(answer_text: str) -> dict[int, str]:
    answers: dict[int, str] = {}
    pattern = re.compile(r"(\d+)\s*-\s*(\d+)\s*([A-Za-z]+)")
    for start_text, end_text, answer_block in pattern.findall(answer_text):
        start = int(start_text)
        end = int(end_text)
        expected_count = end - start + 1
        if len(answer_block) != expected_count:
            raise ValueError(f"Answer count does not match range {start}-{end}")
        for offset, answer in enumerate(answer_block.upper()):
            answers[start + offset] = answer
    return answers


def parse_wrong_marks(wrong_marks: str) -> dict[int, str | None]:
    wrong: dict[int, str | None] = {}
    for raw in re.split(r"[,，、\s]+", wrong_marks.strip()):
        if not raw:
            continue
        match = re.fullmatch(r"(\d+)([A-Za-z])?", raw)
        if not match:
            raise ValueError(f"Invalid wrong mark: {raw}")
        number = int(match.group(1))
        selected = match.group(2).upper() if match.group(2) else None
        wrong[number] = selected
    return wrong


def build_choice_questions(
    question_range: str,
    answer_text: str,
    wrong_marks: str = "",
) -> list[QuestionRecord]:
    numbers = parse_question_range(question_range)
    answers = parse_answer_text(answer_text)
    wrong = parse_wrong_marks(wrong_marks)

    questions: list[QuestionRecord] = []
    for number in numbers:
        selected = wrong.get(number)
        latest_result = "wrong" if number in wrong else "correct"
        note = f"错选 {selected}" if selected else ""
        questions.append(
            QuestionRecord(
                number=number,
                question_type="choice",
                answer=answers.get(number),
                latest_result=latest_result,
                note=note,
                attempts=[latest_result],
                ever_wrong=latest_result == "wrong",
            )
        )
    return questions


def build_written_questions(question_range: str) -> list[QuestionRecord]:
    return [
        QuestionRecord(
            number=number,
            question_type="written",
            latest_result="unattempted",
        )
        for number in parse_question_range(question_range)
    ]


def summarize_section(questions: list[QuestionRecord]) -> SectionSummary:
    total = len(questions)
    correct = sum(1 for q in questions if q.latest_result == "correct")
    wrong = sum(1 for q in questions if q.latest_result == "wrong")
    unattempted = sum(1 for q in questions if q.latest_result == "unattempted")
    attempted = total - unattempted
    accuracy = round(correct / attempted * 100) if attempted else 0

    wrong_numbers: dict[str, list[int]] = {}
    for question in questions:
        if question.latest_result == "wrong":
            wrong_numbers.setdefault(question.question_type, []).append(question.number)

    return SectionSummary(
        total=total,
        correct=correct,
        wrong=wrong,
        unattempted=unattempted,
        accuracy=accuracy,
        wrong_numbers=wrong_numbers,
    )
