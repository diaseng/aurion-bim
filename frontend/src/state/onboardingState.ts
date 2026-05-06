export type OnboardingStep =
  | 'welcome'
  | 'create_project'
  | 'import_sample'
  | 'open_editor'

export interface OnboardingState {
  firstRun: boolean
  currentStep: OnboardingStep
  completed: boolean
}

const ONBOARDING_STORAGE_KEY = 'aurion_onboarding_state_v1'

const DEFAULT_ONBOARDING_STATE: OnboardingState = {
  firstRun: true,
  currentStep: 'welcome',
  completed: false,
}

function hasLocalStorage(): boolean {
  return typeof window !== 'undefined' && !!window.localStorage
}

export function getDefaultOnboardingState(): OnboardingState {
  return { ...DEFAULT_ONBOARDING_STATE }
}

export function loadOnboardingState(): OnboardingState {
  if (!hasLocalStorage()) {
    return getDefaultOnboardingState()
  }

  const raw = window.localStorage.getItem(ONBOARDING_STORAGE_KEY)
  if (!raw) {
    return getDefaultOnboardingState()
  }

  try {
    const parsed = JSON.parse(raw) as Partial<OnboardingState>
    return {
      firstRun: parsed.firstRun !== false,
      currentStep: parsed.currentStep || 'welcome',
      completed: parsed.completed === true,
    }
  } catch {
    return getDefaultOnboardingState()
  }
}

export function saveOnboardingState(state: OnboardingState): void {
  if (!hasLocalStorage()) {
    return
  }
  window.localStorage.setItem(ONBOARDING_STORAGE_KEY, JSON.stringify(state))
}

export function resetOnboardingState(): OnboardingState {
  const state = getDefaultOnboardingState()
  saveOnboardingState(state)
  return state
}

export function markOnboardingCompleted(): OnboardingState {
  const state: OnboardingState = {
    firstRun: false,
    currentStep: 'open_editor',
    completed: true,
  }
  saveOnboardingState(state)
  return state
}

export function isOnboardingFirstRun(): boolean {
  const state = loadOnboardingState()
  return state.firstRun && !state.completed
}

