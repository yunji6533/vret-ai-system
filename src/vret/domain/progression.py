"""개발용 PRE/POST 복합점수 판정. 임상적으로 검증된 척도/경계값이 아니다."""

import math

SUD_WEIGHT = 0.5
SYMPTOM_WEIGHT = 0.714  # 5/7을 소수 셋째 자리로 고정. 증상 최대 4.998점.
SYMPTOM_LIMIT = 7
ADVANCE_MAX = 3.0
CONDITIONAL_MAX = 4.0
INCREASE_MAX_PCT = 50.0
CRITERION = "pre_post_sud_symptoms_increase_v6"


def progression_raw_score(sud: object, symptom_count: object) -> float | None:
    if type(sud) is not int or not 1 <= sud <= 10:
        return None
    if type(symptom_count) is not int or not 0 <= symptom_count <= SYMPTOM_LIMIT:
        return None
    return round(sud * SUD_WEIGHT + symptom_count * SYMPTOM_WEIGHT, 3)


def progression_score(sud: object, symptom_count: object) -> int | None:
    raw_score = progression_raw_score(sud, symptom_count)
    return None if raw_score is None else math.floor(raw_score + 0.5)


def composite_increase_pct(pre_raw: object, post_raw: object) -> float | None:
    """PRE 대비 상승률(하락/동일은 0). 판정 경계 보존을 위해 반올림하지 않는다."""
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for value in (pre_raw, post_raw)
    ):
        return None
    if pre_raw <= 0 or post_raw < 0:
        return None
    return max(0.0, (post_raw - pre_raw) / pre_raw * 100)


def progression_eligible(
    post_raw: object,
    increase_pct: object,
) -> bool | None:
    if (
        isinstance(post_raw, bool)
        or not isinstance(post_raw, (int, float))
        or not math.isfinite(post_raw)
        or not 0.5 <= post_raw <= 10
    ):
        return None
    if post_raw <= ADVANCE_MAX:
        return True
    if post_raw > CONDITIONAL_MAX:
        return False
    if (
        isinstance(increase_pct, bool)
        or not isinstance(increase_pct, (int, float))
        or not math.isfinite(increase_pct)
        or increase_pct < 0
    ):
        return None
    return increase_pct < INCREASE_MAX_PCT


def progression_action(eligible: object, measurable: bool) -> str:
    """오프라인 테스트/원격 응답 검증용. 실제 등급은 온톨로지가 반환한다."""
    if measurable is not True or type(eligible) is not bool:
        return "retry"
    return "advance" if eligible else "retry"
