import { Card } from '@/components/ui';

interface Observation {
  type: string;
  rating?: string;
  score?: number;
  percentage?: number;
  consistency?: number;
  gesture?: string;
  count?: number;
  metric?: string;
  value?: number;
  detail: string;
}

interface NonverbalFeedback {
  eye_contact_percentage?: number;
  observations?: Observation[];
  posture_notes?: string;
  recommendations?: string[];
}

interface BodyLanguageFeedbackProps {
  feedback: NonverbalFeedback;
  gestureDetectionEnabled?: boolean;
}

export function BodyLanguageFeedback({ feedback, gestureDetectionEnabled = true }: BodyLanguageFeedbackProps) {
  // Defensive: ensure arrays exist
  const observations = feedback?.observations ?? [];
  const recommendations = feedback?.recommendations ?? [];
  const _posture_notes = feedback?.posture_notes;

  // Separate observations by type
  const postureObs = observations.filter((o) => o.type === 'posture');
  const eyeContactObs = observations.filter((o) => o.type === 'eye_contact');
  const gestureObs = observations.filter((o) => o.type === 'gesture');
  const expressionObs = observations.filter((o) => o.type === 'expression');

  return (
    <Card className="p-6">
      <div className="flex items-center gap-2 mb-4">
        <svg
          className="w-6 h-6 text-purple-500"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
          />
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
          />
        </svg>
        <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
          Body Language Analysis
        </h2>
      </div>

      <div className="space-y-6">
        {/* Posture Section */}
        {postureObs.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Posture
            </h3>
            {postureObs.map((obs, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
              >
                <div className="flex items-center gap-3">
                  <PostureIcon rating={obs.rating} />
                  <div>
                    <p className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                      {obs.rating} Posture
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-400">
                      {obs.detail}
                    </p>
                  </div>
                </div>
                {obs.score !== undefined && (
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full ${getScoreColor(obs.score)}`}
                        style={{ width: `${obs.score}%` }}
                      />
                    </div>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      {obs.score}%
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Eye Contact Section */}
        {eyeContactObs.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Eye Contact
            </h3>
            {eyeContactObs.map((obs, idx) => (
              <div
                key={idx}
                className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    Camera Focus
                  </span>
                  <span className="text-lg font-bold text-gray-900 dark:text-white">
                    {obs.percentage?.toFixed(0)}%
                  </span>
                </div>
                <div className="w-full h-3 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full ${getScoreColor(obs.percentage || 0)}`}
                    style={{ width: `${obs.percentage || 0}%` }}
                  />
                </div>
                <p className="mt-2 text-xs text-gray-500 dark:text-gray-400">
                  {obs.detail}
                </p>
              </div>
            ))}
          </div>
        )}

        {/* Facial Expressions Section */}
        {expressionObs.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Facial Expressions
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {expressionObs.map((obs, idx) => (
                <div
                  key={idx}
                  className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg"
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-gray-600 dark:text-gray-400 capitalize">
                      {obs.metric || 'Expression'}
                    </span>
                    {obs.value !== undefined && (
                      <span className="text-lg font-bold text-gray-900 dark:text-white">
                        {obs.value}%
                      </span>
                    )}
                  </div>
                  {obs.value !== undefined && (
                    <div className="w-full h-2 bg-gray-200 dark:bg-gray-600 rounded-full overflow-hidden mb-2">
                      <div
                        className={`h-full rounded-full ${getScoreColor(obs.value)}`}
                        style={{ width: `${obs.value}%` }}
                      />
                    </div>
                  )}
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {obs.detail}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Gestures Section */}
        {gestureObs.length > 0 ? (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Detected Gestures
            </h3>
            <div className="flex flex-wrap gap-2">
              {gestureObs.map((obs, idx) => (
                <span
                  key={idx}
                  className={`px-3 py-1 rounded-full text-xs font-medium ${getGestureStyle(obs.gesture)}`}
                >
                  {formatGesture(obs.gesture)} ({obs.count}x)
                </span>
              ))}
            </div>
          </div>
        ) : !gestureDetectionEnabled ? (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Gesture Detection
            </h3>
            <div className="p-3 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Gesture detection was disabled for this session. Most webcam setups only capture
                the face and upper chest, making arm gesture analysis impractical. You can enable
                this feature in Settings if your camera captures your full upper body.
              </p>
            </div>
          </div>
        ) : null}

        {/* Recommendations */}
        {recommendations.length > 0 && (
          <div>
            <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Tips for Improvement
            </h3>
            <ul className="space-y-2">
              {recommendations.map((rec, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2 text-sm text-gray-600 dark:text-gray-400"
                >
                  <svg
                    className="w-4 h-4 text-purple-500 mt-0.5 flex-shrink-0"
                    fill="currentColor"
                    viewBox="0 0 20 20"
                  >
                    <path
                      fillRule="evenodd"
                      d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                      clipRule="evenodd"
                    />
                  </svg>
                  {rec}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
}

function PostureIcon({ rating }: { rating?: string }) {
  const colors = {
    excellent: 'text-green-500',
    good: 'text-blue-500',
    fair: 'text-yellow-500',
    poor: 'text-red-500',
  };

  const color = colors[rating as keyof typeof colors] || 'text-gray-400';

  return (
    <svg
      className={`w-8 h-8 ${color}`}
      fill="none"
      stroke="currentColor"
      viewBox="0 0 24 24"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={2}
        d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
      />
    </svg>
  );
}

function getScoreColor(score: number): string {
  if (score >= 80) return 'bg-green-500';
  if (score >= 60) return 'bg-blue-500';
  if (score >= 40) return 'bg-yellow-500';
  return 'bg-red-500';
}

function getGestureStyle(gesture?: string): string {
  const styles: Record<string, string> = {
    open_hands: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300',
    leaning_forward: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300',
    neutral: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300',
    crossed_arms: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300',
    hand_to_face: 'bg-orange-100 text-orange-800 dark:bg-orange-900/30 dark:text-orange-300',
    leaning_back: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
  };

  return styles[gesture || ''] || styles.neutral;
}

function formatGesture(gesture?: string): string {
  const labels: Record<string, string> = {
    open_hands: 'Open Hands',
    crossed_arms: 'Crossed Arms',
    hand_to_face: 'Hand to Face',
    leaning_forward: 'Leaning Forward',
    leaning_back: 'Leaning Back',
    neutral: 'Neutral',
  };

  return labels[gesture || ''] || gesture || 'Unknown';
}

export function BodyLanguageFeedbackSkeleton() {
  return (
    <Card className="p-6 animate-pulse">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-6 h-6 bg-gray-200 dark:bg-gray-700 rounded" />
        <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-40" />
      </div>
      <div className="space-y-4">
        <div className="h-16 bg-gray-200 dark:bg-gray-700 rounded-lg" />
        <div className="h-16 bg-gray-200 dark:bg-gray-700 rounded-lg" />
        <div className="flex gap-2">
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded-full w-24" />
          <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded-full w-20" />
        </div>
      </div>
    </Card>
  );
}
