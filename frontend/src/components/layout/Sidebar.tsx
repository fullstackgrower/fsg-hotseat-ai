import { Link, useLocation } from 'react-router-dom';
import { Plus, History, Database, Monitor, X } from 'lucide-react';
import { useProfileStore } from '@/services/store';

export interface SidebarProps {
  isOpen?: boolean;
  onClose?: () => void;
}

interface NavItem {
  label: string;
  path: string;
  icon: React.ReactNode;
}

export function Sidebar({ isOpen = true, onClose }: SidebarProps) {
  const location = useLocation();
  const { currentProfile } = useProfileStore();

  const profileId = currentProfile?.id;

  const navItems: NavItem[] = profileId
    ? [
        {
          label: 'New Session',
          path: `/profiles/${profileId}/session/config`,
          icon: <Plus className="w-5 h-5" />,
        },
        {
          label: 'History',
          path: `/profiles/${profileId}/history`,
          icon: <History className="w-5 h-5" />,
        },
      ]
    : [];

  const settingsItems: NavItem[] = [
    {
      label: 'Storage',
      path: '/settings/storage',
      icon: <Database className="w-5 h-5" />,
    },
    {
      label: 'AI Models',
      path: '/setup/models',
      icon: <Monitor className="w-5 h-5" />,
    },
  ];

  const isActive = (path: string) => location.pathname === path;

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && onClose && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`
          fixed top-0 left-0 z-50 h-full w-64
          bg-white dark:bg-gray-800
          border-r border-gray-200 dark:border-gray-700
          transform transition-transform duration-300 ease-in-out
          lg:translate-x-0 lg:static lg:z-0
          ${isOpen ? 'translate-x-0' : '-translate-x-full'}
        `}
      >
        <div className="flex flex-col h-full">
          {/* Header */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200 dark:border-gray-700">
            <Link to="/" className="flex items-center gap-2">
              <div className="w-8 h-8 bg-primary-500 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-lg">H</span>
              </div>
              <span className="text-xl font-bold text-gray-900 dark:text-white">
                HotSeatAI
              </span>
            </Link>
            {onClose && (
              <button
                onClick={onClose}
                className="p-2 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 lg:hidden"
                aria-label="Close sidebar"
              >
                <X className="w-5 h-5" />
              </button>
            )}
          </div>

          {/* Profile Section */}
          {currentProfile && (
            <div className="px-4 py-4 border-b border-gray-200 dark:border-gray-700">
              <Link
                to="/"
                className="flex items-center gap-3 p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
              >
                <div className="w-10 h-10 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
                  <span className="text-lg font-medium text-primary-600 dark:text-primary-400">
                    {currentProfile.name.charAt(0).toUpperCase()}
                  </span>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                    {currentProfile.name}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    Switch profile
                  </p>
                </div>
              </Link>
            </div>
          )}

          {/* Navigation */}
          <nav className="flex-1 px-4 py-4 overflow-y-auto">
            {navItems.length > 0 && (
              <div className="mb-6">
                <h3 className="px-2 mb-2 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Interview
                </h3>
                <ul className="space-y-1">
                  {navItems.map((item) => (
                    <li key={item.path}>
                      <SidebarLink
                        to={item.path}
                        icon={item.icon}
                        active={isActive(item.path)}
                      >
                        {item.label}
                      </SidebarLink>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div>
              <h3 className="px-2 mb-2 text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                Settings
              </h3>
              <ul className="space-y-1">
                {settingsItems.map((item) => (
                  <li key={item.path}>
                    <SidebarLink
                      to={item.path}
                      icon={item.icon}
                      active={isActive(item.path)}
                    >
                      {item.label}
                    </SidebarLink>
                  </li>
                ))}
              </ul>
            </div>
          </nav>

          {/* Footer */}
          <div className="px-4 py-4 border-t border-gray-200 dark:border-gray-700">
            <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
              HotSeatAI v1.0.0
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}

interface SidebarLinkProps {
  to: string;
  icon: React.ReactNode;
  active: boolean;
  children: React.ReactNode;
}

function SidebarLink({ to, icon, active, children }: SidebarLinkProps) {
  return (
    <Link
      to={to}
      className={`
        flex items-center gap-3 px-3 py-2 rounded-lg transition-colors
        ${
          active
            ? 'text-primary-600 dark:text-primary-400 bg-primary-50 dark:bg-primary-900/20'
            : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-700'
        }
      `}
    >
      {icon}
      <span className="text-sm font-medium">{children}</span>
    </Link>
  );
}
