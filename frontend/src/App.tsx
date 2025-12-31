import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { Suspense, lazy } from 'react';
import { Header } from './components/layout';

// Lazy load pages for code splitting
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

function App() {
  return (
    <AppLayout>
      <Suspense fallback={<LoadingSpinner />}>
        <Routes>
          {/* Profile routes */}
          <Route path="/" element={<ProfileSelectionPage />} />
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
