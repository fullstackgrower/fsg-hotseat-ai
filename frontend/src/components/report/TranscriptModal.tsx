import { type TranscriptEntry, type InterviewerPersona } from '@shared/types/api';
import { Button, Modal } from '@/components/ui';

interface TranscriptModalProps {
    isOpen: boolean;
    onClose: () => void;
    entries: TranscriptEntry[];
    persona: InterviewerPersona | null;
    highlightEntryIds?: string[];
    title?: string;
}

export function TranscriptModal({
    isOpen,
    onClose,
    entries,
    persona,
    highlightEntryIds = [],
    title = 'Interview Transcript'
}: TranscriptModalProps) {
    return (
        <Modal
            isOpen={isOpen}
            onClose={onClose}
            title={title}
            size="xl"
            footer={
                <Button onClick={onClose}>
                    Close
                </Button>
            }
        >
            <div className="max-h-[60vh] overflow-y-auto space-y-4 pr-2">
                {entries.length === 0 ? (
                    <div className="text-center py-12">
                        <p className="text-gray-500 dark:text-gray-400">No transcript entries found.</p>
                    </div>
                ) : (
                    entries.map((entry, index) => {
                        const isHighlighted = highlightEntryIds.includes(entry.id);
                        return (
                            <div
                                key={entry.id || index}
                                className={`p-4 rounded-lg transition-all ${isHighlighted
                                        ? 'ring-2 ring-primary-500 bg-primary-50 dark:bg-primary-900/10'
                                        : entry.speaker === 'interviewer'
                                            ? 'bg-blue-50 dark:bg-blue-900/10 border-l-4 border-blue-500'
                                            : 'bg-green-50 dark:bg-green-900/10 border-l-4 border-green-500'
                                    }`}
                            >
                                <div className="flex items-center gap-2 mb-2">
                                    <span className={`text-sm font-medium ${entry.speaker === 'interviewer'
                                            ? 'text-blue-700 dark:text-blue-400'
                                            : 'text-green-700 dark:text-green-400'
                                        }`}>
                                        {entry.speaker === 'interviewer' ? (persona?.name || 'Interviewer') : 'You'}
                                    </span>
                                    <span className="text-xs text-gray-500 dark:text-gray-400">
                                        {new Date(entry.timestamp).toLocaleTimeString()}
                                    </span>
                                    {entry.phase && (
                                        <span className="px-1.5 py-0.5 text-[10px] font-semibold bg-gray-200 dark:bg-gray-700 text-gray-600 dark:text-gray-400 rounded uppercase">
                                            {entry.phase}
                                        </span>
                                    )}
                                </div>
                                <p className={`${entry.speaker === 'interviewer'
                                        ? 'text-gray-700 dark:text-gray-200 italic'
                                        : 'text-gray-800 dark:text-gray-300'
                                    }`}>
                                    {entry.text}
                                </p>
                            </div>
                        );
                    })
                )}
            </div>
        </Modal>
    );
}
