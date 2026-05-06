import React from 'react'

interface OnboardingImportSampleProps {
  projectId?: string
  importId?: string
  loading?: boolean
  errorMessage?: string
  onImportSample: () => Promise<void> | void
}

export const OnboardingImportSample: React.FC<OnboardingImportSampleProps> = ({
  projectId,
  importId,
  loading = false,
  errorMessage,
  onImportSample,
}) => {
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h3 className="text-xl font-semibold text-gray-900">2. Importar modelo exemplo (IFC)</h3>
        <p className="text-sm text-gray-600 mt-1">
          Um modelo IFC de exemplo será importado para acelerar sua primeira edição.
        </p>
      </header>

      <div className="text-sm text-gray-700">
        {projectId ? (
          <p>
            Projeto alvo: <span className="font-mono">{projectId}</span>
          </p>
        ) : (
          <p>Crie o projeto antes de importar o modelo.</p>
        )}
      </div>

      {errorMessage ? (
        <div className="text-sm text-red-600" role="alert">
          {errorMessage}
        </div>
      ) : null}

      {importId ? (
        <div className="text-sm text-green-700">
          Import conclu&iacute;do com sucesso: <span className="font-mono">{importId}</span>
        </div>
      ) : null}

      <button
        type="button"
        disabled={loading || !projectId}
        className="h-10 px-4 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
        onClick={onImportSample}
      >
        {loading ? 'Importando IFC...' : 'Importar modelo exemplo'}
      </button>
    </section>
  )
}

