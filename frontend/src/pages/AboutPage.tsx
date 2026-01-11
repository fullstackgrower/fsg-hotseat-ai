import { useEffect, useState } from 'react';
import {
  Mic,
  Video,
  Brain,
  BarChart3,
  Target,
  TrendingUp,
  Users,
  FileText,
  Sparkles,
  ArrowRight,
  FileSearch,
  Briefcase,
  ListChecks,
} from 'lucide-react';
import { PageContainer } from '@/components/layout';
import { Card } from '@/components/ui';

const features = [
  {
    icon: Users,
    title: 'Realistic AI Interviewers',
    description: 'Practice with diverse AI interviewers across industries - engineering, product, HR, executive, healthcare, finance, and more.',
    color: 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400',
  },
  {
    icon: Mic,
    title: 'Natural Voice Conversations',
    description: 'Engage in realistic dialogue with speech recognition (whisper.cpp) and natural voice synthesis (Kokoro TTS).',
    color: 'bg-green-100 dark:bg-green-900/30 text-green-600 dark:text-green-400',
  },
  {
    icon: Video,
    title: 'Body Language Analysis',
    description: 'Real-time feedback on eye contact, posture, facial expressions, and non-verbal communication via webcam.',
    color: 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400',
  },
  {
    icon: ListChecks,
    title: 'Behavioral Competency Scoring',
    description: 'Get analyzed on STAR method usage, communication skills, problem-solving, leadership, and answer specificity.',
    color: 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400',
  },
  {
    icon: FileSearch,
    title: 'Resume Optimization',
    description: 'ATS compatibility analysis, resume tailoring for specific jobs, keyword optimization, and professional critique.',
    color: 'bg-cyan-100 dark:bg-cyan-900/30 text-cyan-600 dark:text-cyan-400',
  },
  {
    icon: Target,
    title: 'Job Description Matching',
    description: 'Upload job descriptions to get tailored questions, skill gap analysis, and match scoring.',
    color: 'bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400',
  },
  {
    icon: BarChart3,
    title: 'Detailed Performance Reports',
    description: 'Comprehensive scoring with phase-by-phase analysis, Q&A review, and actionable improvement suggestions.',
    color: 'bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400',
  },
  {
    icon: Briefcase,
    title: 'Job Search Analytics',
    description: 'Track your job search progress with practice stats, role insights, and weekly/monthly/yearly trends.',
    color: 'bg-amber-100 dark:bg-amber-900/30 text-amber-600 dark:text-amber-400',
  },
  {
    icon: TrendingUp,
    title: 'Progress Tracking',
    description: 'Monitor improvement over time with session history, category progress, and behavioral insights.',
    color: 'bg-teal-100 dark:bg-teal-900/30 text-teal-600 dark:text-teal-400',
  },
];

const steps = [
  {
    number: '1',
    title: 'Create Your Profile',
    description: 'Set up your profile with target role, experience level, and upload your resume for personalized practice.',
  },
  {
    number: '2',
    title: 'Optimize Your Resume',
    description: 'Get ATS analysis, professional critique, and tailor your resume for specific job applications.',
  },
  {
    number: '3',
    title: 'Add Target Jobs',
    description: 'Paste job descriptions for skill gap analysis, match scoring, and tailored interview questions.',
  },
  {
    number: '4',
    title: 'Choose Interview Mode',
    description: 'Quick Start with templates, Targeted mode for specific companies, or Random for variety.',
  },
  {
    number: '5',
    title: 'Practice the Interview',
    description: 'Engage in realistic voice conversations with body language analysis and real-time feedback.',
  },
  {
    number: '6',
    title: 'Review & Improve',
    description: 'Get detailed reports with behavioral scoring, STAR analysis, and track progress over time.',
  },
];

const technologies = [
  { name: 'Gemma 3 (4B)', description: 'Primary LLM for interview responses, question generation, resume analysis, and evaluation', category: 'ai' },
  { name: 'Qwen 2.5 (3B)', description: 'Lightweight fallback LLM option with faster response times', category: 'ai' },
  { name: 'Ollama', description: 'Local LLM runtime - all AI processing happens privately on your device', category: 'core' },
  { name: 'whisper.cpp', description: 'Fast, accurate speech-to-text transcription', category: 'core' },
  { name: 'Kokoro TTS', description: 'Natural voice synthesis for realistic interviewer speech', category: 'core' },
  { name: 'MediaPipe', description: 'Real-time body language, facial expression, and posture analysis', category: 'core' },
  { name: 'React + Vite', description: 'Modern, responsive user interface with dark mode', category: 'framework' },
  { name: 'FastAPI', description: 'High-performance Python backend with WebSocket support', category: 'framework' },
  { name: 'SQLite', description: 'Local database for session history and analytics', category: 'framework' },
];

