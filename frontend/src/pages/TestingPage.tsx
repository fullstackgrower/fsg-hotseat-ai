import { PageContainer } from '@/components/layout';
import {
  SystemStatusCard,
  MicrophoneTestCard,
  SpeakerTestCard,
  TranscriptionTestCard,
  MockInterviewCard,
} from '@/components/testing';

export default function TestingPage() {
  return (
    <PageContainer
      title="Testing & Diagnostics"
      maxWidth="4xl"
      backTo="/"
      backLabel="Back to Profiles"
    >
      <div className="space-y-6">
        {/* System Status */}
        <SystemStatusCard />

        {/* Audio Device Tests */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <MicrophoneTestCard />
          <SpeakerTestCard />
        </div>

        {/* Transcription Test */}
        <TranscriptionTestCard />

        {/* Mock Interview */}
        <MockInterviewCard />
      </div>
    </PageContainer>
  );
}
