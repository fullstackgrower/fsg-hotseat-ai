import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { MoreVertical, Edit2, Download, Trash2 } from 'lucide-react';
import { Card } from '@/components/ui';
import type { UserProfile } from '../../../shared/types/api';

export interface ProfileCardProps {
  profile: UserProfile;
  onSelect?: (profile: UserProfile) => void;
  onEdit?: (profile: UserProfile) => void;
  onExport?: (profile: UserProfile) => void;
  onDelete?: (profile: UserProfile) => void;
  isSelected?: boolean;
}

export function ProfileCard({ profile, onSelect, onEdit, onExport, onDelete, isSelected }: ProfileCardProps) {
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  // Close menu when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleClick = () => {
    if (onSelect) {
      onSelect(profile);
    }
    navigate(`/profiles/${profile.id}/session/config`);
  };

  const handleMenuClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    setMenuOpen(!menuOpen);
  };

  const handleAction = (action: () => void) => (e: React.MouseEvent) => {
    e.stopPropagation();
    setMenuOpen(false);
    action();
  };

  return (
    <Card
      padding="md"
      variant={isSelected ? 'elevated' : 'default'}
      className={`
        cursor-pointer transition-all duration-200
        hover:shadow-lg hover:-translate-y-1
        ${isSelected ? 'ring-2 ring-primary-500' : ''}
        ${menuOpen ? 'relative z-10' : ''}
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

        {/* Menu Button */}
        <div className={`relative flex-shrink-0 ${menuOpen ? 'z-50' : ''}`} ref={menuRef}>
          <button
            onClick={handleMenuClick}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
            aria-label="Profile options"
          >
            <MoreVertical className="w-5 h-5 text-gray-400" />
          </button>

          {/* Dropdown Menu */}
          {menuOpen && (
            <div className="absolute right-0 top-full mt-1 w-48 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 py-1 z-50">
              {onEdit && (
                <button
                  onClick={handleAction(() => onEdit(profile))}
                  className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-700"
                >
                  <Edit2 className="w-4 h-4" />
                  Edit Profile
                </button>
              )}
              {onExport && (
                <button
                  onClick={handleAction(() => onExport(profile))}
                  className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-200 hover:bg-gray-100 dark:hover:bg-gray-700"
                >
                  <Download className="w-4 h-4" />
                  Export Profile
                </button>
              )}
              {onDelete && (
                <>
                  <div className="border-t border-gray-200 dark:border-gray-700 my-1" />
                  <button
                    onClick={handleAction(() => onDelete(profile))}
                    className="w-full flex items-center gap-3 px-4 py-2 text-sm text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20"
                  >
                    <Trash2 className="w-4 h-4" />
                    Delete Profile
                  </button>
                </>
              )}
            </div>
          )}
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
