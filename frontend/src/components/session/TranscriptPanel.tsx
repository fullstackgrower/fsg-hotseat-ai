import { useEffect, useRef } from 'react';
import { Card } from '@/components/ui';

export type TranscriptEntryType =
  | 'greeting'
  | 'intro'
  | 'question'
  | 'answer'
  | 'feedback'
  | 'transition'
  | 'candidate_question'
  | 'candidate_question_response'
  | 'closing';

// Map various phases to display groups for separators
function getPhaseGroup(phase?: string): string | null {
  if (!phase) return null;

  switch (phase) {
    case 'greeting':
    case 'greeting_response':
      return 'Greeting';
    case 'interviewer_intro':
    case 'intro':
    case 'intro_response':
    case 'introduction':
      return 'Introduction';
    case 'qa':
    case 'question':
    case 'answer':
    case 'response':
    case 'follow_up':
    case 'clarification':
      return 'Questions & Answers';
    case 'candidate_questions':
    case 'candidate_questions_transition':
    case 'candidate_question':
    case 'candidate_question_response':
    case 'transition':
      return 'Your Questions';
    case 'closing':
    case 'closing_acknowledgment':
      return 'Closing';
    default:
      return null;
  }
}

function PhaseSeparator({ phase }: { phase: string }) {
  return (
    <div className="flex items-center gap-3 my-4">
      <div className="flex-1 h-px bg-gray-300 dark:bg-gray-600" />
      <span className="text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wide">
        {phase}
      </span>
      <div className="flex-1 h-px bg-gray-300 dark:bg-gray-600" />
    </div>
  );
}

export interface TranscriptEntry {
  id: string;
  speaker: 'interviewer' | 'candidate';
  text: string;
  timestamp: string;
  isFinal?: boolean;
  entryType?: TranscriptEntryType;
  questionNumber?: number;
  phase?: string;
}

export interface TranscriptPanelProps {
  entries: TranscriptEntry[];
  currentSpeaker?: 'interviewer' | 'candidate';
  isListening?: boolean;
  interimText?: string;
  autoScroll?: boolean;
  maxHeight?: string;
}

export function TranscriptPanel({
  entries,
  currentSpeaker,
  isListening = false,
  interimText,
  autoScroll = true,
  maxHeight = '400px',
}: TranscriptPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [entries, interimText, autoScroll]);

  return (
    <Card padding="none" className="flex flex-col">
      <div className="px-4 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
        <h3 className="font-medium text-gray-900 dark:text-white">Transcript</h3>
        {isListening && (
          <span className="flex items-center gap-2 text-xs text-primary-500">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-primary-500"></span>
            </span>
            Listening...
          </span>
        )}
      </div>

      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto p-4 space-y-4"
        style={{ maxHeight }}
      >
        {entries.length === 0 && !interimText ? (
          <div className="text-center py-8 text-gray-500 dark:text-gray-400">
            <p>The interview transcript will appear here.</p>
          </div>
        ) : (
          entries.map((entry, index) => {
            // Check if we need to show a phase separator
            const prevEntry = index > 0 ? entries[index - 1] : null;
            const currentPhaseGroup = getPhaseGroup(entry.phase || entry.entryType);
            const prevPhaseGroup = prevEntry ? getPhaseGroup(prevEntry.phase || prevEntry.entryType) : null;
            const showSeparator = currentPhaseGroup && prevPhaseGroup && currentPhaseGroup !== prevPhaseGroup;

            return (
              <div key={entry.id}>
                {showSeparator && (
                  <PhaseSeparator phase={currentPhaseGroup} />
                )}
                <TranscriptBubble
                  entry={entry}
                  isActive={currentSpeaker === entry.speaker}
                />
              </div>
            );
          })
        )}

        {/* Interim transcription */}
        {interimText && (
          <TranscriptBubble
            entry={{
              id: 'interim',
              speaker: 'candidate',
              text: interimText,
              timestamp: new Date().toISOString(),
              isFinal: false,
            }}
            isActive={true}
            isInterim={true}
          />
        )}

        <div ref={bottomRef} />
      </div>
    </Card>
  );
}

interface TranscriptBubbleProps {
  entry: TranscriptEntry;
  isActive?: boolean;
  isInterim?: boolean;
}

