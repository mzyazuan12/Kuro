import React from 'react';
import { FileText, X, Image as ImageIcon, FileCode, FileSpreadsheet, FileIcon } from 'lucide-react';

interface FilePreviewProps {
    file?: File;
    fileName?: string;
    fileType?: string;
    onRemove?: () => void;
    readOnly?: boolean;
}

export function FilePreview({ file, fileName, fileType, onRemove, readOnly = false }: FilePreviewProps) {
    const name = fileName || file?.name || 'Unknown File';
    const type = fileType || file?.type || '';

    const getIcon = () => {
        if (type.startsWith('image/')) return <ImageIcon className="w-4 h-4 text-purple-500" />;
        if (type.includes('pdf')) return <FileText className="w-4 h-4 text-red-500" />;
        if (type.includes('json') || type.includes('javascript') || type.includes('python')) return <FileCode className="w-4 h-4 text-yellow-500" />;
        if (type.includes('spreadsheet') || type.includes('csv')) return <FileSpreadsheet className="w-4 h-4 text-green-500" />;
        return <FileIcon className="w-4 h-4 text-blue-500" />;
    };

    return (
        <div className="group relative flex items-center gap-2 px-3 py-2 bg-white dark:bg-stone-700 rounded-lg border border-neutral-200 dark:border-neutral-600 shadow-sm max-w-[200px]">
            <div className="flex-shrink-0">
                {getIcon()}
            </div>
            <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-gray-700 dark:text-gray-200 truncate" title={name}>
                    {name}
                </p>
                <p className="text-[10px] text-gray-400 dark:text-gray-400 truncate uppercase">
                    {type.split('/')[1] || 'FILE'}
                </p>
            </div>
            {!readOnly && onRemove && (
                <button
                    onClick={(e) => {
                        e.stopPropagation();
                        onRemove();
                    }}
                    className="ml-1 p-1 rounded-full text-gray-400 hover:text-red-500 hover:bg-neutral-100 dark:hover:bg-neutral-600 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                    <X className="w-3.5 h-3.5" />
                </button>
            )}
        </div>
    );
}
