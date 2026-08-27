import { useState, useRef, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Mic, X, Square } from 'lucide-react';

interface Props {
  onTranscript: (text: string) => void;
  language?: string; // en, hi, mr, hinglish
}

const LANG_MAP: Record<string, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  mr: 'mr-IN',
  hinglish: 'hi-IN', // Hinglish works best with Hindi recognition
};

export default function VoiceRecorder({ onTranscript, language }: Props) {
  const [isOpen, setIsOpen] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [volume, setVolume] = useState(0);
  const [timeLeft, setTimeLeft] = useState(0);

  const recognitionRef = useRef<any>(null);
  const silenceTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number>(0);
  const streamRef = useRef<MediaStream | null>(null);

  const cleanup = useCallback(() => {
    if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch {}
      recognitionRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }
    analyserRef.current = null;
    setIsListening(false);
    setVolume(0);
  }, []);

  useEffect(() => {
    return cleanup;
  }, [cleanup]);

  const startListening = async () => {
    setTranscript('');
    setIsOpen(true);

    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setTranscript('Speech recognition is not supported in this browser.');
      return;
    }

    // Get microphone for volume visualization
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const audioCtx = new AudioContext();
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 256;
      source.connect(analyser);
      analyserRef.current = analyser;

      // Volume animation loop
      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const updateVolume = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
        setVolume(avg / 255);
        animFrameRef.current = requestAnimationFrame(updateVolume);
      };
      updateVolume();
    } catch {}

    const recognition = new SpeechRecognition();
    const lang = LANG_MAP[language || 'en'] || 'en-IN';
    recognition.lang = lang;
    recognition.continuous = true;
    recognition.interimResults = true;

    let finalText = '';

    recognition.onresult = (event: any) => {
      let interim = '';
      for (let i = 0; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          finalText += event.results[i][0].transcript + ' ';
        } else {
          interim += event.results[i][0].transcript;
        }
      }
      setTranscript((finalText + interim).trim());

      // Reset silence timer on every result
      if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
      silenceTimerRef.current = setTimeout(() => {
        // 3 seconds of silence — stop and close
        stopAndClose(finalText + interim);
      }, 3000);
    };

    recognition.onerror = () => {
      cleanup();
    };

    recognition.onend = () => {
      // If recognition ends on its own (browser timeout), treat as done
      if (isListening) {
        stopAndClose(finalText);
      }
    };

    recognition.start();
    recognitionRef.current = recognition;
    setIsListening(true);

    // Start the 3-second silence countdown from beginning too
    silenceTimerRef.current = setTimeout(() => {
      stopAndClose('');
    }, 8000); // Max 8 second initial wait
  };

  const stopAndClose = (text: string) => {
    const finalText = text.trim() || transcript.trim();
    cleanup();

    if (finalText) {
      // Show countdown then close
      setTimeLeft(3);
      let count = 3;
      const interval = setInterval(() => {
        count--;
        setTimeLeft(count);
        if (count <= 0) {
          clearInterval(interval);
          onTranscript(finalText);
          setIsOpen(false);
          setTranscript('');
          setTimeLeft(0);
        }
      }, 1000);
    } else {
      setIsOpen(false);
      setTranscript('');
    }
  };

  const cancelRecording = () => {
    cleanup();
    setIsOpen(false);
    setTranscript('');
    setTimeLeft(0);
  };

  const sendNow = () => {
    const text = transcript.trim();
    cleanup();
    if (text) {
      onTranscript(text);
    }
    setIsOpen(false);
    setTranscript('');
    setTimeLeft(0);
  };

  // Mic button for the chat bar
  const MicButton = (
    <button
      type="button"
      onClick={startListening}
      className="p-2 text-[#8696a0] hover:text-[#00a884] transition-colors"
      title="Voice message"
    >
      <Mic className="w-6 h-6" />
    </button>
  );

  return (
    <>
      {MicButton}

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[200] bg-black/70 flex items-center justify-center p-4"
          >
            <motion.div
              initial={{ scale: 0.8, y: 50 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.8, y: 50 }}
              transition={{ type: 'spring', stiffness: 300, damping: 25 }}
              className="bg-[#202c33] rounded-2xl w-full max-w-sm shadow-2xl border border-[#2a3942] overflow-hidden"
            >
              {/* Header */}
              <div className="flex items-center justify-between p-4 border-b border-[#2a3942]">
                <div className="flex items-center gap-2">
                  <Mic className="w-5 h-5 text-[#00a884]" />
                  <span className="text-sm font-medium text-[#e9edef]">
                    {isListening ? 'Listening...' : timeLeft > 0 ? `Sending in ${timeLeft}s...` : 'Voice Input'}
                  </span>
                </div>
                <button onClick={cancelRecording} className="p-1 text-[#8696a0] hover:text-red-400 transition-colors">
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Visualization */}
              <div className="p-6 flex flex-col items-center">
                {isListening ? (
                  <>
                    {/* Animated mic with volume rings */}
                    <div className="relative w-24 h-24 flex items-center justify-center mb-4">
                      {/* Outer pulse ring */}
                      <motion.div
                        animate={{
                          scale: [1, 1.2 + volume * 0.8, 1],
                          opacity: [0.3, 0.1 + volume * 0.3, 0.3],
                        }}
                        transition={{ duration: 0.5, repeat: Infinity }}
                        className="absolute inset-0 bg-[#00a884] rounded-full"
                      />
                      {/* Middle ring */}
                      <motion.div
                        animate={{
                          scale: [1, 1.1 + volume * 0.5, 1],
                          opacity: [0.4, 0.2 + volume * 0.4, 0.4],
                        }}
                        transition={{ duration: 0.4, repeat: Infinity, delay: 0.1 }}
                        className="absolute inset-2 bg-[#00a884] rounded-full"
                      />
                      {/* Center button */}
                      <button
                        onClick={() => stopAndClose(transcript)}
                        className="relative w-16 h-16 bg-[#00a884] rounded-full flex items-center justify-center shadow-lg shadow-[#00a884]/30 hover:bg-[#06cf9c] transition-colors z-10"
                      >
                        <Square className="w-6 h-6 text-white" fill="white" />
                      </button>
                    </div>
                    <p className="text-[#8696a0] text-xs">Tap to stop • Auto-stops after 3s silence</p>
                  </>
                ) : timeLeft > 0 ? (
                  <div className="flex flex-col items-center mb-4">
                    <motion.div
                      initial={{ scale: 1.2 }}
                      animate={{ scale: 1 }}
                      className="w-16 h-16 bg-[#00a884]/20 rounded-full flex items-center justify-center mb-3"
                    >
                      <span className="text-2xl font-bold text-[#00a884]">{timeLeft}</span>
                    </motion.div>
                    <p className="text-[#8696a0] text-xs">Closing in {timeLeft}s — edit or send now</p>
                  </div>
                ) : null}

                {/* Transcript */}
                {transcript && (
                  <div className="w-full mt-4 bg-[#182229] rounded-lg p-3 border border-[#2a3942]">
                    <p className="text-xs text-[#8696a0] mb-1">Recognized text:</p>
                    <p className="text-sm text-[#e9edef] leading-relaxed">{transcript}</p>
                  </div>
                )}
              </div>

              {/* Actions */}
              {transcript && (
                <div className="p-4 border-t border-[#2a3942] flex gap-3">
                  <button onClick={cancelRecording} className="flex-1 py-2.5 text-sm text-[#8696a0] border border-[#3b4a54] rounded-lg hover:bg-[#2a3942] transition-colors">
                    Cancel
                  </button>
                  <button onClick={sendNow} className="flex-1 py-2.5 text-sm bg-[#00a884] hover:bg-[#06cf9c] text-white font-medium rounded-lg transition-colors">
                    Send to Chat
                  </button>
                </div>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
