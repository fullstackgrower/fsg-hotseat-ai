import { useNavigate } from 'react-router-dom';
import { Card } from '@/components/ui';
import type { UserProfile } from '../../../shared/types/api';

export interface ProfileCardProps {
  profile: UserProfile;
  onSelect?: (profile: UserProfile) => void;
  isSelected?: boolean;
}

export function ProfileCard({ profile, onSelect, isSelected }: ProfileCardProps) {
  const navigate = useNavigate();

  const handleClick = () => {
    if (onSelect) {
      onSelect(profile);
    }
    navigate(`/profiles/${profile.id}/session/config`);
  };

  return (
    <Card
      padding="md"
      variant={isSelected ? 'elevated' : 'default'}
      className={`
        cursor-pointer transition-all duration-200
        hover:shadow-lg hover:-translate-y-1
        ${isSelected ? 'ring-2 ring-primary-500' : ''}
      `}
      onClick={handleClick}
    >
      <div className="flex items-center gap-4">
        {/* Avatar */}
        <div className="flex-shrink-0">
          <div className="w-14 h-14 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center">
            <span className="text-xl font-bold text-white">
              {profile.name.charAt(0).toUpperCase()}
            </span>
          </div>
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white truncate">
            {profile.name}
          </h3>
          {profile.target_role && (
            <p className="text-sm text-gray-500 dark:text-gray-400 truncate">
              {profile.target_role}
            </p>
          )}
          <div className="mt-1 flex items-center gap-2">
            <ExperienceBadge level={profile.experience_level} />
          </div>
        </div>

        {/* Arrow */}
        <div className="flex-shrink-0 text-gray-400">
          <svg
            className="w-5 h-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M9 5l7 7-7 7"
            />
          </svg>
        </div>
      </div>
    </Card>
  );
}

interface ExperienceBadgeProps {
  level?: string;
}

function ExperienceBadge({ level }: ExperienceBadgeProps) {
  const styles = {
    junior: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    mid: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
    senior: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
    lead: 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-400',
  };

  const displayLevel = level || 'mid';
  const style = styles[displayLevel as keyof typeof styles] || styles.mid;

  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${style}`}>
      {displayLevel.charAt(0).toUpperCase() + displayLevel.slice(1)}
    </span>
  );
}

export interface ProfileCardSkeletonProps {
  count?: number;
}

export function ProfileCardSkeleton({ count = 3 }: ProfileCardSkeletonProps) {
  return (
    <>
      {Array.from({ length: count }).map((_, i) => (
        <Card key={i} padding="md" className="animate-pulse">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-full bg-gray-200 dark:bg-gray-700" />
            <div className="flex-1 space-y-2">
              <div className="h-5 bg-gray-200 dark:bg-gray-700 rounded w-1/3" />
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-1/2" />
              <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-16" />
            </div>
          </div>
        </Card>
      ))}
    </>
  );
}
