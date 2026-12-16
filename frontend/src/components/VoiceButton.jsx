import { useEffect, useRef, useState } from 'react';
import { Mic, MicOff } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useSettings } from '../context/SettingsContext';
import { useToast } from '../context/ToastContext';
import { createRecognizer, isRecognitionSupported } from '../voice';

export default function VoiceButton({ onTranscript, label, className = '' }) {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const { toast } = useToast();
  const [listening, setListening] = useState(false);
  const recRef = useRef(null);
  const supported = isRecognitionSupported();

  useEffect(() => () => {
    try {
      recRef.current?.stop();
    } catch {
      /* ignore */
    }
  }, []);

  const toggle = () => {
    if (!supported) {
      toast(t('general.voiceUnsupported'), 'info', 4500);
      return;
    }
    if (listening) {
      try {
        recRef.current?.stop();
      } catch {
        /* ignore */
      }
      return;
    }
    const rec = createRecognizer(settings.language, {
      onResult: (text) => {
        if (onTranscript) onTranscript(text);
      },
      onError: (err) => {
        if (err === 'not-allowed' || err === 'service-not-allowed') {
          toast(t('general.micDenied'), 'error');
        } else if (err === 'no-speech' || err === 'aborted') {
          /* user was silent or stopped: no error needed */
        } else if (err === 'language-not-supported') {
          toast(t('general.voiceLangUnsupported'), 'info', 4500);
        } else {
          toast(t('general.voiceError'), 'error');
        }
      },
      onEnd: () => {
        setListening(false);
        recRef.current = null;
      },
    });
    if (!rec) return;
    recRef.current = rec;
    setListening(true);
    try {
      rec.start();
    } catch {
      setListening(false);
      recRef.current = null;
    }
  };

  const text = label || t('general.voiceInput');
  return (
    <button
      type="button"
      className={`icon-btn voice-btn ${listening ? 'listening' : ''} ${className}`}
      onClick={toggle}
      aria-pressed={listening}
      aria-label={text}
      title={supported ? text : t('general.voiceUnsupported')}
    >
      {listening ? <MicOff size={18} aria-hidden="true" /> : <Mic size={18} aria-hidden="true" />}
    </button>
  );
}
