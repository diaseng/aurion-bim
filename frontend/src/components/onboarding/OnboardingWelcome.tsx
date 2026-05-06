import React from 'react'

interface OnboardingWelcomeProps {
  onContinue: () => void
}

export const OnboardingWelcome: React.FC<OnboardingWelcomeProps> = ({ onContinue }) => {
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h2 className="text-2xl font-semibold text-gray-900">Bem-vindo ao Aurion BIM</h2>
        <p className="text-sm text-gray-600 mt-1">
          Vamos preparar seu primeiro workspace com um projeto inicial e um modelo IFC de exemplo.
        </p>
      </header>

      <ol className="text-sm text-gray-700 list-decimal pl-5 space-y-1">
        <li>Criar workspace e primeiro projeto</li>
        <li>Importar modelo IFC exemplo</li>
        <li>Abrir no editor para iniciar edição</li>
      </ol>

      <div>
        <button
          type="button"
          className="h-10 px-4 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700"
          onClick={onContinue}
        >
          Iniciar onboarding
        </button>
      </div>
    </section>
  )
}

