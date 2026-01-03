import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Suspense, lazy, useState, useEffect } from 'react';
import { invoke } from '@tauri-apps/api/tauri';
import { Header } from './components/layout';

// Lazy load pages for code splitting
const SetupWizardPage = lazy(() => import('./pages/SetupWizardPage'));
const ProfileSelectionPage = lazy(() => import('./pages/ProfileSelectionPage'));
const ProfileCreationPage = lazy(() => import('./pages/ProfileCreationPage'));
const ProfileEditPage = lazy(() => import('./pages/ProfileEditPage'));
const SessionConfigPage = lazy(() => import('./pages/SessionConfigPage'));
const InterviewSessionPage = lazy(() => import('./pages/InterviewSessionPage'));
const ReportPage = lazy(() => import('./pages/ReportPage'));
const HistoryPage = lazy(() => import('./pages/HistoryPage'));
const ModelDownloadPage = lazy(() => import('./pages/ModelDownloadPage'));
const StorageSettingsPage = lazy(() => import('./pages/StorageSettingsPage'));
const TestingPage = lazy(() => import('./pages/TestingPage'));
const JobsPage = lazy(() => import('./pages/JobsPage'));
const AboutPage = lazy(() => import('./pages/AboutPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

// Loading fallback
function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500"></div>
    </div>
  );
}

// Layout wrapper with Header
function AppLayout({ children }: { children: React.ReactNode }) {
  const location = useLocation();

  // Hide header on interview session page (full screen experience)
  const hideHeader = location.pathname.includes('/session/') &&
                     !location.pathname.includes('/config') &&
                     !location.pathname.includes('/report');

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {!hideHeader && <Header />}
      {children}
    </div>
  );
}

// StartupStatus interface used by Tauri invoke calls
interface _StartupStatus {
  ollama_running: boolean;
  ollama_ready: boolean;
  backend_running: boolean;
  backend_ready: boolean;
  setup_complete: boolean;
}

function App() {
  const [isInitialized, setIsInitialized] = useState(false);
  const [needsSetup, setNeedsSetup] = useState(false);

  // Check if we're in Tauri environment (v1 uses __TAURI__)
  const isTauri = typeof window !== 'undefined' && '__TAURI__' in window;

  useEffect(() => {
    async function checkStartupStatus() {
      console.log('[App] Checking startup status, isTauri:', isTauri);

      if (!isTauri) {
        // In dev mode without Tauri, skip setup check
        console.log('[App] Not in Tauri, skipping setup');
        setNeedsSetup(false);
        setIsInitialized(true);
        return;
      }

      try {
        // Check if setup is required (config incomplete or models missing)
        const setupRequired = await invoke<boolean>('is_setup_required');
        console.log('[App] Setup required:', setupRequired);

        if (setupRequired) {
          // Need full setup wizard (first run or models missing)
          console.log('[App] Setup required - showing setup wizard');
          setNeedsSetup(true);
          setIsInitialized(true);
          return;
        }

        // Setup complete - just need to start services
        console.log('[App] Setup complete, starting services...');

        // Start Ollama
        await invoke('start_ollama');
        // Wait a bit for Ollama to initialize
        await new Promise(r => setTimeout(r, 2000));

        // Start backend
        await invoke('start_backend');
        // Wait for backend to be ready
        for (let i = 0; i < 15; i++) {
          const ready = await invoke<boolean>('check_backend_health');
          if (ready) break;
          await new Promise(r => setTimeout(r, 1000));
        }

        console.log('[App] Services started, proceeding to main app');
        setNeedsSetup(false);
      } catch (err) {
        console.error('[App] Failed during startup:', err);
        // If something fails, show setup wizard to let user retry
        setNeedsSetup(true);
      }

      setIsInitialized(true);
    }

    checkStartupStatus();
  }, [isTauri]);

  // Show loading while checking status
  if (!isInitialized) {
    return <LoadingSpinner />;
  }

  return (
    <AppLayout>
      <Suspense fallback={<LoadingSpinner />}>
        <Routes>
          {/* Setup wizard - shown on first run or when services need starting */}
          <Route path="/setup" element={<SetupWizardPage />} />

          {/* Profile routes - redirect to setup if needed */}
          <Route
            path="/"
            element={needsSetup ? <Navigate to="/setup" replace /> : <ProfileSelectionPage />}
          />
          <Route path="/profiles/new" element={<ProfileCreationPage />} />
          <Route path="/profiles/:profileId/edit" element={<ProfileEditPage />} />

          {/* Session routes */}
          <Route path="/profiles/:profileId/session/config" element={<SessionConfigPage />} />
          <Route path="/profiles/:profileId/session/:sessionId" element={<InterviewSessionPage />} />
          <Route path="/profiles/:profileId/session/:sessionId/report" element={<ReportPage />} />

          {/* History routes */}
          <Route path="/profiles/:profileId/history" element={<HistoryPage />} />

          {/* Jobs route */}
          <Route path="/profiles/:profileId/jobs" element={<JobsPage />} />

          {/* Settings routes */}
          <Route path="/setup/models" element={<ModelDownloadPage />} />
          <Route path="/settings/storage" element={<StorageSettingsPage />} />
          <Route path="/settings/testing" element={<TestingPage />} />
          <Route path="/settings/preferences" element={<SettingsPage />} />

          {/* About page */}
          <Route path="/about" element={<AboutPage />} />

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </AppLayout>
  );
}

export default App;