export default function AboutPage() {
  const [version, setVersion] = useState<string>('');

  useEffect(() => {
    // Dynamically import to handle non-Tauri environments
    const loadVersion = async () => {
      try {
        const { getVersion } = await import('@tauri-apps/api/app');
        const appVersion = await getVersion();
        setVersion(appVersion);
      } catch {
        // Fallback for development or non-Tauri environments
        setVersion('dev');
      }
    };
    loadVersion();
  }, []);

  return (
    <PageContainer
      title="About HotSeatAI"
      subtitle="AI-Powered Interview Practice Assistant"
      backTo="/"
      backLabel="Back to Profiles"
    >
      {/* Hero Section */}
      <Card className="p-8 mb-8 text-center bg-gradient-to-br from-primary-50 to-primary-100 dark:from-primary-900/20 dark:to-primary-800/20 border-primary-200 dark:border-primary-800">
        <div className="inline-flex items-center justify-center w-20 h-20 rounded-2xl mb-6 overflow-hidden shadow-lg">
          <img src="/icon.png" alt="HotSeatAI" className="w-full h-full object-cover" />
        </div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">
          Your Complete Interview Preparation Suite
        </h2>
        <p className="text-lg text-gray-600 dark:text-gray-300 max-w-2xl mx-auto">
          HotSeatAI is a privacy-focused, AI-powered platform for mastering job interviews. Practice with realistic AI interviewers, optimize your resume for ATS systems, get behavioral competency scoring, and track your progress with detailed analytics.
        </p>
        <div className="flex items-center justify-center gap-2 mt-6 text-primary-600 dark:text-primary-400">
          <Sparkles className="w-5 h-5" />
          <span className="text-sm font-medium">All processing happens locally on your device</span>
        </div>
      </Card>

      {/* Key Features */}
      <section className="mb-8">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          Key Features
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {features.map((feature) => (
            <Card key={feature.title} className="p-6">
              <div className={`inline-flex items-center justify-center w-12 h-12 rounded-lg ${feature.color} mb-4`}>
                <feature.icon className="w-6 h-6" />
              </div>
              <h4 className="font-semibold text-gray-900 dark:text-white mb-2">
                {feature.title}
              </h4>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                {feature.description}
              </p>
            </Card>
          ))}
        </div>
      </section>

      {/* How It Works */}
      <section className="mb-8">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          How It Works
        </h3>
        <Card className="p-6">
          <div className="space-y-6">
            {steps.map((step, index) => (
              <div key={step.number} className="flex items-start gap-4">
                <div className="flex-shrink-0 w-10 h-10 rounded-full bg-primary-500 text-white flex items-center justify-center font-bold">
                  {step.number}
                </div>
                <div className="flex-1 pt-1">
                  <h4 className="font-semibold text-gray-900 dark:text-white mb-1">
                    {step.title}
                  </h4>
                  <p className="text-sm text-gray-600 dark:text-gray-400">
                    {step.description}
                  </p>
                </div>
                {index < steps.length - 1 && (
                  <ArrowRight className="w-5 h-5 text-gray-300 dark:text-gray-600 flex-shrink-0 mt-2 hidden md:block" />
                )}
              </div>
            ))}
          </div>
        </Card>
      </section>

      {/* Technologies */}
      <section className="mb-8">
        <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
          Built With
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {technologies.map((tech) => (
            <Card key={tech.name} className="p-4">
              <div className="flex items-center gap-3">
                <Brain className="w-5 h-5 text-primary-500 flex-shrink-0" />
                <div>
                  <p className="font-medium text-gray-900 dark:text-white">
                    {tech.name}
                  </p>
                  <p className="text-xs text-gray-500 dark:text-gray-400">
                    {tech.description}
                  </p>
                </div>
              </div>
            </Card>
          ))}
        </div>
      </section>

      {/* Privacy Note */}
      <Card className="p-6 mb-6 bg-gray-50 dark:bg-gray-800/50 border-gray-200 dark:border-gray-700">
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-green-100 dark:bg-green-900/30 flex items-center justify-center">
            <FileText className="w-6 h-6 text-green-600 dark:text-green-400" />
          </div>
          <div>
            <h4 className="font-semibold text-gray-900 dark:text-white mb-2">
              Your Privacy Matters
            </h4>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              HotSeatAI runs entirely on your local machine. Your interview recordings, transcripts, and performance data never leave your device. All AI processing happens locally using Ollama and other open-source tools.
            </p>
          </div>
        </div>
      </Card>

      {/* Educational Disclaimer */}
      <Card className="p-6 mb-8 bg-amber-50 dark:bg-amber-900/20 border-amber-200 dark:border-amber-800">
        <div className="flex items-start gap-4">
          <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center">
            <svg className="w-6 h-6 text-amber-600 dark:text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <div>
            <h4 className="font-semibold text-gray-900 dark:text-white mb-2">
              Educational Use Disclaimer
            </h4>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              HotSeatAI is provided for educational and personal development purposes only. The AI-generated interview questions, feedback, and assessments are simulations intended to help users practice and improve their interview skills. This software does not guarantee employment outcomes and should not be considered as professional career counseling or coaching services. Users acknowledge that AI responses may contain inaccuracies and should exercise their own judgment. The creators assume no liability for decisions made based on information provided by this application.
            </p>
          </div>
        </div>
      </Card>

      {/* Footer */}
      <div className="border-t border-gray-200 dark:border-gray-700 pt-8 mt-4">
        {/* Attribution */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
          <div className="text-center md:text-left">
            <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              <span className="mr-1">🪴</span> Planted by{' '}
              <a
                href="https://github.com/fullstackgrower/"
                target="_blank"
                rel="noopener noreferrer"
                className="text-primary-600 dark:text-primary-400 hover:underline font-semibold"
              >
                FullStackGrower
              </a>
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Conceived, architected, and curated by a human developer.
            </p>
          </div>
          <div className="text-center md:text-right">
            <p className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              <span className="mr-1">🤖</span> Grown via AI Collective
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Nurtured through the orchestrated intelligence of Claude, Gemini, and GPT.
            </p>
          </div>
        </div>

        {/* Version & License */}
        <div className="text-center pt-4 border-t border-gray-100 dark:border-gray-800">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            HotSeatAI {version ? `v${version}` : ''} • Open Source (MIT License)
          </p>
          <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">
            © {new Date().getFullYear()} FullStackGrower. All rights reserved.
          </p>
        </div>
      </div>
    </PageContainer>
  );
}
