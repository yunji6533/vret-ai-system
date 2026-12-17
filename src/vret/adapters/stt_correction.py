"""녹음 중 점수 표기와 발화 처음·끝의 보정 규칙."""
import re

from .page_parser import parse_decimal_sud, parse_simple_sud


# 모델이 대상 없는 지시어·막연한 평가만 있는 짧은 답도 통과시키는 경우를 막는다.
# 전체 문장이 이 표현들로만 이뤄졌을 때만 적용해 구체적인 증상 진술은 건드리지 않는다.
_VAGUE_ONLY = re.compile(
    r"(?:아|어|음|네|예|그냥|뭐|좀|약간|그|한번|그때|정확히는|잘|"
    r"그거요?|그게|그런거|뭔가|뭐가)*"
    r"(?:그랬(?:어요|지|다니까요)?|이상했(?:어|어요|지)?|"
    r"괜찮았(?:어요|어)?|별로(?:였지|였어요)?|딱히(?:요)?|"
    r"(?:있(?:기는|긴))?있었(?:어요|는데)?|왔(?:어|어요)?|모르겠(?:어요|어)?)"
)
_OPENING_WORD = re.compile(r"(?:아이고|아니|진짜|어|음|아)(?=$|[\s,.…])")
_OPENING_SEPARATOR = re.compile(r"[\s,.…]*")
_SCORE_QUESTION = re.compile(r"몇\s*점|점수|1\s*에서\s*10|1\s*~\s*10")
_SCORE_REPLY_END = re.compile(r"(?<!\d)(?:10|[1-9])\s*점(?:이요|이에요|예요|요)?\?+\s*$")
_SCORE_MENTION = re.compile(r"(?<![가-힣0-9])(?:[가-힣]+|10|[0-9])\s*(?:점|쩜)")
_DECIMAL_DIGITS = re.compile(r"(?<!\d)(?:10|[0-9])\s*\.\s*[0-9]+(?:점|쩜)?")


def _obviously_vague(text: str) -> bool:
    return bool(_VAGUE_ONLY.fullmatch(re.sub(r"[\s.,!?…]+", "", text)))


def _opening(text: str) -> tuple[list[str], int]:
    words: list[str] = []
    pos = len(text) - len(text.lstrip())
    while match := _OPENING_WORD.match(text, pos):
        words.append(match.group())
        pos = _OPENING_SEPARATOR.match(text, match.end()).end()
    return words, pos


def _preserve_opening(original: str, corrected: str) -> str:
    original_words, original_end = _opening(original)
    corrected_words, corrected_end = _opening(corrected)
    if original_words == corrected_words:
        return corrected
    remainder = corrected[corrected_end:].lstrip()
    if not remainder:
        return original.strip()
    prefix = re.sub(r"\.{2,}", "...", original[:original_end].strip())
    return f"{prefix} {remainder}".strip()


def _preserve_spoken_ending(original: str, corrected: str) -> str:
    """Gemma가 원문의 마지막 말에 존댓말 '요'만 덧붙이면 되돌린다."""
    spoken = re.search(r"([^\s.!?…]+)[.!?…]*$", original.strip())
    written = re.search(r"([^\s.!?…]+)[.!?…]*$", corrected)
    if spoken and written and written.group(1) == spoken.group(1) + "요":
        return corrected[:written.start(1)] + spoken.group(1) + corrected[written.end(1):]
    return corrected


def _score_reply_punctuation(question: str, corrected: str) -> str:
    # STT/LLM이 짧은 점수 답변 끝에 붙인 물음표는 질문 의도로 해석하지 않는다.
    if _SCORE_QUESTION.search(question) and _SCORE_REPLY_END.search(corrected):
        return re.sub(r"\?+\s*$", ".", corrected)
    return corrected


def _score_mentions(text: str) -> list[int | None]:
    return [parse_simple_sud(match.group()) for match in _SCORE_MENTION.finditer(text)]


def format_spoken_scores(text: str) -> str:
    """명확한 한글 점수만 숫자로 표기하고 정정 문장은 유지한다."""
    def replace(match: re.Match[str]) -> str:
        score = parse_simple_sud(match.group())
        return f"{score}점" if score is not None else match.group()

    return _SCORE_MENTION.sub(replace, text)


def _format_ambiguous_decimal(text: str) -> str:
    """첫 답변에서 STT가 만든 숫자 소수는 정수 점수로 표시한다."""
    score = parse_decimal_sud(text)
    if score is None or not _DECIMAL_DIGITS.search(text):
        return text
    formatted = _DECIMAL_DIGITS.sub(f"{score}점", text, count=1)
    return re.sub(r"(?<=점)요(?=$|[.!?])", "이요", formatted)
