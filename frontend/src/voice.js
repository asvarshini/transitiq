import { speechLangFor } from './i18n';

export function getSpeechRecognition() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function isRecognitionSupported() {
  return Boolean(getSpeechRecognition());
}

export function isSpeechSynthesisSupported() {
  return typeof window !== 'undefined' && 'speechSynthesis' in window && typeof window.SpeechSynthesisUtterance !== 'undefined';
}

export function createRecognizer(language, { onResult, onError, onEnd } = {}) {
  const Recognition = getSpeechRecognition();
  if (!Recognition) return null;
  const rec = new Recognition();
  rec.lang = speechLangFor(language);
  rec.interimResults = false;
  rec.maxAlternatives = 1;
  rec.continuous = false;
  rec.onresult = (event) => {
    const text = Array.from(event.results)
      .map((r) => r[0].transcript)
      .join(' ')
      .trim();
    if (text && onResult) onResult(text);
  };
  rec.onerror = (event) => {
    if (onError) onError(event.error || 'unknown');
  };
  rec.onend = () => {
    if (onEnd) onEnd();
  };
  return rec;
}

export function speakText(text, language, { onEnd } = {}) {
  if (!isSpeechSynthesisSupported() || !text) return false;
  try {
    window.speechSynthesis.cancel();
    // Split long text into sentence-sized utterances so browsers do not cut it off.
    const parts = String(text)
      .split(/(?<=[.!?।।])\s+/)
      .filter(Boolean);
    let index = 0;
    const speakNext = () => {
      if (index >= parts.length) {
        if (onEnd) onEnd();
        return;
      }
      const utterance = new window.SpeechSynthesisUtterance(parts[index]);
      index += 1;
      utterance.lang = speechLangFor(language);
      utterance.rate = 0.95;
      utterance.onend = speakNext;
      utterance.onerror = () => {
        if (onEnd) onEnd();
      };
      window.speechSynthesis.speak(utterance);
    };
    speakNext();
    return true;
  } catch {
    return false;
  }
}

export function stopSpeaking() {
  try {
    if (isSpeechSynthesisSupported()) window.speechSynthesis.cancel();
  } catch {
    /* ignore */
  }
}

export function speechAvailableFor(language) {
  if (!isSpeechSynthesisSupported() || typeof window.speechSynthesis.getVoices !== 'function') return false;
  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) return true; // voices may load later
  const lang = speechLangFor(language).toLowerCase();
  const base = lang.split('-')[0];
  return voices.some((v) => (v.lang || '').toLowerCase().startsWith(base));
}
