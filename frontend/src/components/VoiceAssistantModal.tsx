import { useCallback, useEffect, useRef, useState } from 'react';
import { getApiHeaders } from '../lib/api';
import { X, Minimize2, Maximize2, Moon, MonitorUp, StopCircle, Globe, User, Palette, Settings, FileText, MessageCircle, Zap, Mic, MicOff, Square, Sparkles } from 'lucide-react';
import VRMAvatarVisualizer, { VRMAvatarHandle } from './VRMAvatarVisualizer';
import HuoHuoVisualizer from './HuoHuoVisualizer';
import { useSpeechRecognition } from '../hooks/useSpeechRecognition';
import { useChatStore } from '../store/chat-store';
import { useUIStore } from '../store/ui-store';
import { Message } from '../types';

import { FlashcardLoadingAnimation } from './FlashcardLoadingAnimation';
import { VideoLoadingAnimation } from './VideoLoadingAnimation';
import { ExamLoadingAnimation } from './ExamLoadingAnimation';
import { GraphLoadingAnimation } from './GraphLoadingAnimation';
import { WebSearchAnimation } from './WebSearchAnimation';
import { WebResultsPanel } from './WebResultsPanel';
import { VoiceItemsPanel } from './VoiceItemsPanel';
import { VoiceConversationPanel } from './VoiceConversationPanel';
import { AgentMiniViewer } from './AgentMiniViewer';
import { RenLogo, RenLogoAnimated } from './RenLogo';
import { AnimatePresence, motion } from 'framer-motion';

