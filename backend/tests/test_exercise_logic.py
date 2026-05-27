import unittest

from app.exercise_logic import (
    build_choice_questions,
    build_written_questions,
    summarize_section,
)


class ExerciseLogicTest(unittest.TestCase):
    def test_build_choice_questions_from_answer_ranges_and_wrong_marks(self):
        questions = build_choice_questions(
            question_range="1-5",
            answer_text="1-5 CDADB",
            wrong_marks="3A, 5C",
        )

        self.assertEqual([q.number for q in questions], [1, 2, 3, 4, 5])
        self.assertEqual([q.answer for q in questions], ["C", "D", "A", "D", "B"])
        self.assertEqual([q.latest_result for q in questions], ["correct", "correct", "wrong", "correct", "wrong"])
        self.assertEqual(questions[2].note, "错选 A")
        self.assertEqual(questions[4].note, "错选 C")

    def test_build_written_questions_default_to_unattempted(self):
        questions = build_written_questions("1-3")

        self.assertEqual([q.number for q in questions], [1, 2, 3])
        self.assertEqual([q.question_type for q in questions], ["written", "written", "written"])
        self.assertEqual([q.latest_result for q in questions], ["unattempted", "unattempted", "unattempted"])

    def test_summarize_section_lists_wrong_numbers_by_type(self):
        questions = build_choice_questions(
            question_range="1-5",
            answer_text="1-5 CDADB",
            wrong_marks="3A, 5C",
        )
        written = build_written_questions("1-2")
        written[0].latest_result = "wrong"
        written[1].latest_result = "correct"

        summary = summarize_section([*questions, *written])

        self.assertEqual(summary.total, 7)
        self.assertEqual(summary.correct, 4)
        self.assertEqual(summary.wrong, 3)
        self.assertEqual(summary.unattempted, 0)
        self.assertEqual(summary.accuracy, 57)
        self.assertEqual(summary.wrong_numbers, {"choice": [3, 5], "written": [1]})


if __name__ == "__main__":
    unittest.main()
