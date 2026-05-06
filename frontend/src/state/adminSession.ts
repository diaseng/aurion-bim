const ADMIN_TOKEN_STORAGE_KEY = 'aurion_admin_token'

function hasSessionStorage(): boolean {
  return typeof window !== 'undefined' && !!window.sessionStorage
}

export function getAdminSessionToken(): string | null {
  if (!hasSessionStorage()) {
    return null
  }

  const value = window.sessionStorage.getItem(ADMIN_TOKEN_STORAGE_KEY)
  if (!value) {
    return null
  }

  const normalized = value.trim()
  return normalized ? normalized : null
}

export function setAdminSessionToken(token: string): void {
  if (!hasSessionStorage()) {
    return
  }

  const normalized = token.trim()
  if (!normalized) {
    window.sessionStorage.removeItem(ADMIN_TOKEN_STORAGE_KEY)
    return
  }

  window.sessionStorage.setItem(ADMIN_TOKEN_STORAGE_KEY, normalized)
}

export function clearAdminSessionToken(): void {
  if (!hasSessionStorage()) {
    return
  }
  window.sessionStorage.removeItem(ADMIN_TOKEN_STORAGE_KEY)
}

