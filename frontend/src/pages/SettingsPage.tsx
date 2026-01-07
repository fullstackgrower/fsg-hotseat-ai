import { useState, useEffect } from 'react';
import {
  Building2,
  Eye,
  Hand,
  Video,
  RotateCcw,
  Save,
  Info,
  Smile,
  Zap,
  FileText,
  HardDrive,
  AlertTriangle
} from 'lucide-react';
import { PageContainer } from '@/components/layout';
import { Button } from '@/components/ui';
import { useSettingsStore, useProfileStore } from '@/services/store';
import { profiles as api } from '@/services/api';
import { getConfiguredDataDir, checkLegacyData } from '@/services/storage';

export default function SettingsPage() {
  const settings = useSettingsStore();
  const { currentProfile, updateProfile } = useProfileStore();

  // Local state for form
  const [candidateName, setCandidateName] = useState(settings.defaultCandidateName);
  const [candidateTitle, setCandidateTitle] = useState(settings.defaultCandidateTitle);
  const [companyName, setCompanyName] = useState(settings.defaultCompanyName);
  const [gradingScale, setGradingScale] = useState(settings.defaultGradingScale);
  const [eyeContactThreshold, setEyeContactThreshold] = useState(settings.eyeContactThreshold);
  const [faceDetectionConfidence, setFaceDetectionConfidence] = useState(settings.faceDetectionConfidence);
  const [facialExpressionEnabled, setFacialExpressionEnabled] = useState(settings.facialExpressionEnabled);
  const [gestureDetectionEnabled, setGestureDetectionEnabled] = useState(settings.gestureDetectionEnabled);
  const [wristVisibility, setWristVisibility] = useState(settings.crossedArmsWristVisibility);
  const [elbowVisibility, setElbowVisibility] = useState(settings.crossedArmsElbowVisibility);
  const [wristCrossThreshold, setWristCrossThreshold] = useState(settings.crossedArmsWristCrossThreshold);
  const [captureInterval, setCaptureInterval] = useState(settings.videoCaptureInterval);
  const [maxCaptures, setMaxCaptures] = useState(settings.maxVideoCaptures);
  const [captureQuality, setCaptureQuality] = useState(settings.videoCaptureQuality);

  // Resume settings
  const [resumeTitleTag, setResumeTitleTag] = useState('');
  const [resumeMaxPages, setResumeMaxPages] = useState(2);

  // Storage info
  const [dataDir, setDataDir] = useState<string>('');
  const [legacyDataPath, setLegacyDataPath] = useState<string | null>(null);

  const [hasChanges, setHasChanges] = useState(false);
  const [saved, setSaved] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  // Load from profile preferences if available
  useEffect(() => {
    if (currentProfile?.preferences) {
      const prefs = currentProfile.preferences;
      if (prefs.default_company) setCompanyName(prefs.default_company);
      if (prefs.eye_contact_threshold) setEyeContactThreshold(prefs.eye_contact_threshold);
      if (prefs.face_detection_confidence) setFaceDetectionConfidence(prefs.face_detection_confidence);
      if (prefs.default_grading_scale) setGradingScale(prefs.default_grading_scale);
      if (prefs.resume_title_tag) setResumeTitleTag(prefs.resume_title_tag);
      if (prefs.resume_max_pages) setResumeMaxPages(prefs.resume_max_pages);
    }
  }, [currentProfile]);

  // Load storage info
  useEffect(() => {
    const loadStorageInfo = async () => {
      try {
        const dir = await getConfiguredDataDir();
        setDataDir(dir);
        const legacy = await checkLegacyData();
        setLegacyDataPath(legacy);
      } catch (err) {
        console.error('Failed to load storage info:', err);
      }
    };
    loadStorageInfo();
  }, []);

  const handleChange = () => {
    setHasChanges(true);
    setSaved(false);
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      // Update local store
      settings.setDefaultCandidateName(candidateName);
      settings.setDefaultCandidateTitle(candidateTitle);
      settings.setDefaultCompanyName(companyName);
      settings.setEyeContactThreshold(eyeContactThreshold);
      settings.setFaceDetectionConfidence(faceDetectionConfidence);
      settings.setDefaultGradingScale(gradingScale);
      settings.setFacialExpressionEnabled(facialExpressionEnabled);
      settings.setGestureDetectionEnabled(gestureDetectionEnabled);
      settings.setCrossedArmsWristVisibility(wristVisibility);
      settings.setCrossedArmsElbowVisibility(elbowVisibility);
      settings.setCrossedArmsWristCrossThreshold(wristCrossThreshold);
      settings.setVideoCaptureInterval(captureInterval);
      settings.setMaxVideoCaptures(maxCaptures);
      settings.setVideoCaptureQuality(captureQuality);

      // Update backend profile if active
      if (currentProfile) {
        const updatedPrefs = {
          ...currentProfile.preferences,
          default_company: companyName,
          eye_contact_threshold: eyeContactThreshold,
          face_detection_confidence: faceDetectionConfidence,
          facial_expression_enabled: facialExpressionEnabled,
          gesture_detection_enabled: gestureDetectionEnabled,
          default_grading_scale: gradingScale,
          resume_title_tag: resumeTitleTag || undefined,
          resume_max_pages: resumeMaxPages,
        };

        const updated = await api.update(currentProfile.id, {
          preferences: updatedPrefs,
        });

        // Update profile store to reflect changes globally
        updateProfile(currentProfile.id, updated);
      }

      setHasChanges(false);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      console.error('Failed to save settings:', err);
      alert('Failed to save settings to profile. Local settings updated.');
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = () => {
    settings.resetToDefaults();
    setCompanyName('Acme');
    setEyeContactThreshold(0.35);
    setFaceDetectionConfidence(0.4);
    setGradingScale('normal');
    setFacialExpressionEnabled(true);
    setGestureDetectionEnabled(false);
    setWristVisibility(0.6);
    setElbowVisibility(0.5);
    setWristCrossThreshold(0.15);
    setCaptureInterval(5000);
    setMaxCaptures(100);
    setCaptureQuality(0.7);
    setResumeTitleTag('');
    setResumeMaxPages(2);
    setHasChanges(false);
  };

  return (
    <PageContainer>
      <div className="py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Settings
          </h1>
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              onClick={handleReset}
              leftIcon={<RotateCcw className="w-4 h-4" />}
            >
              Reset to Defaults
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleSave}
              disabled={!hasChanges || isSaving}
              leftIcon={<Save className={`w-4 h-4 ${isSaving ? 'animate-spin' : ''}`} />}
            >
              {isSaving ? 'Saving...' : saved ? 'Saved!' : 'Save Changes'}
            </Button>
          </div>
        </div>

        <div className="space-y-8">
          {/* General Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-blue-100 dark:bg-blue-900/30 rounded-lg">
                <Building2 className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  General Settings
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Default values for interview simulations
                </p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Your Name
                </label>
                <input
                  type="text"
                  value={candidateName}
                  onChange={(e) => {
                    setCandidateName(e.target.value);
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="e.g., John Smith"
                />
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    How the interviewer will greet you.
                  </span>
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Your Title / Role
                </label>
                <input
                  type="text"
                  value={candidateTitle}
                  onChange={(e) => {
                    setCandidateTitle(e.target.value);
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="e.g., Cloud Infrastructure Engineer"
                />
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Your professional title for context.
                  </span>
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Target Company
                </label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => {
                    setCompanyName(e.target.value);
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="e.g., Acme Corp"
                />
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Job Description company takes priority if set.
                  </span>
                </p>
              </div>
            </div>
          </section>

          {/* Storage Location */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-slate-100 dark:bg-slate-900/30 rounded-lg">
                <HardDrive className="w-5 h-5 text-slate-600 dark:text-slate-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Storage Location
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Where HotSeatAI stores data and models
                </p>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Data Directory
                </label>
                <div className="flex items-center gap-2">
                  <code className="flex-1 px-4 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg text-sm font-mono text-gray-800 dark:text-gray-200 overflow-x-auto">
                    {dataDir || 'Loading...'}
                  </code>
                </div>
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Default: ~/HotSeatAI/ on all platforms. Contains database, models, and interview recordings.
                  </span>
                </p>
              </div>

              {/* Legacy data warning */}
              {legacyDataPath && (
                <div className="p-4 bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg">
                  <div className="flex items-start gap-3">
                    <AlertTriangle className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                    <div>
                      <p className="text-sm font-medium text-amber-800 dark:text-amber-200">
                        Data found at old location
                      </p>
                      <p className="mt-1 text-sm text-amber-700 dark:text-amber-300">
                        Legacy data detected at: <code className="font-mono bg-amber-100 dark:bg-amber-900/30 px-1 rounded">{legacyDataPath}</code>
                      </p>
                      <p className="mt-2 text-sm text-amber-600 dark:text-amber-400">
                        Consider migrating your data to ~/HotSeatAI/ for easier access.
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* Resume Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-indigo-100 dark:bg-indigo-900/30 rounded-lg">
                <FileText className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Resume & PDF Settings
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Settings for ATS-optimized resume generation
                </p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Professional Title Tag
                </label>
                <input
                  type="text"
                  value={resumeTitleTag}
                  onChange={(e) => {
                    setResumeTitleTag(e.target.value);
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                  placeholder="e.g., Cloud Infrastructure Engineer"
                />
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Appears below your name in generated PDFs. Use for ATS keyword optimization.
                  </span>
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Maximum PDF Pages
                </label>
                <select
                  value={resumeMaxPages}
                  onChange={(e) => {
                    setResumeMaxPages(parseInt(e.target.value));
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                >
                  <option value={1}>1 page</option>
                  <option value={2}>2 pages (recommended)</option>
                  <option value={3}>3 pages</option>
                  <option value={4}>4 pages</option>
                </select>
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    Standard resume length. 2 pages is recommended for experienced professionals.
                  </span>
                </p>
              </div>
            </div>
          </section>

          {/* Grading Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-amber-100 dark:bg-amber-900/30 rounded-lg">
                <Zap className="w-5 h-5 text-amber-600 dark:text-amber-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Grading Scale
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Default feedback strictness for interview reports
                </p>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-4">
                  Default Strictness Level
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-2xl">
                  {(['relaxed', 'normal', 'critical'] as const).map((scale) => (
                    <button
                      key={scale}
                      type="button"
                      onClick={() => {
                        setGradingScale(scale);
                        setHasChanges(true);
                      }}
                      className={`px-4 py-3 rounded-xl border-2 text-left transition-all ${gradingScale === scale
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 text-primary-900 dark:text-primary-100'
                          : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 text-gray-700 dark:text-gray-300'
                        }`}
                    >
                      <div className="font-bold capitalize mb-1">{scale}</div>
                      <div className="text-xs opacity-70 leading-relaxed">
                        {scale === 'relaxed' && 'Encouraging tone, focuses on potential and small wins.'}
                        {scale === 'normal' && 'Fair assessment based on standard industry expectations.'}
                        {scale === 'critical' && 'Elite standards, rigorous feedback, and tough scoring.'}
                      </div>
                    </button>
                  ))}
                </div>
                <p className="mt-4 text-sm text-gray-500 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0" />
                  <span>
                    This can be overridden for individual sessions during interview setup.
                    The scale adjusts the AI's "persona" when evaluating your responses.
                  </span>
                </p>
              </div>
            </div>
          </section>

          {/* Eye Contact Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-green-100 dark:bg-green-900/30 rounded-lg">
                <Eye className="w-5 h-5 text-green-600 dark:text-green-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Eye Contact Detection
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Sensitivity for detecting camera focus
                </p>
              </div>
            </div>

            <div className="space-y-4">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Gaze Deviation Threshold
                  </label>
                  <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                    {(eyeContactThreshold * 100).toFixed(0)}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0.1"
                  max="0.5"
                  step="0.05"
                  value={eyeContactThreshold}
                  onChange={(e) => {
                    setEyeContactThreshold(parseFloat(e.target.value));
                    handleChange();
                  }}
                  className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                />
                <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                  <span>Strict (10%)</span>
                  <span>Lenient (50%)</span>
                </div>
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                  Higher values allow more natural eye movement while still detecting when looking away from the camera.
                </p>
              </div>

              <div className="pt-4 border-t border-gray-100 dark:border-gray-700">
                <div className="flex items-center justify-between mb-2">
                  <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                    Face Detection Confidence
                  </label>
                  <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                    {(faceDetectionConfidence * 100).toFixed(0)}%
                  </span>
                </div>
                <input
                  type="range"
                  min="0.1"
                  max="0.9"
                  step="0.05"
                  value={faceDetectionConfidence}
                  onChange={(e) => {
                    setFaceDetectionConfidence(parseFloat(e.target.value));
                    handleChange();
                  }}
                  className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                />
                <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                  <span>Sensitive (10%)</span>
                  <span>Strict (90%)</span>
                </div>
                <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                  Minimum confidence for face landmarker. Lower values detect faces more easily in poor lighting, but may be less accurate.
                </p>
              </div>
            </div>
          </section>

          {/* Facial Expression Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-yellow-100 dark:bg-yellow-900/30 rounded-lg">
                  <Smile className="w-5 h-5 text-yellow-600 dark:text-yellow-400" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Facial Expression Analysis
                  </h2>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    Detect smiles, nervousness, and engagement
                  </p>
                </div>
              </div>
              {/* Toggle switch */}
              <button
                type="button"
                onClick={() => {
                  setFacialExpressionEnabled(!facialExpressionEnabled);
                  handleChange();
                }}
                className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 ${facialExpressionEnabled ? 'bg-primary-500' : 'bg-gray-300 dark:bg-gray-600'
                  }`}
              >
                <span
                  className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${facialExpressionEnabled ? 'translate-x-5' : 'translate-x-0'
                    }`}
                />
              </button>
            </div>

            <p className="text-sm text-gray-500 dark:text-gray-400">
              When enabled, the system analyzes facial micro-expressions to evaluate warmth (smiling) and detect potential nervous habits (lip biting, etc).
              This analysis is performed on the same video snapshots used for eye contact tracking.
            </p>
          </section>

          {/* Body Language Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-purple-100 dark:bg-purple-900/30 rounded-lg">
                  <Hand className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                    Gesture Detection
                  </h2>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    Detect crossed arms and other body language cues
                  </p>
                </div>
              </div>
              {/* Toggle switch */}
              <button
                type="button"
                onClick={() => {
                  setGestureDetectionEnabled(!gestureDetectionEnabled);
                  handleChange();
                }}
                className={`relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 ${gestureDetectionEnabled ? 'bg-primary-500' : 'bg-gray-300 dark:bg-gray-600'
                  }`}
              >
                <span
                  className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${gestureDetectionEnabled ? 'translate-x-5' : 'translate-x-0'
                    }`}
                />
              </button>
            </div>

            {/* Info box when disabled */}
            {!gestureDetectionEnabled && (
              <div className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg mb-4">
                <p className="text-sm text-gray-600 dark:text-gray-400 flex items-start gap-2">
                  <Info className="w-4 h-4 mt-0.5 flex-shrink-0 text-gray-500" />
                  <span>
                    Gesture detection is disabled by default because most webcam setups only capture
                    the face and upper chest, making arm gestures invisible. Enable this if your
                    camera captures your full upper body including arms.
                  </span>
                </p>
              </div>
            )}

            {/* Threshold settings - only shown when enabled */}
            {gestureDetectionEnabled && (
              <div className="space-y-6">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Minimum Wrist Visibility
                    </label>
                    <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                      {(wristVisibility * 100).toFixed(0)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min="0.3"
                    max="0.9"
                    step="0.1"
                    value={wristVisibility}
                    onChange={(e) => {
                      setWristVisibility(parseFloat(e.target.value));
                      handleChange();
                    }}
                    className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                  />
                  <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                    <span>More detections (30%)</span>
                    <span>Fewer false positives (90%)</span>
                  </div>
                  <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                    Lower values detect gestures even when wrists are partially obscured, but may trigger false positives.
                  </p>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-2">
                    <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Minimum Elbow Visibility
                    </label>
                    <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                      {(elbowVisibility * 100).toFixed(0)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min="0.3"
                    max="0.9"
                    step="0.1"
                    value={elbowVisibility}
                    onChange={(e) => {
                      setElbowVisibility(parseFloat(e.target.value));
                      handleChange();
                    }}
                    className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                  />
                  <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                    <span>More detections (30%)</span>
                    <span>Fewer false positives (90%)</span>
                  </div>
                  <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                    Lower values detect gestures even when elbows are partially out of frame, but may be less accurate.
                  </p>
                </div>

                <div>
                  <div className="flex items-center justify-between mb-2">
                    <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      Wrist Cross Threshold
                    </label>
                    <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                      {(wristCrossThreshold * 100).toFixed(0)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min="0.05"
                    max="0.3"
                    step="0.05"
                    value={wristCrossThreshold}
                    onChange={(e) => {
                      setWristCrossThreshold(parseFloat(e.target.value));
                      handleChange();
                    }}
                    className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
                  />
                  <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                    <span>Sensitive (5%)</span>
                    <span>Strict (30%)</span>
                  </div>
                  <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                    Lower values detect crossed arms earlier (when wrists barely overlap), higher values require full arm crossing.
                  </p>
                </div>
              </div>
            )}
          </section>

          {/* Video Capture Settings */}
          <section className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-orange-100 dark:bg-orange-900/30 rounded-lg">
                <Video className="w-5 h-5 text-orange-600 dark:text-orange-400" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white">
                  Video Capture
                </h2>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Settings for capturing frames during interviews
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Capture Interval (seconds)
                </label>
                <input
                  type="number"
                  min="1"
                  max="30"
                  value={captureInterval / 1000}
                  onChange={(e) => {
                    setCaptureInterval(parseInt(e.target.value) * 1000);
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
                <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                  Time between frame captures (1-30 seconds)
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Maximum Captures per Session
                </label>
                <input
                  type="number"
                  min="10"
                  max="500"
                  value={maxCaptures}
                  onChange={(e) => {
                    setMaxCaptures(parseInt(e.target.value));
                    handleChange();
                  }}
                  className="w-full px-4 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
                <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
                  Maximum frames to capture (10-500)
                </p>
              </div>
            </div>

            <div className="mt-6">
              <div className="flex items-center justify-between mb-2">
                <label className="text-sm font-medium text-gray-700 dark:text-gray-300">
                  Image Quality
                </label>
                <span className="text-sm font-mono text-gray-600 dark:text-gray-400">
                  {(captureQuality * 100).toFixed(0)}%
                </span>
              </div>
              <input
                type="range"
                min="0.3"
                max="1.0"
                step="0.1"
                value={captureQuality}
                onChange={(e) => {
                  setCaptureQuality(parseFloat(e.target.value));
                  handleChange();
                }}
                className="w-full h-2 bg-gray-200 dark:bg-gray-700 rounded-lg appearance-none cursor-pointer accent-primary-500"
              />
              <div className="flex justify-between text-xs text-gray-500 dark:text-gray-400 w-full mt-1">
                <span>Smaller files (30%)</span>
                <span>Best quality (100%)</span>
              </div>
              <p className="mt-2 text-sm text-gray-500 dark:text-gray-400">
                Higher quality captures more detail but uses more storage space.
              </p>
            </div>
          </section>
        </div>
      </div>
    </PageContainer>
  );
}
