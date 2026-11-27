import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Mic, MicOff, Volume2, VolumeX, X, Search } from 'lucide-react';
import { useChatStore } from '../store/chat-store';

interface VoiceAssistantProps {
  isOpen: boolean;
  onClose: () => void;
}

const VoiceAssistant: React.FC<VoiceAssistantProps> = ({ isOpen, onClose }) => {
  const { language } = useChatStore();
  const [voiceLanguage, setVoiceLanguage] = useState(language);
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [audioLevel, setAudioLevel] = useState(0);
  const [speechSupported, setSpeechSupported] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [voiceConversation, setVoiceConversation] = useState<Array<{ role: 'user' | 'assistant', content: string, usedWebSearch?: boolean }>>([]);
  const [availableVoices, setAvailableVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [recError, setRecError] = useState<string | null>(null);
  const [fallbackRecording, setFallbackRecording] = useState(false);
  const fallbackRecorderRef = useRef<MediaRecorder | null>(null);
  const fallbackChunksRef = useRef<Blob[]>([]);
  const fallbackStreamRef = useRef<MediaStream | null>(null);

  const recognitionRef = useRef<any>(null);
  const synthRef = useRef<SpeechSynthesis | null>(null);
  const isSpeakingRef = useRef(isSpeaking);

  useEffect(() => {
    isSpeakingRef.current = isSpeaking;
  }, [isSpeaking]);
  const audioContextRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const microphoneRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const animationFrameRef = useRef<number | null>(null);
  const lastSpeechTimeRef = useRef<number>(0);

  // Initialize speech recognition and synthesis
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (SpeechRecognition && 'speechSynthesis' in window) {
      setSpeechSupported(true);
      synthRef.current = window.speechSynthesis;

      // Load available voices
      const loadVoices = () => {
        const voices = synthRef.current?.getVoices() || [];
        setAvailableVoices(voices);
        // Only log once when voices are actually loaded
        if (voices.length > 0) {
          console.log('Available voices loaded:', voices.length);
        }
      };

      // Check if voices are already loaded
      const initialVoices = synthRef.current?.getVoices() || [];
      if (initialVoices.length > 0) {
        setAvailableVoices(initialVoices);
        console.log('Available voices loaded:', initialVoices.length);
      } else {
        // Wait for voices to load
        console.log('Waiting for voices to load...');
      }

      // Listen for voices to be loaded
      if (synthRef.current) {
        synthRef.current.addEventListener('voiceschanged', loadVoices);
      }

      recognitionRef.current = new SpeechRecognition();
      recognitionRef.current.continuous = true;
      recognitionRef.current.interimResults = true;
      recognitionRef.current.lang = getLanguageCode(voiceLanguage);

      recognitionRef.current.onresult = (event: any) => {
        let finalTranscript = '';
        let interimTranscript = '';

        for (let i = event.resultIndex; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += transcript;
          } else {
            interimTranscript += transcript;
          }
        }

        if (finalTranscript) {
          setTranscript(finalTranscript);
          lastSpeechTimeRef.current = Date.now();
          handleVoiceInput(finalTranscript);
        } else {
          setTranscript(interimTranscript);
        }
      };

      recognitionRef.current.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setRecError(event.error || 'unknown');
        if (event.error === 'not-allowed') {
          alert('Microphone access denied. Please allow microphone access to use Ren.');
        }
      };

      recognitionRef.current.onend = () => {
        // Only restart if we're currently in listening state
        setTimeout(() => {
          if (recognitionRef.current && isListening && !isSpeaking) {
            try {
              recognitionRef.current.start();
            } catch (error) {
              console.error('Error restarting recognition:', error);
            }
          }
        }, 100);
      };
    }

    return () => {
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
      if (synthRef.current) {
        synthRef.current.cancel();
      }
    };
  }, [voiceLanguage]); // Removed isListening and isSpeaking from dependencies

  // Initialize audio context for visualization
  const initializeAudioContext = useCallback(async () => {
    try {
      // Close existing context if it exists and is not closed
      if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
        await audioContextRef.current.close().catch(err => {
          console.warn('Error closing existing AudioContext:', err);
        });
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      audioContextRef.current = new (window.AudioContext || (window as any).webkitAudioContext)();
      analyserRef.current = audioContextRef.current.createAnalyser();
      microphoneRef.current = audioContextRef.current.createMediaStreamSource(stream);

      analyserRef.current.fftSize = 256;
      microphoneRef.current.connect(analyserRef.current);

      startAudioVisualization();
    } catch (error) {
      console.error('Error accessing microphone:', error);
    }
  }, []);

  // Audio visualization
  const startAudioVisualization = useCallback(() => {
    if (!analyserRef.current) return;

    const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);

    const updateAudioLevel = () => {
      if (analyserRef.current && isListening) {
        analyserRef.current.getByteFrequencyData(dataArray);
        const average = dataArray.reduce((sum, value) => sum + value, 0) / dataArray.length;
        setAudioLevel(average / 255);
        animationFrameRef.current = requestAnimationFrame(updateAudioLevel);
      } else {
        setAudioLevel(0);
      }
    };

    updateAudioLevel();
  }, [isListening]);

  // Start listening - only when explicitly triggered by user
  const startListening = useCallback(async () => {
    if (!speechSupported || isProcessing) return;

    try {
      // First set up the recognition state
      setIsListening(true);
      setTranscript('');

      // Initialize audio context for visualization
      await initializeAudioContext();

      // Only start recognition if it's not already running
      if (recognitionRef.current) {
        try {
          recognitionRef.current.start();
        } catch (error) {
          // DOMException: Failed to execute 'start' on 'SpeechRecognition': recognition has already started.
          if (error instanceof DOMException && error.message.includes('already started')) {
            console.log('Recognition was already running');
          } else {
            throw error; // Re-throw if it's a different error
          }
        }
      }
    } catch (error) {
      console.error('Error starting voice recognition:', error);
      setIsListening(false);
    }
  }, [speechSupported, isProcessing, initializeAudioContext]);

  // Stop listening
  const stopListening = useCallback(() => {
    setIsListening(false);

    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }

    if (animationFrameRef.current) {
      cancelAnimationFrame(animationFrameRef.current);
    }

    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }

    if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
      audioContextRef.current.close().catch(err => {
        console.warn('Error closing AudioContext:', err);
      });
    }

    setAudioLevel(0);
  }, []);

  // Fallback: record short audio and send to backend Whisper for transcription
  const startFallbackRecording = useCallback(async () => {
    try {
      // Reset chunks
      fallbackChunksRef.current = [];
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      fallbackStreamRef.current = stream;
      const mime = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/ogg';
      const rec = new MediaRecorder(stream, { mimeType: mime });
      fallbackRecorderRef.current = rec;
      rec.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) fallbackChunksRef.current.push(e.data);
      };
      rec.onstop = async () => {
        try {
          const blob = new Blob(fallbackChunksRef.current, { type: mime });
          // Build form data to send to /api/whisper
          const form = new FormData();
          const file = new File([blob], `audio.${mime.includes('webm') ? 'webm' : 'ogg'}`, { type: blob.type });
          form.append('audio', file);
          const resp = await fetch('/api/whisper', { method: 'POST', body: form });
          const data = await resp.json().catch(() => ({ text: '', error: 'Failed to parse server response' }));
          const text = (data && typeof data.text === 'string') ? data.text.trim() : '';
          if (text) {
            await handleVoiceInput(text);
          } else {
            console.warn('No transcription text received from server.', data);
          }
        } catch (e) {
          console.error('Fallback transcription failed:', e);
        } finally {
          // cleanup
          if (fallbackStreamRef.current) {
            fallbackStreamRef.current.getTracks().forEach(t => t.stop());
            fallbackStreamRef.current = null;
          }
          setFallbackRecording(false);
        }
      };
      rec.start();
      setFallbackRecording(true);
    } catch (e) {
      console.error('Failed to start fallback recording:', e);
    }
  }, []); // Remove handleVoiceInput from dependencies to avoid circular reference

  const stopFallbackRecording = useCallback(() => {
    try {
      if (fallbackRecorderRef.current && fallbackRecorderRef.current.state !== 'inactive') {
        fallbackRecorderRef.current.stop();
      }
    } catch (e) {
      console.warn('Failed to stop fallback recorder:', e);
      setFallbackRecording(false);
    }
  }, []);

  // Clean text for speech: remove LaTeX, limit to 5 sentences
  const cleanTextForSpeech = useCallback((text: string): string => {
    let cleaned = text;

    // Remove all LaTeX notation (anything between $ signs)
    cleaned = cleaned.replace(/\$[^$]+\$/g, '');
    cleaned = cleaned.replace(/\$/g, '');

    // Replace common math patterns with spoken equivalents
    cleaned = cleaned.replace(/\^2/g, ' squared');
    cleaned = cleaned.replace(/\^3/g, ' cubed');
    cleaned = cleaned.replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '$1 over $2');
    cleaned = cleaned.replace(/\\sqrt\{([^}]+)\}/g, 'square root of $1');
    cleaned = cleaned.replace(/\\int/g, 'integral of');
    cleaned = cleaned.replace(/\\sum/g, 'sum of');

    // Limit to max 5 sentences
    const sentenceEnders = /([.!?])\s+/g;
    const matches = [...cleaned.matchAll(sentenceEnders)];

    if (matches.length > 5) {
      const fifthSentenceEnd = matches[4].index! + matches[4][0].length;
      cleaned = cleaned.substring(0, fifthSentenceEnd);
    }

    return cleaned.trim();
  }, []);


  // Handle voice input with STREAMING for ultra-low latency
  const handleVoiceInput = useCallback(async (text: string) => {
    if (!text.trim() || isProcessing) return;

    setIsProcessing(true);
    let fullResponse = '';
    let sentenceBuffer = '';
    let ttsQueue: string[] = [];
    let isSpeakingQueue = false;

    try {
      // Add user message immediately
      setVoiceConversation(prev => [...prev, { role: 'user', content: text }]);

      // Add placeholder for assistant response (will update progressively)
      setVoiceConversation(prev => [...prev, {
        role: 'assistant',
        content: '...',
        usedWebSearch: false
      }]);

      // Function to speak queued sentences progressively
      const speakNextInQueue = async () => {
        if (isSpeakingQueue || ttsQueue.length === 0) return;
        isSpeakingQueue = true;

        while (ttsQueue.length > 0) {
          const sentence = ttsQueue.shift()!;
          await speakText(sentence);
        }

        isSpeakingQueue = false;
      };

      // Use fetch with streaming reader for SSE
      const response = await fetch('/api/voice/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      });

      if (!response.ok) {
        throw new Error(`Stream failed: ${response.status}`);
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) {
        throw new Error('No response body');
      }

      // Read streaming response
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;

          try {
            const data = JSON.parse(line.slice(6));

            if (data.type === 'chunk' && data.text) {
              fullResponse += data.text;
              sentenceBuffer += data.text;

              // Update displayed response progressively
              setVoiceConversation(prev => {
                const updated = [...prev];
                if (updated.length > 0 && updated[updated.length - 1].role === 'assistant') {
                  updated[updated.length - 1] = {
                    ...updated[updated.length - 1],
                    content: fullResponse
                  };
                }
                return updated;
              });

              // Check for complete sentences to speak immediately
              const sentenceEnders = /([.!?])\s*/g;
              let match;
              let lastEnd = 0;

              while ((match = sentenceEnders.exec(sentenceBuffer)) !== null) {
                const sentence = sentenceBuffer.slice(lastEnd, match.index + 1).trim();
                if (sentence.length > 5) { // Min sentence length
                  // Clean LaTeX before adding to TTS queue
                  const cleanedSentence = cleanTextForSpeech(sentence);
                  if (cleanedSentence) {
                    ttsQueue.push(cleanedSentence);
                    // Start speaking immediately when first sentence is ready!
                    speakNextInQueue();
                  }
                }
                lastEnd = match.index + match[0].length;
              }

              // Keep unspoken partial sentence in buffer
              sentenceBuffer = sentenceBuffer.slice(lastEnd);
            }

            if (data.type === 'done') {
              // Speak any remaining text (cleaned)
              if (sentenceBuffer.trim().length > 0) {
                const cleanedSentence = cleanTextForSpeech(sentenceBuffer.trim());
                if (cleanedSentence) {
                  ttsQueue.push(cleanedSentence);
                  speakNextInQueue();
                }
              }
            }

            if (data.type === 'error') {
              console.error('Stream error:', data.error);
            }
          } catch (e) {
            // Skip invalid JSON
          }
        }
      }

    } catch (error) {
      console.error('Error processing voice input:', error);

      // Fallback to non-streaming on error
      try {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text, language: voiceLanguage }),
        });

        if (response.ok) {
          const data = await response.json();
          setVoiceConversation(prev => {
            const updated = [...prev];
            if (updated.length > 0 && updated[updated.length - 1].role === 'assistant') {
              updated[updated.length - 1] = {
                ...updated[updated.length - 1],
                content: data.response
              };
            }
            return updated;
          });
          await speakText(data.response);
        }
      } catch (fallbackError) {
        console.error('Fallback also failed:', fallbackError);
      }
    } finally {
      setIsProcessing(false);
      setTranscript('');
    }
  }, [voiceLanguage, isProcessing, cleanTextForSpeech, speakText]);

  // Handle web search
  const handleWebSearch = useCallback(async (text: string) => {
    if (!text.trim() || isSearching) return;

    setIsSearching(true);

    try {
      // Add user message to voice conversation only
      setVoiceConversation(prev => [...prev, { role: 'user', content: text }]);

      // Send to backend for processing with web search
      const response = await fetch('/api/voice', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: text,
          language: voiceLanguage
        }),
      });

      if (response.ok) {
        const data = await response.json();

        // Add assistant response to voice conversation only
        setVoiceConversation(prev => [...prev, {
          role: 'assistant',
          content: data.response,
          usedWebSearch: data.used_web_search
        }]);

        // Speak the response
        await speakText(data.response);
      }
    } catch (error) {
      console.error('Error processing web search:', error);
    } finally {
      setIsSearching(false);
      setTranscript('');
    }
  }, [voiceLanguage, isSearching]);

  // Text-to-speech
  const speakText = useCallback(async (text: string) => {
    const MAX_SPEECH_DURATION = 15005; // 15 seconds overall timeout for TTS operation
    console.log('speakText called with:', text.substring(0, 50));

    if (!('speechSynthesis' in window)) {
      console.error('Speech synthesis not supported in this browser');
      return;
    }

    if (!text.trim()) {
      console.warn('Empty text provided to TTS');
      return;
    }

    // Initialize synthRef if not already done
    if (!synthRef.current) {
      synthRef.current = window.speechSynthesis;
    }

    // Stop any ongoing speech more gracefully
    if (synthRef.current.speaking) {
      synthRef.current.cancel();
      // Wait a bit for cancellation to complete
      await new Promise(resolve => setTimeout(resolve, 100));
    }

    return new Promise<void>((resolvePromise) => {
      setIsSpeaking(true);

      let periodicCheckTimeoutId: NodeJS.Timeout | null = null;
      let overallTTSOperationTimeoutId: NodeJS.Timeout | null = null;

      const clearAllTTSEffectTimeouts = () => {
        if (periodicCheckTimeoutId) clearTimeout(periodicCheckTimeoutId);
        if (overallTTSOperationTimeoutId) clearTimeout(overallTTSOperationTimeoutId);
        periodicCheckTimeoutId = null;
        overallTTSOperationTimeoutId = null;
      };

      const resolveAndCleanup = () => {
        clearAllTTSEffectTimeouts();
        setIsSpeaking(false);
        resolvePromise();
      };

      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = getLanguageCode(voiceLanguage);
      utterance.rate = 0.9;
      utterance.pitch = 1;
      utterance.volume = 1;

      const speakWithVoice = () => {
        // Get fresh voices list
        const voices = synthRef.current!.getVoices();
        console.log('Available voices:', voices.length);

        if (voices.length > 0) {
          const langCode = getLanguageCode(voiceLanguage);
          const suitableVoice = voices.find(voice =>
            voice.lang.toLowerCase().startsWith(langCode.split('-')[0].toLowerCase()) ||
            voice.lang.toLowerCase() === langCode.toLowerCase()
          );

          if (suitableVoice) {
            utterance.voice = suitableVoice;
            console.log('Using voice:', suitableVoice.name, suitableVoice.lang);
          } else {
            console.log('No suitable voice found for', langCode, 'using default');
          }
        }

        // This onstart is for the utterance itself, BEFORE the progress monitor's onstart
        // We will set the main onstart handler later, inside the startProgressMonitor logic if needed
        // or directly if not using the more complex monitor.
        // For now, this can be a simple log or be removed if the other onstart is comprehensive.

        utterance.onend = () => {
          console.log('TTS ended successfully');
          resolveAndCleanup();
        };

        utterance.onerror = (event) => {
          console.error('TTS error:', event.error, event);
          if (event.error === 'canceled') {
            console.warn('TTS was canceled.');
          }
          resolveAndCleanup();
        };

        // Speak the utterance
        try {
          console.log('Calling speechSynthesis.speak()');
          synthRef.current!.speak(utterance);

          utterance.onstart = () => {
            console.log('TTS started successfully (utterance.onstart):', text.substring(0, 50));
            clearAllTTSEffectTimeouts(); // Clear any lingering timeouts from previous attempts or voice loading

            const performPeriodicCheck = () => {
              periodicCheckTimeoutId = setTimeout(() => {
                if (synthRef.current && synthRef.current.speaking) {
                  console.log('TTS periodic check: still speaking.');
                  performPeriodicCheck(); // Reschedule
                } else if (isSpeakingRef.current) {
                  // Check isSpeakingRef.current instead of isSpeaking directly due to closure issues
                  console.warn('TTS periodic check: synth not speaking but state (isSpeakingRef) indicates it should be. Forcing end.');
                  resolveAndCleanup();
                }
                // If !isSpeakingRef.current, it means speech was intentionally stopped or naturally ended, onend/onerror should handle it.
              }, 2000); // Check every 2 seconds
            };
            performPeriodicCheck();

            overallTTSOperationTimeoutId = setTimeout(() => {
              console.warn(`TTS overall timeout after ${MAX_SPEECH_DURATION / 1000}s. Forcing end.`);
              if (synthRef.current?.speaking) {
                synthRef.current.cancel(); // Attempt to stop it
              }
              resolveAndCleanup(); // This will also clear periodicCheckTimeoutId
            }, MAX_SPEECH_DURATION);
          };

        } catch (error) {
          console.error('Error calling speak():', error);
          resolveAndCleanup();
        }
      };

      let attemptToSpeak = () => {
        const voices = synthRef.current!.getVoices();
        if (voices.length > 0) {
          console.log('Voices available, proceeding to speak.');
          speakWithVoice();
        } else {
          console.warn('No voices available after waiting. TTS might not work. Attempting to speak with default voice.');
          speakWithVoice(); // Attempt to speak even if specific voices not found, browser might use a default
        }
      };

      // Check if voices are loaded, or wait for them
      if (synthRef.current!.getVoices().length === 0) {
        console.log('No voices loaded yet, waiting for voiceschanged event or timeout.');
        let voicesLoaded = false;
        const handleVoicesChanged = () => {
          voicesLoaded = true;
          console.log('Voices changed event fired, voices now available.');
          synthRef.current!.removeEventListener('voiceschanged', handleVoicesChanged);
          attemptToSpeak();
        };
        synthRef.current!.addEventListener('voiceschanged', handleVoicesChanged);

        // Set a timeout to attempt speaking even if voiceschanged doesn't fire
        const voiceLoadTimeoutId = setTimeout(() => {
          if (!voicesLoaded) {
            console.warn('Timeout waiting for voiceschanged event. Attempting to speak anyway.');
            synthRef.current!.removeEventListener('voiceschanged', handleVoicesChanged); // Clean up listener
            attemptToSpeak();
          }
        }, 1500); // Increased timeout for voice loading

        // Ensure timeout is cleared if voices load
        const originalAttemptToSpeak = attemptToSpeak;
        attemptToSpeak = () => {
          clearTimeout(voiceLoadTimeoutId);
          originalAttemptToSpeak();
        };

      } else {
        console.log('Voices already loaded, speaking immediately.');
        attemptToSpeak();
      }
    });
  }, [voiceLanguage]);

  // Stop speaking
  const stopSpeaking = useCallback(() => {
    if (synthRef.current && synthRef.current.speaking) {
      synthRef.current.cancel();
      setIsSpeaking(false);
    }
  }, []);

  // Get language code for speech APIs
  const getLanguageCode = (lang: string): string => {
    const langMap: { [key: string]: string } = {
      'en': 'en-US',
      'es': 'es-ES',
      'fr': 'fr-FR',
      'de': 'de-DE',
      'it': 'it-IT',
      'pt': 'pt-PT',
      'tl': 'fil-PH',
      'ru': 'ru-RU',
      'ja': 'ja-JP',
      'ko': 'ko-KR',
      'zh': 'zh-CN'
    };
    return langMap[lang] || 'en-US';
  };

  const getLanguageName = (lang: string): string => {
    const langNames: { [key: string]: string } = {
      'en': 'English',
      'es': 'Español',
      'fr': 'Français',
      'de': 'Deutsch',
      'it': 'Italiano',
      'pt': 'Português',
      'tl': 'Filipino',
      'ru': 'Русский',
      'ja': '日本語',
      'ko': '한국어',
      'zh': '中文'
    };
    return langNames[lang] || 'English';
  };

  const availableLanguages = ['en', 'tl', 'es', 'fr', 'de', 'it', 'pt', 'ru', 'ja', 'ko', 'zh'];

  // Reset state when modal is closed
  useEffect(() => {
    if (!isOpen) {
      stopListening();
      stopSpeaking();
      setTranscript('');
      setVoiceConversation([]);
      setIsProcessing(false);
      // Clean up audio context when modal closes
      if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
        audioContextRef.current.close().catch(err => {
          console.warn('Error closing AudioContext on modal close:', err);
        });
      }
    }
  }, [isOpen, stopListening, stopSpeaking]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopListening();
      stopSpeaking();
      // Final cleanup of audio context
      if (audioContextRef.current && audioContextRef.current.state !== 'closed') {
        audioContextRef.current.close().catch(err => {
          console.warn('Error closing AudioContext on unmount:', err);
        });
      }
    };
  }, [stopListening, stopSpeaking]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-dark-700 bg-opacity-50 dark:bg-dark-700/80 flex items-center justify-center z-50">
      <div className="bg-white dark:bg-dark-700 rounded-lg p-6 w-[500px] max-w-[90vw] max-h-[80vh] overflow-y-auto shadow-xl border border-dark-200 dark:border-dark-700">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-xl font-semibold text-dark-700 dark:text-white">
            Ren
          </h2>
          <button
            onClick={onClose}
            className="p-1 hover:bg-dark-100 dark:hover:bg-dark-700 rounded"
          >
            <X className="w-5 h-5 text-dark-500" />
          </button>
        </div>

        {/* Language Selection */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-dark-700 dark:text-dark-300 mb-2">
            Voice Language
          </label>
          <select
            value={voiceLanguage}
            onChange={(e) => {
              setVoiceLanguage(e.target.value);
              if (recognitionRef.current) {
                recognitionRef.current.lang = getLanguageCode(e.target.value);
              }
            }}
            className="w-full px-3 py-2 border border-dark-300 dark:border-dark-600 rounded-md shadow-sm focus:outline-none focus:ring-0 focus:border-dark-400 dark:bg-dark-700 dark:text-white text-sm"
          >
            {availableLanguages.map((lang) => (
              <option key={lang} value={lang}>
                {getLanguageName(lang)}
              </option>
            ))}
          </select>
        </div>

        {/* Voice Bubble Visualization */}
        <div className="flex justify-center mb-6">
          <div className="relative">
            {/* Main bubble */}
            <div
              className={`w-32 h-32 rounded-full transition-all duration-200 flex items-center justify-center ${isListening
                ? 'bg-green-500 shadow-lg'
                : isSpeaking
                  ? 'bg-green-500 shadow-lg'
                  : 'bg-dark-300 dark:bg-dark-600'
                }`}
              style={{
                transform: `scale(${1 + audioLevel * 0.3})`,
                boxShadow: isListening
                  ? `0 0 ${20 + audioLevel * 30}px rgba(16, 163, 127, 0.5)`
                  : isSpeaking
                    ? `0 0 20px rgba(34, 197, 94, 0.5)`
                    : 'none'
              }}
            >
              {isListening ? (
                <Mic className="w-12 h-12 text-white" />
              ) : isSpeaking ? (
                <Volume2 className="w-12 h-12 text-white" />
              ) : (
                <MicOff className="w-12 h-12 text-dark-500" />
              )}
            </div>

            {/* Ripple effects */}
            {isListening && (
              <>
                <div
                  className="absolute inset-0 rounded-full border-2 border-green-400 animate-ping"
                  style={{ animationDuration: '1s' }}
                />
                <div
                  className="absolute inset-0 rounded-full border-2 border-green-300 animate-ping"
                  style={{ animationDuration: '1.5s', animationDelay: '0.5s' }}
                />
              </>
            )}
          </div>
        </div>

        {/* Voice Conversation History */}
        {voiceConversation.length > 0 && (
          <div className="mb-4 max-h-40 overflow-y-auto bg-dark-50 dark:bg-dark-700 rounded-lg p-3 border border-dark-200 dark:border-dark-700">
            <h3 className="text-sm font-medium text-dark-700 dark:text-dark-300 mb-2">Voice Conversation</h3>
            <div className="space-y-2">
              {voiceConversation.map((msg, index) => (
                <div key={index} className={`text-xs p-2 rounded ${msg.role === 'user'
                  ? 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200 ml-4'
                  : 'bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200 mr-4'
                  }`}>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <span className="font-medium">{msg.role === 'user' ? 'You:' : 'Assistant:'}</span> {msg.content}
                    </div>
                    {msg.usedWebSearch && (
                      <span className="ml-2 px-1 py-0.5 bg-red-200 dark:bg-red-800 text-red-800 dark:text-red-200 rounded text-xs font-medium" title="Enhanced with web search">
                        🌐
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Status Text */}
        <div className="text-center mb-4">
          <p className="text-sm text-dark-600 dark:text-dark-400">
            {isProcessing ? (
              'Processing...'
            ) : isSearching ? (
              <span className="flex items-center justify-center gap-2">
                Searching...
                <span className="text-xs text-red-600 dark:text-red-400">🌐 Web search in progress</span>
              </span>
            ) : isListening ? (
              'Listening... Speak now'
            ) : isSpeaking ? (
              'Speaking...'
            ) : (
              `Click to start voice conversation in ${getLanguageName(voiceLanguage)}`
            )}
          </p>

          {transcript && (
            <p className="mt-2 text-sm bg-dark-100 dark:bg-dark-700 p-2 rounded text-dark-700 dark:text-dark-200">
              "{transcript}"
            </p>
          )}

          {availableVoices.length > 0 && (
            <p className="mt-1 text-xs text-dark-500 dark:text-dark-400">
              {availableVoices.length} voices available
            </p>
          )}
        </div>

        {/* Controls */}
        <div className="flex justify-center space-x-3 flex-wrap">
          <button
            onClick={isListening ? stopListening : startListening}
            disabled={!speechSupported || isProcessing || isSearching}
            className={`px-4 py-2 rounded-lg font-medium transition-colors text-sm ${isListening
              ? 'bg-red-500 hover:bg-red-600 text-white'
              : 'bg-green-500 hover:bg-green-600 text-white disabled:bg-dark-300 dark:disabled:bg-dark-700 disabled:cursor-not-allowed'
              }`}
          >
            {isListening ? (
              <>
                <MicOff className="w-4 h-4 inline mr-1" />
                Stop
              </>
            ) : (
              <>
                <Mic className="w-4 h-4 inline mr-1" />
                Start
              </>
            )}
          </button>

          {/* Fallback recorder when SpeechRecognition unsupported or errored */}
          {(!speechSupported || recError) && (
            <button
              onMouseDown={startFallbackRecording}
              onMouseUp={stopFallbackRecording}
              onTouchStart={startFallbackRecording}
              onTouchEnd={stopFallbackRecording}
              disabled={isProcessing || isSearching}
              className={`px-4 py-2 rounded-lg font-medium transition-colors text-sm ${fallbackRecording ? 'bg-red-500 text-white' : 'bg-blue-500 hover:bg-blue-600 text-white'
                }`}
              title="Hold to record, release to send"
            >
              {fallbackRecording ? 'Recording…' : 'Hold to Talk'}
            </button>
          )}

          {transcript && !isListening && (
            <button
              onClick={() => handleWebSearch(transcript)}
              disabled={isProcessing || isSearching}
              className="px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg font-medium transition-colors text-sm disabled:bg-dark-300 dark:disabled:bg-dark-700 disabled:cursor-not-allowed"
            >
              <Search className="w-4 h-4 inline mr-1" />
              {isSearching ? 'Searching...' : 'Search Web'}
            </button>
          )}

          {isSpeaking && (
            <button
              onClick={stopSpeaking}
              className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white rounded-lg font-medium transition-colors text-sm"
            >
              <VolumeX className="w-4 h-4 inline mr-1" />
              Stop Speaking
            </button>
          )}

          {voiceConversation.length > 0 && (
            <button
              onClick={() => setVoiceConversation([])}
              className="px-4 py-2 bg-dark-500 hover:bg-dark-600 text-white rounded-lg font-medium transition-colors text-sm"
            >
              <X className="w-4 h-4 inline mr-1" />
              Clear
            </button>
          )}
        </div>

        {/* Error message for unsupported browsers */}
        {!speechSupported && (
          <div className="mt-4 p-3 bg-yellow-100 dark:bg-yellow-900 border border-yellow-300 dark:border-yellow-700 rounded">
            <p className="text-sm text-yellow-800 dark:text-yellow-200">
              Ren is not supported in this browser. Please use Chrome, Edge, or Safari.
            </p>
          </div>
        )}

        {/* Debug info */}
        {speechSupported && availableVoices.length === 0 && (
          <div className="mt-4 p-3 bg-green-100 dark:bg-green-900 border border-green-300 dark:border-green-700 rounded">
            <p className="text-sm text-green-800 dark:text-green-200">
              Loading voices... If TTS doesn't work, try refreshing the page.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default VoiceAssistant;