/** 보정된 구간만 이어 표시한다. 원문 이벤트는 이미 표시한 보정문을 덮지 않는다. */
export function voicePreview(previous = {}, partial) {
  const raw = partial.raw_text?.trim() || previous.raw || '';
  const source = partial.correction_source?.trim() || raw;
  const corrected = partial.corrected_text?.trim();
  const stable = partial.stable_text?.trim() || '';
  const appendStable = (base, prefix) => {
    const tail = stable.startsWith(prefix) ? stable.slice(prefix.length) : '';
    return tail ? base.replace(/[.!?]+$/, '') + tail : base;
  };
  // While correction runs, STT can already have appended another phrase.
  // Display that completed prefix now rather than waiting for silence.
  const matches = raw.startsWith(source);
  const older = previous.source && previous.source !== source
    && previous.source.startsWith(source + ' ');
  if (corrected && partial.correction_status !== 'failed' && !partial.needs_retry
    && matches && !older) return {
      raw, text: appendStable(corrected, source), source, baseText: corrected,
    };
  if (partial.correction_status === 'failed' && partial.raw_text?.trim() && matches && !older) {
    return { raw, text: raw, source: raw, baseText: raw };
  }
  if (partial.correction_status === 'pending' && stable && previous.source
    && previous.baseText && stable.startsWith(previous.source)) {
    return { ...previous, raw, text: appendStable(previous.baseText, previous.source) };
  }
  return { ...previous, raw, text: previous.text || '' };
}

/** 보정 실패 시에는 보정 결과 대신 실제 STT 원문을 쓴다. */
export function voiceTranscriptText(transcript) {
  const value = transcript?.correction_status === 'failed'
    ? transcript.raw_text || transcript.text || transcript.corrected_text
    : transcript?.corrected_text || transcript?.text || transcript?.raw_text;
  return typeof value === 'string' ? value.trim() : '';
}

/** 보정 모델이 실패해도 서버가 사용 가능한 STT 문장을 돌려주면 설문 판정에 넘긴다. */
export function usableSurveyTranscript(msg) {
  return msg?.stt_status === 'ok' && !msg.needs_retry
    && Boolean(voiceTranscriptText(msg));
}
