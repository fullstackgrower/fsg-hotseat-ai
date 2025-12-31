import { Card } from '@/components/ui';

export interface DurationOption {
  value: number;
  label: string;
  description: string;
}

export const DEFAULT_DURATION_OPTIONS: DurationOption[] = [
  { value: 15, label: '15 min', description: 'Quick practice session' },
  { value: 30, label: '30 min', description: 'Standard interview' },
  { value: 45, label: '45 min', description: 'Extended practice' },
  { value: 60, label: '60 min', description: 'Full interview simulation' },
];

export interface DurationSelectorProps {
  value: number;
  onChange: (duration: number) => void;
  options?: DurationOption[];
}

export function DurationSelector({
  value,
  onChange,
  options = DEFAULT_DURATION_OPTIONS,
}: DurationSelectorProps) {
  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-gray-900 dark:text-white">
        Session Duration & Style
      </h3>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {options.map((option) => (
          <DurationCard
            key={option.value}
            option={option}
            isSelected={value === option.value}
            onSelect={() => onChange(option.value)}
          />
        ))}
      </div>
    </div>
  );
}

interface DurationCardProps {
  option: DurationOption;
  isSelected: boolean;
  onSelect: () => void;
}

function DurationCard({ option, isSelected, onSelect }: DurationCardProps) {
  return (
    <Card
      padding="sm"
      variant={isSelected ? 'elevated' : 'outlined'}
      className={`
        cursor-pointer transition-all duration-200 text-center
        ${isSelected ? 'ring-2 ring-primary-500 bg-primary-50 dark:bg-primary-900/20' : ''}
        hover:border-primary-300 dark:hover:border-primary-700
      `}
      onClick={onSelect}
    >
      <div className="py-2">
        <div className="flex items-center justify-center gap-1">
          <span className="text-2xl font-bold text-gray-900 dark:text-white">
            {option.value}
          </span>
          <span className="text-sm text-gray-500 dark:text-gray-400">min</span>
        </div>
        <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
          {option.description}
        </p>
        {isSelected && (
          <div className="mt-2">
            <svg
              className="w-5 h-5 mx-auto text-primary-500"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
          </div>
        )}
      </div>
    </Card>
  );
}

export interface DurationSliderProps {
  value: number;
  onChange: (duration: number) => void;
  min?: number;
  max?: number;
  step?: number;
}

export function DurationSlider({
  value,
  onChange,
  min = 10,
  max = 90,
  step = 5,
}: DurationSliderProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">
          Session Duration & Style
        </h3>
        <span className="text-2xl font-bold text-primary-500">{value} min</span>
      </div>
      <div className="space-y-2">
        <input
          type="range"
          min={min}
          max={max}
          step={step}
          value={value}
          onChange={(e) => onChange(parseInt(e.target.value, 10))}
          className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
        />
        <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400">
          <span>{min} min</span>
          <span>{max} min</span>
        </div>
      </div>
    </div>
  );
}
