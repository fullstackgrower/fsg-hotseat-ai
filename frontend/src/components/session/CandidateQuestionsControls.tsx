interface CandidateQuestionsControlsProps {
  isVisible: boolean;
  isListening: boolean;
  questionCount: number;
  onAskAnother: () => void;
  onFinish: () => void;
  className?: string;
}

export function CandidateQuestionsControls({
  isVisible,
  isListening,
  questionCount,
  onAskAnother,
  onFinish,
  className = '',
}: CandidateQuestionsControlsProps) {
  if (!isVisible) return null;

  return (
    <div
      className={`
        fixed bottom-24 left-1/2 -translate-x-1/2 z-50
        bg-gray-800/95 backdrop-blur-sm rounded-xl p-4 shadow-xl border border-gray-700
        transition-all duration-300
        ${className}
      `}
    >
      <div className="text-center mb-3">
        <p className="text-sm text-gray-300">
          {questionCount === 0 ? (
            "It's your turn to ask questions!"
          ) : (
            `You've asked ${questionCount} question${questionCount !== 1 ? 's' : ''}`
          )}
        </p>
        <p className="text-xs text-gray-500 mt-1">
          {isListening ? 'Speak your question...' : 'Waiting for response...'}
        </p>
      </div>

      <div className="flex gap-3 justify-center">
        <button
          onClick={onAskAnother}
          disabled={!isListening}
          className={`
            px-4 py-2 rounded-lg font-medium text-sm transition-all
            bg-blue-600 hover:bg-blue-700 text-white
            disabled:opacity-50 disabled:cursor-not-allowed
            flex items-center gap-2
          `}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          Ask Question
        </button>

        <button
          onClick={onFinish}
          className={`
            px-4 py-2 rounded-lg font-medium text-sm transition-all
            bg-gray-700 hover:bg-gray-600 text-white
            border border-gray-600
            flex items-center gap-2
          `}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
          No More Questions
        </button>
      </div>

      <p className="text-xs text-gray-500 text-center mt-3">
        Click "No More Questions" when you're ready to wrap up
      </p>
    </div>
  );
}
