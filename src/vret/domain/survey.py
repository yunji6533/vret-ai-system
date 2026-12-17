"""설문 척도와 질문봇의 중복 응답을 정리한다."""
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation, ROUND_HALF_DOWN


def round_sud_half_down(value: int | float | Decimal | str) -> int | None:
    """1~10 척도 소수를 반내림해 저장용 정수로 만든다."""
    if isinstance(value, bool):
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not number.is_finite() or not 1 <= number <= 10:
        return None
    return int(number.quantize(Decimal("1"), rounding=ROUND_HALF_DOWN))


def reconcile_post_reactions(
    selected_labels: Iterable[str], mentioned_codes: Iterable[str], allowed: dict[str, str]
) -> tuple[list[str], list[str], list[str]]:
    """질문봇에서 확인된 기존 증상을 사후 선택 결과에 합친다.

    반환값은 (최종 선택, 새로 복구된 선택, 기존 선택과 중복된 선택)이다.
    질문봇 점수 계산과는 분리해 같은 증상이 두 번 반영되지 않게 한다.
    """
    selected = list(dict.fromkeys(selected_labels))
    invalid = set(selected) - {*allowed.values(), "별다른 반응 없음"}
    if invalid:
        raise ValueError(f"허용되지 않은 선택형 증상: {sorted(invalid)}")

    recovered: list[str] = []
    duplicated: list[str] = []
    for code in dict.fromkeys(mentioned_codes):
        if code not in allowed:
            raise ValueError(f"허용되지 않은 증상 코드: {code}")
        label = allowed[code]
        if label in selected:
            duplicated.append(label)
        else:
            recovered.append(label)
            selected.append(label)

    if recovered and "별다른 반응 없음" in selected:
        selected.remove("별다른 반응 없음")
    return selected, recovered, duplicated
