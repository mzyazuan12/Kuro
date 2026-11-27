import { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import { Play, Code2, RefreshCw, Copy, Check, AlertTriangle, Maximize2, Minimize2, X, File, Folder, ChevronRight, ChevronDown, Monitor, Smartphone, FileCode2, FileText, FileImage, FileAudio, FileVideo, FileArchive, Settings, Terminal, PanelLeftOpen } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { cn } from '../utils/cn';
import { useUIStore } from '../store/ui-store';
import { getApiHeaders } from '../lib/api';
import { useChatStore } from '../store/chat-store';
import { KuroLogoAnimated } from './KuroLogo';
import { AgentSwarmPanel, useAgentSwarmStream } from './AgentSwarmPanel';

// Diff utilities for typewriter animations
interface DiffSegment {
    type: 'unchanged' | 'added' | 'removed';
    content: string;
    startIndex: number;
}

function computeLineDiff(oldCode: string, newCode: string): DiffSegment[] {
    const oldLines = oldCode.split('\n');
    const newLines = newCode.split('\n');
    const segments: DiffSegment[] = [];

    let oldIdx = 0;
    let newIdx = 0;
    let charIndex = 0;

    while (oldIdx < oldLines.length || newIdx < newLines.length) {
        if (oldIdx < oldLines.length && newIdx < newLines.length) {
            if (oldLines[oldIdx] === newLines[newIdx]) {
                segments.push({ type: 'unchanged', content: newLines[newIdx] + '\n', startIndex: charIndex });
                charIndex += newLines[newIdx].length + 1;
                oldIdx++;
                newIdx++;
            } else {
                // Check if line was removed
                const oldLineInNew = newLines.slice(newIdx).indexOf(oldLines[oldIdx]);
                const newLineInOld = oldLines.slice(oldIdx).indexOf(newLines[newIdx]);

                if (oldLineInNew === -1 && newLineInOld >= 0) {
                    // Line was removed
                    segments.push({ type: 'removed', content: oldLines[oldIdx] + '\n', startIndex: charIndex });
                    oldIdx++;
                } else if (newLineInOld === -1 || oldLineInNew < newLineInOld) {
                    // Line was added
                    segments.push({ type: 'added', content: newLines[newIdx] + '\n', startIndex: charIndex });
                    charIndex += newLines[newIdx].length + 1;
                    newIdx++;
                } else {
                    // Line was removed
                    segments.push({ type: 'removed', content: oldLines[oldIdx] + '\n', startIndex: charIndex });
                    oldIdx++;
                }
            }
        } else if (newIdx < newLines.length) {
            segments.push({ type: 'added', content: newLines[newIdx] + '\n', startIndex: charIndex });
            charIndex += newLines[newIdx].length + 1;
            newIdx++;
        } else {
            segments.push({ type: 'removed', content: oldLines[oldIdx] + '\n', startIndex: charIndex });
            oldIdx++;
        }
    }

    return segments;
}

// Enhanced syntax highlighting for code with diff support
function highlightCode(code: string, language: string): string {
    const delMarkers: { placeholder: string; content: string }[] = [];
    const addMarkers: { placeholder: string; content: string }[] = [];

    let processedCode = code;
    processedCode = processedCode.replace(/\[\[DEL\]\]([\s\S]*?)\[\[\/DEL\]\]/g, (_, content) => {
        const placeholder = `__DEL_MARKER_${delMarkers.length}__`;
        delMarkers.push({ placeholder, content });
        return placeholder;
    });
    processedCode = processedCode.replace(/\[\[ADD\]\]([\s\S]*?)\[\[\/ADD\]\]/g, (_, content) => {
        const placeholder = `__ADD_MARKER_${addMarkers.length}__`;
        addMarkers.push({ placeholder, content });
        return placeholder;
    });

    const escaped = processedCode
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');

    const applyJsHighlight = (src: string) => {
        const tokenRegex = /(\/\/.*$|\/\*[\s\S]*?\*\/)|(["'`])(?:\\.|(?!\2)[\s\S])*?\2|(\b(?:const|let|var|function|return|if|else|for|while|class|extends|import|export|from|async|await|try|catch|throw|new|this|super|typeof|instanceof|default|interface|type|enum|implements|public|private|protected|readonly|static|abstract|as|is|in|of)\b)|(\b\d+(?:\.\d+)?\b)|(\b[a-zA-Z_]\w*)(?=\s*\()/gm;
        return src.replace(tokenRegex, (match, comment, quote, keyword, number, func) => {
            if (comment) return `<span class="text-gray-500">${comment}</span>`;
            if (quote) return `<span class="text-emerald-500">${match}</span>`;
            if (keyword) return `<span class="text-purple-400">${keyword}</span>`;
            if (number) return `<span class="text-orange-400">${number}</span>`;
            if (func) return `<span class="text-amber-400">${func}</span>`;
            return match;
        });
    };

    const applyHtmlHighlight = (src: string) => {
        const tokenRegex = /(<!--[\s\S]*?-->)|(&lt;\/?)([\w-]+)|(["'`])(?:\\.|(?!\4)[\s\S])*?\4/g;
        return src.replace(tokenRegex, (match, comment, tagOpen, tagName, quote) => {
            if (comment) return `<span class="text-gray-500">${comment}</span>`;
            if (tagOpen && tagName) return `${tagOpen}<span class="text-pink-400">${tagName}</span>`;
            if (quote) return `<span class="text-emerald-500">${match}</span>`;
            return match;
        });
    };

    const applyCssHighlight = (src: string) => {
        const tokenRegex = /([.#][\w-]+)|([\w-]+)(?=\s*:)|(["'`])(?:\\.|(?!\3)[\s\S])*?\3/g;
        return src.replace(tokenRegex, (match, selector, prop, quote) => {
            if (selector) return `<span class="text-amber-400">${selector}</span>`;
            if (prop) return `<span class="text-blue-400">${prop}</span>`;
            if (quote) return `<span class="text-emerald-500">${match}</span>`;
            return match;
        });
    };

    let highlighted = escaped;
    if (['javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx', 'react'].includes(language)) {
        highlighted = applyJsHighlight(highlighted);
    } else if (['html', 'xml'].includes(language)) {
        highlighted = applyHtmlHighlight(highlighted);
    } else if (['css', 'scss', 'sass'].includes(language)) {
        highlighted = applyCssHighlight(highlighted);
    }

    delMarkers.forEach(({ placeholder, content }) => {
        const escapedContent = content
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
        highlighted = highlighted.replace(
            placeholder,
            `<span class="diff-marker bg-red-500/20 text-red-400 line-through decoration-red-500/50">${escapedContent}</span>`
        );
    });

    addMarkers.forEach(({ placeholder, content }) => {
        const escapedContent = content
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');
        highlighted = highlighted.replace(
            placeholder,
            `<span class="diff-marker bg-emerald-500/20 text-emerald-400">${escapedContent}</span>`
        );
    });

    return highlighted;
}

function generatePreviewHtml(code: string, language: string, importOverrides: Record<string, string>): string {
    if (['html', 'htm'].includes(language)) {
        const full = ensureFullHtml(code);
        return injectErrorRelay(full);
    }

    if (['javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx'].includes(language)) {
        const imports: Record<string, string> = {
            // React Core
            "react": "https://esm.sh/react@19.1.1",
            "react-dom": "https://esm.sh/react-dom@19.1.1",
            "react-dom/client": "https://esm.sh/react-dom@19.1.1/client",

            // Routing
            "react-router-dom": "https://esm.sh/react-router-dom@7.6.1",
            "react-router": "https://esm.sh/react-router@7.6.1",

            // State Management
            "zustand": "https://esm.sh/zustand@4.5.2",
            "jotai": "https://esm.sh/jotai@2.8.0",
            "recoil": "https://esm.sh/recoil@0.7.7",
            "@tanstack/react-query": "https://esm.sh/@tanstack/react-query@5.51.1",
            "immer": "https://esm.sh/immer@10.1.1",

            // Animation
            "framer-motion": "https://esm.sh/framer-motion@11.18.2",
            "gsap": "https://esm.sh/gsap@3.12.5",
            "react-spring": "https://esm.sh/@react-spring/web@9.7.3",
            "lottie-react": "https://esm.sh/lottie-react@2.4.0",

            // 3D Graphics
            "three": "https://esm.sh/three@0.164.1",
            "@react-three/fiber": "https://esm.sh/@react-three/fiber@9.3.0",
            "@react-three/drei": "https://esm.sh/@react-three/drei",
            "@react-three/postprocessing": "https://esm.sh/@react-three/postprocessing",

            // UI Component Libraries
            "@mui/material": "https://esm.sh/@mui/material@7.1.2",
            "@mui/icons-material": "https://esm.sh/@mui/icons-material@7.1.2",
            "@mui/system": "https://esm.sh/@mui/system@7.1.2",
            "@emotion/react": "https://esm.sh/@emotion/react@11.11.4",
            "@emotion/styled": "https://esm.sh/@emotion/styled@11.11.5",
            "@chakra-ui/react": "https://esm.sh/@chakra-ui/react@2.8.2",
            "antd": "https://esm.sh/antd@5.18.3",
            "@radix-ui/react-dialog": "https://esm.sh/@radix-ui/react-dialog@1.1.1",
            "@radix-ui/react-dropdown-menu": "https://esm.sh/@radix-ui/react-dropdown-menu@2.1.1",
            "@radix-ui/react-popover": "https://esm.sh/@radix-ui/react-popover@1.1.1",
            "@radix-ui/react-tabs": "https://esm.sh/@radix-ui/react-tabs@1.1.0",
            "@radix-ui/react-tooltip": "https://esm.sh/@radix-ui/react-tooltip@1.1.2",
            "@radix-ui/react-slot": "https://esm.sh/@radix-ui/react-slot@1.1.0",
            "class-variance-authority": "https://esm.sh/class-variance-authority@0.7.0",
            "clsx": "https://esm.sh/clsx@2.1.1",
            "tailwind-merge": "https://esm.sh/tailwind-merge@2.3.0",

            // Icons
            "lucide-react": "https://esm.sh/lucide-react@0.397.0",
            "react-icons": "https://esm.sh/react-icons@5.2.1",
            "@heroicons/react": "https://esm.sh/@heroicons/react@2.1.4",

            // Forms
            "react-hook-form": "https://esm.sh/react-hook-form@7.52.0",
            "@hookform/resolvers": "https://esm.sh/@hookform/resolvers@3.6.0",
            "zod": "https://esm.sh/zod@3.23.8",
            "yup": "https://esm.sh/yup@1.4.0",
            "formik": "https://esm.sh/formik@2.4.6",

            // Charts & Visualization
            "recharts": "https://esm.sh/recharts@2.12.7",
            "chart.js": "https://esm.sh/chart.js@4.4.3",
            "react-chartjs-2": "https://esm.sh/react-chartjs-2@5.2.0",
            "d3": "https://esm.sh/d3@7.9.0",
            "@visx/visx": "https://esm.sh/@visx/visx@3.10.2",

            // Utilities
            "lodash": "https://esm.sh/lodash@4.17.21",
            "lodash-es": "https://esm.sh/lodash-es@4.17.21",
            "date-fns": "https://esm.sh/date-fns@3.6.0",
            "dayjs": "https://esm.sh/dayjs@1.11.11",
            "uuid": "https://esm.sh/uuid@10.0.0",
            "axios": "https://esm.sh/axios@1.7.2",
            "ky": "https://esm.sh/ky@1.3.0",

            // Markdown & Content
            "react-markdown": "https://esm.sh/react-markdown@9.0.1",
            "remark-gfm": "https://esm.sh/remark-gfm@4.0.0",
            "react-syntax-highlighter": "https://esm.sh/react-syntax-highlighter@15.5.0",

            // Audio & Media
            "howler": "https://esm.sh/howler@2.2.4",
            "tone": "https://esm.sh/tone@14.7.77",
            "wavesurfer.js": "https://esm.sh/wavesurfer.js@7.7.15",

            // Maps
            "leaflet": "https://esm.sh/leaflet@1.9.4",
            "react-leaflet": "https://esm.sh/react-leaflet@4.2.1",
            "@react-google-maps/api": "https://esm.sh/@react-google-maps/api@2.19.3",

            // Drag & Drop
            "@dnd-kit/core": "https://esm.sh/@dnd-kit/core@6.1.0",
            "@dnd-kit/sortable": "https://esm.sh/@dnd-kit/sortable@8.0.0",
            "react-beautiful-dnd": "https://esm.sh/react-beautiful-dnd@13.1.1",

            // Tables
            "@tanstack/react-table": "https://esm.sh/@tanstack/react-table@8.17.3",

            // Virtualization
            "@tanstack/react-virtual": "https://esm.sh/@tanstack/react-virtual@3.7.0",
            "react-window": "https://esm.sh/react-window@1.8.10",

            // Carousel & Slider
            "swiper": "https://esm.sh/swiper@11.1.4",
            "embla-carousel-react": "https://esm.sh/embla-carousel-react@8.1.5",

            // Toasts & Notifications
            "react-hot-toast": "https://esm.sh/react-hot-toast@2.4.1",
            "sonner": "https://esm.sh/sonner@1.5.0",
            "react-toastify": "https://esm.sh/react-toastify@10.0.5",

            // Confetti & Effects
            "canvas-confetti": "https://esm.sh/canvas-confetti@1.9.3",
            "react-confetti": "https://esm.sh/react-confetti@6.1.0",

            // PDF
            "@react-pdf/renderer": "https://esm.sh/@react-pdf/renderer@3.4.4",

            // QR Codes
            "qrcode.react": "https://esm.sh/qrcode.react@3.1.0",
        };

        const importRegex = /from\s+['"]([^'"]+)['"]/g;
        let match;
        while ((match = importRegex.exec(code)) !== null) {
            const pkg = match[1];
            if (!imports[pkg] && !pkg.startsWith('.')) {
                imports[pkg] = `https://esm.sh/${pkg}`;
            }
        }

        const mergedImports = { ...imports, ...importOverrides };
        const modifiedCode = code.includes('export default')
            ? code.replace(/export\s+default\s+/, 'const __DefaultExport = ')
            : code;

        return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script src="https://unpkg.com/@babel/standalone@7.24.4/babel.min.js"></script>
  <script src="https://cdn.tailwindcss.com"></script>
  <script type="importmap">
    {
      "imports": ${JSON.stringify(mergedImports, null, 2)}
    }
  </script>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap">
  <style>
    body { font-family: 'Inter', system-ui, -apple-system, sans-serif; padding: 0; margin: 0; }
    #root { min-height: 100vh; }
    /* Utility animations */
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes slideUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.5; } }
    .animate-fade-in { animation: fadeIn 0.3s ease-out; }
    .animate-slide-up { animation: slideUp 0.4s ease-out; }
  </style>
  <script>
    tailwind.config = {
      darkMode: 'class',
      theme: {
        extend: {
          fontFamily: { sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'] },
        }
      }
    }
  </script>
</head>
<body class="bg-white dark:bg-gray-950">
  <div id="root"></div>
  <script type="text/babel" data-presets="react,typescript" data-type="module">
    import React from 'react';
    import { createRoot } from 'react-dom/client';

    function send(message) {
      try { window.parent && window.parent.postMessage({ type: 'sandbox-error', message: String(message || '') }, '*') } catch (e) {}
    }
    window.addEventListener('error', function (event) {
      send(event && (event.message || (event.error && event.error.message)));
    });
    window.addEventListener('unhandledrejection', function (event) {
      send(event && (event.reason && (event.reason.message || event.reason)));
    });

    ${modifiedCode}

    function renderApp() {
      const root = createRoot(document.getElementById('root'));
      if (typeof __DefaultExport !== 'undefined') {
        root.render(React.createElement(__DefaultExport));
      } else if (typeof App !== 'undefined') {
        root.render(React.createElement(App));
      } else if (typeof Main !== 'undefined') {
        root.render(React.createElement(Main));
      } else {
        throw new Error("No component found. Export default a React component.");
      }
    }

    try {
      renderApp();
    } catch (err) {
      send(err && err.message);
    }
  </script>
</body>
</html>`;
    }

    if (['css'].includes(language)) {
        return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; padding: 1rem; margin: 0; }
    ${code}
  </style>
</head>
<body>
  <div class="demo-container">
    <h1>CSS Preview</h1>
    <p>This is a paragraph element for styling demonstration.</p>
    <button>Button Element</button>
    <div class="box">Box Element</div>
  </div>
</body>
</html>`;
    }

    return '';
}

function escapeHtml(text: string): string {
    return (text || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function generateNextJsPreviewPlaceholder(files: { [path: string]: { code: string; language: string } }): string {
    const entries = Object.keys(files || {}).sort().slice(0, 40);
    const listItems = entries
        .map((path) => `<li><code>${escapeHtml(path)}</code></li>`)
        .join('');

    return `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <style>
    :root { color-scheme: light dark; }
    body { margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: #0b1020; color: #dbe3ff; }
    .wrap { max-width: 860px; margin: 0 auto; padding: 24px; }
    .card { background: #111833; border: 1px solid #273363; border-radius: 14px; padding: 16px; margin-bottom: 14px; }
    .title { font-size: 18px; font-weight: 700; margin: 0 0 8px; color: #ffffff; }
    .muted { margin: 0; color: #aab7e8; font-size: 13px; line-height: 1.5; }
    ul { margin: 10px 0 0; padding-left: 18px; max-height: 360px; overflow: auto; }
    li { margin: 4px 0; color: #c4cff5; font-size: 13px; }
    code { color: #8ec5ff; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <h1 class="title">Next.js project detected</h1>
      <p class="muted">Inline iframe preview is limited for multi-file Next.js projects. Use your local runtime for full fidelity.</p>
      <p class="muted">Run: <code>npm install && npm run dev</code></p>
    </div>
    <div class="card">
      <h2 class="title">Generated files</h2>
      <ul>${listItems}</ul>
    </div>
  </div>
</body>
</html>`;
}

function extractMissingDependency(error: string | null | undefined): string | null {
    if (!error) return null;
    const msg = String(error);
    const patterns = [
        /Failed to resolve module specifier ['"]([^'"]+)['"]/i,
        /Error resolving module specifier ['"]([^'"]+)['"]/i,
        /Cannot find module ['"]([^'"]+)['"]/i,
        /Could not resolve ['"]([^'"]+)['"]/i,
    ];
    for (const p of patterns) {
        const m = msg.match(p);
        const spec = m?.[1]?.trim();
        if (spec && !spec.startsWith('.') && !spec.startsWith('/') && !spec.startsWith('http')) return spec;
    }
    return null;
}

function ensureFullHtml(code: string): string {
    const trimmed = code.trim();
    if (!trimmed) {
        return '<!doctype html><html><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1" /></head><body></body></html>';
    }
    const lower = trimmed.toLowerCase();
    if (lower.includes('<!doctype') || lower.includes('<html')) return trimmed;
    return `<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
</head>
<body>
${trimmed}
</body>
</html>`;
}

function injectErrorRelay(html: string): string {
    const relay = `
<script>
(function () {
  function send(message) {
    try { window.parent && window.parent.postMessage({ type: 'sandbox-error', message: String(message || '') }, '*') } catch (e) {}
  }
  window.addEventListener('error', function (event) {
    send(event && (event.message || (event.error && event.error.message)));
  });
  window.addEventListener('unhandledrejection', function (event) {
    send(event && (event.reason && (event.reason.message || event.reason)));
  });
  var origError = console.error;
  console.error = function () {
    try { send(Array.prototype.slice.call(arguments).join(' ')); } catch (e) {}
    return origError.apply(console, arguments);
  };
})();
</script>`;
    const idx = html.toLowerCase().lastIndexOf('</body>');
    if (idx !== -1) return html.slice(0, idx) + relay + html.slice(idx);
    return html + relay;
}

function getFileIcon(path: string) {
    const lower = path.toLowerCase();
    const name = lower.split('/').pop() || lower;
    const ext = name.includes('.') ? name.split('.').pop() || '' : '';

    if (name === 'package.json' || name === 'tsconfig.json' || name === 'next.config.js') {
        return <Settings className="w-3 h-3 text-purple-400" />;
    }
    if (name.startsWith('.env')) {
        return <Terminal className="w-3 h-3 text-yellow-400" />;
    }
    if (['ts', 'tsx', 'js', 'jsx', 'mjs', 'cjs'].includes(ext)) {
        return <FileCode2 className="w-3 h-3 text-blue-400" />;
    }
    if (['css', 'scss', 'sass', 'less'].includes(ext)) {
        return <FileText className="w-3 h-3 text-emerald-400" />;
    }
    if (['html', 'htm', 'md', 'markdown', 'txt', 'json', 'yml', 'yaml'].includes(ext)) {
        return <FileText className="w-3 h-3 text-gray-400" />;
    }
    if (['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'ico', 'avif'].includes(ext)) {
        return <FileImage className="w-3 h-3 text-pink-400" />;
    }
    if (['mp3', 'wav', 'ogg', 'flac', 'm4a'].includes(ext)) {
        return <FileAudio className="w-3 h-3 text-orange-400" />;
    }
    if (['mp4', 'webm', 'mov', 'ogv'].includes(ext)) {
        return <FileVideo className="w-3 h-3 text-red-400" />;
    }
    if (['zip', 'tar', 'gz', 'bz2', '7z'].includes(ext)) {
        return <FileArchive className="w-3 h-3 text-amber-400" />;
    }
    return <File className="w-3 h-3 opacity-70" />;
}

interface CodeSandboxSidebarProps {
    isInlineMode?: boolean;
}

export function CodeSandboxSidebar({ isInlineMode = false }: CodeSandboxSidebarProps) {
    const {
        isCodeSandboxOpen,
        codeSandboxCode,
        codeSandboxLanguage,
        codeSandboxFiles, // Add this
        codeSandboxPreviewHtml,
        codeSandboxIsStreaming,
        codeSandboxError,
        codeSandboxActiveTab,
        closeCodeSandbox,
        setCodeSandboxActiveTab,
        setCodeSandboxError,
        activeCodeVersion,

        // Agent Swarm State
        agentSwarmActive,
        agentSwarmAgents,
        agentSwarmSessionId,
        setAgentSwarmActive,
    } = useUIStore();

    const { codeMode } = useChatStore();
    const { conversations, activeConversationId, isLoading } = useChatStore();
    const { setCodeSandboxCode, setCodeSandboxLanguage, setCodeSandboxStreaming, setCodeSandboxFiles, setCodeSandboxPreviewHtml } = useUIStore();

    // File Explorer State (Moved up)
    const [expandedFolders, setExpandedFolders] = useState<Set<string>>(new Set(['components', 'app', 'lib', 'utils', 'hooks', 'public']));
    const [activeFile, setActiveFile] = useState<string | null>(null);
    const [showInstallBanner, setShowInstallBanner] = useState(true);

    // Stream Callback
    const onFileChunk = useCallback((path: string, chunk: string) => {
        const state = useUIStore.getState();
        const currentFiles = state.codeSandboxFiles || {};
        const oldFile = currentFiles[path];

        let language = oldFile?.language || 'tsx';
        if (!oldFile) {
            const ext = path.split('.').pop()?.toLowerCase();
            if (ext === 'css') language = 'css';
            else if (ext === 'json') language = 'json';
            else if (ext === 'html') language = 'html';
            else if (ext === 'js') language = 'javascript';
            else if (ext === 'ts') language = 'typescript';
        }

        const newCode = (oldFile ? oldFile.code : '') + chunk;
        const newFiles = { ...currentFiles, [path]: { code: newCode, language } };

        state.setCodeSandboxFiles(newFiles);
        state.setCodeSandboxStreaming(true);

        // Update active file to follow the stream
        setActiveFile(path);

        // Update code view
        state.setCodeSandboxCode(newCode);
        state.setCodeSandboxLanguage(language);
    }, []);

    // Agent Swarm Stream Hook
    const swarmStream = useAgentSwarmStream(agentSwarmSessionId, onFileChunk);

    // Sync swarm stream state with store
    useEffect(() => {
        if (swarmStream.agents.length > 0) {
            // We only need to sync if the stream has agents, 
            // as the hook manages its own internal state,
            // but we might want to persist it or use it elsewhere.
            // For now, we'll mostly rely on the hook's state for the panel,
            // but we should update the store for persistence if needed.

            // Note: In a real app, we might want to debounce this or only update on completion
            // to avoid too many store updates. 
        }

        // Auto-close swarm panel if complete/error (optional, maybe keep it open for review)
        if (!swarmStream.isConnected && swarmStream.agents.length > 0 && !swarmStream.error) {
            // Swarm finished
        }
    }, [swarmStream.agents, swarmStream.isConnected, swarmStream.error]);

    const activeConversation = conversations.find(c => c.id === activeConversationId);

    // Detect swarm mode activation
    useEffect(() => {
        if (activeConversationId) {
            // Check if init message has agent_swarm metadata
            const msgs = activeConversation?.messages || [];

            // Check if any message indicates swarm mode
            const hasSwarm = msgs.some((m: any) => m.metadata?.agent_swarm === true);

            if (activeConversation?.id !== agentSwarmSessionId && hasSwarm) {
                // If we're looking at a conversation that had a swarm, we might want to load its state
                // For now, we'll just respect the store's active state
            }
        }
    }, [activeConversationId, activeConversation, agentSwarmSessionId]);
    const codeVersions = useMemo(() => {
        const existing = activeConversation?.codeVersions;
        if (existing && existing.length > 0) return existing;
        const msgs: any[] = (activeConversation?.messages as any[]) || [];
        const derived: any[] = [];
        for (const m of msgs) {
            const codeSandbox = m?.code_sandbox;
            const code = (codeSandbox?.code || '').toString();
            if (m?.role !== 'assistant' || !code.trim()) continue;
            const language = (codeSandbox?.language || 'html').toString();
            const version = derived.length + 1;
            const files = codeSandbox?.files || { 'index.html': { code, language } };
            derived.push({
                version,
                title: (m?.content || `Code v${version}`).toString().slice(0, 80),
                code,
                language,
                timestamp: m?.timestamp instanceof Date ? m.timestamp : new Date(m?.timestamp || new Date()),
                messageId: (m?.id || '').toString(),
                files,
                preview_html: codeSandbox?.preview_html,
                framework: codeSandbox?.framework
            });
        }
        return derived;
    }, [activeConversation]);
    const currentVersion = activeCodeVersion || codeVersions.length;

    const [copied, setCopied] = useState(false);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [displayedCode, setDisplayedCode] = useState('');
    const [iframeError, setIframeError] = useState<string | null>(null);
    const [previewMode, setPreviewMode] = useState<'mobile' | 'desktop'>('desktop');
    const [importOverrides, setImportOverrides] = useState<Record<string, string>>({});
    const [missingDependency, setMissingDependency] = useState<string | null>(null);
    const [editAnimation, setEditAnimation] = useState<{
        phase: 'idle' | 'highlighting' | 'deleting' | 'inserting' | 'complete';
        segments: DiffSegment[];
        currentIndex: number;
    }>({ phase: 'idle', segments: [], currentIndex: 0 });

    // File Explorer State
    // Moved to top for streaming callback access


    // Detect if this is a Next.js project
    const isNextJsProject = useMemo(() => {
        if (!codeSandboxFiles) return false;
        const paths = Object.keys(codeSandboxFiles);
        return paths.some(p => p === 'package.json' || p === 'next.config.js' || p.startsWith('app/'));
    }, [codeSandboxFiles]);

    // Auto-expand all folders when files change
    useEffect(() => {
        if (!codeSandboxFiles) return;
        const folders = new Set<string>();
        Object.keys(codeSandboxFiles).forEach(path => {
            const parts = path.split('/');
            if (parts.length > 1) {
                folders.add(parts[0]);
            }
        });
        if (folders.size > 0) {
            setExpandedFolders(prev => new Set([...prev, ...folders]));
        }
    }, [codeSandboxFiles]);

    const toggleFolder = (folder: string) => {
        const next = new Set(expandedFolders);
        if (next.has(folder)) next.delete(folder);
        else next.add(folder);
        setExpandedFolders(next);
    };

    const handleFileClick = (path: string) => {
        setActiveFile(path);
        if (codeSandboxFiles && codeSandboxFiles[path]) {
            setCodeSandboxCode(codeSandboxFiles[path].code);
            setCodeSandboxLanguage(codeSandboxFiles[path].language);
        }
    };

    const handleCopyInstallCommand = async () => {
        try {
            await navigator.clipboard.writeText('npm install && npm run dev');
        } catch (e) {
            console.error('Failed to copy:', e);
        }
    };

    const defaultFileName = useMemo(() => {
        const lang = (codeSandboxLanguage || '').toLowerCase();
        if (lang === 'html' || lang === 'htm') return 'index.html';
        if (lang === 'css') return 'app/globals.css';
        if (lang === 'javascript' || lang === 'js') return 'index.js';
        if (lang === 'typescript' || lang === 'ts') return 'index.ts';
        if (lang === 'tsx' || lang === 'jsx') return 'app/page.tsx';
        return 'index.txt';
    }, [codeSandboxLanguage]);

    // Group files by folder (always return a structure so Explorer can always render)
    const fileStructure = useMemo(() => {
        const structure: { [key: string]: string[] } = { '.': [] };

        const filePaths = codeSandboxFiles ? Object.keys(codeSandboxFiles) : [];
        if (filePaths.length > 0) {
            filePaths.forEach(path => {
                const parts = path.split('/');
                if (parts.length === 1) {
                    structure['.'].push(path);
                } else {
                    const folder = parts[0];
                    if (!structure[folder]) structure[folder] = [];
                    structure[folder].push(path);
                }
            });
        } else {
            // No files yet (e.g., still loading) — show a default entry so user can track active file.
            structure['.'].push(defaultFileName);
        }

        return structure;
    }, [codeSandboxFiles, defaultFileName]);

    useEffect(() => {
        const root = (fileStructure['.'] || []).slice().sort();
        const folders = Object.keys(fileStructure).filter(k => k !== '.').sort();
        const firstFolderFile = folders.length > 0 ? (fileStructure[folders[0]] || []).slice().sort()[0] : null;
        const nextActive = root[0] || firstFolderFile || null;
        const allPaths = new Set<string>();
        for (const p of root) allPaths.add(p);
        for (const f of folders) for (const p of (fileStructure[f] || [])) allPaths.add(p);

        if (activeFile && allPaths.has(activeFile)) return;
        if (nextActive) setActiveFile(nextActive);
    }, [fileStructure, activeFile]);

    const codeRef = useRef<HTMLDivElement>(null);
    const explorerRef = useRef<HTMLDivElement>(null);
    const iframeRef = useRef<HTMLIFrameElement>(null);
    const typewriterIndex = useRef(0);
    const lastProcessedMessageId = useRef<string | null>(null);
    const previousCodeRef = useRef<string>('');
    const isVersionOneRef = useRef(true);
    const versionOneCodeRef = useRef<string>('');
    const previousActiveCodeVersion = useRef<number | null>(null);

    useEffect(() => {
        typewriterIndex.current = 0;
        lastProcessedMessageId.current = null;
        previousCodeRef.current = '';
        versionOneCodeRef.current = '';
        setDisplayedCode('');
        setEditAnimation({ phase: 'idle', segments: [], currentIndex: 0 });
        isVersionOneRef.current = true;
    }, [activeConversationId]);

    useEffect(() => {
        if (previousActiveCodeVersion.current === activeCodeVersion) return;

        const applyVersion = (v: any) => {
            if (!v?.code) return;
            const language = (v.language || 'html').toString();
            const files = v.files || { 'index.html': { code: v.code, language } };
            setCodeSandboxStreaming(false);
            setEditAnimation({ phase: 'idle', segments: [], currentIndex: 0 });
            setDisplayedCode(v.code);
            typewriterIndex.current = v.code.length;
            isVersionOneRef.current = false;
            versionOneCodeRef.current = '';
            previousCodeRef.current = v.code;
            lastProcessedMessageId.current = (v.messageId || `version-${v.version}`).toString();
            setCodeSandboxCode(v.code);
            setCodeSandboxLanguage(language);
            setCodeSandboxFiles(files);
            setCodeSandboxPreviewHtml(v.preview_html || null);
            setActiveFile(null);
            setIframeError(null);
            setCodeSandboxError(null);
        };

        if (activeCodeVersion !== null) {
            const v = codeVersions.find((cv: any) => cv.version === activeCodeVersion);
            applyVersion(v);
        } else if (previousActiveCodeVersion.current !== null) {
            const latest = codeVersions[codeVersions.length - 1];
            applyVersion(latest);
        }

        previousActiveCodeVersion.current = activeCodeVersion;
    }, [activeCodeVersion, codeVersions, setCodeSandboxCode, setCodeSandboxError, setCodeSandboxFiles, setCodeSandboxLanguage, setCodeSandboxStreaming, setCodeSandboxPreviewHtml]);

    useEffect(() => {
        if (activeCodeVersion !== null) return;
        if (!isCodeSandboxOpen && !codeMode) return;
        const activeConversation = conversations.find(c => c.id === activeConversationId);
        if (!activeConversation) return;
        const messages = activeConversation.messages || [];
        for (let i = messages.length - 1; i >= 0; i--) {
            const msg: any = messages[i];
            if (msg.role === 'assistant' && msg.code_sandbox) {
                const { code, language, files } = msg.code_sandbox;
                const isNewMessage = lastProcessedMessageId.current !== msg.id;
                const hasCodeChanged = code && previousCodeRef.current && code !== previousCodeRef.current;
                if (isNewMessage || hasCodeChanged) {
                    lastProcessedMessageId.current = msg.id;
                    if (code) {
                        if (previousCodeRef.current && code !== previousCodeRef.current) {
                            const segments = computeLineDiff(previousCodeRef.current, code);
                            setEditAnimation({ phase: 'highlighting', segments, currentIndex: 0 });
                            setCodeSandboxStreaming(false);
                            isVersionOneRef.current = false;
                        } else if (!previousCodeRef.current) {
                            typewriterIndex.current = 0;
                            setDisplayedCode('');
                            setCodeSandboxStreaming(!msg?.code_sandbox?.preview_html);
                            isVersionOneRef.current = true;
                            versionOneCodeRef.current = code;
                        } else {
                            if (hasCodeChanged) isVersionOneRef.current = false;
                        }
                        previousCodeRef.current = code;
                        setCodeSandboxCode(code);
                        if (language) setCodeSandboxLanguage(language);
                        const nextFiles = files || { 'index.html': { code, language: language || 'html' } };
                        setCodeSandboxFiles(nextFiles);
                        setCodeSandboxPreviewHtml(msg?.code_sandbox?.preview_html || null);
                    }
                }
                break;
            }
        }
    }, [conversations, activeConversationId, isCodeSandboxOpen, codeMode, setCodeSandboxCode, setCodeSandboxLanguage, setCodeSandboxStreaming, setCodeSandboxFiles, setCodeSandboxPreviewHtml]);

    // V1 Auto-Preview Effect
    useEffect(() => {
        // If streaming finishes and it was V1 (full generation), switch to preview
        if (!codeSandboxIsStreaming && isVersionOneRef.current && codeSandboxCode.length > 0) {
            // Only auto-switch if we can preview
            if (['html', 'htm', 'javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx', 'css'].includes(codeSandboxLanguage)) {
                setTimeout(() => setCodeSandboxActiveTab('preview'), 800); // Small delay to let user see "done" state
            }
        }
    }, [codeSandboxIsStreaming, codeSandboxCode, codeSandboxLanguage, setCodeSandboxActiveTab]);

    useEffect(() => {
        if (editAnimation.phase !== 'idle' && editAnimation.phase !== 'complete') {
            const { phase, segments, currentIndex } = editAnimation;
            if (phase === 'highlighting') {
                let displayContent = '';
                segments.forEach((seg: DiffSegment) => {
                    if (seg.type === 'removed') displayContent += `[[DEL]]${seg.content}[[/DEL]]`;
                    else if (seg.type === 'unchanged') displayContent += seg.content;
                });
                setDisplayedCode(displayContent);
                const timer = setTimeout(() => setEditAnimation((prev: typeof editAnimation) => ({ ...prev, phase: 'deleting' })), 600);
                return () => clearTimeout(timer);
            }
            if (phase === 'deleting') {
                let displayContent = '';
                segments.forEach((seg: DiffSegment) => { if (seg.type === 'unchanged') displayContent += seg.content; });
                setDisplayedCode(displayContent);
                const timer = setTimeout(() => setEditAnimation((prev: typeof editAnimation) => ({ ...prev, phase: 'inserting', currentIndex: 0 })), 200);
                return () => clearTimeout(timer);
            }
            if (phase === 'inserting') {
                const additions = segments.filter((s: DiffSegment) => s.type === 'added');
                const totalAddedChars = additions.reduce((sum: number, s: DiffSegment) => sum + s.content.length, 0);
                if (currentIndex >= totalAddedChars) {
                    setDisplayedCode(codeSandboxCode);
                    setEditAnimation({ phase: 'complete', segments: [], currentIndex: 0 });
                    const timer = setTimeout(() => setEditAnimation((prev: typeof editAnimation) => ({ ...prev, phase: 'idle' })), 500);
                    return () => clearTimeout(timer);
                }
                let displayContent = '';
                let addedSoFar = 0;
                segments.forEach((seg: DiffSegment) => {
                    if (seg.type === 'unchanged') displayContent += seg.content;
                    else if (seg.type === 'added') {
                        const charsToShow = Math.min(seg.content.length, currentIndex - addedSoFar);
                        if (charsToShow > 0) displayContent += `[[ADD]]${seg.content.slice(0, charsToShow)}[[/ADD]]`;
                        addedSoFar += seg.content.length;
                    }
                });
                setDisplayedCode(displayContent);
                const interval = setInterval(() => {
                    setEditAnimation((prev: typeof editAnimation) => {
                        const nextIdx = prev.currentIndex + 5;
                        if (nextIdx >= totalAddedChars) clearInterval(interval);
                        return { ...prev, currentIndex: nextIdx };
                    });
                }, 10);
                return () => clearInterval(interval);
            }
            return;
        }
        if (editAnimation.phase === 'complete') {
            setDisplayedCode(codeSandboxCode);
            return;
        }
        if (!codeSandboxIsStreaming) {
            setDisplayedCode(codeSandboxCode);
            typewriterIndex.current = codeSandboxCode.length;
            return;
        }
        const interval = setInterval(() => {
            if (typewriterIndex.current < codeSandboxCode.length) {
                const remaining = codeSandboxCode.length - typewriterIndex.current;
                const charsToAdd = remaining > 500 ? 12 : remaining > 200 ? 8 : 4;
                typewriterIndex.current += Math.min(charsToAdd, remaining);
                setDisplayedCode(codeSandboxCode.slice(0, typewriterIndex.current));
            } else {
                clearInterval(interval);
                setCodeSandboxStreaming(false);
            }
        }, 10);
        return () => clearInterval(interval);
    }, [codeSandboxCode, codeSandboxIsStreaming, editAnimation, setCodeSandboxStreaming]);

    // Scroll Logic
    useEffect(() => {
        if (!codeRef.current) return;

        // V2: Scroll to Diff Markers
        if (editAnimation.phase === 'inserting' || editAnimation.phase === 'highlighting' || editAnimation.phase === 'deleting') {
            // Find the most relevant marker (first one usually good enough for flow)
            const marker = codeRef.current.querySelector('.diff-marker');
            if (marker) {
                marker.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }
        // V1: Scroll to Bottom while streaming
        else if (isVersionOneRef.current && codeSandboxIsStreaming) {
            codeRef.current.scrollTop = codeRef.current.scrollHeight;
        }
    }, [displayedCode, codeSandboxIsStreaming, editAnimation.phase]);

    const preview = useMemo(() => {
        if (codeSandboxIsStreaming) return '';
        if (codeSandboxPreviewHtml) return codeSandboxPreviewHtml;
        if (isNextJsProject && codeSandboxFiles && Object.keys(codeSandboxFiles).length > 0) {
            return generateNextJsPreviewPlaceholder(codeSandboxFiles);
        }
        return generatePreviewHtml(codeSandboxCode, codeSandboxLanguage, importOverrides);
    }, [codeSandboxCode, codeSandboxLanguage, codeSandboxIsStreaming, importOverrides, codeSandboxPreviewHtml, isNextJsProject, codeSandboxFiles]);

    useEffect(() => {
        const handleMessage = (event: MessageEvent) => {
            if (event.data?.type === 'sandbox-error') {
                setIframeError(event.data.message);
                setCodeSandboxError(event.data.message);
            }
        };
        window.addEventListener('message', handleMessage);
        return () => window.removeEventListener('message', handleMessage);
    }, [setCodeSandboxError]);

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(codeSandboxCode);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (e) { console.error('Failed to copy:', e); }
    };

    const handleShowExplorer = () => {
        setCodeSandboxActiveTab('code');
        requestAnimationFrame(() => {
            explorerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'start' });
        });
    };

    const handleRefresh = () => {
        if (iframeRef.current && preview) {
            iframeRef.current.srcdoc = preview;
            setIframeError(null);
            setCodeSandboxError(null);
        }
    };

    const [isFixing, setIsFixing] = useState(false);

    const handleFixError = async () => {
        const errorToFix = codeSandboxError || iframeError;
        if (!errorToFix || isFixing) return;

        setIsFixing(true);

        try {
            const response = await fetch('/api/debug_code', {
                method: 'POST',
                headers: getApiHeaders(),
                body: JSON.stringify({
                    code: codeSandboxCode,
                    language: codeSandboxLanguage,
                    error: errorToFix,
                    context: "User clicked Fix Error in CodeSandbox"
                })
            });

            const data = await response.json().catch(() => null);
            if (!response.ok || !data?.success) {
                setCodeSandboxError((data && (data.error || data.message)) || 'Failed to fix error');
                return;
            }

            const fixedCode = data?.data?.fixed_code;
            if (typeof fixedCode !== 'string' || !fixedCode.trim()) {
                setCodeSandboxError('Debugger returned no fixed code');
                return;
            }

            const deps = data?.data?.dependencies;
            if (Array.isArray(deps) && deps.length > 0) {
                setImportOverrides((prev) => {
                    const next = { ...prev };
                    for (const d of deps) {
                        if (typeof d !== 'string') continue;
                        const spec = d.trim();
                        if (!spec) continue;
                        if (spec.startsWith('.') || spec.startsWith('/') || spec.startsWith('http')) continue;
                        if (!next[spec]) next[spec] = `https://esm.sh/${spec}`;
                    }
                    return next;
                });
            }

            setCodeSandboxCode(fixedCode);
            const targetPath = (activeFile && codeSandboxFiles[activeFile]) ? activeFile : (codeSandboxFiles['index.html'] ? 'index.html' : null);
            if (targetPath) {
                setCodeSandboxFiles({
                    ...codeSandboxFiles,
                    [targetPath]: { ...codeSandboxFiles[targetPath], code: fixedCode, language: codeSandboxLanguage }
                });
            }
            setCodeSandboxError(null);
            setIframeError(null);
        } catch (e) {
            console.error(e);
        } finally {
            setIsFixing(false);
        }
    };

    const versionOneCode = versionOneCodeRef.current;
    const highlightedCode = useMemo(() => highlightCode(displayedCode, codeSandboxLanguage), [displayedCode, codeSandboxLanguage]);
    const versionOneHighlightedCode = useMemo(
        () => (versionOneCode ? highlightCode(versionOneCode, codeSandboxLanguage) : ''),
        [versionOneCode, codeSandboxLanguage]
    );
    const lineNumbers = useMemo(() => displayedCode.split('\n').map((_, i) => i + 1), [displayedCode]);
    const displayError = codeSandboxError || iframeError;
    const canPreview = Boolean(codeSandboxPreviewHtml) || ['html', 'htm', 'javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx', 'css'].includes(codeSandboxLanguage);
    const showBlurBackground = Boolean(versionOneCode) && editAnimation.phase !== 'idle' && editAnimation.phase !== 'complete';
    const showWritingOverlay = Boolean(codeSandboxIsStreaming) && isVersionOneRef.current;

    // Improved loading state: show until we have meaningful code content or streaming stops
    // For clone mode (has files), skip the waiting state and show file explorer immediately
    const hasMultipleFiles = codeSandboxFiles && Object.keys(codeSandboxFiles).length > 1;
    const isWaitingForCode = (isInlineMode && codeMode && !hasMultipleFiles && (!codeSandboxCode || codeSandboxCode.trim().length === 0)) && !agentSwarmActive;

    useEffect(() => {
        setMissingDependency(extractMissingDependency(displayError));
    }, [displayError]);

    const handleInstallDependency = () => {
        if (!missingDependency) return;
        setImportOverrides((prev) => {
            if (prev[missingDependency]) return prev;
            return { ...prev, [missingDependency]: `https://esm.sh/${missingDependency}` };
        });
        setIframeError(null);
        setCodeSandboxError(null);
    };

    if (isInlineMode && !codeMode) return null;
    if (!isInlineMode && !isCodeSandboxOpen) return null;

    const panelClasses = isInlineMode
        ? "h-full w-full flex flex-col bg-white dark:bg-[#0a0a0a] border-l border-gray-200 dark:border-white/10"
        : cn(
            "fixed right-0 top-0 h-full z-50 flex flex-col shadow-2xl overflow-hidden transition-all duration-300 ease-in-out",
            "bg-white/95 dark:bg-[#0a0a0a]/95 backdrop-blur-xl border-l border-gray-200 dark:border-white/10",
            isFullscreen ? "w-full" : "w-[50vw] min-w-[500px] max-w-[800px]"
        );

    if (isWaitingForCode && isLoading) {
        return (
            <motion.aside
                initial={isInlineMode ? false : { x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                className={panelClasses}
            >
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-white/[0.02]">
                    <div className="flex items-center gap-3">
                        <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10"><Code2 className="w-4 h-4 text-gray-700 dark:text-white/80" /></div>
                        <div className="flex flex-col">
                            <span className="text-sm font-semibold text-gray-900 dark:text-white">Code Sandbox</span>
                            <span className="text-[10px] text-gray-500 dark:text-white/40 uppercase tracking-wide">Preparing...</span>
                        </div>
                    </div>
                </div>
                <div className="flex-1 flex flex-col items-center justify-center p-8">
                    <div className="mb-6">
                        <KuroLogoAnimated size={48} />
                    </div>
                    <span className="text-sm font-medium tracking-wide">
                        <span className="status-shimmer-white">Preparing workspace</span>
                    </span>
                </div>
            </motion.aside>
        );
    }

    // Agent Swarm Panel Overlay
    if (agentSwarmActive) {
        return (
            <motion.aside
                initial={isInlineMode ? false : { x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={isInlineMode ? {} : { x: '100%', opacity: 0 }}
                className={panelClasses}
            >
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-white/[0.02]">
                    <div className="flex items-center gap-3">
                        <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10"><Code2 className="w-4 h-4 text-gray-700 dark:text-white/80" /></div>
                        <div className="flex flex-col">
                            <span className="text-sm font-semibold text-gray-900 dark:text-white">Agent Swarm</span>
                            <span className="text-[10px] text-gray-500 dark:text-white/40 uppercase tracking-wide">
                                {swarmStream.isConnected ? 'Generating...' : 'Complete'}
                            </span>
                        </div>
                    </div>
                    {/* Allow closing swarm view to see code if available */}
                    {(codeSandboxCode || Object.keys(codeSandboxFiles || {}).length > 0) && (
                        <button
                            onClick={() => setAgentSwarmActive(false)}
                            className="p-1.5 text-xs bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 rounded-md hover:bg-gray-50 dark:hover:bg-white/20 transition-colors"
                        >
                            View Code
                        </button>
                    )}
                </div>

                {/* Agent Swarm Visualization */}
                <div className="flex-1 overflow-hidden relative">
                    <AgentSwarmPanel
                        agents={swarmStream.agents.length > 0 ? swarmStream.agents : agentSwarmAgents}
                        isActive={swarmStream.isConnected}
                        className="h-full border-none"
                    />
                </div>
            </motion.aside>
        );
    }

    return (
        <AnimatePresence>
            <motion.aside
                initial={isInlineMode ? false : { x: '100%', opacity: 0 }}
                animate={{ x: 0, opacity: 1 }}
                exit={isInlineMode ? {} : { x: '100%', opacity: 0 }}
                className={panelClasses}
            >
                <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-white/[0.02]">
                    <div className="flex items-center gap-3">
                        <div className="p-1.5 rounded-lg bg-gray-100 dark:bg-white/10"><Code2 className="w-4 h-4 text-gray-700 dark:text-white/80" /></div>
                        <div className="flex flex-col">
                            <div className="flex items-center gap-2">
                                <span className="text-sm font-semibold text-gray-900 dark:text-white">Code Sandbox</span>
                                {codeVersions.length > 0 && <span className="px-2 py-0.5 text-[10px] font-medium rounded-full bg-blue-500/10 text-blue-600 dark:text-blue-400">v{currentVersion}</span>}
                            </div>
                            <span className="text-[10px] text-gray-500 dark:text-white/40 uppercase tracking-wide">{codeSandboxLanguage}</span>
                        </div>
                    </div>
                    <div className="flex items-center gap-1">
                        <button onClick={handleCopy} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors" title="Copy code">
                            {copied ? <Check className="w-4 h-4 text-emerald-500" /> : <Copy className="w-4 h-4 text-gray-500 dark:text-white/50" />}
                        </button>
                        <button onClick={handleShowExplorer} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors" title="Show explorer">
                            <PanelLeftOpen className="w-4 h-4 text-gray-500 dark:text-white/50" />
                        </button>
                        {canPreview && !codeSandboxIsStreaming && (
                            <>
                                <button
                                    onClick={() => setPreviewMode(prev => prev === 'mobile' ? 'desktop' : 'mobile')}
                                    className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors"
                                    title={previewMode === 'mobile' ? "Switch to Desktop view" : "Switch to Mobile view"}
                                >
                                    {previewMode === 'mobile' ? (
                                        <Smartphone className="w-4 h-4 text-gray-500 dark:text-white/50" />
                                    ) : (
                                        <Monitor className="w-4 h-4 text-gray-500 dark:text-white/50" />
                                    )}
                                </button>
                                <button onClick={handleRefresh} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors" title="Refresh preview">
                                    <RefreshCw className="w-4 h-4 text-gray-500 dark:text-white/50" />
                                </button>
                            </>
                        )}
                        {!isInlineMode ? (
                            <>
                                <button onClick={() => setIsFullscreen(!isFullscreen)} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 transition-colors">
                                    {isFullscreen ? <Minimize2 className="w-4 h-4 text-gray-500 dark:text-white/50" /> : <Maximize2 className="w-4 h-4 text-gray-500 dark:text-white/50" />}
                                </button>
                                <button onClick={closeCodeSandbox} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 hover:text-gray-900 dark:hover:text-white transition-colors ml-1">
                                    <X className="w-4 h-4" />
                                </button>
                            </>
                        ) : (
                            <button onClick={closeCodeSandbox} className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-white/10 text-gray-500 dark:text-white/50 transition-colors ml-1"><X className="w-4 h-4" /></button>
                        )}
                    </div>
                </div>

                {/* Next.js Installation Banner */}
                {isNextJsProject && showInstallBanner && (
                    <div className="px-4 py-3 bg-gradient-to-r from-blue-500/10 to-purple-500/10 border-b border-blue-200 dark:border-blue-500/20">
                        <div className="flex items-center justify-between gap-3">
                            <div className="flex items-center gap-2 min-w-0">
                                <div className="p-1.5 rounded-lg bg-blue-500/20">
                                    <Terminal className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                                </div>
                                <div className="min-w-0">
                                    <p className="text-xs font-medium text-gray-900 dark:text-white">Next.js Project</p>
                                    <p className="text-[10px] text-gray-600 dark:text-gray-400 truncate">Run locally: <code className="px-1 py-0.5 bg-gray-200 dark:bg-white/10 rounded">npm install && npm run dev</code></p>
                                </div>
                            </div>
                            <div className="flex items-center gap-1.5 flex-shrink-0">
                                <button
                                    onClick={handleCopyInstallCommand}
                                    className="px-2.5 py-1 text-xs font-medium bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                                >
                                    Copy
                                </button>
                                <button
                                    onClick={() => setShowInstallBanner(false)}
                                    className="p-1 rounded hover:bg-gray-200 dark:hover:bg-white/10 text-gray-500"
                                >
                                    <X className="w-3 h-3" />
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                <div className="flex border-b border-gray-200 dark:border-white/10 bg-gray-50/30 dark:bg-white/[0.01]">
                    <button onClick={() => setCodeSandboxActiveTab('code')} className={cn("flex items-center gap-2 px-4 py-2.5 text-sm font-medium transition-all relative", codeSandboxActiveTab === 'code' ? "text-gray-900 dark:text-white" : "text-gray-500 dark:text-white/40 hover:text-gray-700 dark:hover:text-white/60")}>
                        <Code2 className="w-4 h-4" />Code
                        {codeSandboxActiveTab === 'code' && <motion.div layoutId="sandbox-tab-indicator" className="absolute bottom-0 left-0 right-0 h-0.5 bg-gray-900 dark:bg-white" />}
                    </button>
                    <button onClick={() => setCodeSandboxActiveTab('preview')} disabled={codeSandboxIsStreaming || !canPreview} className={cn("flex items-center gap-2 px-4 py-2.5 text-sm font-medium transition-all relative", codeSandboxActiveTab === 'preview' ? "text-gray-900 dark:text-white" : "text-gray-500 dark:text-white/40 hover:text-gray-700 dark:hover:text-white/60", (codeSandboxIsStreaming || !canPreview) && "opacity-40 cursor-not-allowed")}>
                        <Play className="w-4 h-4" />Preview
                        {codeSandboxActiveTab === 'preview' && <motion.div layoutId="sandbox-tab-indicator" className="absolute bottom-0 left-0 right-0 h-0.5 bg-gray-900 dark:bg-white" />}
                    </button>
                </div>

                <div className="flex-1 overflow-hidden flex min-w-0">
                    {/* File Explorer (always visible in Code tab) */}
                    {codeSandboxActiveTab === 'code' && (
                        <div ref={explorerRef} className="w-48 flex-shrink-0 bg-gray-50/50 dark:bg-[#0a0a0a] border-r border-gray-200 dark:border-white/5 flex flex-col font-mono text-sm overflow-y-auto">
                            <div className="px-3 py-2 text-xs font-semibold text-gray-400 dark:text-white/30 uppercase tracking-wider">
                                Explorer
                            </div>
                            <div className="flex-1 p-2">
                                {/* Folders */}
                                {Object.keys(fileStructure).filter(k => k !== '.').sort().map(folder => (
                                    <div key={folder} className="mb-1">
                                        <button
                                            onClick={() => toggleFolder(folder)}
                                            className="flex items-center gap-1.5 w-full text-left px-2 py-1 rounded hover:bg-gray-100 dark:hover:bg-white/5 text-gray-700 dark:text-gray-300"
                                        >
                                            {expandedFolders.has(folder) ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                                            <Folder className="w-3.5 h-3.5 text-blue-400" />
                                            <span className="truncate">{folder}</span>
                                        </button>
                                        {expandedFolders.has(folder) && (
                                            <div className="pl-4 mt-0.5 space-y-0.5">
                                                {fileStructure[folder].sort().map(path => (
                                                    <button
                                                        key={path}
                                                        onClick={() => handleFileClick(path)}
                                                        className={cn(
                                                            "flex items-center gap-1.5 w-full text-left px-2 py-1 rounded text-xs transition-colors",
                                                            activeFile === path
                                                                ? "bg-blue-100 dark:bg-blue-500/20 text-blue-600 dark:text-blue-300"
                                                                : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-white/5"
                                                        )}
                                                    >
                                                        {getFileIcon(path)}
                                                        <span className="truncate">{path.split('/').pop()}</span>
                                                    </button>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                ))}
                                {/* Root Files */}
                                {fileStructure['.'].sort().map(path => (
                                    <button
                                        key={path}
                                        onClick={() => handleFileClick(path)}
                                        className={cn(
                                            "flex items-center gap-1.5 w-full text-left px-2 py-1 rounded text-xs transition-colors mb-0.5",
                                            activeFile === path
                                                ? "bg-blue-100 dark:bg-blue-500/20 text-blue-600 dark:text-blue-300"
                                                : "text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-white/5"
                                        )}
                                    >
                                        {getFileIcon(path)}
                                        <span className="truncate">{path}</span>
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {codeSandboxActiveTab === 'code' ? (
                        <div className="flex flex-col flex-1 h-full min-h-0 min-w-0 bg-[#0d1117]">
                            <div ref={codeRef} className="flex-1 overflow-auto font-mono text-sm relative">
                                <div className="flex min-h-full">
                                    <div className="flex-shrink-0 py-4 px-3 text-right select-none border-r border-gray-200 dark:border-white/5 bg-gray-100/50 dark:bg-white/[0.02] sticky left-0 z-10">
                                        {lineNumbers.map(num => <div key={num} className="text-gray-400 dark:text-white/20 text-xs leading-6 pr-2 tabular-nums">{num}</div>)}
                                    </div>
                                    <pre className="flex-1 py-4 px-4 overflow-x-auto relative">
                                        {showBlurBackground && (
                                            <code
                                                className="absolute inset-0 py-4 px-4 text-gray-800/30 dark:text-gray-200/10 leading-6 blur-sm pointer-events-none select-none"
                                                dangerouslySetInnerHTML={{ __html: versionOneHighlightedCode }}
                                            />
                                        )}
                                        <code className="text-gray-800 dark:text-gray-200 leading-6" dangerouslySetInnerHTML={{ __html: highlightedCode }} />
                                        {codeSandboxIsStreaming && <span className="inline-block w-2 h-5 bg-gray-900 dark:bg-white animate-pulse ml-0.5 rounded-sm" />}
                                    </pre>
                                </div>
                                <AnimatePresence>
                                    {showWritingOverlay && (
                                        <motion.div
                                            initial={{ opacity: 0 }}
                                            animate={{ opacity: 1 }}
                                            exit={{ opacity: 0 }}
                                            className="absolute top-4 left-4 right-4 z-20 pointer-events-none"
                                        >
                                            <div className="inline-flex items-center gap-2 px-3 py-2 rounded-xl bg-white/80 dark:bg-black/40 backdrop-blur border border-gray-200/60 dark:border-white/10 shadow-sm">
                                                <KuroLogoAnimated size={18} />
                                                <span className="text-sm font-semibold text-gray-900 dark:text-white">
                                                    {activeFile ? `Updating: ${activeFile.split('/').pop()}` : 'Updating files'}
                                                </span>
                                            </div>
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </div>

                        </div>
                    ) : (
                        <div className="h-full w-full bg-white relative overflow-hidden">
                            {preview ? (
                                <div className={cn("w-full h-full flex items-center justify-center bg-gray-50/50 dark:bg-[#0d1117]")}>
                                    <div className={cn(
                                        "transition-all duration-300 relative bg-white",
                                        previewMode === 'desktop'
                                            ? "w-full h-full"
                                            : "w-[375px] h-[667px] max-h-[95%] shadow-2xl border border-gray-200 dark:border-white/10 rounded-[2rem] overflow-hidden"
                                    )}>
                                        <iframe
                                            ref={iframeRef}
                                            srcDoc={preview}
                                            sandbox="allow-scripts allow-forms allow-popups allow-downloads"
                                            className="w-full h-full border-0"
                                            title="Code Preview"
                                        />
                                        {displayError && (
                                            <div className="absolute top-3 left-3 right-3 z-10">
                                                <div className="flex items-start justify-between gap-3 px-3 py-2 rounded-xl bg-red-50/95 border border-red-200 shadow-sm">
                                                    <div className="flex items-start gap-2 min-w-0">
                                                        <AlertTriangle className="w-4 h-4 text-red-700 mt-0.5 flex-shrink-0" />
                                                        <div className="min-w-0">
                                                            <div className="text-sm font-semibold text-red-800">Preview error</div>
                                                            <div className="text-xs text-red-700/90 truncate">{displayError}</div>
                                                        </div>
                                                    </div>
                                                    <div className="flex items-center gap-2 flex-shrink-0">
                                                        {missingDependency && (
                                                            <button
                                                                onClick={handleInstallDependency}
                                                                className="px-3 py-1.5 text-xs font-semibold bg-gray-900 hover:bg-black text-white rounded-lg transition-colors"
                                                            >
                                                                Install {missingDependency}
                                                            </button>
                                                        )}
                                                        <button
                                                            onClick={handleFixError}
                                                            disabled={isFixing}
                                                            className="px-3 py-1.5 text-xs font-semibold bg-red-600 hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg transition-colors flex items-center gap-2"
                                                        >
                                                            {isFixing ? (
                                                                <>
                                                                    <div className="w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                                                    <span>Fixing...</span>
                                                                </>
                                                            ) : (
                                                                "Fix Error"
                                                            )}
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ) : (
                                <div className="flex items-center justify-center h-full text-gray-500"><p>Preview not available</p></div>
                            )}
                        </div>
                    )}
                </div>

                {displayError && (
                    <div className="flex items-center justify-between px-4 py-3 bg-red-50 dark:bg-red-500/10 border-t border-red-200 dark:border-red-500/20">
                        <div className="flex items-center gap-2 text-red-700 dark:text-red-400"><AlertTriangle className="w-4 h-4" /><span className="text-sm font-medium">Error detected</span><span className="text-sm opacity-75 truncate max-w-[300px]">{displayError}</span></div>
                        <div className="flex items-center gap-2">
                            {missingDependency && (
                                <button
                                    onClick={handleInstallDependency}
                                    className="px-3 py-1.5 text-sm font-medium bg-gray-900 hover:bg-black text-white rounded-lg transition-colors"
                                >
                                    Install {missingDependency}
                                </button>
                            )}
                            <button
                                onClick={handleFixError}
                                disabled={isFixing}
                                className="px-3 py-1.5 text-sm font-medium bg-red-600 hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-lg transition-colors flex items-center gap-2"
                            >
                                {isFixing ? (
                                    <>
                                        <div className="w-3 h-3 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                        <span>Fixing...</span>
                                    </>
                                ) : (
                                    "Fix Error"
                                )}
                            </button>
                        </div>
                    </div>
                )}
            </motion.aside>
        </AnimatePresence >
    );
}
