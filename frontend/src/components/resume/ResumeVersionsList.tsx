import { useState } from 'react';
import { Button } from '../ui/Button';
import { resumeVersions, type ResumeVersion, type ResumeSourceType } from '../../services/api';

interface ResumeVersionsListProps {
  profileId: string;
  versions: ResumeVersion[];
  onRefresh: () => void;
  onViewVersion: (version: ResumeVersion) => void;
}

function SourceBadge({ source }: { source: ResumeSourceType }) {
  const styles: Record<ResumeSourceType, string> = {
    uploaded: 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300',
    pasted: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400',
    ats_optimized: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    tailored: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
  };

  const labels: Record<ResumeSourceType, string> = {
    uploaded: 'Uploaded',
    pasted: 'Pasted',
    ats_optimized: 'ATS Optimized',
    tailored: 'Tailored',
  };

  return (
    <span className={`px-2 py-0.5 text-xs font-medium rounded-full ${styles[source]}`}>
      {labels[source]}
    </span>
  );
}

function formatDate(dateString: string): string {
  const date = new Date(dateString);
  return date.toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function ResumeVersionsList({
  profileId,
  versions,
  onRefresh,
  onViewVersion,
}: ResumeVersionsListProps) {
  const [settingDefault, setSettingDefault] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [downloading, setDownloading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSetDefault = async (versionId: string) => {
    setSettingDefault(versionId);
    setError(null);

    try {
      await resumeVersions.setDefault(profileId, versionId);
      onRefresh();
    } catch (err: any) {
      setError(err.message || 'Failed to set as default');
    } finally {
      setSettingDefault(null);
    }
  };

  const handleDelete = async (versionId: string) => {
    if (!confirm('Are you sure you want to delete this version?')) return;

    setDeleting(versionId);
    setError(null);

    try {
      await resumeVersions.delete(profileId, versionId);
      onRefresh();
    } catch (err: any) {
      setError(err.message || 'Failed to delete version');
    } finally {
      setDeleting(null);
    }
  };

  const handleDownloadPdf = async (version: ResumeVersion) => {
    setDownloading(version.id);
    setError(null);

    try {
      const safeName = version.name.replace(/[^a-zA-Z0-9 \-_]/g, '_');
      await resumeVersions.downloadPdf(profileId, version.id, `${safeName}.pdf`);
    } catch (err: any) {
      setError(err.message || 'Failed to download PDF');
    } finally {
      setDownloading(null);
    }
  };

  if (versions.length === 0) {
    return (
      <div className="text-center py-12">
        <div className="w-16 h-16 mx-auto mb-4 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center">
          <svg className="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">No Resume Versions</h3>
        <p className="text-gray-500 dark:text-gray-400">
          Upload a resume to get started. You can also create optimized versions from the Optimizations tab.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {error && (
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-3">
          <p className="text-red-700 dark:text-red-400 text-sm">{error}</p>
        </div>
      )}

      <div className="space-y-3">
        {versions.map((version) => (
          <div
            key={version.id}
            className={`border rounded-lg p-4 transition-colors ${
              version.is_default
                ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                : 'border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800'
            }`}
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <h4 className="font-medium text-gray-900 dark:text-white">{version.name}</h4>
                  {version.is_default && (
                    <span className="px-2 py-0.5 text-xs font-medium bg-primary-100 text-primary-700 dark:bg-primary-900/50 dark:text-primary-400 rounded-full">
                      Default
                    </span>
                  )}
                  <SourceBadge source={version.source} />
                </div>
                <div className="flex items-center gap-4 text-sm text-gray-500 dark:text-gray-400">
                  <span>Created: {formatDate(version.created_at)}</span>
                  {version.updated_at !== version.created_at && (
                    <span>Modified: {formatDate(version.updated_at)}</span>
                  )}
                </div>
                {version.extracted_skills && version.extracted_skills.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-2">
                    {version.extracted_skills.slice(0, 5).map((skill, i) => (
                      <span
                        key={i}
                        className="px-2 py-0.5 text-xs bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400 rounded"
                      >
                        {skill}
                      </span>
                    ))}
                    {version.extracted_skills.length > 5 && (
                      <span className="text-xs text-gray-400">
                        +{version.extracted_skills.length - 5} more
                      </span>
                    )}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2 ml-4">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => onViewVersion(version)}
                >
                  View
                </Button>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => handleDownloadPdf(version)}
                  disabled={downloading === version.id}
                  title="Download as PDF"
                >
                  {downloading === version.id ? (
                    <span className="flex items-center gap-1">
                      <svg className="animate-spin h-3 w-3" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                      </svg>
                      PDF
                    </span>
                  ) : (
                    <span className="flex items-center gap-1">
                      <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                      </svg>
                      PDF
                    </span>
                  )}
                </Button>
                {!version.is_default && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => handleSetDefault(version.id)}
                    disabled={settingDefault === version.id}
                  >
                    {settingDefault === version.id ? 'Setting...' : 'Set Default'}
                  </Button>
                )}
                {/* Allow deleting any version if there are other versions, or non-default versions */}
                {(versions.length > 1 || !version.is_default) && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => handleDelete(version.id)}
                    disabled={deleting === version.id}
                    className="text-red-600 hover:text-red-700 dark:text-red-400"
                    title={version.is_default ? 'Deleting will make another version the default' : 'Delete this version'}
                  >
                    {deleting === version.id ? 'Deleting...' : 'Delete'}
                  </Button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
