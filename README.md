# VR 공포증 노출 훈련 | 음성 설문과 단계 판정

**더픽트 기업부설연구소 · AI 개발 인턴 · 팀 프로젝트**<br>
Python · FastAPI · WebSocket · faster-whisper · Gemma · BGE-M3 · JavaScript

VR 체험 중 사용자가 “네”라고 답했습니다. 이 말을 4점으로 저장하면 체험 전후의 불편감 변화가 달라집니다. **말한 숫자를 확인할 수 있을 때만 점수로 해석하고, 확인되지 않은 값은 다음 단계로 넘기지 않도록 했습니다.**

![“네”는 점수를 확정하지 않고 “네 점”은 숫자 4로 해석](docs/voice.svg)

## 담당 범위

폐쇄공포와 의료기기 공포를 다루는 VR 콘텐츠에서 참고 논문 5편을 검토하고, 주관적 불편감(SUD)과 증상 수를 반영한 단계 판정 규칙을 설계했습니다. STT 보정, 질문봇의 증상 대조, 설문 화면을 구현했고 Unreal 세션 연동은 팀과 공동 개발했습니다.

| 제가 맡은 문제 | 구현 |
|---|---|
| 발화 도중 보정 결과가 늦게 도착하면 화면이 이전 문장으로 돌아감 | [서버에서 확정 구간 추적](src/vret/api/voice.py) · [화면에 최신 문장 유지](frontend/src/backend/voice.js) |
| “네”와 “네 점”, “3점 아니 7점”을 구분해야 함 | [한국어 점수 해석](src/vret/adapters/page_parser.py) · [전사 보정](src/vret/adapters/stt_correction.py) |
| 질문봇이 설문에서 고른 증상을 다시 언급하거나 누락한 증상을 찾아냄 | [문항과 응답 대조](src/survey_parser.py) · [중복 제거와 누락 복구](src/vret/domain/survey.py) |
| 반올림에 따라 단계 경계의 결과가 달라짐 | [표시용 점수와 판정용 점수 분리](src/vret/domain/progression.py) |

## 서비스 구조와 담당 모듈

```mermaid
flowchart LR
    A["Unreal · 세션 공동 개발"] -->|WebSocket| B["FastAPI 세션 관리"]
    B --> C["음성 전사"]
    C --> D["한국어 보정과 점수 해석"]
    D -->|불명확| E["질문봇 재확인"]
    E --> F["기존·추가 증상 대조"]
    D -->|점수 확인| G["사전·사후 응답 비교"]
    F --> G
    G --> H["단계 판정"]
    H --> B
```

### 음성 처리 중 Unreal 연결이 끊기면

제가 맡은 음성 처리와 설문 판정 결과를 Unreal에 전달하는 부분은 팀과 공동 개발했습니다. 전사에는 시간이 걸려서 녹음을 보낸 연결과 결과를 받을 연결이 달라질 수 있었습니다. 팀과 함께 설문 이벤트를 세션 단위로 묶고, 중복 수신과 재접속을 구분해 처리했습니다.

| 연결이 끊긴 시점 | 서버 동작 |
|---|---|
| 녹음하는 중 | 전송이 끝나지 않은 음성 버퍼를 비워 다음 답변과 분리 |
| 전사하는 중 | 제출된 설문 처리를 마치고 결과를 저장한 뒤 재접속한 세션으로 전달 |
| 같은 이벤트가 다시 도착 | 이미 처리한 순번이면 중복 반영 방지 |

위 표는 인턴 프로젝트의 세션 처리 방식입니다. 공개 코드에서는 음성 판정과 화면 갱신을 독립적으로 실행할 수 있습니다.

**회귀 테스트** · “네”에 점수 단위가 있을 때만 4점으로 해석합니다. “어, 네.”와 “네, 네”는 보류하고 “네 점”과 “3점 아니 네 점”은 4점으로 판정합니다. [입력별 기대 결과](tests/test_flow.py)

## 발화가 끝나기 전에 보여줄 수 있는 문장

음성 인식과 문장 보정은 서로 다른 시점에 끝납니다. 사용자가 말을 이어가면 이전 문장에 대한 보정 결과가 더 늦게 도착할 수 있습니다.

1. 서버의 `_stable_prefix`가 앞뒤 전사에서 일치하는 완성 단어를 찾습니다.
2. 화면의 `voicePreview`가 이미 표시한 문장보다 오래된 보정 결과를 걸러냅니다.
3. 보정이 실패하면 `voiceTranscriptText`가 원문으로 복구합니다. 재질문 표시가 남아 있으면 설문에 넘기지 않습니다.

[화면 테스트 3개](frontend/src/backend/voice.test.js)에서 지연된 응답, 원문 복구, 확정된 뒷부분 추가를 확인할 수 있습니다.

## 점수와 단계 판정을 분리한 이유

화면에는 반올림한 점수를 표시하지만 단계 판정에는 반올림 전 값을 사용합니다. 아래 공개 버전에서는 사후 복합점수가 3.6일 때 상승률 49.99%와 50%의 결과가 갈립니다. 측정할 수 없는 경우에는 진행을 보류합니다.

저장소 루트에서 Python으로 실행할 수 있습니다.

```python
from src.vret.adapters.page_parser import parse_simple_sud, parse_self_corrected_sud
from src.vret.domain.progression import progression_raw_score, progression_eligible

print(parse_simple_sud("네"), parse_simple_sud("네 점"))
print(parse_self_corrected_sud("3점 아니 7점"))
print(progression_raw_score(4, 1))
print(progression_eligible(3.6, 49.99), progression_eligible(3.6, 50))
```

```text
None 4
7
2.714
True False
```

## 검증

- **인턴 프로젝트**에서 자체 한국어 문장 24개로 점수 명시 여부를 평가했습니다. 같은 문장에서 정답 수가 18개에서 24개로 늘었습니다. **75% → 100%**는 텍스트 판정 결과입니다.
- **공개 코드**에는 제가 구현한 6차 판정 규칙과 [경계값 테스트](tests/test_flow.py), [문항 누락·중복 검사](tests/test_survey.py)를 담았습니다. 개발용 규칙이며 임상 평가용 척도로 사용할 수 없습니다.

Python 3.11 이상과 Node.js 22 이상에서 외부 모델 연결 없이 실행합니다.

```sh
python -m unittest discover -s tests -v
node --test frontend/src/backend/voice.test.js
```
