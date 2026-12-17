"""한국어 점수 표현, 범위, 정정 발화 처리."""
import re

from ..domain.survey import round_sud_half_down


_SPOKEN_SUD = {
    "일": 1, "하나": 1, "한": 1,
    "이": 2, "둘": 2, "두": 2,
    "삼": 3, "셋": 3, "세": 3,
    "사": 4, "넷": 4, "네": 4,
    "오": 5, "다섯": 5,
    "육": 6, "여섯": 6,
    "칠": 7, "일곱": 7,
    "팔": 8, "여덟": 8,
    "구": 9, "아홉": 9,
    "십": 10, "열": 10,
}
_SUD_TOKEN = "|".join(sorted(map(re.escape, _SPOKEN_SUD), key=len, reverse=True))
_SPOKEN_DIGIT = {word: digit for word, digit in _SPOKEN_SUD.items() if digit < 10}
_SPOKEN_DIGIT.update({"영": 0, "공": 0})
_DIGIT_TOKEN = "|".join(sorted(map(re.escape, _SPOKEN_DIGIT), key=len, reverse=True))
_SIMPLE_SUD = re.compile(
    r"^\s*(?:음+|어+)?[\s,.…]*"
    r"(?:(?:지금은|현재는|저는|(?:제\s*)?점수는|불편함은)\s*)?"
    r"(?:(?:10|십|열)\s*점\s*만점에\s*)?"
    rf"(?:한\s+)?(?P<value>10|[1-9]|{_SUD_TOKEN})\s*"
    r"(?P<unit>점|쩜)?\s*(?:정도|정두|쯤)?\s*"
    r"(?:이요|이여|요|여|입니다|이에요|예요|이었어요|였어요|이었는데요|였는데요|인데요|"
    r"같아요|(?:인|일)\s*(?:것|거)\s*같아요|"
    r"될\s*것\s*같아요|되는\s*것\s*같아요)?[.!~…?]*\s*$"
)
_SUD_RANGE = re.compile(
    r"(?:한\s*두|두\s*세|서너|세\s*네|네\s*다섯|대여섯|예닐곱|"
    r"이\s*삼|삼\s*사|사\s*오|오\s*륙|육\s*칠|칠\s*팔|팔\s*구)\s*점|"
    r"(?<!\d)(?:10|[1-9])\s*(?:~|-|에서|부터)\s*(?:10|[1-9])(?!\d)"
)
_EXPLICIT_SUD = re.compile(
    rf"(?<![가-힣])(?!네(?!\s*[점쩜]))(?:{_SUD_TOKEN})(?=\s*(?:점|쩜|정도|쯤|으로|로|을|를|에|"
    r"이요|요|입니다|이에요|이었|였|$))"
)
_SUD_ACKNOWLEDGEMENT = re.compile(r"\s*(?:네|예|응|아니요|아뇨)[.!~…]*\s*")
_DECIMAL_SUD = re.compile(
    r"^\s*(?:음+|어+)?[\s,.…]*"
    r"(?:(?:지금은|현재는|저는|(?:제\s*)?점수는|불편함은)\s*)?"
    rf"(?:한\s+)?(?P<whole>10|[0-9]|{_SUD_TOKEN})\s*(?:\.|점|쩜)\s*"
    rf"(?P<fraction>[0-9]+|{_DIGIT_TOKEN})\s*(?P<unit>점|쩜)?\s*"
    r"(?:정도|정두|쯤)?\s*(?:이요|이여|요|여|입니다|이에요|예요|였어요|같아요)?"
    r"[.!~…?]*\s*$"
)
_SCORE_MENTION = re.compile(
    rf"(?<![가-힣0-9])(?:10|[0-9]|{_SUD_TOKEN})\s*(?:점|쩜)"
)
_SCORE_CORRECTION = re.compile(r"(?:^|[\s,.…])(?:아니(?:고|요|다)?|말고)(?=[\s,.…]|$)")
def parse_simple_sud(text: str) -> int | None:
    """Accept a single stated 1–10 score, including Korean STT number words."""
    if _SUD_ACKNOWLEDGEMENT.fullmatch(text):
        return None
    if _SUD_RANGE.search(text):
        return None
    if text.rstrip().endswith("?") and not re.search(r"(?:정도|정두|쯤)\?\s*$", text):
        return None
    match = _SIMPLE_SUD.fullmatch(text)
    if not match:
        return None
    value = match.group("value")
    # '어, 네'처럼 앞말이 붙은 맞장구도 점수 단위가 없으면 확정하지 않는다.
    if value == "네" and match.group("unit") is None:
        return None
    return int(value) if value.isascii() and value.isdigit() else _SPOKEN_SUD[value]


def parse_decimal_sud(text: str) -> int | None:
    """명확한 숫자·한글 소수 점수를 반내림한다."""
    if _SUD_RANGE.search(text):
        return None
    match = _DECIMAL_SUD.fullmatch(text)
    if match is None:
        return None
    whole, fraction = match.group("whole", "fraction")
    # `칠점이요`의 `이요`는 보통 종결어미다. 소수 7.2는 `7.2`나 `칠점이점`처럼 명시해야 한다.
    if fraction == "이" and match.group("unit") is None:
        return None
    whole_value = int(whole) if whole.isascii() and whole.isdigit() else _SPOKEN_SUD[whole]
    fraction_value = (
        fraction if fraction.isascii() and fraction.isdigit()
        else str(_SPOKEN_DIGIT[fraction])
    )
    return round_sud_half_down(f"{whole_value}.{fraction_value}")


def format_spoken_decimal_sud(text: str) -> str | None:
    """숫자가 뒤따르는 '점/쩜'만 소수점으로 표기한다."""
    match = _DECIMAL_SUD.fullmatch(text)
    if match is None or parse_decimal_sud(text) is None:
        return None
    whole, fraction = match.group("whole", "fraction")
    whole_value = int(whole) if whole.isascii() and whole.isdigit() else _SPOKEN_SUD[whole]
    fraction_value = (
        fraction if fraction.isascii() and fraction.isdigit()
        else str(_SPOKEN_DIGIT[fraction])
    )
    end = match.end("unit") if match.group("unit") else match.end("fraction")
    unit = "점" if match.group("unit") else ""
    return f"{text[:match.start('whole')]}{whole_value}.{fraction_value}{unit}{text[end:]}"


def parse_self_corrected_sud(text: str) -> int | None:
    """Use the final explicitly corrected score, leaving ranges and unclear replies to the LLM."""
    if _SUD_RANGE.search(text):
        return None
    matches = list(_SCORE_MENTION.finditer(text))
    if len(matches) != 2:
        return None
    first, last = matches
    if not _SCORE_CORRECTION.search(text[first.end():last.start()]):
        return None
    if parse_simple_sud(first.group()) is None:
        return None
    final = text[last.start():]
    return parse_simple_sud(final) or parse_decimal_sud(final)


def _has_explicit_sud(text: str) -> bool:
    if _SUD_ACKNOWLEDGEMENT.fullmatch(text):
        return False
    simple = _SIMPLE_SUD.fullmatch(text)
    if simple:
        return parse_simple_sud(text) is not None
    return bool(re.search(r"(?<!\d)(?:10|[1-9])(?!\d)", text) or _EXPLICIT_SUD.search(text))
