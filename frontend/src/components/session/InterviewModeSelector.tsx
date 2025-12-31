import { useState, useEffect } from 'react';
import { Card } from '@/components/ui';
import { personas as personasApi } from '@/services/api';
import type { InterviewMode, TemplatePersona, TemplatePersonasByCategory, InterviewerPersona } from '../../../shared/types/api';

export interface InterviewModeSelectorProps {
  profileId: string;
  selectedMode: InterviewMode;
  onModeChange: (mode: InterviewMode) => void;
  selectedPersona: InterviewerPersona | null;
  onPersonaSelect: (persona: InterviewerPersona | null) => void;
  onPersonaCreated: (persona: InterviewerPersona) => void;
}

interface TargetedPersonaForm {
  name: string;
  role: string;
  company: string;
}

const CATEGORY_LABELS: Record<string, string> = {
  engineering: 'Engineering',
  product: 'Product',
  hr: 'HR & Recruiting',
  executive: 'Executive',
  design: 'Design',
  data: 'Data Science',
  healthcare: 'Healthcare',
  finance: 'Finance',
  retail: 'Retail',
  hospitality: 'Hospitality',
  legal: 'Legal',
};

const CATEGORY_ICONS: Record<string, string> = {
  engineering: '💻',
  product: '📊',
  hr: '🤝',
  executive: '👔',
  design: '🎨',
  data: '📈',
  healthcare: '🏥',
  finance: '💰',
  retail: '🛍️',
  hospitality: '🏨',
  legal: '⚖️',
};

