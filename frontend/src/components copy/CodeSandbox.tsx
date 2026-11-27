import { useState, useEffect, useRef, useMemo } from 'react';
import { Play, RefreshCw, Copy, Check, AlertTriangle, Maximize2, Minimize2, Code2, PanelLeftOpen } from 'lucide-react';
import { cn } from '../utils/cn';
import { useUIStore } from '../store/ui-store';

interface CodeSandboxProps {
    code: string;
    language: string;
    previewHtml?: string;
    error?: string;
    isStreaming?: boolean;
    onFix?: (error: string) => void;
}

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
                const oldLineInNew = newLines.slice(newIdx).indexOf(oldLines[oldIdx]);
                const newLineInOld = oldLines.slice(oldIdx).indexOf(newLines[newIdx]);
                if (oldLineInNew === -1 && newLineInOld >= 0) {
                    segments.push({ type: 'removed', content: oldLines[oldIdx] + '\n', startIndex: charIndex });
                    oldIdx++;
                } else if (newLineInOld === -1 || oldLineInNew < newLineInOld) {
                    segments.push({ type: 'added', content: newLines[newIdx] + '\n', startIndex: charIndex });
                    charIndex += newLines[newIdx].length + 1;
                    newIdx++;
                } else {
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

// Simple syntax highlighting for code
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
            if (quote) return `<span class="text-emerald-400">${match}</span>`;
            if (keyword) return `<span class="text-purple-400">${keyword}</span>`;
            if (number) return `<span class="text-orange-400">${number}</span>`;
            if (func) return `<span class="text-blue-400">${func}</span>`;
            return match;
        });
    };

    const applyHtmlHighlight = (src: string) => {
        const tokenRegex = /(<!--[\s\S]*?-->)|(&lt;\/?)([\w-]+)|(["'`])(?:\\.|(?!\4)[\s\S])*?\4/g;
        return src.replace(tokenRegex, (match, comment, tagOpen, tagName, quote) => {
            if (comment) return `<span class="text-gray-500">${comment}</span>`;
            if (tagOpen && tagName) return `${tagOpen}<span class="text-pink-400">${tagName}</span>`;
            if (quote) return `<span class="text-emerald-400">${match}</span>`;
            return match;
        });
    };

    const applyCssHighlight = (src: string) => {
        const tokenRegex = /([.#][\w-]+)|([\w-]+)(?=\s*:)|(["'`])(?:\\.|(?!\3)[\s\S])*?\3/g;
        return src.replace(tokenRegex, (match, selector, prop, quote) => {
            if (selector) return `<span class="text-yellow-400">${selector}</span>`;
            if (prop) return `<span class="text-blue-400">${prop}</span>`;
            if (quote) return `<span class="text-emerald-400">${match}</span>`;
            return match;
        });
    };

    let highlighted = escaped;
    if (['javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx'].includes(language)) {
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

// Generate preview HTML from code
function generatePreviewHtml(code: string, language: string): string {
    // 1. Handle HTML
    if (['html', 'htm'].includes(language)) {
        if (code.includes('<html') || code.includes('<!DOCTYPE')) {
            return code;
        }
        return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; padding: 1rem; margin: 0; }
  </style>
</head>
<body>
${code}
</body>
</html>`;
    }

    // 2. Handle JS/TS/React
    if (['javascript', 'js', 'typescript', 'ts', 'jsx', 'tsx'].includes(language)) {
        const imports: Record<string, string> = {
            "react": "https://esm.sh/react@19.1.1",
            "react-dom": "https://esm.sh/react-dom@19.1.1",
            "react-dom/client": "https://esm.sh/react-dom@19.1.1/client",
        };

        const importRegex = /from\s+['"]([^'"]+)['"]/g;
        let match;
        while ((match = importRegex.exec(code)) !== null) {
            const pkg = match[1];
            if (!imports[pkg] && !pkg.startsWith('.')) {
                imports[pkg] = `https://esm.sh/${pkg}`;
            }
        }

        const filename = ['tsx', 'jsx'].includes(language) ? 'index.tsx' : 'index.ts';
        const safeCode = code.replace(/<\/script>/gi, '<\\/script>');

        return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
  <script type="importmap">
    {
      "imports": ${JSON.stringify(imports, null, 2)}
    }
  </script>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; padding: 0; margin: 0; }
    #root { padding: 1rem; }
    #error-container { 
        display: none; 
        padding: 1rem; 
        background: #fee2e2; 
        color: #b91c1c; 
        border-bottom: 1px solid #ef4444; 
        font-family: monospace; 
        white-space: pre-wrap; 
    }
  </style>
</head>
<body>
  <div id="error-container"></div>
  <div id="root"></div>
  <script type="module">
    import React from 'react';
    import { createRoot } from 'react-dom/client';

    const originalError = console.error;
    const errorContainer = document.getElementById('error-container');

    function showError(msg) {
        if (errorContainer) {
            errorContainer.textContent = msg;
            errorContainer.style.display = 'block';
        }
    }

    window.onerror = function(msg, source, lineno) {
        showError(msg + '\\nLine: ' + lineno);
        window.parent.postMessage({ type: 'sandbox-error', message: msg }, '*');
        return false;
    };

    console.error = (...args) => {
        originalError.apply(console, args);
    };

    const source = ${JSON.stringify(safeCode)};
    let compiled = '';
    try {
        compiled = Babel.transform(source, {
            filename: ${JSON.stringify(filename)},
            presets: [
                ['env', { modules: false, targets: { esmodules: true } }],
                ['react', { runtime: 'automatic' }],
                ['typescript', { isTSX: true, allExtensions: true }]
            ]
        }).code;
    } catch (err) {
        showError(err && err.message ? err.message : String(err));
        window.parent.postMessage({ type: 'sandbox-error', message: err && err.message ? err.message : String(err) }, '*');
        throw err;
    }

    const blobUrl = URL.createObjectURL(new Blob([compiled], { type: 'text/javascript' }));
    try {
        const mod = await import(blobUrl);
        const Component = mod.default || mod.App || mod.Main;
        if (!Component) throw new Error('No component found. Export default a React component.');
        const root = createRoot(document.getElementById('root'));
        root.render(React.createElement(Component));
    } catch (err) {
        showError(err && err.message ? err.message : String(err));
        window.parent.postMessage({ type: 'sandbox-error', message: err && err.message ? err.message : String(err) }, '*');
        throw err;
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

export function CodeSandbox({
    code,
    language,
    previewHtml,
    error,
    isStreaming = false,
    onFix,
}: CodeSandboxProps) {
    const { openCodeSandbox, setCodeSandboxPreviewHtml, setCodeSandboxError } = useUIStore();
    const [copied, setCopied] = useState(false);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [iframeError, setIframeError] = useState<string | null>(null);
    const [displayedCode, setDisplayedCode] = useState('');
    const codeRef = useRef<HTMLDivElement>(null);
    const iframeRef = useRef<HTMLIFrameElement>(null);
    const typewriterIndex = useRef(0);
    const previousCodeRef = useRef('');
    const [editAnimation, setEditAnimation] = useState<{
        phase: 'idle' | 'highlighting' | 'deleting' | 'inserting' | 'complete';
        segments: DiffSegment[];
        currentIndex: number;
    }>({ phase: 'idle', segments: [], currentIndex: 0 });
    const [activeTab, setActiveTab] = useState<'code' | 'preview'>('code');

    // Automatically switch to preview when streaming finishes if possible
    useEffect(() => {
        if (!isStreaming && ['html', 'htm'].includes(language)) {
            setActiveTab('preview');
        }
    }, [isStreaming, language]);

    // Typewriter effect for streaming code
    useEffect(() => {
        if (!isStreaming && previousCodeRef.current && code !== previousCodeRef.current) {
            const segments = computeLineDiff(previousCodeRef.current, code);
            setEditAnimation({ phase: 'highlighting', segments, currentIndex: 0 });
            previousCodeRef.current = code;
            return;
        }

        if (!isStreaming) {
            setDisplayedCode(code);
            previousCodeRef.current = code;
            return;
        }

        if (typewriterIndex.current > code.length) {
            typewriterIndex.current = 0;
        }

        const interval = setInterval(() => {
            if (typewriterIndex.current < code.length) {
                const charsToAdd = Math.min(3, code.length - typewriterIndex.current);
                typewriterIndex.current += charsToAdd;
                setDisplayedCode(code.slice(0, typewriterIndex.current));
            } else {
                clearInterval(interval);
            }
        }, 15);

        previousCodeRef.current = code;
        return () => clearInterval(interval);
    }, [code, isStreaming]);

    // Auto-scroll code panel
    useEffect(() => {
        if (!codeRef.current) return;
        const marker = codeRef.current.querySelector('.diff-marker');
        if (marker) {
            marker.scrollIntoView({ behavior: 'smooth', block: 'center' });
            return;
        }
        if (isStreaming) {
            codeRef.current.scrollTop = codeRef.current.scrollHeight;
        }
    }, [displayedCode, isStreaming]);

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
                const timer = setTimeout(() => setEditAnimation((prev) => ({ ...prev, phase: 'deleting' })), 600);
                return () => clearTimeout(timer);
            }
            if (phase === 'deleting') {
                let displayContent = '';
                segments.forEach((seg: DiffSegment) => { if (seg.type === 'unchanged') displayContent += seg.content; });
                setDisplayedCode(displayContent);
                const timer = setTimeout(() => setEditAnimation((prev) => ({ ...prev, phase: 'inserting', currentIndex: 0 })), 200);
                return () => clearTimeout(timer);
            }
            if (phase === 'inserting') {
                const additions = segments.filter((s: DiffSegment) => s.type === 'added');
                const totalAddedChars = additions.reduce((sum, s) => sum + s.content.length, 0);
                if (currentIndex >= totalAddedChars) {
                    setDisplayedCode(code);
                    setEditAnimation({ phase: 'complete', segments: [], currentIndex: 0 });
                    const timer = setTimeout(() => setEditAnimation((prev) => ({ ...prev, phase: 'idle' })), 500);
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
                    setEditAnimation((prev) => {
                        const nextIdx = prev.currentIndex + 5;
                        if (nextIdx >= totalAddedChars) clearInterval(interval);
                        return { ...prev, currentIndex: nextIdx };
                    });
                }, 10);
                return () => clearInterval(interval);
            }
        }
        if (editAnimation.phase === 'complete') {
            setDisplayedCode(code);
            return;
        }
    }, [editAnimation, code]);

    // Generate preview HTML
    const preview = useMemo(() => {
        if (previewHtml) return previewHtml;
        if (!isStreaming) return generatePreviewHtml(code, language);
        return '';
    }, [code, language, previewHtml, isStreaming]);

    // Copy code to clipboard
    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(code);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        } catch (e) {
            console.error('Failed to copy:', e);
        }
    };

    // Refresh preview
    const handleRefresh = () => {
        if (iframeRef.current) {
            iframeRef.current.srcdoc = preview;
            setIframeError(null);
        }
    };

    // Handle iframe errors
    useEffect(() => {
        const handleMessage = (event: MessageEvent) => {
            if (event.data?.type === 'sandbox-error') {
                setIframeError(event.data.message);
            }
        };
        window.addEventListener('message', handleMessage);
        return () => window.removeEventListener('message', handleMessage);
    }, []);

    const highlightedCode = useMemo(() => highlightCode(displayedCode, language), [displayedCode, language]);
    const lineNumbers = useMemo(() => displayedCode.split('\n').map((_, i) => i + 1), [displayedCode]);

    const displayError = error || iframeError;
    const canPreview = Boolean(previewHtml) || ['html', 'htm', 'javascript', 'js', 'css'].includes(language);

    const defaultFileName = useMemo(() => {
        const lang = (language || '').toLowerCase();
        if (lang === 'html' || lang === 'htm') return 'index.html';
        if (lang === 'css') return 'styles.css';
        if (lang === 'javascript' || lang === 'js') return 'index.js';
        if (lang === 'typescript' || lang === 'ts') return 'index.ts';
        if (lang === 'tsx') return 'App.tsx';
        if (lang === 'jsx') return 'App.jsx';
        return 'index.txt';
    }, [language]);

    const handleForceExplorerVisible = () => {
        openCodeSandbox(code, language, { [defaultFileName]: { code, language } }, isStreaming);
        setCodeSandboxPreviewHtml(previewHtml ?? null);
        setCodeSandboxError(error ?? null);
    };

    return (
        <div className={cn(
            "rounded-xl border border-gray-200 dark:border-white/10 overflow-hidden bg-white dark:bg-[#0d1117] transition-all",
            isFullscreen && "fixed inset-4 z-50"
        )}>
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-2 bg-gray-50 dark:bg-[#161b22] border-b border-gray-200 dark:border-white/10">
                <div className="flex items-center gap-2">
                    <Code2 className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">Code Sandbox</span>
                    <span className="px-2 py-0.5 text-xs font-mono rounded-full bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-300">
                        {language}
                    </span>
                    {isStreaming && (
                        <span className="flex items-center gap-1 text-xs text-blue-500">
                            <span className="w-1.5 h-1.5 bg-blue-500 rounded-full animate-pulse" />
                            Generating...
                        </span>
                    )}
                </div>
                <div className="flex items-center gap-1">
                    <button
                        onClick={handleCopy}
                        className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                        title="Copy code"
                    >
                        {copied ? (
                            <Check className="w-4 h-4 text-green-500" />
                        ) : (
                            <Copy className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                        )}
                    </button>
                    <button
                        onClick={handleForceExplorerVisible}
                        className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                        title="Show explorer"
                    >
                        <PanelLeftOpen className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                    </button>
                    {canPreview && (
                        <button
                            onClick={handleRefresh}
                            className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                            title="Refresh preview"
                        >
                            <RefreshCw className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                        </button>
                    )}
                    <button
                        onClick={() => setIsFullscreen(!isFullscreen)}
                        className="p-1.5 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                        title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
                    >
                        {isFullscreen ? (
                            <Minimize2 className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                        ) : (
                            <Maximize2 className="w-4 h-4 text-gray-500 dark:text-gray-400" />
                        )}
                    </button>
                </div>
            </div>

            {/* Content */}
            <div className={cn(
                "flex flex-col",
                isFullscreen ? "h-[calc(100%-48px)]" : "h-[400px]"
            )}>
                {/* Tabs (Only if preview is available) */}
                {canPreview && !isStreaming && (
                    <div className="flex border-b border-gray-200 dark:border-white/10 bg-gray-50/50 dark:bg-[#0d1117]">
                        <button
                            onClick={() => setActiveTab('code')}
                            className={cn(
                                "flex items-center gap-2 px-4 py-2 text-xs font-medium transition-colors border-b-2",
                                activeTab === 'code'
                                    ? "border-blue-500 text-blue-600 dark:text-blue-400 bg-white dark:bg-[#161b22]"
                                    : "border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
                            )}
                        >
                            <Code2 className="w-3.5 h-3.5" />
                            Code
                        </button>
                        <button
                            onClick={() => setActiveTab('preview')}
                            className={cn(
                                "flex items-center gap-2 px-4 py-2 text-xs font-medium transition-colors border-b-2",
                                activeTab === 'preview'
                                    ? "border-blue-500 text-blue-600 dark:text-blue-400 bg-white dark:bg-[#161b22]"
                                    : "border-transparent text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
                            )}
                        >
                            <Play className="w-3.5 h-3.5" />
                            Preview
                        </button>
                    </div>
                )}

                {/* Main View Area */}
                <div className="flex-1 overflow-hidden relative">
                    {/* Code Panel */}
                    <div className={cn(
                        "flex flex-col h-full bg-[#0d1117] transition-all duration-300 absolute inset-0",
                        activeTab === 'code' || isStreaming ? "translate-x-0 opacity-100 z-10" : "-translate-x-full opacity-0 z-0"
                    )}>
                        <div
                            ref={codeRef}
                            className="flex-1 overflow-auto font-mono text-sm"
                        >
                            <div className="flex min-h-full">
                                {/* Line numbers */}
                                <div className="flex-shrink-0 py-4 px-2 text-right select-none border-r border-gray-800 bg-[#0d1117] sticky left-0">
                                    {lineNumbers.map(num => (
                                        <div key={num} className="text-gray-600 text-xs leading-6 pr-2">
                                            {num}
                                        </div>
                                    ))}
                                </div>
                                {/* Code content */}
                                <pre className="flex-1 py-4 px-4 overflow-x-auto">
                                    <code
                                        className="text-gray-300 leading-6"
                                        dangerouslySetInnerHTML={{ __html: highlightedCode }}
                                    />
                                    {isStreaming && (
                                        <span className="inline-block w-2 h-5 bg-blue-500 animate-pulse ml-0.5" />
                                    )}
                                </pre>
                            </div>
                        </div>

                    </div>

                    {/* Preview Panel */}
                    {canPreview && !isStreaming && (
                        <div className={cn(
                            "h-full bg-white dark:bg-[#0d1117] absolute inset-0 transition-all duration-300",
                            activeTab === 'preview' ? "translate-x-0 opacity-100 z-10" : "translate-x-full opacity-0 z-0"
                        )}>
                            <iframe
                                ref={iframeRef}
                                srcDoc={preview}
                                sandbox="allow-scripts allow-forms allow-popups allow-downloads"
                                className="w-full h-full border-0"
                                title="Code Preview"
                            />
                        </div>
                    )}
                </div>
            </div>

            {/* Error Banner */}
            {displayError && (
                <div className="flex items-center justify-between px-4 py-3 bg-red-50 dark:bg-red-900/20 border-t border-red-200 dark:border-red-800">
                    <div className="flex items-center gap-2 text-red-700 dark:text-red-400">
                        <AlertTriangle className="w-4 h-4" />
                        <span className="text-sm font-medium">Error detected</span>
                        <span className="text-sm opacity-75">{displayError}</span>
                    </div>
                    {onFix && (
                        <button
                            onClick={() => onFix(displayError)}
                            className="px-3 py-1.5 text-sm font-medium bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
                        >
                            Fix Error
                        </button>
                    )}
                </div>
            )}
        </div>
    );
}
