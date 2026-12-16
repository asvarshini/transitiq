import { useEffect, useRef, useState } from 'react';
import { Bot, RotateCcw, Send, Square, User as UserIcon, Volume2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useSettings } from '../context/SettingsContext';
import { useToast } from '../context/ToastContext';
import RouteCard from '../components/RouteCard';
import RouteDetailModal from '../components/RouteDetailModal';
import VoiceButton from '../components/VoiceButton';
import { speakText, stopSpeaking } from '../voice';

function TypingDots() {
  return (
    <span className="typing" aria-hidden="true">
      <span /><span /><span />
    </span>
  );
}

export default function AssistantPage() {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const { toast } = useToast();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [thinking, setThinking] = useState(false);
  const [context, setContext] = useState({});
  const [detailRoute, setDetailRoute] = useState(null);
  const [speakingIndex, setSpeakingIndex] = useState(null);
  const endRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    setMessages((prev) =>
      prev.length
        ? prev
        : [{ id: 'welcome', role: 'assistant', text: t('chat.welcome'), routes: [], provider: null }],
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [t]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: settings.reducedMotion ? 'auto' : 'smooth', block: 'end' });
  }, [messages, thinking, settings.reducedMotion]);

  useEffect(() => () => stopSpeaking(), []);

  const sendMessage = async (textOverride) => {
    const text = (textOverride ?? input).trim();
    if (!text || thinking) return;
    setInput('');
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', text }]);
    setThinking(true);
    try {
      const res = await api.assistant.chat({ message: text, language: settings.language, context });
      setContext(res.context || {});
      const msg = {
        id: `a-${Date.now()}`,
        role: 'assistant',
        text: res.reply,
        routes: res.routes || [],
        provider: res.provider,
      };
      setMessages((prev) => [...prev, msg]);
      if (settings.voiceOutput && res.reply) {
        const ok = speakText(res.reply, settings.language);
        if (!ok) toast(t('general.voiceError'), 'info');
      }
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        {
          id: `e-${Date.now()}`,
          role: 'assistant',
          text: e.status === 429 ? t('general.rateLimited') : t('chat.error'),
          routes: [],
          error: true,
        },
      ]);
    } finally {
      setThinking(false);
      inputRef.current?.focus();
    }
  };

  const speakMessage = (msg, idx) => {
    if (speakingIndex === idx) {
      stopSpeaking();
      setSpeakingIndex(null);
      return;
    }
    const ok = speakText(msg.text, settings.language, { onEnd: () => setSpeakingIndex(null) });
    if (ok) setSpeakingIndex(idx);
    else toast(t('general.voiceUnsupported'), 'info');
  };

  const reset = () => {
    stopSpeaking();
    setContext({});
    setMessages([{ id: 'welcome', role: 'assistant', text: t('chat.welcome'), routes: [], provider: null }]);
  };

  const suggestions = [t('chat.s1'), t('chat.s2'), t('chat.s3')];

  return (
    <div className="page narrow-page">
      <div className="page-head">
        <div>
          <h1><Bot size={26} aria-hidden="true" /> {t('chat.title')}</h1>
          <p className="section-sub">{t('chat.subtitle')}</p>
        </div>
        <button type="button" className="btn btn-small btn-ghost" onClick={reset}>
          <RotateCcw size={15} aria-hidden="true" /> {t('chat.clear')}
        </button>
      </div>

      <section className="chat-shell card" aria-label={t('chat.title')}>
        <div className="chat-messages" aria-live="polite">
          {messages.map((msg, idx) => (
            <div key={msg.id} className={`chat-row ${msg.role}`}>
              <span className="chat-avatar" aria-hidden="true">
                {msg.role === 'user' ? <UserIcon size={16} /> : <Bot size={16} />}
              </span>
              <div className="chat-bubble-wrap">
                <div className={`chat-bubble ${msg.error ? 'error' : ''}`}>
                  <div className="chat-meta">
                    <strong>{msg.role === 'user' ? t('chat.you') : t('chat.assistant')}</strong>
                    {msg.role === 'assistant' && msg.provider && (
                      <span className="chip subtle tiny-chip">{msg.provider === 'llm' ? t('chat.llmTag') : t('chat.ruleBased')}</span>
                    )}
                  </div>
                  <p className="chat-text">{msg.text}</p>
                  {msg.role === 'assistant' && !msg.error && (
                    <div className="chat-tools">
                      <button
                        type="button"
                        className="icon-btn small"
                        onClick={() => speakMessage(msg, idx)}
                        aria-label={speakingIndex === idx ? t('route.stop') : t('route.speak')}
                        title={speakingIndex === idx ? t('route.stop') : t('route.speak')}
                      >
                        {speakingIndex === idx ? <Square size={14} aria-hidden="true" /> : <Volume2 size={15} aria-hidden="true" />}
                      </button>
                    </div>
                  )}
                </div>
                {msg.routes?.length > 0 && (
                  <div className="chat-routes">
                    {msg.routes.map((route, rIdx) => (
                      <RouteCard
                        key={route.id}
                        route={{ ...route, optionIndex: rIdx + 1 }}
                        compact
                        compareEnabled={false}
                        onDetails={setDetailRoute}
                        onSelect={(r) => setDetailRoute(r)}
                      />
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {thinking && (
            <div className="chat-row assistant">
              <span className="chat-avatar" aria-hidden="true"><Bot size={16} /></span>
              <div className="chat-bubble typing-bubble" role="status" aria-label={t('chat.thinking')}>
                <TypingDots /> <span className="muted small">{t('chat.thinking')}…</span>
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        <div className="chat-suggestions">
          <span className="muted small">{t('chat.suggestions')}:</span>
          {suggestions.map((s) => (
            <button key={s} type="button" className="chip chip-btn" onClick={() => sendMessage(s)} disabled={thinking}>
              {s}
            </button>
          ))}
        </div>

        <form
          className="chat-input-row"
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
        >
          <label htmlFor="chat-input" className="sr-only">{t('chat.placeholder')}</label>
          <input
            id="chat-input"
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t('chat.placeholder')}
            maxLength={1000}
            autoComplete="off"
          />
          <VoiceButton onTranscript={(text) => sendMessage(text)} label={t('chat.voiceInput')} />
          <button type="submit" className="btn btn-primary" disabled={thinking || !input.trim()}>
            <Send size={16} aria-hidden="true" /> {t('chat.send')}
          </button>
        </form>
        <p className="muted small chat-note">{t('chat.dataNote')}</p>
      </section>

      <RouteDetailModal
        open={Boolean(detailRoute)}
        onClose={() => setDetailRoute(null)}
        route={detailRoute}
      />
    </div>
  );
}
