import { useState, useRef, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  PlayCircle,
  Briefcase,
  BarChart3,
  ChevronDown,
  Monitor,
  Database,
  TestTube,
  SlidersHorizontal,
  Info,
  User,
  LogOut
} from 'lucide-react';
import { useProfileStore } from '@/services/store';
import { ThemeToggleCompact } from '@/components/ui';

export interface HeaderProps {
  showNav?: boolean;
}

export function Header({ showNav = true }: HeaderProps) {
  const location = useLocation();
  const navigate = useNavigate();
  const { currentProfile } = useProfileStore();
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const profileMenuRef = useRef<HTMLDivElement>(null);

  const isActive = (path: string) => location.pathname.startsWith(path);
  const isExactActive = (path: string) => location.pathname === path;

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (profileMenuRef.current && !profileMenuRef.current.contains(event.target as Node)) {
        setProfileMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="sticky top-0 z-50 bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
              <span className="text-white font-bold text-lg">H</span>
            </div>
            <span className="text-xl font-bold text-gray-900 dark:text-white">
              HotSeatAI
            </span>
          </Link>

          {/* Navigation Tabs */}
          {showNav && currentProfile && (
            <nav className="flex items-center gap-1">
              <NavLink
                to={`/profiles/${currentProfile.id}/session/config`}
                active={isActive('/profiles') && location.pathname.includes('/session/config')}
                icon={<PlayCircle className="w-4 h-4" />}
              >
                Practice
              </NavLink>
              <NavLink
                to={`/profiles/${currentProfile.id}/jobs`}
                active={isActive('/profiles') && location.pathname.includes('/jobs')}
                icon={<Briefcase className="w-4 h-4" />}
              >
                Jobs
              </NavLink>
              <NavLink
                to={`/profiles/${currentProfile.id}/history`}
                active={isActive('/profiles') && (location.pathname.includes('/history') || location.pathname.includes('/report'))}
                icon={<BarChart3 className="w-4 h-4" />}
              >
                Reports
              </NavLink>
              <NavLink
                to="/about"
                active={isExactActive('/about')}
                icon={<Info className="w-4 h-4" />}
              >
                About
              </NavLink>
            </nav>
          )}

          {/* Right side - Profile dropdown */}
          <div className="flex items-center gap-2">
            {/* Profile Menu */}
            {currentProfile ? (
              <div className="relative" ref={profileMenuRef}>
                <button
                  onClick={() => setProfileMenuOpen(!profileMenuOpen)}
                  className={`
                    flex items-center gap-2 px-3 py-1.5 rounded-lg transition-colors
                    ${profileMenuOpen
                      ? 'bg-gray-100 dark:bg-gray-700'
                      : 'hover:bg-gray-100 dark:hover:bg-gray-700'
                    }
                  `}
                >
                  <div className="w-7 h-7 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
                    <span className="text-sm font-medium text-primary-600 dark:text-primary-400">
                      {currentProfile.name.charAt(0).toUpperCase()}
                    </span>
                  </div>
                  <span className="text-sm text-gray-700 dark:text-gray-300">
                    {currentProfile.name}
                  </span>
                  <ChevronDown className={`w-4 h-4 text-gray-500 transition-transform ${profileMenuOpen ? 'rotate-180' : ''}`} />
                </button>

                {/* Profile Dropdown Menu */}
                {profileMenuOpen && (
                  <div className="absolute right-0 mt-2 w-56 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 py-1 z-50">
                    {/* Theme Toggle */}
                    <div className="px-1 pb-2 border-b border-gray-200 dark:border-gray-700">
                      <ThemeToggleCompact />
                    </div>

                    {/* Application Settings */}
                    <div className="py-1">
                      <div className="px-4 py-1.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Application
                      </div>
                      <button
                        onClick={() => {
                          navigate('/settings/preferences');
                          setProfileMenuOpen(false);
                        }}
                        className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <SlidersHorizontal className="w-4 h-4" />
                        Settings
                      </button>
                    </div>

                    {/* System Settings */}
                    <div className="py-1 border-t border-gray-200 dark:border-gray-700">
                      <div className="px-4 py-1.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        System
                      </div>
                      <button
                        onClick={() => {
                          navigate('/setup/models');
                          setProfileMenuOpen(false);
                        }}
                        className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <Monitor className="w-4 h-4" />
                        AI Models
                      </button>
                      <button
                        onClick={() => {
                          navigate('/settings/storage');
                          setProfileMenuOpen(false);
                        }}
                        className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <Database className="w-4 h-4" />
                        Storage
                      </button>
                    </div>

                    {/* Developer */}
                    <div className="py-1 border-t border-gray-200 dark:border-gray-700">
                      <div className="px-4 py-1.5 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                        Developer
                      </div>
                      <button
                        onClick={() => {
                          navigate('/settings/testing');
                          setProfileMenuOpen(false);
                        }}
                        className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <TestTube className="w-4 h-4" />
                        Testing
                      </button>
                    </div>

                    {/* Profile Actions */}
                    <div className="py-1 border-t border-gray-200 dark:border-gray-700">
                      <button
                        onClick={() => {
                          navigate('/');
                          setProfileMenuOpen(false);
                        }}
                        className="w-full flex items-center gap-3 px-4 py-2 text-sm text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                      >
                        <LogOut className="w-4 h-4" />
                        Switch Profile
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <NavLink
                to="/about"
                active={isExactActive('/about')}
                icon={<Info className="w-4 h-4" />}
              >
                About
              </NavLink>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}

interface NavLinkProps {
  to: string;
  active: boolean;
  icon?: React.ReactNode;
  children: React.ReactNode;
}

function NavLink({ to, active, icon, children }: NavLinkProps) {
  return (
    <Link
      to={to}
      className={`
        flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-lg transition-colors
        ${
          active
            ? 'text-primary-600 dark:text-primary-400 bg-primary-50 dark:bg-primary-900/20'
            : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-700'
        }
      `}
    >
      {icon}
      {children}
    </Link>
  );
}
