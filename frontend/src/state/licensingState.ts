import {
  DEFAULT_LICENSING_SHELL,
  type LicensingShell,
} from '@/api/licensing'

const LICENSING_STORAGE_KEY = 'aurion_licensing_shell_v2'

export interface LicensingStateModel extends LicensingShell {
  loading: boolean
  error: string | null
}

function hasLocalStorage(): boolean {
  return typeof window !== 'undefined' && !!window.localStorage
}

function clampDays(value: unknown, fallback: number): number {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) {
    return fallback
  }
  return Math.max(0, Math.floor(numeric))
}

function cloneDefault(): LicensingStateModel {
  return {
    plan: DEFAULT_LICENSING_SHELL.plan,
    license_mode: DEFAULT_LICENSING_SHELL.license_mode,
    license_source: DEFAULT_LICENSING_SHELL.license_source,
    licensed_modules: [...DEFAULT_LICENSING_SHELL.licensed_modules],
    trial_active: DEFAULT_LICENSING_SHELL.trial_active,
    days_remaining: DEFAULT_LICENSING_SHELL.days_remaining,
    entitlements: { ...DEFAULT_LICENSING_SHELL.entitlements },
    payment_status: DEFAULT_LICENSING_SHELL.payment_status,
    pending_plan: DEFAULT_LICENSING_SHELL.pending_plan,
    billing_cycle: DEFAULT_LICENSING_SHELL.billing_cycle,
    billing_amount: DEFAULT_LICENSING_SHELL.billing_amount,
    billing_currency: DEFAULT_LICENSING_SHELL.billing_currency,
    next_due_date: DEFAULT_LICENSING_SHELL.next_due_date,
    billing_provider: DEFAULT_LICENSING_SHELL.billing_provider,
    commercial_status: DEFAULT_LICENSING_SHELL.commercial_status,
    external_customer_id: DEFAULT_LICENSING_SHELL.external_customer_id,
    external_subscription_id: DEFAULT_LICENSING_SHELL.external_subscription_id,
    external_checkout_id: DEFAULT_LICENSING_SHELL.external_checkout_id,
    machine_fingerprint: DEFAULT_LICENSING_SHELL.machine_fingerprint,
    loading: false,
    error: null,
  }
}

function normalizePlan(value: unknown, fallback: LicensingShell['plan']): LicensingShell['plan'] {
  if (value === 'trial' || value === 'starter' || value === 'pro' || value === 'enterprise') {
    return value
  }
  return fallback
}

function normalizeLicensedModules(value: unknown, fallback: string[]): string[] {
  if (!Array.isArray(value)) {
    return [...fallback]
  }
  const normalized = value
    .map((row) => (typeof row === 'string' ? row.trim().toLowerCase() : ''))
    .filter((row) => row.length > 0)
  return Array.from(new Set(normalized)).sort()
}

function normalizeEntitlements(
  value: unknown,
  fallback: Record<string, boolean>
): Record<string, boolean> {
  if (!value || typeof value !== 'object') {
    return { ...fallback }
  }
  const merged = { ...fallback }
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    const normalizedKey = key.trim().toLowerCase()
    if (!normalizedKey) {
      continue
    }
    merged[normalizedKey] = Boolean(raw)
  }
  return merged
}

export function createLicensingState(
  shell: LicensingShell,
  options: { loading?: boolean; error?: string | null } = {}
): LicensingStateModel {
  const fallback = cloneDefault()
  return {
    plan: normalizePlan(shell.plan, fallback.plan),
    license_mode: shell.license_mode || fallback.license_mode,
    license_source: shell.license_source || fallback.license_source,
    licensed_modules: normalizeLicensedModules(shell.licensed_modules, fallback.licensed_modules),
    trial_active: shell.trial_active !== false,
    days_remaining: clampDays(shell.days_remaining, fallback.days_remaining),
    entitlements: normalizeEntitlements(shell.entitlements, fallback.entitlements),
    payment_status: shell.payment_status || fallback.payment_status,
    pending_plan: shell.pending_plan || null,
    billing_cycle: shell.billing_cycle || null,
    billing_amount: shell.billing_amount ?? null,
    billing_currency: shell.billing_currency || fallback.billing_currency,
    next_due_date: shell.next_due_date || null,
    billing_provider: shell.billing_provider || fallback.billing_provider,
    commercial_status: shell.commercial_status || fallback.commercial_status,
    external_customer_id: shell.external_customer_id || null,
    external_subscription_id: shell.external_subscription_id || null,
    external_checkout_id: shell.external_checkout_id || null,
    machine_fingerprint: shell.machine_fingerprint || null,
    loading: Boolean(options.loading),
    error: options.error ?? null,
  }
}

