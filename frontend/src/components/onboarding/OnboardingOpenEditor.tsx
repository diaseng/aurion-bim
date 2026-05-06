import React from 'react'

interface OnboardingOpenEditorProps {
  projectId?: string
  importId?: string
  loading?: boolean
  errorMessage?: string
  onOpenEditor: () => Promise<void> | void
}

export const OnboardingOpenEditor: React.FC<OnboardingOpenEditorProps> = ({
  projectId,
  importId,
  loading = false,
  errorMessage,
  onOpenEditor,
}) => {
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h3 className="text-xl font-semibold text-gray-900">3. Abrir modelo no editor</h3>
        <p className="text-sm text-gray-600 mt-1">
          Finalize o onboarding abrindo o modelo importado no fluxo principal de edi&ccedil;&atilde;o.
        </p>
      </header>

      <div className="text-sm text-gray-700 space-y-1">
        <p>
          Projeto: <span className="font-mono">{projectId || 'n/a'}</span>
        </p>
        <p>
          Import: <span className="font-mono">{importId || 'n/a'}</span>
        </p>
      </div>

      {errorMessage ? (
        <div className="text-sm text-red-600" role="alert">
          {errorMessage}
        </div>
      ) : null}

      <button
        type="button"
        disabled={loading || !projectId || !importId}
        className="h-10 px-4 rounded-md bg-emerald-600 text-white font-medium hover:bg-emerald-700 disabled:opacity-50"
        onClick={onOpenEditor}
      >
        {loading ? 'Abrindo editor...' : 'Abrir editor'}
      </button>
    </section>
  )
}