// Helper to strip markdown formatting for TTS (fixes "star star" issue)
const cleanMarkdownForTTS = (text: string): string => {
  let cleaned = text;
  // Remove code blocks
  cleaned = cleaned.replace(/```[\s\S]*?```/g, '');
  cleaned = cleaned.replace(/`[^`]+`/g, '');
  // Remove headers
  cleaned = cleaned.replace(/^#{1,6}\s+/gm, '');
  // Remove bold/italic markers
  cleaned = cleaned.replace(/\*\*\*(.+?)\*\*\*/g, '$1');
  cleaned = cleaned.replace(/\*\*(.+?)\*\*/g, '$1');
  cleaned = cleaned.replace(/\*(.+?)\*/g, '$1');
  cleaned = cleaned.replace(/___(.+?)___/g, '$1');
  cleaned = cleaned.replace(/__(.+?)__/g, '$1');
  cleaned = cleaned.replace(/_(.+?)_/g, '$1');
  // Remove links but keep text: [text](url) -> text
  cleaned = cleaned.replace(/\[([^\]]+)\]\([^)]+\)/g, '$1');
  // Remove image syntax
  cleaned = cleaned.replace(/!\[([^\]]*)\]\([^)]+\)/g, '$1');
  // Remove horizontal rules
  cleaned = cleaned.replace(/^[-*_]{3,}$/gm, '');
  // Remove blockquotes
  cleaned = cleaned.replace(/^>\s*/gm, '');
  // Remove bullet/list markers
  cleaned = cleaned.replace(/^[\s]*[-*+]\s+/gm, '');
  cleaned = cleaned.replace(/^[\s]*\d+\.\s+/gm, '');
  // Clean up extra whitespace
  cleaned = cleaned.replace(/\n{3,}/g, '\n\n');
  return cleaned.trim();
};

// Map display names to katakana for VoiceVox (Japanese TTS) so names are pronounced correctly
const NAME_TO_KATAKANA: Record<string, string> = {
  'zayn': 'ザヤン',
  'zayan': 'ザヤン',
};

function getVoiceUserName(displayName: string, voiceLang: 'en' | 'ja'): string {
  const trimmed = (displayName || '').trim();
  if (!trimmed) return '';
  if (voiceLang !== 'ja') return trimmed;
  const key = trimmed.toLowerCase();
  return NAME_TO_KATAKANA[key] ?? trimmed;
}

interface VoiceAssistantModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export default function VoiceAssistantModal({ isOpen, onClose }: VoiceAssistantModalProps) {
  const [isMinimized, setIsMinimized] = useState(false);
  const [isMaximized, setIsMaximized] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isAudioPlaying, setIsAudioPlaying] = useState(false);
  const [voiceLang, setVoiceLang] = useState<'en' | 'ja'>('en');
  const [isScreenSharing, setIsScreenSharing] = useState(false);
  const [autoAttachScreen, setAutoAttachScreen] = useState(true);
  const [isMuted, setIsMuted] = useState(false);
  // VOICEVOX speaker/style mapping (English labels)
  const VOICEVOX_SPEAKERS = [
    {
      key: 'shikoku_metan', en: 'Shikoku Metan', ja: '四国めたん', styles: [
        { id: 2, en: 'Normal', ja: 'ノーマル' },
        { id: 0, en: 'Sweet', ja: 'あまあま' },
        { id: 6, en: 'Tsuntsun', ja: 'ツンツン' },
        { id: 4, en: 'Sexy', ja: 'セクシー' },
        { id: 36, en: 'Whisper', ja: 'ささやき' },
        { id: 37, en: 'Hushed', ja: 'ヒソヒソ' },
      ]
    },
    {
      key: 'zundamon', en: 'Zundamon', ja: 'ずんだもん', styles: [
        { id: 3, en: 'Normal', ja: 'ノーマル' },
        { id: 1, en: 'Sweet', ja: 'あまあま' },
        { id: 7, en: 'Tsuntsun', ja: 'ツンツン' },
        { id: 5, en: 'Sexy', ja: 'セクシー' },
        { id: 22, en: 'Whisper', ja: 'ささやき' },
        { id: 38, en: 'Hushed', ja: 'ヒソヒソ' },
      ]
    },
    { key: 'kasukabe_tsumugi', en: 'Kasukabe Tsumugi', ja: '春日部つむぎ', styles: [{ id: 8, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'amehare_hau', en: 'Amehare Hau', ja: '雨晴はう', styles: [{ id: 10, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'namine_ritsu', en: 'Namine Ritsu', ja: '波音リツ', styles: [{ id: 9, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'Kira_no_takehiro', en: 'Kira no Takehiro', ja: '玄野武宏', styles: [
        { id: 11, en: 'Normal', ja: 'ノーマル' },
        { id: 39, en: 'Joy', ja: '喜び' },
        { id: 40, en: 'Tsungire', ja: 'ツンギレ' },
        { id: 41, en: 'Sorrow', ja: '悲しみ' },
      ]
    },
    {
      key: 'shirakami_kotaro', en: 'Shirakami Kotaro', ja: '白上虎太郎', styles: [
        { id: 12, en: 'Normal', ja: 'ふつう' },
        { id: 32, en: 'Cheerful', ja: 'わーい' },
        { id: 33, en: 'Timid', ja: 'びくびく' },
        { id: 34, en: 'Angry', ja: 'おこ' },
        { id: 35, en: 'Crying', ja: 'びえーん' },
      ]
    },
    { key: 'aoyama_ryusei', en: 'Aoyama Ryusei', ja: '青山龍星', styles: [{ id: 13, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'meinari_himari', en: 'Meinari Himari', ja: '冥鳴ひまり', styles: [{ id: 14, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'kyushu_sora', en: 'Kyushu Sora', ja: '九州そら', styles: [
        { id: 16, en: 'Normal', ja: 'ノーマル' },
        { id: 15, en: 'Sweet', ja: 'あまあま' },
        { id: 18, en: 'Tsuntsun', ja: 'ツンツン' },
        { id: 17, en: 'Sexy', ja: 'セクシー' },
        { id: 19, en: 'Whisper', ja: 'ささやき' },
      ]
    },
    { key: 'mochiko_san', en: 'Mochiko-san', ja: 'もち子さん', styles: [{ id: 20, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'kenzaki_shiyu', en: 'Kenzaki Shiyu', ja: '剣崎雌雄', styles: [{ id: 21, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'whitecul', en: 'WhiteCUL', ja: 'WhiteCUL', styles: [
        { id: 23, en: 'Normal', ja: 'ノーマル' },
        { id: 24, en: 'Fun', ja: 'たのしい' },
        { id: 25, en: 'Sad', ja: 'かなしい' },
        { id: 26, en: 'Crying', ja: 'びえーん' },
      ]
    },
    {
      key: 'goki', en: 'Goki', ja: '後鬼', styles: [
        { id: 27, en: 'Human ver.', ja: '人間ver.' },
        { id: 28, en: 'Plush ver.', ja: 'ぬいぐるみver.' },
      ]
    },
    {
      key: 'no7', en: 'No.7', ja: 'No.7', styles: [
        { id: 29, en: 'Normal', ja: 'ノーマル' },
        { id: 30, en: 'Announce', ja: 'アナウンス' },
        { id: 31, en: 'Storyteller', ja: '読み聞かせ' },
      ]
    },
    { key: 'chibi_shiki_jii', en: 'Chibi-Shiki Jii', ja: 'ちび式じい', styles: [{ id: 42, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'ouka_miko', en: 'Ouka Miko', ja: '櫻歌ミコ', styles: [
        { id: 43, en: 'Normal', ja: 'ノーマル' },
        { id: 44, en: 'Second Form', ja: '第二形態' },
        { id: 45, en: 'Loli', ja: 'ロリ' },
      ]
    },
    { key: 'sayo', en: 'SAYO', ja: '小夜/SAYO', styles: [{ id: 46, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'nurse_robo_t', en: 'Nurse Robo Type-T', ja: 'ナースロボ＿タイプＴ', styles: [
        { id: 47, en: 'Normal', ja: 'ノーマル' },
        { id: 48, en: 'Relaxed', ja: '楽々' },
        { id: 49, en: 'Fear', ja: '恐怖' },
        { id: 50, en: 'Secret', ja: '内緒話' },
      ]
    },
    { key: 'holy_knight_benizakura', en: 'Holy Knight Benizakura', ja: '†聖騎士 紅桜†', styles: [{ id: 51, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'suzumematsu_akashi', en: 'Suzumematsu Akashi', ja: '雀松朱司', styles: [{ id: 52, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'kigashima_sourin', en: 'Kigashima Sourin', ja: '麒ヶ島宗麟', styles: [{ id: 53, en: 'Normal', ja: 'ノーマル' }] },
    { key: 'haruka_nana', en: 'Haruka Nana', ja: '春歌ナナ', styles: [{ id: 54, en: 'Normal', ja: 'ノーマル' }] },
    {
      key: 'nekotsukai_aru', en: 'Nekotsukai Aru', ja: '猫使アル', styles: [
        { id: 55, en: 'Normal', ja: 'ノーマル' },
        { id: 56, en: 'Calm', ja: 'おちつき' },
        { id: 57, en: 'Lively', ja: 'うきうき' },
      ]
    },
    {
      key: 'nekotsukai_bii', en: 'Nekotsukai Bii', ja: '猫使ビィ', styles: [
        { id: 58, en: 'Normal', ja: 'ノーマル' },
        { id: 59, en: 'Calm', ja: 'おちつき' },
        { id: 60, en: 'Shy', ja: '人見知り' },
      ]
    },
  ] as const;
  const [voicevoxSpeakerKey, setVoicevoxSpeakerKey] = useState<string>('goki');
  const [voicevoxStyleId, setVoicevoxStyleId] = useState<number>(27);
  const [followCursor, setFollowCursor] = useState(true);
  const currentSpeaker = VOICEVOX_SPEAKERS.find(s => s.key === voicevoxSpeakerKey) || VOICEVOX_SPEAKERS[0];

  // Visualizer selection: Ren = HuoHuo (Live2D), Rika = 3D VRM Avatar
  const [visualizerMode, setVisualizerMode] = useState<'ren' | 'rika'>(() => {
    try {
      const saved = localStorage.getItem('voice_assistant_visualizer');
      if (saved === 'ren' || saved === 'rika') return saved;
    } catch { }
    return 'rika';
  });

  useEffect(() => {
    try { localStorage.setItem('voice_assistant_visualizer', visualizerMode); } catch { }
  }, [visualizerMode]);

  const assistantName = (visualizerMode === 'ren' ? 'Ren' : 'Rika');
  const [voiceMessages, setVoiceMessages] = useState<Message[]>([]);
  const [voiceSessionId, setVoiceSessionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const audioElRef = useRef<HTMLAudioElement | null>(null);
  const voiceSessionIdRef = useRef<string | null>(null);
  const screenStreamRef = useRef<MediaStream | null>(null);
  const screenVideoRef = useRef<HTMLVideoElement | null>(null);
  const cancelledRef = useRef<boolean>(false);
  // TTS queue refs for stop speaking functionality
  const ttsQueueRef = useRef<string[]>([]);
  const ttsStopped = useRef<boolean>(false);
  // Always transcribe in English per requirement (English transcript), regardless of response language
  const { isListening, startListening, stopListening, transcript } = useSpeechRecognition('en-US');

  // New state for redesigned UI
  const [activeGenerationMode, setActiveGenerationMode] = useState<'video' | 'flashcard' | 'exam' | 'graph' | 'web_search' | null>(null);

  const [showSettings, setShowSettings] = useState(false);
  const [showItemsPanel, setShowItemsPanel] = useState(false);
  const [showConversationPanel, setShowConversationPanel] = useState(false);
  const [showAgentController, setShowAgentController] = useState(false);
  const [showWebResults, setShowWebResults] = useState(false);
  const [latestScreenCapture, setLatestScreenCapture] = useState<string | null>(null);

  // Agent Auto-Allow Mode state
  const [agentAutoMode, setAgentAutoMode] = useState(false);  // Voice-triggered agent mode
  const [agentCursorPosition, setAgentCursorPosition] = useState({ x: 50, y: 50 });
  const [agentCurrentAction, setAgentCurrentAction] = useState<{ type: string; description: string; target?: string } | null>(null);
  const [agentGoal, setAgentGoal] = useState<string | null>(null);

  // Verification loop states
  type VerificationState = 'idle' | 'proposing' | 'verifying' | 'verified' | 'adjusting' | 'failed';
  const [verificationState, setVerificationState] = useState<VerificationState>('idle');
  const [verificationMessage, setVerificationMessage] = useState<string>('');

  // Agent Zero Mode - strict agent-only mode
  const [agentZeroMode, setAgentZeroMode] = useState(false);

  // UI Store for study panel integration
  const { openStudySidebar, addVoiceStudyItem } = useUIStore();

  // Avatar gesture control
  type GestureType = 'wave' | 'bow' | 'think' | 'point' | 'excited' | 'sad' | 'nod' | 'shake_head' | 'none';
  const avatarRef = useRef<VRMAvatarHandle>(null);
  const [currentGesture, setCurrentGesture] = useState<GestureType>('none');

  // Detect gesture from text (assistant response or user request)
  const detectGestureFromText = useCallback((text: string): GestureType => {
    const lower = text.toLowerCase();
    if (/\b(wave|hi|hello|hey|greet)\b/.test(lower)) return 'wave';
    if (/\b(bow|respect|thank)\b/.test(lower)) return 'bow';
    if (/\b(think|hmm|ponder|consider|wonder)\b/.test(lower)) return 'think';
    if (/\b(point|look at|there|show)\b/.test(lower)) return 'point';
    if (/\b(excited|yay|hooray|celebrate|great|awesome|fantastic)\b/.test(lower)) return 'excited';
    if (/\b(sad|sorry|apolog|unfortunate|regret)\b/.test(lower)) return 'sad';
    if (/\b(yes|agree|correct|right|exactly|indeed)\b/.test(lower)) return 'nod';
    if (/\b(no|disagree|wrong|incorrect|not quite)\b/.test(lower)) return 'shake_head';
    return 'none';
  }, []);

  // Avatar Command Parser
  const parseAvatarCommand = useCallback((text: string) => {
    const lower = text.toLowerCase();
    const avatar = avatarRef.current;
    if (!avatar) return;

    if (lower.includes('sit') && (lower.includes('chair') || lower.includes('desk') || lower.includes('table'))) {
      avatar.sitOnChair();
      return true;
    }
    if (lower.includes('sit') && (lower.includes('floor') || lower.includes('down'))) {
      avatar.sitOnFloor();
      return true;
    }
    if (lower.includes('stand') || lower.includes('up')) {
      avatar.standUp();
      return true;
    }
    if (lower.includes('spin') || lower.includes('turn around')) {
      avatar.triggerGesture('spin');
      return true;
    }
    if (lower.includes('dance')) {
      avatar.dance();
      return true;
    }
    if (lower.includes('computer') || lower.includes('work') || lower.includes('type')) {
      avatar.useComputer();
      return true;
    }
    if (lower.includes('come') || lower.includes('here') || lower.includes('closer')) {
      avatar.approachCamera();
      return true;
    }
    if (lower.includes('go') && (lower.includes('away') || lower.includes('back'))) {
      avatar.retreatFromCamera();
      return true;
    }
    if (lower.includes('headphone') && (lower.includes('on') || lower.includes('wear'))) {
      avatar.wearHeadphones();
      return true;
    }
    if (lower.includes('headphone') && (lower.includes('off') || lower.includes('remove'))) {
      avatar.removeHeadphones();
      return true;
    }
    return false;
  }, []);

  // User Name System
  const [userName, setUserName] = useState<string>('');
  const [showNamePrompt, setShowNamePrompt] = useState(false);
  const [textInput, setTextInput] = useState('');

  useEffect(() => {
    let savedName = localStorage.getItem('avatar_user_name');
    if (savedName) {
      // Migrate "zayn" -> "zayan" for correct spelling
      if (savedName.trim().toLowerCase() === 'zayn') {
        savedName = 'zayan';
        localStorage.setItem('avatar_user_name', savedName);
      }
      setUserName(savedName);
    } else if (isOpen) {
      // Delay prompt slightly
      setTimeout(() => setShowNamePrompt(true), 1000);
    }
  }, [isOpen]);

  const handleNameSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (userName.trim()) {
      localStorage.setItem('avatar_user_name', userName.trim());
      setShowNamePrompt(false);
      // Greet user
      generateAndSpeak(`Nice to meet you, ${userName.trim()}. I'm ${visualizerMode === 'ren' ? 'Ren' : 'Rika'}.`);
    }
  };

  // VAD-like end-of-utterance via transcript idle
  const lastTranscriptRef = useRef('');
  const lastChangeAtRef = useRef<number>(0);
  const vadTimerRef = useRef<number | null>(null);

  // Minimal: only need theme for background hints and language
  const theme = useChatStore(s => s.theme);
  // const uiLanguage = useChatStore(s => s.language);

  // Keep a ref in sync with the latest session id to avoid stale closures
  useEffect(() => {
    voiceSessionIdRef.current = voiceSessionId;
  }, [voiceSessionId]);

  useEffect(() => {
    if (!isOpen) {
      // =====================================================================
      // COMPREHENSIVE CLEANUP ON CLOSE - NO CACHE/MEMORY BETWEEN SESSIONS
      // =====================================================================
      setIsMinimized(false);
      setIsMaximized(false);
      try { stopListening(); } catch { }
      cleanupAudio();
      // Stop screen share on close
      try {
        screenStreamRef.current?.getTracks()?.forEach(t => { try { t.stop(); } catch { } });
      } catch { }
      screenStreamRef.current = null;
      setIsScreenSharing(false);

      // Clear ALL voice session state
      setVoiceMessages([]);
      setVoiceSessionId(null);
      voiceSessionIdRef.current = null;

      // Clear TTS queue
      ttsQueueRef.current = [];
      ttsStopped.current = false;

      // Clear ALL agent state - fresh slate
      setAgentAutoMode(false);
      setAgentCursorPosition({ x: 50, y: 50 });
      setAgentCurrentAction(null);
      setAgentGoal(null);
      setVerificationState('idle');
      setVerificationMessage('');
      setAgentZeroMode(false);
      setLatestScreenCapture(null);

      // Clear generation/UI state
      setActiveGenerationMode(null);
      setShowSettings(false);
      setShowItemsPanel(false);
      setShowConversationPanel(false);
      setShowAgentController(false);
      setShowWebResults(false);

      setError(null);
      setIsGenerating(false);
      setIsSpeaking(false);

      // Delete any cached session from localStorage
      try { localStorage.removeItem('voice_session_id'); } catch { }

      // Tell backend to stop any agent tasks (clean server-side state)
      try { fetch('/api/agent/stop', { method: 'POST' }); } catch { }

      document.body.classList.remove('va-modal-open');
    } else {
      // =====================================================================
      // FRESH START ON OPEN - ALWAYS CREATE NEW SESSION (NO RESTORATION)
      // =====================================================================
      cancelledRef.current = false;
      document.body.classList.add('va-modal-open');

      // Clear any stale localStorage session (don't restore it!)
      try { localStorage.removeItem('voice_session_id'); } catch { }

      // Always create a fresh new session
      (async () => {
        try {
          const res = await fetch('/api/voice/session', {
            method: 'POST',
            headers: getApiHeaders(),
            body: JSON.stringify({ title: assistantName }),
          });
          const isJson = res.headers.get('Content-Type')?.includes('application/json');
          if (res.ok && isJson) {
            const j = await res.json();
            if (j.success && j.data && j.data.id) {
              const sid = j.data.id;
              if (!cancelledRef.current) {
                setVoiceSessionId(sid);
                voiceSessionIdRef.current = sid;
              }
            }
          }
          if (!cancelledRef.current) {
            try { if (!isMuted) startListening(); } catch { }
          }
        } catch { }
      })();
    }
    return () => {
      cancelledRef.current = true;
      document.body.classList.remove('va-modal-open');
    };
  }, [isOpen, startListening, stopListening, assistantName, isMuted]);

  // Centralized close handler: COMPLETELY clear ALL state (no memory between sessions)
  const handleClose = useCallback(async () => {
    // Delete server-side voice session
    try {
      const sid = voiceSessionId || '';
      if (sid) {
        await fetch(`/api/voice/session/${encodeURIComponent(sid)}`, { method: 'DELETE' });
      }
    } catch { }

    // Stop any running agent tasks on server
    try {
      await fetch('/api/agent/stop', { method: 'POST' });
    } catch { }

    // Clear localStorage completely
    try { localStorage.removeItem('voice_session_id'); } catch { }

    // Clear all state (the useEffect will handle most of this, but be explicit)
    setVoiceSessionId(null);
    setVoiceMessages([]);

    // Close the modal - the useEffect cleanup will handle the rest
    onClose();
  }, [onClose, voiceSessionId]);

  // Reset session mid-conversation: creates fresh session without closing window
  const handleResetSession = useCallback(async () => {
    // Stop any running agent tasks
    try {
      await fetch('/api/agent/stop', { method: 'POST' });
    } catch { }

    // Delete current voice session from server
    try {
      const sid = voiceSessionId || '';
      if (sid) {
        await fetch(`/api/voice/session/${encodeURIComponent(sid)}`, { method: 'DELETE' });
      }
    } catch { }

    // Clear localStorage
    try { localStorage.removeItem('voice_session_id'); } catch { }

    // Clear ALL state for fresh start
    setVoiceSessionId(null);
    setVoiceMessages([]);
    setAgentAutoMode(false);
    setAgentCursorPosition({ x: 50, y: 50 });
    setAgentCurrentAction(null);
    setAgentGoal(null);
    setVerificationState('idle');
    setVerificationMessage('');
    setAgentZeroMode(false);
    setActiveGenerationMode(null);
    setShowWebResults(false);
    ttsQueueRef.current = [];
    ttsStopped.current = false;

    // Create a fresh new session
    try {
      const res = await fetch('/api/voice/session', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({ title: assistantName }),
      });
      const isJson = res.headers.get('Content-Type')?.includes('application/json');
      if (res.ok && isJson) {
        const j = await res.json();
        if (j.success && j.data && j.data.id) {
          setVoiceSessionId(j.data.id);
          voiceSessionIdRef.current = j.data.id;
        }
      }
    } catch { }
  }, [voiceSessionId, assistantName]);

  const cleanupAudio = () => {
    try {
      if (audioUrlRef.current) { URL.revokeObjectURL(audioUrlRef.current); audioUrlRef.current = null; }
    } catch { }
  };

  // Screen share helpers
  const startScreenShare = useCallback(async () => {
    if (isScreenSharing) return;
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia({ video: { cursor: 'always' } as any, audio: false } as any);
      screenStreamRef.current = stream;
      if (screenVideoRef.current) {
        (screenVideoRef.current as any).srcObject = stream;
        try { await screenVideoRef.current.play(); } catch { }
      }
      setIsScreenSharing(true);
      const [track] = stream.getVideoTracks();
      if (track) {
        track.addEventListener('ended', () => {
          try { stopScreenShare(); } catch { }
        }, { once: true } as any);
      }
    } catch (e: any) {
      setError(e?.message || 'Screen share failed');
      setIsScreenSharing(false);
    }
  }, [isScreenSharing]);

  const stopScreenShare = useCallback(() => {
    try {
      screenStreamRef.current?.getTracks()?.forEach(t => { try { t.stop(); } catch { } });
    } catch { }
    screenStreamRef.current = null;
    if (screenVideoRef.current) {
      try { (screenVideoRef.current as any).srcObject = null; } catch { }
    }
    setIsScreenSharing(false);
  }, []);

  const captureScreenDataUrl = useCallback((): string | null => {
    const video = screenVideoRef.current;
    if (!video || !isScreenSharing) return null;
    const w = (video as any).videoWidth || (video as any).clientWidth || 0;
    const h = (video as any).videoHeight || (video as any).clientHeight || 0;
    if (!w || !h) return null;
    const maxW = 1280;
    const scale = Math.min(1, maxW / w);
    const cw = Math.max(1, Math.floor(w * scale));
    const ch = Math.max(1, Math.floor(h * scale));
    const canvas = document.createElement('canvas');
    canvas.width = cw; canvas.height = ch;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;
    ctx.drawImage(video as any, 0, 0, cw, ch);
    try {
      const dataUrl = canvas.toDataURL('image/png', 0.92 as any);
      setLatestScreenCapture(dataUrl);
      return dataUrl;
    } catch {
      return null;
    }
  }, [isScreenSharing]);

  // Execute agent action via backend system automation (pyautogui)
  // Passes video dimensions for precise coordinate mapping within the shared region
  const executeAgentAction = async (instructions: any) => {
    const { type, target, text, url, direction, amount_pixels } = instructions;

    // Get video dimensions for coordinate mapping
    const video = screenVideoRef.current;
    const videoWidth = video?.videoWidth || 0;
    const videoHeight = video?.videoHeight || 0;

    // Try to get window title from the screen share track
    let windowTitle = '';
    try {
      const stream = screenStreamRef.current;
      if (stream) {
        const track = stream.getVideoTracks()[0];
        if (track) {
          const label = track.label || '';
          // Extract window title from track label (format varies by browser)
          // Chrome: "screen:0:0" for full screen, "window:123:Application Name" for window
          if (label.includes(':')) {
            const parts = label.split(':');
            if (parts.length >= 3) {
              windowTitle = parts.slice(2).join(':');
            }
          } else {
            windowTitle = label;
          }
        }
      }
    } catch { }

    // Base payload with video dimensions for coordinate mapping
    const basePayload = {
      video_width: videoWidth,
      video_height: videoHeight,
      window_title: windowTitle
    };

    try {
      switch (type) {
        case 'click':
          if (target?.x_percent !== undefined && target?.y_percent !== undefined) {
            // Call backend system automation for actual mouse click
            const res = await fetch('/api/agent/system-action', {
              method: 'POST',
              headers: getApiHeaders(),
              body: JSON.stringify({
                ...basePayload,
                action: 'click',
                x_percent: target.x_percent,
                y_percent: target.y_percent,
                double_click: false
              })
            });
            const data = await res.json();
            if (data.success) {
              console.log(`Agent clicked at (${data.data?.x}, ${data.data?.y}) - region: ${data.data?.region?.detection_method}`);
            } else {
              console.error('System click failed:', data.error);
            }
          }
          break;

        case 'type':
          if (text) {
            // First click on target if provided, then type
            if (target?.x_percent !== undefined && target?.y_percent !== undefined) {
              await fetch('/api/agent/system-action', {
                method: 'POST',
                headers: getApiHeaders(),
                body: JSON.stringify({
                  ...basePayload,
                  action: 'click',
                  x_percent: target.x_percent,
                  y_percent: target.y_percent
                })
              });
              // Small delay to let focus settle
              await new Promise(r => setTimeout(r, 200));
            }
            // Now type the text
            const res = await fetch('/api/agent/system-action', {
              method: 'POST',
              headers: getApiHeaders(),
              body: JSON.stringify({ ...basePayload, action: 'type', text })
            });
            const data = await res.json();
            if (data.success) {
              console.log(`Agent typed: ${text}`);
            } else {
              console.error('System type failed:', data.error);
            }
          }
          break;

        case 'scroll':
          const scrollAmount = Math.ceil((amount_pixels || 300) / 100); // Convert pixels to scroll clicks
          const res = await fetch('/api/agent/system-action', {
            method: 'POST',
            headers: getApiHeaders(),
            body: JSON.stringify({
              ...basePayload,
              action: 'scroll',
              direction: direction || 'down',
              amount: scrollAmount,
              // Even for scroll, pass target coords if available
              x_percent: target?.x_percent,
              y_percent: target?.y_percent
            })
          });
          const data = await res.json();
          if (data.success) {
            console.log(`Agent scrolled ${direction} by ${scrollAmount} clicks`);
          } else {
            console.error('System scroll failed:', data.error);
          }
          break;

        case 'navigate':
          // Navigate can't be done via system automation - open URL in browser
          if (url) {
            window.open(url, '_blank');
            console.log(`Agent opened URL: ${url}`);
          }
          break;

        case 'wait':
          await new Promise(resolve => setTimeout(resolve, 2000));
          break;
      }
    } catch (err) {
      console.error('Failed to execute agent action:', err);
    }
  };

  // Intent parser - only trigger agent control when explicitly asked
  // When screen sharing but just chatting, use 'chat' mode to discuss the screen
  // IMPORTANT: When screen sharing, web_search should ONLY trigger on explicit "web search" commands
  const parseIntent = (raw: string, sharingScreen: boolean): { kind: 'video' | 'flashcard' | 'exam' | 'web_search' | 'graph' | 'agent_control' | 'chat'; prompt: string } => {
    const text = raw.trim().toLowerCase();

    // Generation commands (same with or without screen sharing)
    if (/^(plot|graph|draw|show (me )?the graph)/.test(text)) return { kind: 'graph', prompt: raw.replace(/^(plot|graph|draw|show (me )?the graph( of)?)/i, '').trim() || raw };
    if (/(^|\b)(make|create|generate) (a |an )?video\b/.test(text)) return { kind: 'video', prompt: raw };

    // Relaxation of flashcard detection to match backend robustness
    // If user mentions flashcards and any intent verb, assume they want flashcards
    const hasFlashcard = /\bflashcards?\b/.test(text) || /flashcard set/.test(text);
    const hasIntent = /(make|create|generate|build|set|study|review|give|show|want|need)/.test(text);
    if (hasFlashcard && (hasIntent || /(^|\b)(make|create|generate) (a |an )?flashcards?\b/.test(text))) {
      return { kind: 'flashcard', prompt: raw };
    }

    if (/(practice exam|exam|test|quiz)/.test(text) && /(make|create|generate)/.test(text)) return { kind: 'exam', prompt: raw };

    // When SCREEN SHARING: prioritize agent control over web search
    if (sharingScreen) {
      // Only trigger web search if user EXPLICITLY says "web search" or "search the web"
      if (/\b(search the web|web search|google search|internet search)\b/i.test(text)) {
        return { kind: 'web_search', prompt: raw.replace(/^(web )?search( for)?/i, '').trim() || raw };
      }

      // Agent control for screen-based actions (search on YouTube, search in browser, etc.)
      const hasScreenActionVerb = /(search|find|look|click|tap|press|type|enter|fill|scroll|navigate|open|close|go to|move to|select|choose|submit|drag|hover)/i.test(text);
      const hasScreenTarget = /(youtube|browser|screen|here|there|app|window|page|button|link|menu|form|field|input|tab|icon|checkbox|dropdown|slider|text.?box|search.?bar|url|address|that|this|it)/i.test(text);

      if (hasScreenActionVerb && hasScreenTarget) {
        return { kind: 'agent_control', prompt: raw };
      }

      // Default to chat mode when screen sharing (to describe what's on screen)
      return { kind: 'chat', prompt: raw };
    }

    // NOT screen sharing: normal web search detection
    if (/^(web )?search\b/.test(text) || /(search|look up|find)\b/.test(text)) {
      return { kind: 'web_search', prompt: raw.replace(/^(web )?search( for)?/i, '').trim() || raw };
    }

    // AGENT CONTROL: Only when user explicitly asks to control/interact with screen elements
    // Must use action verbs AND screen-related words
    const hasActionVerb = /(click|tap|press|type|enter|fill|scroll|navigate|open|close|go to|move to|select|choose|submit|drag|hover|right.?click|double.?click)/i.test(text);
    const hasTargetWord = /(button|link|menu|form|field|input|page|tab|window|icon|checkbox|dropdown|slider|text.?box|search.?bar|url|address|here|there|that|this|it)/i.test(text);
    const hasControlPhrase = /(take control|control (my|the) screen|do it for me|help me (click|type|fill|navigate|scroll)|can you (click|type|fill|navigate|scroll))/i.test(text);

    if ((hasActionVerb && hasTargetWord) || hasControlPhrase) {
      return { kind: 'agent_control', prompt: raw };
    }

    // Everything else is chat (including questions about the screen when sharing)
    return { kind: 'chat', prompt: raw };
  };

  // Agent Zero streamlined handler
  const handleAgentZeroAction = useCallback(async (prompt: string): Promise<{ mode: string; text?: string; action?: any; executed?: boolean; status?: string }> => {
    const screenshot = captureScreenDataUrl();
    if (!screenshot) {
      return { mode: 'response', text: 'Could not capture screen. Make sure screen sharing is active.' };
    }

    const video = screenVideoRef.current;
    const videoWidth = video?.videoWidth || 0;
    const videoHeight = video?.videoHeight || 0;

    try {
      const res = await fetch('/api/agent-zero/action', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({
          prompt,
          image_data: screenshot,
          video_width: videoWidth,
          video_height: videoHeight
        })
      });

      if (!res.ok) {
        return { mode: 'response', text: `Agent Zero error: ${res.status}` };
      }

      const data = await res.json();
      if (data.success) {
        return data.data;
      } else {
        return { mode: 'response', text: data.error || 'Agent Zero failed' };
      }
    } catch (err: any) {
      return { mode: 'response', text: err?.message || 'Agent Zero request failed' };
    }
  }, [captureScreenDataUrl]);

  // Verification-first action executor
  // Implements: Propose → Show Red Dot → Verify → (Adjust if needed) → Execute
  const verifyAndExecute = useCallback(async (
    goal: string,
    actionHistory: string[]
  ): Promise<{ success: boolean; completed: boolean; action?: any; error?: string }> => {
    const video = screenVideoRef.current;
    const videoWidth = video?.videoWidth || 0;
    const videoHeight = video?.videoHeight || 0;

    // Step 1: Propose an action
    setVerificationState('proposing');
    setVerificationMessage('Analyzing screen...');

    const screenshot = captureScreenDataUrl();
    if (!screenshot) {
      setVerificationState('failed');
      setVerificationMessage('Screen capture failed');
      return { success: false, completed: false, error: 'Could not capture screen' };
    }

    try {
      const proposeRes = await fetch('/api/agent/propose', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({
          image_data: screenshot,
          goal,
          action_history: actionHistory.slice(-5)
        })
      });

      if (!proposeRes.ok) {
        setVerificationState('failed');
        setVerificationMessage('Proposal failed');
        return { success: false, completed: false, error: `Proposal failed: ${proposeRes.status}` };
      }

      const proposeData = await proposeRes.json();
      if (!proposeData.success) {
        setVerificationState('failed');
        setVerificationMessage(proposeData.error || 'Unknown error');
        return { success: false, completed: false, error: proposeData.error };
      }

      const proposal = proposeData.data.proposal;

      // Check for done action
      if (proposal.action_type === 'done') {
        setVerificationState('verified');
        setVerificationMessage('Task complete!');
        return { success: true, completed: true, action: proposal };
      }

      // Step 2: Move cursor to proposed position (show red dot)
      setAgentCursorPosition({ x: proposal.x_percent, y: proposal.y_percent });
      setAgentCurrentAction({
        type: proposal.action_type,
        description: proposal.element_label || proposal.reasoning,
        target: proposal.element_label
      });
      setVerificationState('verifying');
      setVerificationMessage(`Checking: ${proposal.element_label || proposal.element_type}...`);

      // Move real cursor to position for verification
      await fetch('/api/agent/move-cursor', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({
          x_percent: proposal.x_percent,
          y_percent: proposal.y_percent,
          video_width: videoWidth,
          video_height: videoHeight
        })
      });

      // Wait for cursor to settle
      await new Promise(r => setTimeout(r, 300));

      // Step 3: Skip verification for high confidence, otherwise verify
      let finalX = proposal.x_percent;
      let finalY = proposal.y_percent;
      let verificationAttempts = 0;
      const maxAttempts = 3;

      if (!proposal.skip_verification) {
        while (verificationAttempts < maxAttempts) {
          verificationAttempts++;

          // Capture new screenshot with cursor position
          const verifyScreenshot = captureScreenDataUrl();
          if (!verifyScreenshot) break;

          const verifyRes = await fetch('/api/agent/verify', {
            method: 'POST',
            headers: getApiHeaders(),
            body: JSON.stringify({
              image_data: verifyScreenshot,
              x_percent: finalX,
              y_percent: finalY,
              element_type: proposal.element_type,
              element_label: proposal.element_label
            })
          });

          if (!verifyRes.ok) break;
          const verifyData = await verifyRes.json();
          if (!verifyData.success) break;

          const verification = verifyData.data;

          if (verification.verified) {
            // Verification passed!
            setVerificationState('verified');
            setVerificationMessage('Confirmed!');
            await new Promise(r => setTimeout(r, 200)); // Brief green flash
            break;
          } else if (verification.corrected_x !== null && verification.corrected_y !== null) {
            // Adjustment needed
            setVerificationState('adjusting');
            setVerificationMessage('Adjusting position...');
            finalX = verification.corrected_x;
            finalY = verification.corrected_y;

            // Animate cursor to new position
            setAgentCursorPosition({ x: finalX, y: finalY });

            // Move real cursor
            await fetch('/api/agent/move-cursor', {
              method: 'POST',
              headers: getApiHeaders(),
              body: JSON.stringify({
                x_percent: finalX,
                y_percent: finalY,
                video_width: videoWidth,
                video_height: videoHeight
              })
            });

            await new Promise(r => setTimeout(r, 400));
          } else if (!verification.element_found) {
            // Element not found
            setVerificationState('failed');
            setVerificationMessage('Element not found');
            return { success: false, completed: false, error: 'Target element not found on screen' };
          }
        }
      } else {
        // High confidence - brief verification state then proceed
        setVerificationState('verified');
        setVerificationMessage('High confidence');
        await new Promise(r => setTimeout(r, 150));
      }

      // Step 4: Execute the verified action
      setVerificationState('idle');
      setVerificationMessage('');

      const execRes = await fetch('/api/agent/execute-verified', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({
          action_type: proposal.action_type,
          x_percent: finalX,
          y_percent: finalY,
          text: proposal.text,
          scroll_direction: proposal.scroll_direction,
          video_width: videoWidth,
          video_height: videoHeight
        })
      });

      if (!execRes.ok) {
        return { success: false, completed: false, error: `Execution failed: ${execRes.status}` };
      }

      const execData = await execRes.json();
      return {
        success: execData.data?.executed ?? false,
        completed: false,
        action: { ...proposal, x_percent: finalX, y_percent: finalY }
      };

    } catch (err: any) {
      setVerificationState('failed');
      setVerificationMessage(err?.message || 'Error');
      return { success: false, completed: false, error: err?.message };
    }
  }, [captureScreenDataUrl]);

  const generateAndSpeak = useCallback(async (text: string) => {
    // 1. Check for local avatar commands first
    if (parseAvatarCommand(text)) {
      return; // Handled locally, no need to call LLM
    }

    const userMessage: Message = { id: crypto.randomUUID(), role: 'user', content: text, timestamp: new Date() };
    setVoiceMessages(prev => [...prev, userMessage]);
    setIsGenerating(true);

    // 2. Prepare system instruction with personality and name
    // In Japanese (VoiceVox) mode, use katakana for the user's name so TTS pronounces it correctly
    const voiceName = getVoiceUserName(userName, voiceLang);
    const systemInstruction = `
System Instruction:
You are ${voiceName ? `talking to ${voiceName}, and ` : ''}an AI assistant named ${visualizerMode === 'ren' ? 'Ren' : 'Rika'}. 
Your personality: humorous, brief, and cold—but genuinely helpful.
Keep responses short and to the point. Use dry wit and deadpan humor when appropriate.
Be direct and matter-of-fact; avoid being warm or effusive. Still solve problems effectively.
Occasionally use ${voiceName || 'the user'}'s name when it fits. When responding in Japanese, always use the user's name in katakana (e.g. ザヤン for Zayan).
    `.trim();

    const fullPrompt = `${systemInstruction}\n\nUser: ${text}`;

    // Agent Zero Mode: strictly agent-only when enabled
    if (agentZeroMode && isScreenSharing) {
      try {
        stopListening();
      } catch { }

      setAgentAutoMode(true);
      let loopCount = 0;
      const maxLoops = 20;

      while (loopCount < maxLoops) {
        loopCount++;
        const result = await handleAgentZeroAction(text);

        if (result.mode === 'response') {
          // Speak the response
          const responseText = result.text || '';
          setVoiceMessages(prev => [...prev, { id: crypto.randomUUID(), role: 'assistant', content: responseText, timestamp: new Date() }]);

          // TTS
          setIsSpeaking(true);
          try {
            const cleanedText = cleanMarkdownForTTS(responseText);
            const endpoint = voiceLang === 'ja' ? '/api/tts/voicevox' : '/api/tts/deepgram';
            const body = voiceLang === 'ja' ? { text: cleanedText, speaker: voicevoxStyleId } : { text: cleanedText };
            const tts = await fetch(endpoint, { method: 'POST', headers: getApiHeaders(), body: JSON.stringify(body) });
            if (tts.ok) {
              const ttsBlob = await tts.blob();
              cleanupAudio();
              const url = URL.createObjectURL(ttsBlob);
              audioUrlRef.current = url;
              if (audioElRef.current) {
                audioElRef.current.src = url;
                await new Promise<void>(resolve => {
                  audioElRef.current!.onended = () => resolve();
                  audioElRef.current!.onerror = () => resolve();
                  audioElRef.current!.play().catch(() => resolve());
                });
              }
            }
          } catch { }
          setIsSpeaking(false);
          break;
        }

        if (result.mode === 'action') {
          const action = result.action || {};

          // Update UI with action
          if (action.x_percent !== undefined) {
            setAgentCursorPosition({ x: action.x_percent, y: action.y_percent || 50 });
          }
          setAgentCurrentAction({
            type: action.type || 'action',
            description: action.target || '',
            target: action.target
          });

          // Check for completion
          if (action.type === 'done' || result.status === 'completed') {
            setVoiceMessages(prev => [...prev, { id: crypto.randomUUID(), role: 'assistant', content: 'Done!', timestamp: new Date() }]);
            break;
          }

          // Action was executed by backend, wait for screen update
          if (result.executed) {
            const delay = action.type === 'type' ? 1000 : action.type === 'click' ? 800 : 500;
            await new Promise(r => setTimeout(r, delay));
          }
        }
      }

      setAgentAutoMode(false);
      setAgentCurrentAction(null);
      setIsGenerating(false);
      if (!isMuted) {
        try { startListening(); } catch { }
      }
      return;
    }

    const { kind, prompt } = parseIntent(text, isScreenSharing);

    if (kind === 'agent_control') {
      try {
        if (!isScreenSharing) {
          await startScreenShare();
          await new Promise(r => setTimeout(r, 500));
        }
        setAgentGoal(prompt);
        setAgentAutoMode(true);
        const assistantResponse = `Working on it! Let me analyze the screen and help you with that...`;
        setVoiceMessages(prev => [...prev, { id: crypto.randomUUID(), role: 'assistant', content: assistantResponse, timestamp: new Date() }]);
        setIsSpeaking(true);
        try { stopListening(); } catch { }
        const speakPromise = (async () => {
          try {
            const endpoint = voiceLang === 'ja' ? '/api/tts/voicevox' : '/api/tts/deepgram';
            const speakText = voiceLang === 'ja' ? 'わかりました' : 'Working on it';
            const body = voiceLang === 'ja' ? { text: speakText, speaker: voicevoxStyleId } : { text: speakText };
            const tts = await fetch(endpoint, { method: 'POST', headers: getApiHeaders(), body: JSON.stringify(body) });
            if (tts.ok) {
              const ttsBlob = await tts.blob();
              cleanupAudio();
              const url = URL.createObjectURL(ttsBlob);
              audioUrlRef.current = url;
              if (audioElRef.current) {
                audioElRef.current.src = url;
                audioElRef.current.onended = () => setIsSpeaking(false);
                audioElRef.current.onerror = () => setIsSpeaking(false);
                await audioElRef.current.play();
              }
            } else { setIsSpeaking(false); }
          } catch { setIsSpeaking(false); }
        })();

        const runAgentLoop = async () => {
          let loopCount = 0;
          const maxLoops = 35;
          const actionHistory: string[] = [];
          let lastError: string | null = null;

          // Track action signatures for deduplication
          const actionSignatures: string[] = [];
          let consecutiveSameAction = 0;
          let lastActionSignature = '';

          while (loopCount < maxLoops) {
            loopCount++;

            try {
              // Use the verification loop
              const result = await verifyAndExecute(prompt, actionHistory);

              if (result.completed) {
                // Task is done!
                setVoiceMessages(prev => [...prev, {
                  id: crypto.randomUUID(),
                  role: 'assistant',
                  content: 'Done! I\'ve completed the task.',
                  timestamp: new Date()
                }]);
                break;
              }

              if (!result.success) {
                // Error occurred
                if (result.error?.includes('not found')) {
                  // Element not found - report and stop
                  lastError = result.error;
                  break;
                }
                // Other error - retry
                await new Promise(r => setTimeout(r, 1000));
                continue;
              }

              // Success - record action and check for repetition
              if (result.action) {
                const action = result.action;
                let actionDesc = `${action.action_type}`;
                if (action.element_label) actionDesc += `: ${action.element_label}`;
                if (action.text) actionDesc += ` "${action.text.slice(0, 30)}"`;
                actionHistory.push(actionDesc);

                // Create action signature for deduplication
                const x = Math.round(action.x_percent || 50);
                const y = Math.round(action.y_percent || 50);
                const sig = `${action.action_type}:${x}:${y}:${(action.text || '').slice(0, 20)}`;

                // Check for repetition
                if (sig === lastActionSignature) {
                  consecutiveSameAction++;

                  // If same action 3+ times, we're stuck
                  if (consecutiveSameAction >= 3) {
                    lastError = `Stuck repeating action: ${action.action_type}. The screen may not be responding.`;
                    setVoiceMessages(prev => [...prev, {
                      id: crypto.randomUUID(),
                      role: 'assistant',
                      content: `I seem to be stuck repeating the same action. Let me stop and you can try a different approach.`,
                      timestamp: new Date()
                    }]);
                    break;
                  }
                } else {
                  consecutiveSameAction = 0;
                }
                lastActionSignature = sig;
                actionSignatures.push(sig);

                // Show what we're doing
                if (loopCount <= 3 || loopCount % 3 === 0) {
                  setVoiceMessages(prev => [...prev, {
                    id: crypto.randomUUID(),
                    role: 'assistant',
                    content: `${action.action_type === 'click' ? 'Clicking' : action.action_type === 'type' ? 'Typing' : action.action_type === 'scroll' ? 'Scrolling' : 'Executing'}: ${action.element_label || action.text || '...'}`,
                    timestamp: new Date()
                  }]);
                }
              }

              // Wait for screen to update after action (longer waits for better detection)
              const delay = result.action?.action_type === 'type' ? 1500 :
                result.action?.action_type === 'click' ? 1000 : 600;
              await new Promise(r => setTimeout(r, delay));

            } catch (err: any) {
              console.error('Agent loop error:', err);
              lastError = err?.message || 'Agent error';
              break;
            }
          }

          // Cleanup
          setVerificationState('idle');
          setVerificationMessage('');

          if (loopCount >= maxLoops && !lastError) {
            setVoiceMessages(prev => [...prev, {
              id: crypto.randomUUID(),
              role: 'assistant',
              content: 'I\'ve been working on this for a while. Let me know if you\'d like me to continue.',
              timestamp: new Date()
            }]);
          }

          if (lastError) {
            setVoiceMessages(prev => [...prev, {
              id: crypto.randomUUID(),
              role: 'assistant',
              content: `I encountered an issue: ${lastError}`,
              timestamp: new Date()
            }]);
          }

          setAgentAutoMode(false);
          setAgentCurrentAction(null);
          setIsGenerating(false);
        };
        await Promise.all([speakPromise, runAgentLoop()]);
      } catch (e: any) {
        setError(e?.message || 'Agent control failed');
        setAgentAutoMode(false);
      }
      setIsGenerating(false);
      return;
    }

    if (kind !== 'chat') {
      if (kind === 'video' || kind === 'flashcard' || kind === 'exam' || kind === 'graph' || kind === 'web_search') {
        setActiveGenerationMode(kind);
      }
      try {
        let imageDataUrl: string | null = null;
        if (isScreenSharing && autoAttachScreen) {
          try { imageDataUrl = captureScreenDataUrl(); } catch { }
        }
        const res = await fetch('/api/voice/message', {
          method: 'POST', headers: getApiHeaders(),
          body: JSON.stringify({
            session_id: voiceSessionIdRef.current || voiceSessionId || undefined,
            content: prompt,
            language: voiceLang,
            video_mode: kind === 'video', flashcard_mode: kind === 'flashcard', practice_exam_mode: kind === 'exam',
            web_search_mode: kind === 'web_search', graph_mode: kind === 'graph', app_theme: theme,
            ...(imageDataUrl ? { image_data: imageDataUrl, image_filename: 'screen.png' } : {}),
          })
        });
        let j: any = null;
        try { if (res.headers.get('Content-Type')?.includes('application/json')) { j = await res.json(); } } catch { }
        if (j?.success && j.data?.messages) {
          const mapped: Message[] = (j.data.messages || []).map((m: any) => ({ id: String(m.id), role: m.role, content: String(m.content || ''), timestamp: new Date(), ...(m.metadata || {}) }));
          setVoiceMessages(mapped);

          // Add to study items if relevant
          const lastMsg = [...mapped].reverse().find(m => m.role === 'assistant');
          if (lastMsg) {
            if (kind === 'flashcard') addVoiceStudyItem('flashcard', lastMsg);
            else if (kind === 'video') addVoiceStudyItem('video', lastMsg);
            else if (kind === 'exam') addVoiceStudyItem('exam', lastMsg);
            else if (kind === 'graph') addVoiceStudyItem('graph', lastMsg);
          }
          const lastAssistant = [...mapped].reverse().find(mm => mm.role === 'assistant');
          const rawSpeakText = lastAssistant?.content?.slice(0, 220) || 'Generated result';
          const speakText = cleanMarkdownForTTS(rawSpeakText);
          setIsSpeaking(true); try { stopListening(); } catch { }
          // Auto-open web results panel when web search completes
          if (kind === 'web_search') {
            setShowWebResults(true);
          }
          try {
            let textForTTS = speakText;
            if (voiceLang === 'ja') {
              try {
                const translateRes = await fetch('/api/translate', {
                  method: 'POST',
                  headers: getApiHeaders(),
                  body: JSON.stringify({ text: speakText, target_lang: 'ja' })
                });
                if (translateRes.ok) {
                  const translateData = await translateRes.json();
                  textForTTS = translateData.data?.translated || speakText;
                }
              } catch { textForTTS = speakText; }
            }
            const endpoint = voiceLang === 'ja' ? '/api/tts/voicevox' : '/api/tts/deepgram';
            const body = voiceLang === 'ja' ? { text: textForTTS, speaker: voicevoxStyleId } : { text: textForTTS };
            const tts = await fetch(endpoint, { method: 'POST', headers: getApiHeaders(), body: JSON.stringify(body) });
            if (tts.ok) { const ttsBlob = await tts.blob(); cleanupAudio(); const url = URL.createObjectURL(ttsBlob); audioUrlRef.current = url; if (audioElRef.current) { audioElRef.current.src = url; audioElRef.current.onended = () => setIsSpeaking(false); audioElRef.current.onerror = () => setIsSpeaking(false); await audioElRef.current.play(); } } else { setIsSpeaking(false); }
          } catch { setIsSpeaking(false); }
        }
        setIsGenerating(false);
      } catch (e: any) { setError(e?.message || `${assistantName} error`); setIsGenerating(false); setIsSpeaking(false); }
      return;
    }

    try {
      const assistantMsgId = crypto.randomUUID();
      setVoiceMessages(prev => [...prev, { id: assistantMsgId, role: 'assistant', content: '...', timestamp: new Date() }]);
      let fullResponse = '';
      let sentenceBuffer = '';
      // Use refs for TTS queue so stop button can clear it
      ttsQueueRef.current = [];
      ttsStopped.current = false;
      let isTTSRunning = false;
      const speakNextInQueue = async () => {
        if (isTTSRunning || ttsQueueRef.current.length === 0 || ttsStopped.current) return;
        isTTSRunning = true;
        setIsSpeaking(true);
        try { stopListening(); } catch { }
        while (ttsQueueRef.current.length > 0 && !ttsStopped.current) {
          const sentence = ttsQueueRef.current.shift()!;
          try {
            // Japanese: stream already outputs Japanese when language=ja, so no translation needed
            const textForTTS = sentence;
            const endpoint = voiceLang === 'ja' ? '/api/tts/voicevox' : '/api/tts/deepgram';
            const body = voiceLang === 'ja' ? { text: textForTTS, speaker: voicevoxStyleId } : { text: textForTTS };
            const tts = await fetch(endpoint, { method: 'POST', headers: getApiHeaders(), body: JSON.stringify(body) });
            if (tts.ok) {
              const ttsBlob = await tts.blob();
              cleanupAudio();
              const url = URL.createObjectURL(ttsBlob);
              audioUrlRef.current = url;
              if (audioElRef.current) {
                audioElRef.current.src = url;
                await new Promise<void>((resolve) => {
                  audioElRef.current!.onended = () => resolve();
                  audioElRef.current!.onerror = () => resolve();
                  audioElRef.current!.play().catch(() => resolve());
                });
              }
            }
          } catch { }
        }
        isTTSRunning = false;
        setIsSpeaking(false);
      };
      const cleanForSpeech = (txt: string): string => {
        let cleaned = txt;
        cleaned = cleaned.replace(/\$[^$]+\$/g, '');
        cleaned = cleaned.replace(/\$/g, '');
        cleaned = cleaned.replace(/\^2/g, ' squared');
        cleaned = cleaned.replace(/\^3/g, ' cubed');
        return cleaned.trim();
      };
      let imageDataUrl: string | null = null;
      if (isScreenSharing && autoAttachScreen) {
        try { imageDataUrl = captureScreenDataUrl(); } catch { }
      }
      const response = await fetch('/api/voice/stream', {
        method: 'POST',
        headers: getApiHeaders(),
        body: JSON.stringify({
          message: fullPrompt, // Use enriched prompt
          language: voiceLang, // ja = stream in Japanese (no per-chunk translation)
          ...(imageDataUrl ? { image_data: imageDataUrl } : {})
        }),
      });
      if (!response.ok) throw new Error(`Stream failed: ${response.status}`);
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      if (reader) {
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
                setVoiceMessages(prev => {
                  const updated = [...prev];
                  const idx = updated.findIndex(m => m.id === assistantMsgId);
                  if (idx >= 0) updated[idx] = { ...updated[idx], content: fullResponse };
                  return updated;
                });
                // English: . ! ?  |  Japanese: 。 ！ ？  (also 、 for shorter chunks when ja)
                const sentenceEnders = voiceLang === 'ja'
                  ? /([。！？、.!?])\s*/g
                  : /([.!?])\s*/g;
                let match;
                let lastEnd = 0;
                while ((match = sentenceEnders.exec(sentenceBuffer)) !== null) {
                  const sentence = sentenceBuffer.slice(lastEnd, match.index + 1).trim();
                  const minLen = voiceLang === 'ja' ? 3 : 5;  // Japanese: speak shorter chunks sooner
                  if (sentence.length > minLen && !ttsStopped.current) {
                    const cleanedSentence = cleanForSpeech(sentence);
                    if (cleanedSentence) {
                      ttsQueueRef.current.push(cleanedSentence);
                      speakNextInQueue();
                    }
                  }
                  lastEnd = match.index + match[0].length;
                }
                sentenceBuffer = sentenceBuffer.slice(lastEnd);
              }
              if (data.type === 'done') {
                if (sentenceBuffer.trim().length > 0 && !ttsStopped.current) {
                  const cleanedSentence = cleanForSpeech(sentenceBuffer.trim());
                  if (cleanedSentence) {
                    ttsQueueRef.current.push(cleanedSentence);
                    speakNextInQueue();
                  }
                }
              }
            } catch { }
          }
        }
      }
      // Trigger avatar gesture based on the full response content
      const detectedGesture = detectGestureFromText(fullResponse);
      if (detectedGesture !== 'none') {
        setCurrentGesture(detectedGesture);
        // Reset gesture after animation completes
        setTimeout(() => setCurrentGesture('none'), 3000);
      }
      setIsGenerating(false);
    } catch (e: any) { setError(e?.message || `${assistantName} error`); setIsGenerating(false); setIsSpeaking(false); }
  }, [voiceSessionId, voiceLang, theme, stopListening, voicevoxStyleId, isScreenSharing, autoAttachScreen, captureScreenDataUrl, assistantName, startListening, agentZeroMode, handleAgentZeroAction, isMuted, detectGestureFromText, visualizerMode, userName]);

  useEffect(() => {
    if (!isOpen) return;
    if (transcript !== lastTranscriptRef.current) {
      lastTranscriptRef.current = transcript;
      lastChangeAtRef.current = Date.now();
      if (vadTimerRef.current) window.clearTimeout(vadTimerRef.current);
      vadTimerRef.current = window.setTimeout(async () => {
        const idle = Date.now() - lastChangeAtRef.current;
        const t = lastTranscriptRef.current.trim();
        if (idle >= 900 && t && !isGenerating && !isSpeaking) {
          try { stopListening(); } catch { }
          await generateAndSpeak(t);
        }
      }, 950);
    }
  }, [transcript, isGenerating, isSpeaking, isOpen, generateAndSpeak, stopListening]);

  useEffect(() => {
    if (isOpen && !isSpeaking && !isGenerating) {
      try { if (!isMuted) startListening(); } catch { }
    }
  }, [isSpeaking, isGenerating, isOpen, startListening, isMuted]);

  useEffect(() => {
    if (!isOpen) return;
    try { stopListening(); } catch { }
    try { if (!isMuted) startListening(); } catch { }
  }, [voiceLang, isOpen, startListening, stopListening, isMuted]);

  const handleStopSpeaking = useCallback(() => {
    // Set stop flag first to prevent any new audio from playing
    ttsStopped.current = true;
    // Clear the entire TTS queue
    ttsQueueRef.current = [];
    // Stop current audio
    if (audioElRef.current) {
      audioElRef.current.pause();
      audioElRef.current.currentTime = 0;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    setIsSpeaking(false);
    // Resume listening if not muted
    if (!isMuted) {
      try { startListening(); } catch { }
    }
  }, [isMuted, startListening]);

  // Sync mouth movement with actual audio playback (play/pause/ended)
  useEffect(() => {
    if (!isOpen) {
      setIsAudioPlaying(false);
      return;
    }
    const el = document.getElementById('assistant-audio') as HTMLAudioElement | null;
    if (!el) return;
    const onPlay = () => setIsAudioPlaying(true);
    const onPause = () => setIsAudioPlaying(false);
    const onEnded = () => setIsAudioPlaying(false);
    el.addEventListener('play', onPlay);
    el.addEventListener('pause', onPause);
    el.addEventListener('ended', onEnded);
    return () => {
      el.removeEventListener('play', onPlay);
      el.removeEventListener('pause', onPause);
      el.removeEventListener('ended', onEnded);
    };
  }, [isOpen]);

  const toggleMute = useCallback(() => {
    setIsMuted(prev => {
      const newVal = !prev;
      if (newVal) {
        try { stopListening(); } catch { }
      } else {
        if (!isSpeaking) {
          try { startListening(); } catch { }
        }
      }
      return newVal;
    });
  }, [stopListening, startListening, isSpeaking]);

  const getExpression = useCallback(() => {
    const lastAssistantMessage = [...voiceMessages].reverse().find(m => m.role === 'assistant');
    if (!lastAssistantMessage) return 'neutral';
    const content = lastAssistantMessage.content.toLowerCase();
    if (content.includes('sorry') || content.includes('sad') || content.includes('unfortunate') || content.includes('cry')) return 'sad';
    if (content.includes('angry') || content.includes('mad') || content.includes('frustrated') || content.includes('stop')) return 'angry';
    if (content.includes('wow') || content.includes('shock') || content.includes('surpris') || content.includes('impossible')) return 'shocked';
    if (content.includes('happy') || content.includes('glad') || content.includes('excellent') || content.includes('great')) return 'happy';
    if (content.includes('think') || content.includes('hmm') || content.includes('let me see')) return 'thinking';
    return 'neutral';
  }, [voiceMessages]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {isMinimized ? (
            <motion.div
              key="minimized"
              initial={{ opacity: 0, scale: 0.9, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              className="fixed bottom-4 right-4 z-[99999]"
            >
              <div className="w-[min(360px,92vw)] rounded-2xl border border-gray-200 dark:border-white/10 bg-white/98 dark:bg-[#0A0A0A]/98 backdrop-blur-xl shadow-2xl overflow-hidden ring-1 ring-gray-100 dark:ring-white/5">
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 dark:border-white/5 text-gray-900 dark:text-white bg-gray-50/50 dark:bg-black/20">
                  <div className="flex items-center gap-3">
                    {(isGenerating || isSpeaking) ? (
                      <RenLogoAnimated size={28} />
                    ) : (
                      <RenLogo size={28} />
                    )}
                    <span className="text-sm font-medium">{assistantName}</span>
                    <span className="text-[9px] font-medium text-gray-500 dark:text-white/40 tracking-wide">ALPHA</span>
                    <div className="flex items-center gap-1.5">
                      {isListening && (
                        <span className="text-[11px] font-medium tracking-wide">
                          <span className="status-shimmer-white">Listening</span>
                        </span>
                      )}
                      {isGenerating && (
                        <span className="text-[11px] font-medium tracking-wide">
                          <span className="status-shimmer-white">Reasoning</span>
                        </span>
                      )}
                      {isSpeaking && (
                        <span className="text-[11px] font-medium tracking-wide">
                          <span className="status-shimmer-white">Speaking</span>
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <button onClick={() => setIsMinimized(false)} className="p-1.5 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors" title="Restore">
                      <Maximize2 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => {
                        if (agentAutoMode) {
                          if (confirm('Agent is running. Stop and close?')) {
                            setAgentAutoMode(false);
                            handleClose();
                          }
                          return;
                        }
                        handleClose();
                      }}
                      className={`p-1.5 rounded-lg hover:bg-red-100 dark:hover:bg-red-500/20 text-gray-500 dark:text-white/60 hover:text-red-500 transition-colors ${agentAutoMode ? 'opacity-50' : ''}`}
                      title={agentAutoMode ? "Agent running - click to stop" : "Close"}
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="p-4 text-gray-700 dark:text-white/80 text-sm">
                  <div className="truncate">{voiceMessages[voiceMessages.length - 1]?.content || 'Ready to assist.'}</div>
                </div>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="maximized"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-[99999] flex items-center justify-center bg-black/70 dark:bg-black/85 backdrop-blur-md"
              onClick={() => {
                // Don't close modal if agent mode is active, speaking, or generating
                if (agentAutoMode || isSpeaking || isGenerating) return;
                handleClose();
              }}
            >
              {/* Name Prompt Overlay */}
              <AnimatePresence>
                {showNamePrompt && (
                  <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.9 }}
                    className="absolute inset-0 z-[100000] flex items-center justify-center bg-black/60 backdrop-blur-sm"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="w-[400px] p-6 rounded-2xl bg-white dark:bg-[#1A1A1A] border border-gray-200 dark:border-white/10 shadow-2xl">
                      <h3 className="text-xl font-bold text-gray-900 dark:text-white mb-2">Hello! I'm {visualizerMode === 'ren' ? 'Ren' : 'Rika'}.</h3>
                      <p className="text-gray-600 dark:text-white/60 mb-6">What should I call you?</p>
                      <form onSubmit={handleNameSubmit} className="space-y-4">
                        <input
                          type="text"
                          value={userName}
                          onChange={(e) => setUserName(e.target.value)}
                          placeholder="Enter your name..."
                          className="w-full px-4 py-3 rounded-xl bg-gray-50 dark:bg-black/20 border border-gray-200 dark:border-white/10 text-gray-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-pink-500/50"
                          autoFocus
                        />
                        <button
                          type="submit"
                          disabled={!userName.trim()}
                          className="w-full py-3 rounded-xl bg-gradient-to-r from-pink-500 to-rose-500 text-white font-medium disabled:opacity-50 disabled:cursor-not-allowed hover:opacity-90 transition-opacity"
                        >
                          Nice to meet you!
                        </button>
                      </form>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>

              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className={`${isMaximized ? 'w-[min(2000px,96vw)] h-[min(1100px,92vh)]' : 'w-[min(1100px,92vw)] h-[min(620px,88vh)]'} transition-all duration-500 ease-in-out rounded-2xl border overflow-hidden ${agentAutoMode ? 'border-gray-400 dark:border-white/30 ring-2 ring-gray-300 dark:ring-white/20' : agentZeroMode ? 'border-gray-300 dark:border-white/20' : 'border-gray-200 dark:border-white/10'} bg-white dark:bg-[#0A0A0A] shadow-2xl`}
                onClick={(e) => e.stopPropagation()}
              >
                {/* Header */}
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100 dark:border-white/5 bg-gray-50/50 dark:bg-black/20 backdrop-blur-sm">
                  <div className="flex items-center gap-3 text-gray-900 dark:text-white">
                    {(isGenerating || isSpeaking) ? (
                      <RenLogoAnimated size={32} />
                    ) : (
                      <RenLogo size={32} />
                    )}
                    <div className="flex flex-col">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium">{assistantName}</span>
                        <span className="text-[9px] font-medium text-gray-500 dark:text-white/40 tracking-wide">ALPHA</span>
                      </div>
                      <div className="flex items-center gap-2">
                        {isListening && (
                          <span className="text-[11px] font-medium tracking-wide">
                            <span className="status-shimmer-white">Listening</span>
                          </span>
                        )}
                        {isGenerating && (
                          <span className="text-[11px] font-medium tracking-wide">
                            <span className="status-shimmer-white">Reasoning</span>
                          </span>
                        )}
                        {isSpeaking && (
                          <span className="text-[11px] font-medium tracking-wide">
                            <span className="status-shimmer-white">Speaking</span>
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={() => { setShowItemsPanel(!showItemsPanel); setShowConversationPanel(false); }}
                      className={`p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors ${showItemsPanel ? 'bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white' : ''}`}
                      title="Created Items"
                    >
                      <FileText className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => { setShowConversationPanel(!showConversationPanel); setShowItemsPanel(false); }}
                      className={`p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors ${showConversationPanel ? 'bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white' : ''}`}
                      title="View Conversation"
                    >
                      <MessageCircle className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => setShowAgentController(true)}
                      className="px-3 py-1.5 rounded-xl hover:bg-gray-100 dark:hover:bg-white/10 text-gray-600 dark:text-white/70 transition-all border border-gray-200 dark:border-white/10 flex items-center gap-2 hidden"
                      title="Agent Controller"
                    >
                      <Zap className="w-3.5 h-3.5" />
                      <span className="text-[10px] font-medium">Controller</span>
                    </button>
                    {/* Agent Zero Toggle */}
                    <button
                      onClick={() => setAgentZeroMode(v => !v)}
                      className={`group relative px-3 py-1.5 rounded-xl transition-all duration-300 flex items-center gap-2 ${agentZeroMode
                        ? 'bg-gradient-to-r from-gray-900 to-gray-800 dark:from-white dark:to-gray-100 text-white dark:text-gray-900 shadow-lg ring-1 ring-gray-700 dark:ring-white/20'
                        : 'hover:bg-gray-100 dark:hover:bg-white/10 text-gray-600 dark:text-white/60 border border-gray-200 dark:border-white/10'}`}
                      title={agentZeroMode ? 'Agent Zero: ON (strict agent-only mode)' : 'Agent Zero: OFF (normal mode)'}
                    >
                      <span className={`w-1.5 h-1.5 rounded-full transition-all ${agentZeroMode ? 'bg-emerald-400 animate-pulse' : 'bg-gray-400 dark:bg-white/40'}`} />
                      <span className="text-[10px] font-semibold tracking-wide">Agent Zero</span>
                      <span className="text-[9px] font-medium text-gray-500 dark:text-white/40 tracking-wide">ALPHA</span>
                    </button>
                    <div className="w-px h-5 bg-gray-200 dark:bg-white/10 mx-2" />
                    <button onClick={() => setIsMaximized((v) => !v)} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors" title={isMaximized ? 'Restore size' : 'Maximize'}>
                      {isMaximized ? (<Minimize2 className="w-4 h-4" />) : (<Maximize2 className="w-4 h-4" />)}
                    </button>
                    <button onClick={handleResetSession} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors" title="Reset session">
                      <span className="text-[10px] font-medium">Reset</span>
                    </button>
                    <button onClick={() => setIsMinimized(true)} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/60 transition-colors" title="Minimize">
                      <Minimize2 className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => {
                        if (agentAutoMode) {
                          if (confirm('Agent is currently running. Stop agent and close?')) {
                            setAgentAutoMode(false);
                            handleClose();
                          }
                          return;
                        }
                        handleClose();
                      }}
                      className={`p-2 rounded-lg hover:bg-red-100 dark:hover:bg-red-500/20 text-gray-500 dark:text-white/60 hover:text-red-600 dark:hover:text-red-300 transition-colors ${agentAutoMode ? 'opacity-50' : ''}`}
                      title={agentAutoMode ? "Agent is running - click to stop and close" : "Close"}
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="relative w-full h-[calc(100%-56px)] overflow-hidden">
                  <VoiceConversationPanel
                    isOpen={showConversationPanel}
                    onClose={() => setShowConversationPanel(false)}
                    messages={voiceMessages}
                  />
                  <VoiceItemsPanel
                    isOpen={showItemsPanel}
                    onClose={() => setShowItemsPanel(false)}
                    onOpenItem={(item) => {
                      setIsMinimized(true);
                      openStudySidebar(item.message);
                    }}
                  />
                  <WebResultsPanel
                    isOpen={showWebResults}
                    onClose={() => setShowWebResults(false)}
                    message={[...voiceMessages].reverse().find(m => m.role === 'assistant' && (m.sources || m.digest)) || null}
                  />

                  {/* Agent Mini Viewer - shows screen preview with cursor when agent mode is active */}
                  {agentAutoMode && isScreenSharing && (
                    <AgentMiniViewer
                      videoRef={screenVideoRef}
                      cursorPosition={agentCursorPosition}
                      cursorAction={agentCurrentAction?.type}
                      currentAction={agentCurrentAction}
                      isVisible={true}
                      isAnalyzing={isGenerating}
                      verificationState={verificationState}
                      verificationMessage={verificationMessage}
                      onClose={() => setAgentAutoMode(false)}
                    />
                  )}
                  <div className="absolute inset-0">
                    {visualizerMode === 'ren' ? (
                      <HuoHuoVisualizer
                        audioElementId="assistant-audio"
                        active={isSpeaking}
                        isAudioPlaying={isAudioPlaying}
                        height="100%"
                        expression={getExpression()}
                        followCursor={followCursor}
                        onFollowCursorToggle={setFollowCursor}
                      />
                    ) : (
                      <VRMAvatarVisualizer
                        ref={avatarRef}
                        audioElementId="assistant-audio"
                        active={isSpeaking}
                        isAudioPlaying={isAudioPlaying}
                        height="100%"
                        expression={getExpression()}
                        followCursor={followCursor}
                        onFollowCursorToggle={setFollowCursor}
                        gesture={currentGesture}
                        isAgentZeroActive={agentZeroMode}
                      />
                    )}
                  </div>
                  <AnimatePresence>
                    {activeGenerationMode && (
                      <motion.div
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.9 }}
                        className="absolute inset-0 flex items-center justify-center bg-black/40 backdrop-blur-sm z-20"
                      >
                        <button
                          onClick={() => setActiveGenerationMode(null)}
                          className="absolute top-4 right-4 p-2 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors z-30"
                        >
                          <X className="w-5 h-5" />
                        </button>
                        {activeGenerationMode === 'flashcard' && <FlashcardLoadingAnimation onComplete={() => setActiveGenerationMode(null)} />}
                        {activeGenerationMode === 'video' && <VideoLoadingAnimation onComplete={() => setActiveGenerationMode(null)} sessionId={voiceSessionId || undefined} />}
                        {activeGenerationMode === 'exam' && <ExamLoadingAnimation onComplete={() => setActiveGenerationMode(null)} />}
                        {activeGenerationMode === 'graph' && <GraphLoadingAnimation onComplete={() => setActiveGenerationMode(null)} />}
                        {activeGenerationMode === 'web_search' && (
                          <div className="p-6 rounded-2xl bg-white/95 dark:bg-gray-900/95 backdrop-blur-xl border border-gray-200 dark:border-white/10 shadow-2xl">
                            <WebSearchAnimation
                              prompt={voiceMessages[voiceMessages.length - 1]?.content || 'Searching...'}
                              onComplete={() => setActiveGenerationMode(null)}
                            />
                          </div>
                        )}
                      </motion.div>
                    )}
                  </AnimatePresence>
                  <div className="absolute top-4 left-4 z-10 flex flex-col gap-2">
                    <button
                      onClick={async () => {
                        if (isSpeaking || isGenerating) return;
                        const testText = voiceLang === 'ja' ? '準備できています。ご用件は何でしょうか。' : 'I am awake my student! whats up?';
                        setIsSpeaking(true); try { stopListening(); } catch { }
                        try {
                          const endpoint = voiceLang === 'ja' ? '/api/tts/voicevox' : '/api/tts/deepgram';
                          const body = voiceLang === 'ja' ? { text: testText, speaker: voicevoxStyleId } : { text: testText };
                          let tts = await fetch(endpoint, { method: 'POST', headers: getApiHeaders(), body: JSON.stringify(body) });
                          if (!tts.ok && voiceLang === 'ja') tts = await fetch('/api/tts/deepgram', { method: 'POST', headers: getApiHeaders(), body: JSON.stringify({ text: testText }) });
                          if (tts.ok) { const ttsBlob = await tts.blob(); cleanupAudio(); const url = URL.createObjectURL(ttsBlob); audioUrlRef.current = url; if (audioElRef.current) { audioElRef.current.src = url; audioElRef.current.onended = () => setIsSpeaking(false); audioElRef.current.onerror = () => setIsSpeaking(false); await audioElRef.current.play(); } } else setIsSpeaking(false);
                        } catch { setIsSpeaking(false); }
                      }}
                      className="px-4 py-2.5 rounded-xl bg-white/95 dark:bg-white/10 hover:bg-white dark:hover:bg-white/15 border border-gray-200 dark:border-white/10 backdrop-blur-sm text-gray-700 dark:text-white text-xs font-medium flex items-center gap-2 shadow-lg ring-1 ring-gray-100 dark:ring-white/5 transition-all"
                    >
                      <Moon className="w-3.5 h-3.5" /> Wake me up
                    </button>
                    {isScreenSharing && (
                      <div className="px-4 py-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-500/20 border border-emerald-200 dark:border-emerald-500/30 backdrop-blur-sm text-emerald-700 dark:text-emerald-300 text-xs flex items-center gap-2 shadow-lg ring-1 ring-emerald-100 dark:ring-emerald-500/10">
                        <MonitorUp className="w-3.5 h-3.5" /> Screen Sharing
                      </div>
                    )}
                  </div>

                  {/* Settings button + panel (working layout: bottom-left, no input) */}
                  <div className="absolute bottom-4 left-4 z-10">
                    <button
                      onClick={() => setShowSettings(!showSettings)}
                      className="p-2.5 rounded-xl bg-white/95 dark:bg-white/10 hover:bg-white dark:hover:bg-white/15 border border-gray-200 dark:border-white/10 backdrop-blur-sm text-gray-600 dark:text-white/70 shadow-lg transition-all ring-1 ring-gray-100 dark:ring-white/5"
                    >
                      <Settings className="w-4 h-4" />
                    </button>
                    <AnimatePresence>
                      {showSettings && (
                        <motion.div
                          initial={{ opacity: 0, y: 10 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, y: 10 }}
                          className="absolute bottom-14 left-0 p-4 rounded-2xl bg-white/98 dark:bg-[#0A0A0A]/98 border border-gray-200 dark:border-white/10 backdrop-blur-xl shadow-2xl min-w-[220px] space-y-4 ring-1 ring-gray-100 dark:ring-white/5"
                        >
                          <div className="flex items-center gap-3">
                            <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10">
                              <Sparkles className="w-3.5 h-3.5 text-gray-500 dark:text-white/50" />
                            </div>
                            <select value={visualizerMode} onChange={(e) => setVisualizerMode(e.target.value as 'ren' | 'rika')} className="flex-1 bg-gray-100 dark:bg-white/10 border-none rounded-lg text-xs text-gray-700 dark:text-white focus:ring-1 focus:ring-gray-300 dark:focus:ring-white/20 px-3 py-2">
                              <option value="ren">Ren (Huo Huo)</option>
                              <option value="rika">Rika (3D Avatar)</option>
                            </select>
                          </div>
                          <div className="flex items-center gap-3">
                            <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10">
                              <Globe className="w-3.5 h-3.5 text-gray-500 dark:text-white/50" />
                            </div>
                            <select value={voiceLang} onChange={(e) => setVoiceLang(e.target.value as 'en' | 'ja')} className="flex-1 bg-gray-100 dark:bg-white/10 border-none rounded-lg text-xs text-gray-700 dark:text-white focus:ring-1 focus:ring-gray-300 dark:focus:ring-white/20 px-3 py-2">
                              <option value="en">English</option>
                              <option value="ja">日本語</option>
                            </select>
                          </div>
                          {voiceLang === 'ja' && (
                            <>
                              <div className="flex items-center gap-3">
                                <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10">
                                  <User className="w-3.5 h-3.5 text-gray-500 dark:text-white/50" />
                                </div>
                                <select value={voicevoxSpeakerKey} onChange={(e) => { const key = e.target.value; setVoicevoxSpeakerKey(key); const sp = VOICEVOX_SPEAKERS.find(s => s.key === key); if (sp) setVoicevoxStyleId(sp.styles[0]?.id || 27); }} className="flex-1 bg-gray-100 dark:bg-white/10 border-none rounded-lg text-xs text-gray-700 dark:text-white focus:ring-1 focus:ring-gray-300 dark:focus:ring-white/20 px-3 py-2">{VOICEVOX_SPEAKERS.map(sp => <option key={sp.key} value={sp.key}>{sp.en}</option>)}</select>
                              </div>
                              <div className="flex items-center gap-3">
                                <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10">
                                  <Palette className="w-3.5 h-3.5 text-gray-500 dark:text-white/50" />
                                </div>
                                <select value={voicevoxStyleId} onChange={(e) => setVoicevoxStyleId(Number(e.target.value))} className="flex-1 bg-gray-100 dark:bg-white/10 border-none rounded-lg text-xs text-gray-700 dark:text-white focus:ring-1 focus:ring-gray-300 dark:focus:ring-white/20 px-3 py-2">{currentSpeaker.styles.map(st => <option key={st.id} value={st.id}>{st.en}</option>)}</select>
                              </div>
                            </>
                          )}
                          <div className="flex items-center gap-2">
                            {!isScreenSharing ? (
                              <button onClick={startScreenShare} className="flex-1 px-3 py-2 rounded-xl bg-gray-100 dark:bg-white/10 text-xs font-medium hover:bg-gray-200 dark:hover:bg-white/15 text-gray-700 dark:text-white flex items-center justify-center gap-2 transition-colors">
                                <MonitorUp className="w-3.5 h-3.5" /> Share Screen
                              </button>
                            ) : (
                              <button onClick={stopScreenShare} className="flex-1 px-3 py-2 rounded-xl bg-red-100 dark:bg-red-500/20 text-xs font-medium hover:bg-red-200 dark:hover:bg-red-500/30 text-red-600 dark:text-red-300 flex items-center justify-center gap-2 transition-colors">
                                <StopCircle className="w-3.5 h-3.5" /> Stop Sharing
                              </button>
                            )}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                  {/* Input bar – bottom right */}
                  <div className="absolute bottom-4 right-4 z-10 w-[min(280px,85vw)]">
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (textInput.trim() && !isGenerating && !isSpeaking) {
                          generateAndSpeak(textInput.trim());
                          setTextInput('');
                        }
                      }}
                      className="flex items-center gap-2"
                    >
                      <input
                        type="text"
                        value={textInput}
                        onChange={(e) => setTextInput(e.target.value)}
                        placeholder="Type a command or message..."
                        className="flex-1 min-w-0 px-4 py-2.5 rounded-xl bg-white/95 dark:bg-white/10 border border-gray-200 dark:border-white/10 text-gray-800 dark:text-white placeholder-gray-400 dark:placeholder-white/40 focus:outline-none focus:ring-2 focus:ring-gray-300 dark:focus:ring-white/20 focus:border-transparent text-sm shadow-lg ring-1 ring-gray-100 dark:ring-white/5"
                      />
                      <button
                        type="submit"
                        disabled={!textInput.trim() || isGenerating || isSpeaking}
                        className="shrink-0 p-2.5 rounded-xl bg-white/95 dark:bg-white/10 border border-gray-200 dark:border-white/10 text-gray-600 dark:text-white/70 hover:bg-gray-100 dark:hover:bg-white/15 disabled:opacity-40 disabled:cursor-not-allowed transition-colors shadow-lg ring-1 ring-gray-100 dark:ring-white/5"
                        title="Send"
                      >
                        <Zap className="w-4 h-4" />
                      </button>
                    </form>
                  </div>
                  <div className="absolute bottom-8 left-1/2 transform -translate-x-1/2 z-40 flex flex-col items-center gap-4 w-full max-w-2xl pointer-events-none">
                    <AnimatePresence>
                      {isSpeaking && (
                        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 10 }} className="px-6 py-4 rounded-2xl bg-gray-900/80 dark:bg-white/10 backdrop-blur-xl border border-gray-700 dark:border-white/10 shadow-2xl max-w-xl text-center pointer-events-auto ring-1 ring-white/5">
                          <p className="text-base font-medium text-white/95 leading-relaxed">{voiceMessages.slice().reverse().find(m => m.role === 'assistant')?.content || '...'}</p>
                        </motion.div>
                      )}
                    </AnimatePresence>
                    {transcript && (
                      <div className="px-5 py-2.5 rounded-2xl bg-white/95 dark:bg-white/10 border border-gray-200 dark:border-white/10 backdrop-blur-xl shadow-lg max-w-lg pointer-events-auto ring-1 ring-gray-100 dark:ring-white/5">
                        <p className="text-sm text-gray-700 dark:text-white/90 text-center">"{transcript}"</p>
                      </div>
                    )}
                    <div className="flex items-center gap-4 pointer-events-auto">
                      <button onClick={toggleMute} className={`p-4 rounded-2xl backdrop-blur-xl border transition-all shadow-xl ${isMuted ? 'bg-red-500 border-red-400 text-white hover:bg-red-600 ring-2 ring-red-400/30' : 'bg-white/95 dark:bg-white/10 border-gray-200 dark:border-white/20 text-gray-700 dark:text-white hover:bg-white dark:hover:bg-white/15 ring-1 ring-gray-100 dark:ring-white/5'}`}>
                        {isMuted ? <MicOff className="w-6 h-6" /> : <Mic className="w-6 h-6" />}
                      </button>
                      <button onClick={handleStopSpeaking} disabled={!isSpeaking} className={`p-4 rounded-2xl backdrop-blur-xl border transition-all shadow-xl ${isSpeaking ? 'bg-white/95 dark:bg-white/10 border-gray-200 dark:border-white/20 text-gray-700 dark:text-white hover:bg-red-50 dark:hover:bg-red-500/20 hover:border-red-300 dark:hover:border-red-400 hover:text-red-500 cursor-pointer ring-1 ring-gray-100 dark:ring-white/5' : 'bg-gray-100 dark:bg-white/5 border-gray-200 dark:border-white/5 text-gray-300 dark:text-white/20 cursor-not-allowed'}`}>
                        <Square className="w-6 h-6 fill-current" />
                      </button>
                    </div>
                  </div>
                </div>
                <audio id="assistant-audio" ref={audioElRef} autoPlay className="hidden" />
                <video ref={screenVideoRef} playsInline muted className="hidden" />
              </motion.div>
            </motion.div>
          )}
        </>
      )}
    </AnimatePresence>
  );
}
