"""실시간 음성 입력의 미리보기 안정화와 무음 검사."""
import re
import struct
from difflib import SequenceMatcher


VOICE_RMS_MIN = 160


def _stable_prefix(previous: str, current: str) -> str:
    """두 미리보기에서 일치한 완성 단어만 표시한다. 최종 전사에는 영향을 주지 않는다."""
    if not previous:
        # 첫 인식부터 끝난 단어는 표시한다. 마지막 단어는 이어 말할 때 바뀔 수 있다.
        words = re.findall(r"\S+\s*", current)
        return "".join(words[:-1]) if len(words) > 1 else ""
    if previous and previous == current:
        return current
    stable = ""
    for before, after in zip(
        re.findall(r"\S+\s*", previous), re.findall(r"\S+\s*", current), strict=False,
    ):
        if before.rstrip() != after.rstrip() or not after[-1].isspace():
            break
        stable += after
    return stable


def _present_preview(previous: str, current: str, stable: str) -> str:
    """녹음 중에는 확인된 단어만 뒤에 붙인다. 충돌한 인식은 최종 결과에서 정정한다."""
    agreed = _stable_prefix(previous, current)
    return agreed if agreed.startswith(stable) else stable


def _grounded_preview_correction(raw: str, corrected: str) -> bool:
    """녹음 중에는 아직 말하지 않은 단어·문장 끝을 모델이 완성하지 못하게 한다."""
    if ("".join(char for char in raw if char.isalnum())
            == "".join(char for char in corrected if char.isalnum())):
        return True  # 띄어쓰기·문장부호만 고친 경우
    original_words = raw.rstrip(".!?…").split()
    corrected_words = corrected.rstrip(".!?…").split()
    return bool(
        original_words and corrected_words
        and len(corrected_words) <= len(original_words)
        and sum(char.isalnum() for char in corrected)
        <= sum(char.isalnum() for char in raw) + 2
        and SequenceMatcher(None, original_words[-1], corrected_words[-1]).ratio() >= 0.5
    )


def _has_voice_energy(data: bytes) -> bool:
    samples = len(data) // 2
    if not samples:
        return False
    energy = sum(value * value for (value,) in struct.iter_unpack("<h", data[:samples * 2]))
    return energy >= VOICE_RMS_MIN * VOICE_RMS_MIN * samples


def _valid_sud(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 10