function getEntryLabel(entry: TranscriptEntry): string {
  const isInterviewer = entry.speaker === 'interviewer';

  // Use entryType if provided
  if (entry.entryType) {
    switch (entry.entryType) {
      case 'greeting':
        return isInterviewer ? 'Interviewer Greeting' : 'Your Greeting';
      case 'intro':
        return isInterviewer ? 'Interviewer Intro' : 'Your Introduction';
      case 'question':
        return entry.questionNumber
          ? `Interviewer Question #${entry.questionNumber}`
          : 'Interviewer Question';
      case 'answer':
        return entry.questionNumber
          ? `Your Answer #${entry.questionNumber}`
          : 'Your Answer';
      case 'feedback':
        return 'Interviewer Feedback';
      case 'transition':
        return 'Interviewer';
      case 'candidate_question':
        return entry.questionNumber
          ? `Your Question #${entry.questionNumber}`
          : 'Your Question';
      case 'candidate_question_response':
        return 'Interviewer Answer';
      case 'closing':
        return isInterviewer ? 'Interviewer Closing' : 'Your Closing';
      default:
        return isInterviewer ? 'Interviewer' : 'You';
    }
  }

  // Fallback: infer from phase if available
  if (entry.phase) {
    switch (entry.phase) {
      case 'greeting':
        return isInterviewer ? 'Interviewer Greeting' : 'Your Greeting';
      case 'interviewer_intro':
        return 'Interviewer Intro';
      case 'intro':
      case 'intro_response':
        return isInterviewer ? 'Interviewer' : 'Your Introduction';
      case 'candidate_questions_transition':
        return 'Interviewer';
      case 'candidate_question_response':
        return 'Interviewer Answer';
      case 'closing':
        return isInterviewer ? 'Interviewer Closing' : 'Your Closing';
      default:
        break;
    }
  }

  // Default labels
  return isInterviewer ? 'Interviewer' : 'You';
}

function TranscriptBubble({ entry, isActive, isInterim }: TranscriptBubbleProps) {
  const isInterviewer = entry.speaker === 'interviewer';
  const label = getEntryLabel(entry);

  return (
    <div
      className={`flex ${isInterviewer ? 'justify-start' : 'justify-end'}`}
    >
      <div
        className={`
          max-w-[85%] rounded-2xl px-4 py-2
          ${isInterviewer
            ? 'bg-gray-100 dark:bg-gray-700 rounded-tl-sm'
            : 'bg-primary-500 text-white rounded-tr-sm'
          }
          ${isActive && !isInterim ? 'ring-2 ring-primary-300 dark:ring-primary-700' : ''}
          ${isInterim ? 'opacity-70 italic' : ''}
        `}
      >
        <div className="flex items-center gap-2 mb-1">
          <span
            className={`
              text-xs font-bold
              ${isInterviewer ? 'text-gray-600 dark:text-gray-300' : 'text-primary-100'}
            `}
          >
            {label}:
          </span>
          <span
            className={`
              text-xs
              ${isInterviewer ? 'text-gray-400 dark:text-gray-500' : 'text-primary-200'}
            `}
          >
            {formatTimestamp(entry.timestamp)}
          </span>
        </div>
        <p
          className={`
            text-sm leading-relaxed
            ${isInterviewer ? 'text-gray-800 dark:text-gray-200' : 'text-white'}
          `}
        >
          {entry.text}
          {isInterim && <span className="animate-pulse">|</span>}
        </p>
      </div>
    </div>
  );
}

function formatTimestamp(timestamp: string): string {
  try {
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch {
    return '';
  }
}

export interface CompactTranscriptProps {
  entries: TranscriptEntry[];
  maxItems?: number;
}

export function CompactTranscript({ entries, maxItems = 3 }: CompactTranscriptProps) {
  const recentEntries = entries.slice(-maxItems);

  return (
    <div className="space-y-2">
      {recentEntries.map((entry) => (
        <div
          key={entry.id}
          className="text-sm text-gray-600 dark:text-gray-400 truncate"
        >
          <span className="font-medium">
            {entry.speaker === 'interviewer' ? 'Q: ' : 'A: '}
          </span>
          {entry.text}
        </div>
      ))}
    </div>
  );
}

export interface TranscriptExportProps {
  entries: TranscriptEntry[];
  sessionId: string;
}

export function TranscriptExport({ entries, sessionId }: TranscriptExportProps) {
  const handleExport = () => {
    const text = entries
      .map(
        (e) =>
          `[${formatTimestamp(e.timestamp)}] ${e.speaker === 'interviewer' ? 'Interviewer' : 'Candidate'}: ${e.text}`
      )
      .join('\n\n');

    const blob = new Blob([text], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `transcript-${sessionId}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <button
      onClick={handleExport}
      className="flex items-center gap-2 px-3 py-1.5 text-sm text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
    >
      <svg
        className="w-4 h-4"
        fill="none"
        stroke="currentColor"
        viewBox="0 0 24 24"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
        />
      </svg>
      Export Transcript
    </button>
  );
}
