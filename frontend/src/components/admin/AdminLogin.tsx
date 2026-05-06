import React from 'react'

interface AdminLoginProps {
  errorMessage?: string
  isSubmitting?: boolean
  onLogin: (token: string) => Promise<void> | void
}

export const AdminLogin: React.FC<AdminLoginProps> = ({
  errorMessage,
  isSubmitting = false,
  onLogin,
}) => {
  const [token, setToken] = React.useState('')

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const submittedToken = String(new FormData(event.currentTarget).get('adminToken') ?? token).trim()
    if (!submittedToken || isSubmitting) {
      return
    }
    setToken(submittedToken)
    await onLogin(submittedToken)
  }

  return (
    <div className="h-full w-full flex items-center justify-center p-8 bg-gray-50">
      <div className="w-full max-w-md bg-white border border-gray-200 rounded-lg p-6 shadow-sm">
        <h2 className="text-xl font-semibold text-gray-900">Admin Login</h2>
        <p className="text-sm text-gray-600 mt-1">
          Informe o token administrativo para acessar o painel.
        </p>

        <form
          className="mt-5 space-y-4"
          onSubmit={handleSubmit}
          data-testid="admin-login-form"
        >
          <div>
            <label htmlFor="admin-token" className="block text-sm font-medium text-gray-700 mb-1">
              Token administrativo
            </label>
            <input
              id="admin-token"
              name="adminToken"
              type="password"
              value={token}
              onChange={(event) => setToken(event.target.value)}
              onInput={(event) => setToken((event.target as HTMLInputElement).value)}
              className="w-full h-10 px-3 rounded-md border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Bearer token"
              autoComplete="off"
            />
          </div>

          {errorMessage ? (
            <div className="text-sm text-red-600" role="alert">
              {errorMessage}
            </div>
          ) : null}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full h-10 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
          >
            {isSubmitting ? 'Validando...' : 'Entrar no Admin'}
          </button>
        </form>
      </div>
    </div>
  )
}
