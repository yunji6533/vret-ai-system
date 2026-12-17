import struct
import unittest

from src.vret.adapters.page_parser import (
    _has_explicit_sud, parse_simple_sud, parse_decimal_sud, parse_self_corrected_sud,
)
from src.vret.adapters.stt_correction import format_spoken_scores
from src.vret.api.voice import _grounded_preview_correction, _has_voice_energy, _present_preview
from src.vret.domain.progression import (
    composite_increase_pct, progression_action, progression_eligible,
    progression_raw_score, progression_score,
)
from src.vret.domain.survey import reconcile_post_reactions


class VoiceTests(unittest.TestCase):
    def test_acknowledgements_with_fillers(self):
        for text in ("네", "음 네", "어 네", "어, 네.", "지금은 네", "음 네요",
                     "네, 네", "응 네", "아 네", "네 네"):
            with self.subTest(text=text):
                self.assertIsNone(parse_simple_sud(text))
                self.assertFalse(_has_explicit_sud(text))

    def test_explicit_four_is_still_a_score(self):
        for text in ("네 점", "어, 네 쩜", "네 점이요", "4", "넷", "사 점"):
            with self.subTest(text=text):
                self.assertEqual(parse_simple_sud(text), 4)
                self.assertTrue(_has_explicit_sud(text))
        self.assertEqual(parse_self_corrected_sud("3점 아니 네 점"), 4)
        self.assertTrue(_has_explicit_sud("아 네 점이요"))

    def test_spoken_score_and_acknowledgement(self):
        self.assertIsNone(parse_simple_sud("네"))
        self.assertEqual(parse_simple_sud("칠 점"), 7)
        self.assertEqual(format_spoken_scores("칠 점"), "7점")
        self.assertIsNone(parse_simple_sud("3점에서 5점"))

    def test_decimal_and_correction(self):
        self.assertEqual(parse_decimal_sud("4.5점"), 4)
        self.assertEqual(parse_decimal_sud("4.6점"), 5)
        self.assertEqual(parse_self_corrected_sud("3점 아니 7점"), 7)

    def test_partial_text_cannot_invent_a_tail(self):
        self.assertEqual(_present_preview("", "지금 조금 답", ""), "지금 조금 ")
        self.assertFalse(_grounded_preview_correction("지금", "지금 조금 답답해요"))
        self.assertTrue(_grounded_preview_correction("조금답답해요", "조금 답답해요."))

    def test_quiet_audio(self):
        self.assertFalse(_has_voice_energy(bytes(100)))
        self.assertTrue(_has_voice_energy(struct.pack("<hh", 200, -200)))


class ProgressionTests(unittest.TestCase):
    def test_follow_up_recovers_only_new_items(self):
        labels = {"A": "항목 가", "B": "항목 나"}
        result = reconcile_post_reactions(["항목 가"], ["A", "B", "B"], labels)
        self.assertEqual(result, (["항목 가", "항목 나"], ["항목 나"], ["항목 가"]))
        with self.assertRaises(ValueError):
            reconcile_post_reactions([], ["Z"], labels)

    def test_raw_score_before_rounding(self):
        self.assertEqual(progression_raw_score(4, 1), 2.714)
        self.assertEqual(progression_score(4, 1), 3)
        self.assertIsNone(progression_score(True, 2))

    def test_exact_increase_boundary(self):
        self.assertTrue(progression_eligible(3.6, 49.99))
        self.assertFalse(progression_eligible(3.6, 50))
        self.assertEqual(composite_increase_pct(4, 3), 0)

    def test_same_spoken_reply_with_different_pre_survey_scores(self):
        # 같은 사후 발화라도 사전 점수가 다르면 상승률이 달라진다.
        reply = parse_self_corrected_sud("3점 아니 네 점")
        after = progression_raw_score(reply, 2)
        self.assertEqual(after, 3.428)
        for pre, expected_pct, expected_action in [(4, 26.3, "advance"), (3, 54.8, "retry")]:
            with self.subTest(pre=pre):
                before = progression_raw_score(pre, 1)
                change = composite_increase_pct(before, after)
                self.assertAlmostEqual(change, expected_pct, places=1)
                eligible = progression_eligible(after, change)
                self.assertEqual(progression_action(eligible, True), expected_action)
        self.assertIsNone(progression_raw_score(parse_simple_sud("네"), 2))

    def test_unmeasurable_does_not_advance(self):
        self.assertEqual(progression_action(True, False), "retry")
        self.assertIsNone(progression_eligible(float("nan"), 1))
        self.assertIsNone(composite_increase_pct(0, 2))
