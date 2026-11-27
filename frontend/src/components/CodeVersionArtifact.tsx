import { motion } from 'framer-motion';
import { ExternalLink, Code2 } from 'lucide-react';
import { cn } from '../utils/cn';
import { useUIStore } from '../store/ui-store';
import { useChatStore } from '../store/chat-store';
import { CodeVersion } from '../types';

interface CodeVersionArtifactProps {
    version: CodeVersion;
    isActive: boolean;
    requestTitle: string;
}

export function CodeVersionArtifact({ version, isActive }: CodeVersionArtifactProps) {
    const { setActiveCodeVersion, setCodeSandboxCode, setCodeSandboxLanguage, openCodeSandbox } = useUIStore();
    const { codeMode, setExclusiveMode } = useChatStore();

    const handleClick = () => {
        setActiveCodeVersion(version.version);
        setCodeSandboxCode(version.code);
        setCodeSandboxLanguage(version.language);

        // If not in code mode, activate it so user can see the code properly
        if (!codeMode) {
            setExclusiveMode('code');
        }

        // Open the sandbox with the version's code and files
        openCodeSandbox(version.code, version.language, version.files, false);
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            onClick={handleClick}
            className={cn(
                "group relative cursor-pointer rounded-xl border transition-all duration-200 overflow-hidden max-w-sm",
                "bg-gray-50 dark:bg-white/[0.03] border-gray-200 dark:border-white/10 hover:border-gray-300 dark:hover:border-white/20"
            )}
        >
            <div className="p-4 flex items-center gap-3">
                <div className="p-2 rounded-lg bg-gray-100 dark:bg-white/10 text-gray-700 dark:text-white/70">
                    <Code2 className="w-4 h-4" />
                </div>
                <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-gray-900 dark:text-white truncate">
                        v{version.version}
                    </h3>
                    <p className="text-xs text-gray-500 dark:text-white/50">
                        Artifact
                    </p>
                </div>
                <button
                    type="button"
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-700 dark:text-white/70 bg-white dark:bg-white/10 border border-gray-200 dark:border-white/10 rounded-lg hover:bg-gray-50 dark:hover:bg-white/15 transition-colors"
                >
                    <span>Open</span>
                    <ExternalLink className="w-3 h-3" />
                </button>
            </div>
        </motion.div>
    );
}
