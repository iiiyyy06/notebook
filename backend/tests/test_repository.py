import tempfile
import unittest
from pathlib import Path

from app.repository import StudyRepository


class StudyRepositoryTest(unittest.TestCase):
    def test_creates_subject_book_section_and_questions(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = StudyRepository(Path(tmp) / "study.sqlite")
            repository.initialize()

            subject = repository.create_subject("数学")
            book = repository.create_workbook(subject.id, "660 题")
            section = repository.create_section(book.id, "1.1.4", "P37")
            repository.add_choice_group(section.id, "1-5", "1-5 CDADB", "3A")
            repository.add_written_group(section.id, "1-2")

            snapshot = repository.get_workbook_snapshot(book.id)

        self.assertEqual(snapshot["subject"]["name"], "数学")
        self.assertEqual(snapshot["workbook"]["name"], "660 题")
        self.assertEqual(snapshot["sections"][0]["chapter_code"], "1.1.4")
        self.assertEqual(snapshot["sections"][0]["summary"]["total"], 7)
        self.assertEqual(snapshot["sections"][0]["summary"]["wrong_numbers"], {"choice": [3]})

    def test_updates_question_result_and_section_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = StudyRepository(Path(tmp) / "study.sqlite")
            repository.initialize()

            subject = repository.create_subject("数学")
            book = repository.create_workbook(subject.id, "660 题")
            section = repository.create_section(book.id, "1.1.4", "P37")
            repository.add_written_group(section.id, "1-2")

            snapshot = repository.get_workbook_snapshot(book.id)
            first_question = snapshot["sections"][0]["questions"][0]
            repository.update_question_result(first_question["id"], "correct")

            updated = repository.get_workbook_snapshot(book.id)

        questions = updated["sections"][0]["questions"]
        self.assertEqual(questions[0]["latest_result"], "correct")
        self.assertEqual(questions[0]["attempts"], ["correct"])
        self.assertEqual(updated["sections"][0]["summary"]["accuracy"], 100)

    def test_exports_backup_with_core_table_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = StudyRepository(Path(tmp) / "study.sqlite")
            repository.initialize()

            subject = repository.create_subject("数学")
            book = repository.create_workbook(subject.id, "660 题")
            section = repository.create_section(book.id, "1.1.4", "P37")
            repository.add_choice_group(section.id, "1-2", "1-2 AB", "2C")

            backup = repository.export_backup()

        self.assertEqual(backup["version"], 1)
        self.assertEqual(backup["subjects"][0]["name"], "数学")
        self.assertEqual(backup["workbooks"][0]["name"], "660 题")
        self.assertEqual(backup["sections"][0]["chapter_code"], "1.1.4")
        self.assertEqual([question["number"] for question in backup["questions"]], [1, 2])
        self.assertEqual(backup["attempts"][0]["result"], "correct")
        self.assertEqual(backup["attempts"][1]["result"], "wrong")

    def test_imports_backup_and_restores_snapshot_with_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = StudyRepository(Path(tmp) / "source.sqlite")
            source.initialize()
            subject = source.create_subject("数学")
            book = source.create_workbook(subject.id, "660 题")
            section = source.create_section(book.id, "1.1.4", "P37")
            source.add_written_group(section.id, "1")
            snapshot = source.get_workbook_snapshot(book.id)
            question_id = snapshot["sections"][0]["questions"][0]["id"]
            source.update_question_result(question_id, "wrong")
            source.update_question_result(question_id, "correct")

            backup = source.export_backup()

            target = StudyRepository(Path(tmp) / "target.sqlite")
            target.initialize()
            old_subject = target.create_subject("英语")
            target.create_workbook(old_subject.id, "旧题册")
            target.import_backup(backup)
            restored = target.get_workbook_snapshot(book.id)
            subjects = target.list_subjects()

        self.assertEqual(restored["subject"]["name"], "数学")
        self.assertEqual(restored["workbook"]["name"], "660 题")
        self.assertEqual([subject["name"] for subject in subjects], ["数学"])
        restored_question = restored["sections"][0]["questions"][0]
        self.assertEqual(restored_question["latest_result"], "correct")
        self.assertEqual(restored_question["attempts"], ["wrong", "correct"])
        self.assertTrue(restored_question["ever_wrong"])

    def test_ever_wrong_uses_attempt_history_not_latest_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = StudyRepository(Path(tmp) / "study.sqlite")
            repository.initialize()

            subject = repository.create_subject("数学")
            book = repository.create_workbook(subject.id, "660 题")
            section = repository.create_section(book.id, "1.1.4", "P37")
            repository.add_written_group(section.id, "1")
            snapshot = repository.get_workbook_snapshot(book.id)
            question_id = snapshot["sections"][0]["questions"][0]["id"]
            repository.update_question_result(question_id, "wrong")
            repository.update_question_result(question_id, "correct")

            updated = repository.get_workbook_snapshot(book.id)

        question = updated["sections"][0]["questions"][0]
        self.assertEqual(question["latest_result"], "correct")
        self.assertEqual(question["attempts"], ["wrong", "correct"])
        self.assertTrue(question["ever_wrong"])

    def test_updates_and_archives_subjects_and_workbooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = StudyRepository(Path(tmp) / "study.sqlite")
            repository.initialize()

            subject = repository.create_subject("数学")
            workbook = repository.create_workbook(subject.id, "1000a")
            repository.update_subject(subject.id, "408")
            repository.update_workbook(workbook.id, "数据结构")

            renamed = repository.list_subjects()
            repository.archive_workbook(workbook.id)
            after_workbook_archive = repository.list_subjects()
            repository.archive_subject(subject.id)
            after_subject_archive = repository.list_subjects()

        self.assertEqual(renamed[0]["name"], "408")
        self.assertEqual(renamed[0]["workbooks"][0]["name"], "数据结构")
        self.assertEqual(after_workbook_archive[0]["workbooks"], [])
        self.assertEqual(after_subject_archive, [])


if __name__ == "__main__":
    unittest.main()
