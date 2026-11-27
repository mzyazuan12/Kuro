import { create } from 'zustand';
import { Message, Certificate as CertificateType } from '../types';
import { SubAgent } from '../components/AgentSwarmPanel';

interface VoiceStudyItem {
  id: string;
  type: 'flashcard' | 'exam' | 'video' | 'graph';
  message: Message;
  createdAt: Date;
}

interface UIStore {
  // Right Sidebar State
  isStudySidebarOpen: boolean;
  studySidebarWidth: number;
  activeStudyMessage: Message | null;

  // Certificate State
  certificates: CertificateType[];
  isCertificateModalOpen: boolean;
  activeCertificate: CertificateType | null;

  // Voice Assistant State
  isVoiceModalOpen: boolean;
  voiceStudyItems: VoiceStudyItem[];

  // Code Sandbox Sidebar State
  isCodeSandboxOpen: boolean;
  codeSandboxCode: string;
  codeSandboxLanguage: string;
  codeSandboxFiles: { [path: string]: { code: string; language: string } }; // Multi-file support
  codeSandboxPreviewHtml: string | null;
  codeSandboxIsStreaming: boolean;
  codeSandboxError: string | null;
  codeSandboxActiveTab: 'code' | 'preview';
  activeCodeVersion: number | null; // Currently viewed version (null = latest)

  // Agent Swarm State
  agentSwarmActive: boolean;
  agentSwarmAgents: SubAgent[];
  agentSwarmStreamingFile: string | null;
  agentSwarmSessionId: string | null;

  // Agent Mode (toolkit) - cursor/action for mini viewer when agent responds
  agentCursorPosition: { x: number; y: number };
  agentCurrentAction: { type: string; description: string; target?: string } | null;

  // Actions
  openStudySidebar: (message: Message) => void;
  closeStudySidebar: () => void;
  setStudySidebarWidth: (width: number) => void;
  toggleStudySidebar: () => void;

  // Certificate Actions
  addCertificate: (cert: Omit<CertificateType, 'id' | 'earnedAt'>) => void;
  openCertificate: (cert: CertificateType) => void;
  closeCertificate: () => void;

  // Voice Assistant Actions
  setIsVoiceModalOpen: (open: boolean) => void;
  addVoiceStudyItem: (type: VoiceStudyItem['type'], message: Message) => void;
  clearVoiceStudyItems: () => void;

  // Code Sandbox Actions
  openCodeSandbox: (code?: string, language?: string, files?: { [path: string]: { code: string; language: string } }, isStreaming?: boolean) => void;
  closeCodeSandbox: () => void;
  resetCodeSandbox: () => void;  // Reset sandbox state without changing isCodeSandboxOpen
  setCodeSandboxCode: (code: string) => void;
  setCodeSandboxLanguage: (language: string) => void;
  setCodeSandboxPreviewHtml: (html: string | null) => void;
  setCodeSandboxStreaming: (isStreaming: boolean) => void;
  setCodeSandboxError: (error: string | null) => void;
  setCodeSandboxActiveTab: (tab: 'code' | 'preview') => void;
  setActiveCodeVersion: (version: number | null) => void;
  setCodeSandboxFiles: (files: { [path: string]: { code: string; language: string } }) => void;

  // Agent Swarm Actions
  setAgentSwarmActive: (active: boolean) => void;
  addAgentSwarmAgent: (agent: SubAgent) => void;
  updateAgentSwarmAgent: (id: string, updates: Partial<SubAgent>) => void;
  clearAgentSwarmAgents: () => void;
  setAgentSwarmStreamingFile: (file: string | null) => void;
  setAgentSwarmSessionId: (sessionId: string | null) => void;

  // Agent Mode (toolkit) - for mini viewer
  setAgentCursorPosition: (p: { x: number; y: number }) => void;
  setAgentCurrentAction: (a: { type: string; description: string; target?: string } | null) => void;
}