export function getDefaultLicensingState(): LicensingStateModel {
  return cloneDefault()
}

export function loadLicensingState(): LicensingStateModel {
  if (!hasLocalStorage()) {
    return cloneDefault()
  }

  const raw = window.localStorage.getItem(LICENSING_STORAGE_KEY)
  if (!raw) {
    return cloneDefault()
  }

  try {
    const parsed = JSON.parse(raw) as Partial<LicensingStateModel>
    const fallback = cloneDefault()
    return createLicensingState(
      {
        plan: normalizePlan(parsed.plan, fallback.plan),
        license_mode: parsed.license_mode || fallback.license_mode,
        license_source: parsed.license_source || fallback.license_source,
        licensed_modules: normalizeLicensedModules(
          parsed.licensed_modules,
          fallback.licensed_modules
        ),
        trial_active: parsed.trial_active !== false,
        days_remaining: clampDays(parsed.days_remaining, fallback.days_remaining),
        entitlements: normalizeEntitlements(parsed.entitlements, fallback.entitlements),
        payment_status: parsed.payment_status || fallback.payment_status,
        pending_plan: parsed.pending_plan || fallback.pending_plan,
        billing_cycle: parsed.billing_cycle || fallback.billing_cycle,
        billing_amount: parsed.billing_amount ?? fallback.billing_amount,
        billing_currency: parsed.billing_currency || fallback.billing_currency,
        next_due_date: parsed.next_due_date || fallback.next_due_date,
        billing_provider: parsed.billing_provider || fallback.billing_provider,
        commercial_status: parsed.commercial_status || fallback.commercial_status,
        external_customer_id: parsed.external_customer_id || fallback.external_customer_id,
        external_subscription_id: parsed.external_subscription_id || fallback.external_subscription_id,
        external_checkout_id: parsed.external_checkout_id || fallback.external_checkout_id,
        machine_fingerprint: parsed.machine_fingerprint || fallback.machine_fingerprint,
      },
      {
        loading: false,
        error: null,
      }
    )
  } catch {
    return cloneDefault()
  }
}

export function saveLicensingState(state: LicensingStateModel): void {
  if (!hasLocalStorage()) {
    return
  }

  const persistPayload: LicensingShell = {
    plan: state.plan,
    license_mode: state.license_mode,
    license_source: state.license_source,
    licensed_modules: [...state.licensed_modules],
    trial_active: state.trial_active,
    days_remaining: clampDays(state.days_remaining, DEFAULT_LICENSING_SHELL.days_remaining),
    entitlements: { ...state.entitlements },
    payment_status: state.payment_status,
    pending_plan: state.pending_plan,
    billing_cycle: state.billing_cycle,
    billing_amount: state.billing_amount,
    billing_currency: state.billing_currency,
    next_due_date: state.next_due_date,
    billing_provider: state.billing_provider,
    commercial_status: state.commercial_status,
    external_customer_id: state.external_customer_id,
    external_subscription_id: state.external_subscription_id,
    external_checkout_id: state.external_checkout_id,
    machine_fingerprint: state.machine_fingerprint,
  }
  window.localStorage.setItem(LICENSING_STORAGE_KEY, JSON.stringify(persistPayload))
}

export function resetLicensingState(): LicensingStateModel {
  const state = cloneDefault()
  saveLicensingState(state)
  return state
}
