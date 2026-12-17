import unittest

from src.survey_parser import ParseError, parse_record


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.record = {
            "record_id": "demo", "session_id": "sample", "survey_id": "sample",
            "survey_version": "1", "phobia_type": "sample", "stage": 1,
            "created_at": "2026-01-01T00:00:00Z",
            "responses": [{
                "question_id": "1", "phase": "PRE", "type": "SCALE",
                "question": "점수를 말해주세요.", "transcript": "칠 점",
                "scale": {"min": 0, "max": 10},
            }],
        }

    def parse(self, *scores):
        answers = [{"question_id": "1", "value": value} for value in scores]
        return parse_record(self.record, {"record_id": "demo", "answers": answers})

    def test_score_and_boundaries(self):
        for score in (0, 7, 10):
            self.assertEqual(self.parse(score)["values"]["PRE.Q1.SCALE"], score)

    def test_missing_or_duplicate(self):
        for values in ((), (7, 7)):
            with self.subTest(values=values), self.assertRaises(ParseError):
                self.parse(*values)

    def test_invalid_score(self):
        for value in (-1, 11, True):
            with self.subTest(value=value), self.assertRaises(ParseError):
                self.parse(value)
