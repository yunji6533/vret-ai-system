# VR 공포증 노출 훈련 시스템

**더픽트 기업부설연구소 · AI 개발 인턴 · 팀 프로젝트**
Python · Whisper · FastAPI · Socket.IO · JavaScript

폐쇄공포와 의료기기 공포를 다루는 VR 콘텐츠에서 사전·사후 응답을 비교해 다음 단계로 진행할지 결정하는 기능을 개발했습니다. **논문 5편을 검토해 단계 판정 규칙을 설계하고, 음성 설문과 후속 질문의 응답 처리까지 구현했습니다.** Unreal 세션 연동은 팀과 함께 진행했습니다.

## 음성에서 단계 판정까지

| 제가 맡은 문제 | 구현 |
|---|---|
| 발화 도중 보정 결과가 늦게 도착하면 화면이 이전 문장으로 돌아감 | [서버에서 확정 구간 추적](src/vret/api/voice.py) · [화면에 최신 문장 유지](frontend/src/backend/voice.js) |
| “네”와 “네 점”, “3점 아니 7점”을 구분해야 함 | [한국어 점수 해석](src/vret/adapters/page_parser.py) · [전사 보정](src/vret/adapters/stt_correction.py) |
| 질문봇이 설문에서 고른 증상을 다시 언급하거나 누락한 증상을 찾아냄 | [문항과 응답 대조](src/survey_parser.py) · [중복 제거와 누락 복구](src/vret/domain/survey.py) |
| 반올림에 따라 단계 경계의 결과가 달라짐 | [표시용 점수와 판정용 점수 분리](src/vret/domain/progression.py) |

## 판정 기준을 코드로 옮긴 과정

주관적 불편감(SUD)과 증상 수를 함께 반영하고, 사후 점수가 경계 구간에 있을 때 사전 대비 변화율을 비교했습니다. [경계값 테스트](tests/test_flow.py)에서는 측정값이 없거나 유효하지 않은 상태에서 다음 단계로 넘어가지 않는지 확인합니다.

공개 코드에는 제가 작성한 6차 판정 규칙과 독립 실행 가능한 음성 처리 모듈을 담았습니다. 개발 단계에서 사용한 규칙이며 임상용 평가 척도와는 구분됩니다.

## 검증

한국어 문장 24개에서 **점수를 명시했는지 구분하는 정확도**가 75%에서 100%로 개선됐습니다. 인턴 프로젝트에서 같은 문장으로 변경 전후를 비교한 결과입니다.

Python 3.11 이상과 Node.js 22 이상에서 실행합니다.

```sh
python -m unittest discover -s tests -v
node --test frontend/src/backend/voice.test.js
```
