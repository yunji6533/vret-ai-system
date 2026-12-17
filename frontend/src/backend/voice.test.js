import { test } from 'node:test';
import assert from 'node:assert/strict';
import { voicePreview, voiceTranscriptText, usableSurveyTranscript } from './voice.js';

test('지연된 보정으로 더 긴 문장이 지워지지 않는다', () => {
  const current = voicePreview({}, {raw_text: '테스트 문장', corrected_text: '테스트 문장.'});
  const stale = voicePreview(current, {raw_text: '테스트', corrected_text: '테스트.'});
  assert.equal(stale.text, '테스트 문장.');
});

test('보정에 실패해도 인식 원문이 남아 있다', () => {
  const msg = {stt_status: 'ok', correction_status: 'failed', raw_text: '칠 점'};
  assert.equal(voiceTranscriptText(msg), '칠 점');
  assert.ok(usableSurveyTranscript(msg));
  assert.equal(usableSurveyTranscript({...msg, needs_retry: true}), false);
});

test('보정 이후 확정된 구간만 이어 붙인다', () => {
  const msg = {raw_text: '지금 조금', corrected_text: '지금.', correction_source: '지금',
               stable_text: '지금 조금'};
  assert.equal(voicePreview({}, msg).text, '지금 조금');
});