export const useUIStore = create<UIStore>((set) => ({
  isStudySidebarOpen: false,
  studySidebarWidth: 450, // Default width
  activeStudyMessage: null,

  certificates: [],
  isCertificateModalOpen: false,
  activeCertificate: null,

  isVoiceModalOpen: false,
  voiceStudyItems: [],

  // Code Sandbox initial state
  isCodeSandboxOpen: false,
  codeSandboxCode: '',
  codeSandboxLanguage: 'javascript',
  codeSandboxFiles: {},
  codeSandboxPreviewHtml: null,
  codeSandboxIsStreaming: false,
  codeSandboxError: null,
  codeSandboxActiveTab: 'code',
  activeCodeVersion: null,

  // Agent Swarm initial state
  agentSwarmActive: false,
  agentSwarmAgents: [],
  agentSwarmStreamingFile: null,
  agentSwarmSessionId: null,

  // Agent Mode (toolkit) initial state
  agentCursorPosition: { x: 50, y: 50 },
  agentCurrentAction: null,

  openStudySidebar: (message) => set({
    isStudySidebarOpen: true,
    activeStudyMessage: message
  }),

  closeStudySidebar: () => set({
    isStudySidebarOpen: false,
    activeStudyMessage: null
  }),

  setStudySidebarWidth: (width) => set({ studySidebarWidth: width }),

  toggleStudySidebar: () => set((state) => ({
    isStudySidebarOpen: !state.isStudySidebarOpen
  })),

  addCertificate: (cert) => set((state) => {
    const newCert: CertificateType = {
      ...cert,
      id: Math.random().toString(36).substring(7),
      earnedAt: new Date()
    };
    return {
      certificates: [...state.certificates, newCert],
      isCertificateModalOpen: true,
      activeCertificate: newCert
    };
  }),

  openCertificate: (cert) => set({
    isCertificateModalOpen: true,
    activeCertificate: cert
  }),

  closeCertificate: () => set({
    isCertificateModalOpen: false,
    activeCertificate: null
  }),

  setIsVoiceModalOpen: (open) => set({ isVoiceModalOpen: open }),

  addVoiceStudyItem: (type, message) => set((state) => ({
    voiceStudyItems: [
      ...state.voiceStudyItems,
      {
        id: Math.random().toString(36).substring(7),
        type,
        message,
        createdAt: new Date()
      }
    ]
  })),

  clearVoiceStudyItems: () => set({ voiceStudyItems: [] }),

  // Code Sandbox Actions
  openCodeSandbox: (code = '', language = 'javascript', files = {}, isStreaming = false) => set({
    isCodeSandboxOpen: true,
    codeSandboxCode: code,
    codeSandboxLanguage: language,
    codeSandboxFiles: files,
    codeSandboxPreviewHtml: null,
    codeSandboxIsStreaming: Boolean(isStreaming),
    codeSandboxError: null,
    codeSandboxActiveTab: 'code'
  }),

  closeCodeSandbox: () => set({
    isCodeSandboxOpen: false,
    codeSandboxCode: '',
    codeSandboxLanguage: 'javascript',
    codeSandboxFiles: {},
    codeSandboxPreviewHtml: null,
    codeSandboxIsStreaming: false,
    codeSandboxError: null,
    codeSandboxActiveTab: 'code',
    activeCodeVersion: null
  }),

  // Reset sandbox state for new conversation (keeps isCodeSandboxOpen unchanged)
  resetCodeSandbox: () => set({
    codeSandboxCode: '',
    codeSandboxLanguage: 'javascript',
    codeSandboxFiles: {},
    codeSandboxPreviewHtml: null,
    codeSandboxIsStreaming: false,
    codeSandboxError: null,
    codeSandboxActiveTab: 'code',
    activeCodeVersion: null
  }),

  setCodeSandboxCode: (code) => set({ codeSandboxCode: code }),

  setCodeSandboxLanguage: (language) => set({ codeSandboxLanguage: language }),

  setCodeSandboxPreviewHtml: (html) => set({ codeSandboxPreviewHtml: html }),

  setCodeSandboxStreaming: (isStreaming) => set({ codeSandboxIsStreaming: isStreaming }),

  setCodeSandboxError: (error) => set({ codeSandboxError: error }),

  setCodeSandboxActiveTab: (tab) => set({ codeSandboxActiveTab: tab }),

  setActiveCodeVersion: (version) => set({ activeCodeVersion: version }),

  setCodeSandboxFiles: (files) => set({ codeSandboxFiles: files }),

  // Agent Swarm Actions
  setAgentSwarmActive: (active) => set({ agentSwarmActive: active }),

  addAgentSwarmAgent: (agent) => set((state) => ({
    agentSwarmAgents: [...state.agentSwarmAgents, agent]
  })),

  updateAgentSwarmAgent: (id, updates) => set((state) => ({
    agentSwarmAgents: state.agentSwarmAgents.map((a) =>
      a.id === id ? { ...a, ...updates } : a
    )
  })),

  clearAgentSwarmAgents: () => set({
    agentSwarmAgents: [],
    agentSwarmStreamingFile: null,
    agentSwarmActive: false
  }),

  setAgentSwarmStreamingFile: (file) => set({ agentSwarmStreamingFile: file }),

  setAgentSwarmSessionId: (sessionId) => set({ agentSwarmSessionId: sessionId }),

  setAgentCursorPosition: (p) => set({ agentCursorPosition: p }),

  setAgentCurrentAction: (a) => set({ agentCurrentAction: a }),
}));
