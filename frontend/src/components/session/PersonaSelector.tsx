import { useState } from 'react';
import { Card } from '@/components/ui';
import type { InterviewerPersona } from '../../../shared/types/api';

export interface PersonaSelectorProps {
  personas: InterviewerPersona[];
  selectedId?: string;
  onSelect: (persona: InterviewerPersona) => void;
  isLoading?: boolean;
}

export function PersonaSelector({
  personas,
  selectedId,
  onSelect,
  isLoading,
}: PersonaSelectorProps) {
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  if (isLoading) {
    return <PersonaSelectorSkeleton />;
  }

  return (
    <div className="space-y-4">
      <h3 className="text-lg font-medium text-gray-900 dark:text-white">
        Select Interviewer Style
      </h3>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {personas.map((persona) => (
          <PersonaCard
            key={persona.id}
            persona={persona}
            isSelected={persona.id === selectedId}
            isHovered={persona.id === hoveredId}
            onSelect={() => onSelect(persona)}
            onHover={() => setHoveredId(persona.id)}
            onLeave={() => setHoveredId(null)}
          />
        ))}
      </div>
    </div>
  );
}

interface PersonaCardProps {
  persona: InterviewerPersona;
  isSelected: boolean;
  isHovered: boolean;
  onSelect: () => void;
  onHover: () => void;
  onLeave: () => void;
}

function PersonaCard({
  persona,
  isSelected,
  isHovered,
  onSelect,
  onHover,
  onLeave,
}: PersonaCardProps) {
  const genderIcons = {
    male: '👨‍💼',
    female: '👩‍💼',
    neutral: '🧑‍💼',
  };

  return (
    <Card
      padding="md"
      variant={isSelected ? 'elevated' : 'outlined'}
      className={`
        cursor-pointer transition-all duration-200
        ${isSelected ? 'ring-2 ring-primary-500 bg-primary-50 dark:bg-primary-900/20' : ''}
        ${isHovered && !isSelected ? 'border-primary-300 dark:border-primary-700' : ''}
      `}
      onClick={onSelect}
      onMouseEnter={onHover}
      onMouseLeave={onLeave}
    >
      <div className="flex items-start gap-3">
        {/* Icon */}
        <span className="text-2xl">
          {genderIcons[persona.gender as keyof typeof genderIcons] || '👤'}
        </span>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-gray-900 dark:text-white">
              {persona.name}
            </h4>
            {isSelected && (
              <svg
                className="w-5 h-5 text-primary-500"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
            )}
          </div>

          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            {persona.role}
          </p>

          {persona.company && (
            <p className="mt-1 text-xs text-gray-400 dark:text-gray-500">
              {persona.company}
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}

function PersonaSelectorSkeleton() {
  return (
    <div className="space-y-4">
      <div className="h-6 bg-gray-200 dark:bg-gray-700 rounded w-48 animate-pulse" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <Card key={i} padding="md" variant="outlined" className="animate-pulse">
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="flex-1 space-y-2">
                <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-24" />
                <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-full" />
                <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-2/3" />
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