export function InterviewModeSelector({
  profileId,
  selectedMode,
  onModeChange,
  selectedPersona,
  onPersonaSelect,
  onPersonaCreated,
}: InterviewModeSelectorProps) {
  const [templates, setTemplates] = useState<TemplatePersonasByCategory | null>(null);
  const [templatesLoading, setTemplatesLoading] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedTemplate, setSelectedTemplate] = useState<TemplatePersona | null>(null);
  const [isCreatingPersona, setIsCreatingPersona] = useState(false);

  // Targeted mode form
  const [targetedForm, setTargetedForm] = useState<TargetedPersonaForm>({
    name: '',
    role: '',
    company: '',
  });
  const [isCreatingTargeted, setIsCreatingTargeted] = useState(false);

  // Load templates when quick_start mode is selected
  useEffect(() => {
    if (selectedMode === 'quick_start' && !templates) {
      loadTemplates();
    }
  }, [selectedMode]);

  async function loadTemplates() {
    try {
      setTemplatesLoading(true);
      const data = await personasApi.listTemplates();
      setTemplates(data);

      // Auto-select first category if available
      const categories = Object.keys(data.categories);
      if (categories.length > 0 && !selectedCategory) {
        setSelectedCategory(categories[0]);
      }
    } catch (err) {
      console.error('Failed to load templates:', err);
    } finally {
      setTemplatesLoading(false);
    }
  }

  async function handleTemplateSelect(template: TemplatePersona) {
    setSelectedTemplate(template);

    try {
      setIsCreatingPersona(true);
      // Create or get persona from template
      const persona = await personasApi.createFromTemplate(
        profileId,
        template.name,
        template.category
      );
      onPersonaCreated(persona);
      onPersonaSelect(persona);
    } catch (err) {
      console.error('Failed to create persona from template:', err);
    } finally {
      setIsCreatingPersona(false);
    }
  }

  async function handleCreateTargetedPersona() {
    if (!targetedForm.name.trim() || !targetedForm.role.trim()) {
      return;
    }

    try {
      setIsCreatingTargeted(true);
      const persona = await personasApi.create(profileId, {
        name: targetedForm.name.trim(),
        role: targetedForm.role.trim(),
        company: targetedForm.company.trim() || undefined,
        gender: 'neutral',
        is_template: false,
        style_notes: `Targeted interview prep: ${targetedForm.name} at ${targetedForm.company || 'the company'}`,
      });
      onPersonaCreated(persona);
      onPersonaSelect(persona);
    } catch (err) {
      console.error('Failed to create targeted persona:', err);
    } finally {
      setIsCreatingTargeted(false);
    }
  }

  async function handleRandomMode() {
    // For random mode, we'll pick a random template
    let templateData = templates;
    if (!templateData) {
      try {
        setTemplatesLoading(true);
        templateData = await personasApi.listTemplates();
        setTemplates(templateData);
      } catch (err) {
        console.error('Failed to load templates:', err);
        return;
      } finally {
        setTemplatesLoading(false);
      }
    }

    if (templateData) {
      const allTemplates = Object.values(templateData.categories).flat();
      if (allTemplates.length > 0) {
        const randomTemplate = allTemplates[Math.floor(Math.random() * allTemplates.length)];
        handleTemplateSelect(randomTemplate);
      }
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">
          Interview Mode
        </h3>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Choose how to set up your interviewer
        </p>
      </div>

      {/* Mode Selection Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        {/* Quick Start */}
        <ModeCard
          title="Quick Start"
          description="Choose from template interviewers"
          icon="⚡"
          isSelected={selectedMode === 'quick_start'}
          onClick={() => {
            onModeChange('quick_start');
            onPersonaSelect(null);
            setSelectedTemplate(null);
          }}
        />

        {/* Targeted */}
        <ModeCard
          title="Targeted"
          description="Enter your actual interviewer's details"
          icon="🎯"
          isSelected={selectedMode === 'targeted'}
          onClick={() => {
            onModeChange('targeted');
            onPersonaSelect(null);
            setSelectedTemplate(null);
          }}
        />

        {/* Random */}
        <ModeCard
          title="Random"
          description="Surprise me with any interviewer style"
          icon="🎲"
          isSelected={selectedMode === 'random'}
          onClick={() => {
            onModeChange('random');
            handleRandomMode();
          }}
        />
      </div>

      {/* Mode-specific content */}
      {selectedMode === 'quick_start' && (
        <QuickStartContent
          templates={templates}
          isLoading={templatesLoading}
          selectedCategory={selectedCategory}
          onCategorySelect={setSelectedCategory}
          selectedTemplate={selectedTemplate}
          onTemplateSelect={handleTemplateSelect}
          isCreatingPersona={isCreatingPersona}
        />
      )}

      {selectedMode === 'targeted' && (
        <TargetedContent
          form={targetedForm}
          onChange={setTargetedForm}
          onSubmit={handleCreateTargetedPersona}
          isLoading={isCreatingTargeted}
          hasPersona={!!selectedPersona}
        />
      )}

      {selectedMode === 'random' && (
        <div className="p-6 bg-gradient-to-br from-purple-50 to-pink-50 dark:from-purple-900/20 dark:to-pink-900/20 rounded-lg border border-purple-200 dark:border-purple-800">
          <div className="text-center space-y-4">
            <div className="text-5xl animate-bounce">🎲</div>
            <div>
              <p className="font-bold text-xl text-purple-900 dark:text-purple-100">
                Mystery Interview Mode
              </p>
              <p className="text-purple-700 dark:text-purple-300 mt-2">
                Who will interview you? What questions will they ask?
              </p>
              <p className="text-sm text-purple-600 dark:text-purple-400 mt-1">
                Everything is randomized - interviewer, question style, and focus area.
              </p>
            </div>
            <div className="flex justify-center gap-2 text-2xl">
              <span className="animate-pulse" style={{ animationDelay: '0ms' }}>❓</span>
              <span className="animate-pulse" style={{ animationDelay: '200ms' }}>❓</span>
              <span className="animate-pulse" style={{ animationDelay: '400ms' }}>❓</span>
            </div>
            {selectedPersona ? (
              <p className="text-sm text-green-600 dark:text-green-400 font-medium">
                Ready to begin your mystery interview!
              </p>
            ) : templatesLoading ? (
              <div className="flex items-center justify-center gap-2 text-purple-600 dark:text-purple-400">
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-current"></div>
                <span className="text-sm">Preparing the mystery...</span>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
}

// Mode selection card
interface ModeCardProps {
  title: string;
  description: string;
  icon: string;
  isSelected: boolean;
  onClick: () => void;
}

function ModeCard({ title, description, icon, isSelected, onClick }: ModeCardProps) {
  return (
    <Card
      padding="md"
      variant={isSelected ? 'elevated' : 'outlined'}
      className={`
        cursor-pointer transition-all duration-200
        ${isSelected ? 'ring-2 ring-primary-500 bg-primary-50 dark:bg-primary-900/20' : 'hover:border-primary-300 dark:hover:border-primary-700'}
      `}
      onClick={onClick}
    >
      <div className="flex items-start gap-3">
        <span className="text-2xl">{icon}</span>
        <div className="flex-1">
          <div className="flex items-center justify-between">
            <h4 className="font-semibold text-gray-900 dark:text-white">
              {title}
            </h4>
            {isSelected && (
              <svg className="w-5 h-5 text-primary-500" fill="currentColor" viewBox="0 0 20 20">
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
            )}
          </div>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            {description}
          </p>
        </div>
      </div>
    </Card>
  );
}

// Quick Start content
interface QuickStartContentProps {
  templates: TemplatePersonasByCategory | null;
  isLoading: boolean;
  selectedCategory: string | null;
  onCategorySelect: (category: string) => void;
  selectedTemplate: TemplatePersona | null;
  onTemplateSelect: (template: TemplatePersona) => void;
  isCreatingPersona: boolean;
}

function QuickStartContent({
  templates,
  isLoading,
  selectedCategory,
  onCategorySelect,
  selectedTemplate,
  onTemplateSelect,
  isCreatingPersona,
}: QuickStartContentProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  if (!templates) {
    return (
      <div className="text-center py-8 text-gray-500 dark:text-gray-400">
        Failed to load interviewer templates
      </div>
    );
  }

  const categories = Object.keys(templates.categories);
  const currentTemplates = selectedCategory ? templates.categories[selectedCategory] || [] : [];

  return (
    <div className="space-y-4">
      {/* Category selection label */}
      <div>
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
          Interviewer Department
        </label>
        <div className="flex flex-wrap gap-2">
          {categories.map((category) => (
          <button
            key={category}
            onClick={() => onCategorySelect(category)}
            className={`
              px-4 py-2 rounded-lg text-sm font-medium transition-colors
              ${selectedCategory === category
                ? 'bg-primary-500 text-white'
                : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
              }
            `}
          >
            {CATEGORY_ICONS[category] || '👤'} {CATEGORY_LABELS[category] || category}
          </button>
        ))}
        </div>
      </div>

      {/* Template grid */}
      {selectedCategory && (
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Select Interviewer
          </label>
          <div className="grid gap-3 sm:grid-cols-2">
          {currentTemplates.map((template) => (
            <button
              key={`${template.category}-${template.name}`}
              onClick={() => onTemplateSelect(template)}
              disabled={isCreatingPersona}
              className={`
                text-left p-4 rounded-lg border transition-all
                ${selectedTemplate?.name === template.name && selectedTemplate?.category === template.category
                  ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20 ring-2 ring-primary-500'
                  : 'border-gray-200 dark:border-gray-700 hover:border-primary-300 dark:hover:border-primary-700 hover:bg-gray-50 dark:hover:bg-gray-800'
                }
                ${isCreatingPersona ? 'opacity-50 cursor-not-allowed' : ''}
              `}
            >
              <div className="flex items-center gap-3">
                <span className="text-xl">{CATEGORY_ICONS[template.category] || '👤'}</span>
                <div className="flex-1">
                  <h4 className="font-medium text-gray-900 dark:text-white">
                    {template.name}
                  </h4>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {template.role}
                  </p>
                  {template.style_notes && (
                    <p className="text-xs text-gray-400 dark:text-gray-500 mt-1 line-clamp-1">
                      {template.style_notes}
                    </p>
                  )}
                </div>
                {selectedTemplate?.name === template.name && selectedTemplate?.category === template.category && (
                  <svg className="w-5 h-5 text-primary-500 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                    <path
                      fillRule="evenodd"
                      d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                      clipRule="evenodd"
                    />
                  </svg>
                )}
              </div>
            </button>
          ))}
          </div>
        </div>
      )}
    </div>
  );
}

// Targeted content - form for entering interviewer details
interface TargetedContentProps {
  form: TargetedPersonaForm;
  onChange: (form: TargetedPersonaForm) => void;
  onSubmit: () => void;
  isLoading: boolean;
  hasPersona: boolean;
}

function TargetedContent({
  form,
  onChange,
  onSubmit,
  isLoading,
  hasPersona,
}: TargetedContentProps) {
  const isValid = form.name.trim() && form.role.trim();

  return (
    <div className="p-4 bg-gray-50 dark:bg-gray-800 rounded-lg space-y-4">
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Interviewer Name *
          </label>
          <input
            type="text"
            value={form.name}
            onChange={(e) => onChange({ ...form, name: e.target.value })}
            placeholder="e.g., Sarah Chen"
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Interviewer Title/Role *
          </label>
          <input
            type="text"
            value={form.role}
            onChange={(e) => onChange({ ...form, role: e.target.value })}
            placeholder="e.g., Engineering Manager"
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Company (Optional)
          </label>
          <input
            type="text"
            value={form.company}
            onChange={(e) => onChange({ ...form, company: e.target.value })}
            placeholder="e.g., Google"
            className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 focus:ring-2 focus:ring-primary-500 focus:border-transparent"
          />
        </div>

        <button
          onClick={onSubmit}
          disabled={!isValid || isLoading || hasPersona}
          className={`
            w-full py-2 px-4 rounded-lg font-medium transition-colors
            ${isValid && !hasPersona
              ? 'bg-primary-500 text-white hover:bg-primary-600'
              : 'bg-gray-200 dark:bg-gray-700 text-gray-400 dark:text-gray-500 cursor-not-allowed'
            }
          `}
        >
          {isLoading ? (
            <span className="flex items-center justify-center gap-2">
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
              Creating...
            </span>
          ) : hasPersona ? (
            'Interviewer Created!'
          ) : (
            'Create Interviewer Profile'
          )}
        </button>

        {hasPersona && (
          <p className="text-sm text-green-600 dark:text-green-400 text-center">
            Ready to start your practice interview!
          </p>
        )}
      </div>

      <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
        <p className="text-sm text-blue-700 dark:text-blue-300">
          Enter the details of your actual upcoming interviewer. Questions will be tailored to their role and company context.
        </p>
      </div>
    </div>
  );
}
