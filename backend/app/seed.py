from pathlib import Path

from .repository import StudyRepository


def seed_demo_data(db_path: Path) -> None:
    repository = StudyRepository(db_path)
    repository.initialize()
    subject = repository.create_subject("数学")
    workbook = repository.create_workbook(subject.id, "660 题")
    section = repository.create_section(workbook.id, "1.1.4", "P37")
    repository.add_choice_group(section.id, "1-14", "1-5 CDADB 6-10 CBBCA 11-14 ADDA", "3D, 8A, 12C")
    repository.add_written_group(section.id, "1-3")
