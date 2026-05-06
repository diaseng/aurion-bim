import { resolveApiBaseUrl } from './base'
import { getRuntimeAppMode } from '@/app/appMode'

export type LicensingPlan = 'trial' | 'starter' | 'pro' | 'enterprise'
export type BillingPlan = 'starter' | 'pro' | 'enterprise'
export type BillingCycle = 'monthly' | 'quarterly' | 'yearly'
export type LicenseMode = 'dev' | 'trial' | 'commercial'
export type PaymentStatus =
  | 'trial'
  | 'pending_payment'
  | 'active_subscription'
  | 'overdue'
  | 'canceled'
  | 'inactive'

export type LicensingSource = 'api' | 'fallback'

export interface LicensingShell {
  plan: LicensingPlan
  license_mode: LicenseMode
  license_source: string
  licensed_modules: string[]
  trial_active: boolean
  days_remaining: number
  entitlements: Record<string, boolean>
  payment_status: PaymentStatus
  pending_plan: LicensingPlan | null
  billing_cycle: BillingCycle | null
  billing_amount: number | null
  billing_currency: string
  next_due_date: string | null
  billing_provider: string
  commercial_status: string
  external_customer_id: string | null
  external_subscription_id: string | null
  external_checkout_id: string | null
  machine_fingerprint: string | null
}

export interface LicensingShellEnvelope {
  shell: LicensingShell
  source: LicensingSource
  tenant_id: string
  error?: string
}

export interface StartTrialInput {
  tenant_id?: string
  days?: number
}

export interface UpdatePlanInput {
  tenant_id?: string
  plan: LicensingPlan
  licensed_modules?: string[]
  entitlements?: Record<string, boolean>
}

export interface CheckEntitlementInput {
  tenant_id?: string
  module: string
}

export interface EntitlementCheckResult {
  tenant_id: string
  module: string
  allowed: boolean
  reason: string
  plan: LicensingPlan
  trial_active: boolean
  source: LicensingSource
  feature_enabled?: boolean
}

export interface LicensingSessionInput {
  tenant_id?: string
  session_id?: string
}

export interface LicensingSessionStartInput {
  tenant_id?: string
  ttl_minutes?: number
}

export interface LicensingSessionState {
  tenant_id: string
  session_id: string | null
  session_expires_at: string | null
  device_fingerprint_hash: string | null
  valid: boolean
  reasons: string[]
  plan: LicensingPlan
  trial_active: boolean
  feature_enabled: boolean
  source: LicensingSource
}

export interface BillingCheckoutCustomer {
  name: string
  email: string
  cpfCnpj: string
}

export interface BillingCheckoutInput {
  tenant_id?: string
  plan: BillingPlan
  billing_cycle: BillingCycle
  customer: BillingCheckoutCustomer
}

export interface BillingCheckoutResult {
  status: 'created' | 'disabled' | 'error'
  checkout_url: string
  external_id: string
  provider: string
  tenant_id: string
  source: string
  feature_enabled: boolean
  message?: string
  detail?: string
  error?: string
}

export interface BillingSubscriptionResult {
  status: 'created' | 'disabled' | 'error'
  external_subscription_id: string
  provider: string
  tenant_id: string
  source: string
  feature_enabled: boolean
  message?: string
  detail?: string
  error?: string
}

export interface BillingCurrentResult {
  tenant_id: string
  plan: LicensingPlan
  pending_plan: LicensingPlan | null
  payment_status: PaymentStatus
  commercial_status: string
  billing_cycle: BillingCycle | null
  amount: number | null
  currency: string
  next_due_date: string | null
  provider: string
  external_customer_id: string | null
  external_subscription_id: string | null
  external_checkout_id: string | null
  checkout_url?: string
  feature_enabled: boolean
  source: string
}

export interface BillingCancelResult extends BillingCurrentResult {
  status: 'canceled' | 'disabled' | 'error'
  message?: string
  detail?: string
  error?: string
}

const API_BASE_URL = resolveApiBaseUrl()
const DEFAULT_TENANT_ID = 'tenant_default'
const DEFAULT_TRIAL_DAYS = 14
const MS_PER_DAY = 24 * 60 * 60 * 1000
const DEVICE_FINGERPRINT_STORAGE_KEY = 'aurion_device_fingerprint_v1'
const LICENSING_SESSION_STORAGE_KEY = 'aurion_licensing_session_v1'

const MODULE_CATALOG = [
  'arquitetura',
  'orcamento',
  'ifc',
  'mep',
  'simulacao',
  'paisagismo',
  'terreno',
  'interiores',
  'solar',
  'esportes',
]

const PLAN_BASE_MODULES: Record<LicensingPlan, string[]> = {
  trial: ['arquitetura', 'orcamento', 'ifc'],
  starter: ['arquitetura', 'orcamento', 'ifc', 'terreno'],
  pro: [
    'arquitetura',
    'orcamento',
    'ifc',
    'terreno',
    'mep',
    'simulacao',
    'paisagismo',
    'interiores',
  ],
  enterprise: [...MODULE_CATALOG],
}

function parseBoolean(value: unknown, fallback: boolean): boolean {
  if (typeof value === 'boolean') {
    return value
  }
  const text = String(value ?? '').trim().toLowerCase()
  if (!text) {
    return fallback
  }
  if (['1', 'true', 'yes', 'on'].includes(text)) {
    return true
  }
  if (['0', 'false', 'no', 'off'].includes(text)) {
    return false
  }
  return fallback
}

function billingFrontendEnabled(): boolean {
  return parseBoolean(import.meta.env.VITE_ENABLE_ASAAS_BILLING, true)
}

function normalizeTenantId(value?: string): string {
  const fromEnv = String(import.meta.env.VITE_AURION_TENANT_ID || '').trim().toLowerCase()
  const normalized = String(value || '').trim().toLowerCase()
  return normalized || fromEnv || DEFAULT_TENANT_ID
}

function hasBrowserStorage(): boolean {
  return typeof window !== 'undefined' && !!window.localStorage
}

function getOrCreateDeviceFingerprint(): string {
  if (!hasBrowserStorage()) {
    return 'aurion-browserless-client'
  }
  const existing = window.localStorage.getItem(DEVICE_FINGERPRINT_STORAGE_KEY)
  if (existing && existing.trim().length > 0) {
    return existing
  }
  const created =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `aurion-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
  window.localStorage.setItem(DEVICE_FINGERPRINT_STORAGE_KEY, created)
  return created
}

function getStoredLicensingSessionId(): string | null {
  if (typeof window === 'undefined' || !window.sessionStorage) {
    return null
  }
  const value = window.sessionStorage.getItem(LICENSING_SESSION_STORAGE_KEY)
  return value && value.trim().length > 0 ? value : null
}

function setStoredLicensingSessionId(value: string | null | undefined): void {
  if (typeof window === 'undefined' || !window.sessionStorage) {
    return
  }
  const normalized = String(value || '').trim()
  if (!normalized) {
    window.sessionStorage.removeItem(LICENSING_SESSION_STORAGE_KEY)
    return
  }
  window.sessionStorage.setItem(LICENSING_SESSION_STORAGE_KEY, normalized)
}

function normalizeSessionState(
  payload: Record<string, unknown>,
  tenantId: string,
  source: LicensingSource
): LicensingSessionState {
  const sessionId = String(payload.session_id || '').trim() || null
  const reasons = Array.isArray(payload.reasons)
    ? payload.reasons.map((item) => String(item))
    : []
  return {
    tenant_id: tenantFromPayload(payload, tenantId),
    session_id: sessionId,
    session_expires_at: payload.session_expires_at ? String(payload.session_expires_at) : null,
    device_fingerprint_hash: payload.device_fingerprint_hash
      ? String(payload.device_fingerprint_hash)
      : null,
    valid: Boolean(payload.valid),
    reasons,
    plan: normalizePlan(payload.plan),
    trial_active: normalizeTrialActive(payload.trial_active, true),
    feature_enabled: payload.feature_enabled !== false,
    source,
  }
}

function cloneShell(shell: LicensingShell): LicensingShell {
  return {
    plan: shell.plan,
    license_mode: shell.license_mode,
    license_source: shell.license_source,
    licensed_modules: [...shell.licensed_modules],
    trial_active: shell.trial_active,
    days_remaining: shell.days_remaining,
    entitlements: { ...shell.entitlements },
    payment_status: shell.payment_status,
    pending_plan: shell.pending_plan,
    billing_cycle: shell.billing_cycle,
    billing_amount: shell.billing_amount,
    billing_currency: shell.billing_currency,
    next_due_date: shell.next_due_date,
    billing_provider: shell.billing_provider,
    commercial_status: shell.commercial_status,
    external_customer_id: shell.external_customer_id,
    external_subscription_id: shell.external_subscription_id,
    external_checkout_id: shell.external_checkout_id,
    machine_fingerprint: shell.machine_fingerprint,
  }
}

function clampDays(value: number): number {
  if (!Number.isFinite(value)) {
    return 0
  }
  return Math.max(0, Math.floor(value))
}

function normalizePlan(value: unknown): LicensingPlan {
  if (value === 'trial' || value === 'starter' || value === 'pro' || value === 'enterprise') {
    return value
  }
  return 'trial'
}

function normalizeLicenseMode(value: unknown, plan: LicensingPlan): LicenseMode {
  const normalized = String(value ?? '').trim().toLowerCase()
  if (normalized === 'dev' || normalized === 'trial' || normalized === 'commercial') {
    return normalized
  }
  return plan === 'trial' ? 'trial' : 'commercial'
}

function normalizeBillingCycle(value: unknown): BillingCycle | null {
  const normalized = String(value ?? '').trim().toLowerCase()
  if (normalized === 'monthly' || normalized === 'quarterly' || normalized === 'yearly') {
    return normalized
  }
  return null
}

function normalizePaymentStatus(value: unknown, trialActive: boolean): PaymentStatus {
  const normalized = String(value ?? '').trim().toLowerCase()
  if (
    normalized === 'trial' ||
    normalized === 'pending_payment' ||
    normalized === 'active_subscription' ||
    normalized === 'overdue' ||
    normalized === 'canceled' ||
    normalized === 'inactive'
  ) {
    return normalized
  }
  return trialActive ? 'trial' : 'inactive'
}

function normalizeAmount(value: unknown): number | null {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) {
    return null
  }
  return numeric
}

function useDemoLicensingFallback(): boolean {
  if (getRuntimeAppMode() === 'demo') {
    return true
  }
  return typeof window !== 'undefined' && window.__AURION_RUNTIME_CONFIG__?.browserMockBackend === true
}

function normalizeLicensedModules(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return []
  }
  const normalized = value
    .map((row) => (typeof row === 'string' ? row.trim().toLowerCase() : ''))
    .filter((row) => row.length > 0)
  return Array.from(new Set(normalized)).sort()
}

function parseOptionalDays(value: unknown): number | null {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) {
    return null
  }
  return clampDays(numeric)
}

function parseDaysFromTrialExpires(value: unknown): number | null {
  if (typeof value !== 'string' || !value.trim()) {
    return null
  }
  const expiresAt = new Date(value)
  if (Number.isNaN(expiresAt.getTime())) {
    return null
  }
  const remainingMs = expiresAt.getTime() - Date.now()
  if (remainingMs <= 0) {
    return 0
  }
  return clampDays(Math.ceil(remainingMs / MS_PER_DAY))
}

function buildEntitlements(plan: LicensingPlan, licensedModules: string[]): Record<string, boolean> {
  const allowed = new Set<string>(PLAN_BASE_MODULES[plan] || [])
  for (const moduleName of licensedModules) {
    allowed.add(moduleName)
  }
  const entitlements: Record<string, boolean> = {}
  for (const moduleName of MODULE_CATALOG) {
    entitlements[moduleName] = allowed.has(moduleName)
  }
  for (const moduleName of licensedModules) {
    if (!(moduleName in entitlements)) {
      entitlements[moduleName] = true
    }
  }
  return entitlements
}

function normalizeEntitlements(
  value: unknown,
  plan: LicensingPlan,
  licensedModules: string[]
): Record<string, boolean> {
  const base = buildEntitlements(plan, licensedModules)
  if (!value || typeof value !== 'object') {
    return base
  }
  const merged = { ...base }
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    const normalizedKey = key.trim().toLowerCase()
    if (!normalizedKey) {
      continue
    }
    merged[normalizedKey] = Boolean(raw)
  }
  return merged
}

function normalizeTrialActive(value: unknown, defaultValue = true): boolean {
  if (typeof value === 'boolean') {
    return value
  }
  return defaultValue
}

function normalizeLicensingShell(input: unknown): LicensingShell {
  if (!input || typeof input !== 'object') {
    return cloneShell(DEFAULT_LICENSING_SHELL)
  }

  const payload = input as Record<string, unknown>
  const plan = normalizePlan(payload.plan)
  const licensedModules = normalizeLicensedModules(payload.licensed_modules)
  const trialActive = normalizeTrialActive(payload.trial_active, true)

  const payloadDays = parseOptionalDays(payload.days_remaining)
  const expiresDays = parseDaysFromTrialExpires(payload.trial_expires)
  const defaultDays = trialActive ? DEFAULT_TRIAL_DAYS : 0
  const daysRemaining = payloadDays ?? expiresDays ?? defaultDays
  const paymentStatus = normalizePaymentStatus(payload.payment_status, trialActive)
  const billingCycle = normalizeBillingCycle(payload.billing_cycle)
  const commercialStatus = String(payload.commercial_status || paymentStatus)
    .trim()
    .toLowerCase()

  return {
    plan,
    license_mode: normalizeLicenseMode(payload.license_mode, plan),
    license_source: String(payload.license_source || 'store').trim() || 'store',
    licensed_modules: licensedModules.length > 0 ? licensedModules : [...PLAN_BASE_MODULES[plan]],
    trial_active: trialActive,
    days_remaining: clampDays(daysRemaining),
    entitlements: normalizeEntitlements(payload.entitlements, plan, licensedModules),
    payment_status: paymentStatus,
    pending_plan: payload.pending_plan ? normalizePlan(payload.pending_plan) : null,
    billing_cycle: billingCycle,
    billing_amount: normalizeAmount(payload.billing_amount),
    billing_currency: String(payload.billing_currency || 'BRL').trim() || 'BRL',
    next_due_date: payload.next_due_date ? String(payload.next_due_date) : null,
    billing_provider: String(payload.billing_provider || 'local').trim() || 'local',
    commercial_status: commercialStatus || paymentStatus,
    external_customer_id: payload.external_customer_id
      ? String(payload.external_customer_id)
      : null,
    external_subscription_id: payload.external_subscription_id
      ? String(payload.external_subscription_id)
      : null,
    external_checkout_id: payload.external_checkout_id
      ? String(payload.external_checkout_id)
      : null,
    machine_fingerprint: payload.machine_fingerprint ? String(payload.machine_fingerprint) : null,
  }
}

function sourceFromPayload(input: unknown): LicensingSource {
  if (!input || typeof input !== 'object') {
    return 'api'
  }
  const payload = input as Record<string, unknown>
  const featureEnabled = payload.feature_enabled !== false
  if (!featureEnabled) {
    return 'fallback'
  }
  if (typeof payload.source === 'string' && payload.source.trim().toLowerCase() === 'fallback') {
    return 'fallback'
  }
  return 'api'
}

function tenantFromPayload(input: unknown, fallbackTenant: string): string {
  if (!input || typeof input !== 'object') {
    return fallbackTenant
  }
  const payloadTenant = String((input as Record<string, unknown>).tenant_id || '')
    .trim()
    .toLowerCase()
  return payloadTenant || fallbackTenant
}

function buildHeaders(tenantId: string): Record<string, string> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
    'Content-Type': 'application/json',
    'X-Aurion-Tenant': tenantId,
  }
  const deviceFingerprint = getOrCreateDeviceFingerprint()
  if (deviceFingerprint) {
    headers['X-Aurion-Device'] = deviceFingerprint
  }
  const sessionId = getStoredLicensingSessionId()
  if (sessionId) {
    headers['X-Aurion-Session'] = sessionId
  }
  return headers
}

function buildFallbackShell(basePlan: LicensingPlan = 'trial'): LicensingShell {
  const baseModules = [...PLAN_BASE_MODULES[basePlan]]
  return {
    plan: basePlan,
    license_mode: basePlan === 'trial' ? 'trial' : 'commercial',
    license_source: 'fallback',
    licensed_modules: baseModules,
    trial_active: basePlan === 'trial',
    days_remaining: basePlan === 'trial' ? DEFAULT_TRIAL_DAYS : 0,
    entitlements: buildEntitlements(basePlan, baseModules),
    payment_status: basePlan === 'trial' ? 'trial' : 'inactive',
    pending_plan: null,
    billing_cycle: null,
    billing_amount: null,
    billing_currency: 'BRL',
    next_due_date: null,
    billing_provider: 'local',
    commercial_status: basePlan === 'trial' ? 'trial' : 'inactive',
    external_customer_id: null,
    external_subscription_id: null,
    external_checkout_id: null,
    machine_fingerprint: null,
  }
}

export const DEFAULT_LICENSING_SHELL: LicensingShell = buildFallbackShell('trial')

async function parseJsonSafe(response: Response): Promise<unknown> {
  try {
    return await response.json()
  } catch {
    return {}
  }
}

async function fetchLicensingStatus(tenantId: string): Promise<LicensingShellEnvelope> {
  const response = await fetch(
    `${API_BASE_URL}/licensing/status?tenant_id=${encodeURIComponent(tenantId)}`,
    {
      method: 'GET',
      headers: buildHeaders(tenantId),
    }
  )
  const payload = await parseJsonSafe(response)
  if (!response.ok) {
    throw new Error(`licensing status unavailable (${response.status})`)
  }
  return {
    shell: normalizeLicensingShell(payload),
    source: sourceFromPayload(payload),
    tenant_id: tenantFromPayload(payload, tenantId),
  }
}

function normalizeCheckoutResult(
  payload: Record<string, unknown>,
  tenantId: string,
  fallbackStatus: BillingCheckoutResult['status']
): BillingCheckoutResult {
  const status = String(payload.status || fallbackStatus).trim().toLowerCase()
  const mappedStatus: BillingCheckoutResult['status'] =
    status === 'created' || status === 'disabled' ? status : 'error'
  return {
    status: mappedStatus,
    checkout_url: String(payload.checkout_url || ''),
    external_id: String(payload.external_id || ''),
    provider: String(payload.provider || 'asaas'),
    tenant_id: tenantFromPayload(payload, tenantId),
    source: String(payload.source || 'api'),
    feature_enabled: payload.feature_enabled !== false,
    message: payload.message ? String(payload.message) : undefined,
    detail: payload.detail ? String(payload.detail) : undefined,
  }
}

function normalizeSubscriptionResult(
  payload: Record<string, unknown>,
  tenantId: string,
  fallbackStatus: BillingSubscriptionResult['status']
): BillingSubscriptionResult {
  const status = String(payload.status || fallbackStatus).trim().toLowerCase()
  const mappedStatus: BillingSubscriptionResult['status'] =
    status === 'created' || status === 'disabled' ? status : 'error'
  return {
    status: mappedStatus,
    external_subscription_id: String(payload.external_subscription_id || ''),
    provider: String(payload.provider || 'asaas'),
    tenant_id: tenantFromPayload(payload, tenantId),
    source: String(payload.source || 'api'),
    feature_enabled: payload.feature_enabled !== false,
    message: payload.message ? String(payload.message) : undefined,
    detail: payload.detail ? String(payload.detail) : undefined,
  }
}

function normalizeCurrentBilling(
  payload: Record<string, unknown>,
  tenantId: string,
  source: string
): BillingCurrentResult {
  const trialActive = normalizeTrialActive(payload.trial_active, true)
  const paymentStatus = normalizePaymentStatus(payload.payment_status, trialActive)
  return {
    tenant_id: tenantFromPayload(payload, tenantId),
    plan: normalizePlan(payload.plan),
    pending_plan: payload.pending_plan ? normalizePlan(payload.pending_plan) : null,
    payment_status: paymentStatus,
    commercial_status: String(payload.commercial_status || paymentStatus),
    billing_cycle: normalizeBillingCycle(payload.billing_cycle),
    amount: normalizeAmount(payload.amount),
    currency: String(payload.currency || 'BRL'),
    next_due_date: payload.next_due_date ? String(payload.next_due_date) : null,
    provider: String(payload.provider || payload.billing_provider || 'local'),
    external_customer_id: payload.external_customer_id
      ? String(payload.external_customer_id)
      : null,
    external_subscription_id: payload.external_subscription_id
      ? String(payload.external_subscription_id)
      : null,
    external_checkout_id: payload.external_checkout_id
      ? String(payload.external_checkout_id)
      : null,
    checkout_url: payload.checkout_url ? String(payload.checkout_url) : undefined,
    feature_enabled: payload.feature_enabled !== false,
    source,
  }
}

export const licensingAPI = {
  async getLicensingStatus(tenant_id?: string): Promise<LicensingShellEnvelope> {
    const tenantId = normalizeTenantId(tenant_id)
    if (useDemoLicensingFallback()) {
      return {
        shell: cloneShell(DEFAULT_LICENSING_SHELL),
        source: 'fallback',
        tenant_id: tenantId,
      }
    }
    try {
      return await fetchLicensingStatus(tenantId)
    } catch (error) {
      return {
        shell: cloneShell(DEFAULT_LICENSING_SHELL),
        source: 'fallback',
        tenant_id: tenantId,
        error: error instanceof Error ? error.message : 'licensing status unavailable',
      }
    }
  },

  async getLicensingShell(tenant_id?: string): Promise<LicensingShellEnvelope> {
    return this.getLicensingStatus(tenant_id)
  },

  async startTrial(input: StartTrialInput = {}): Promise<LicensingShellEnvelope> {
    const tenantId = normalizeTenantId(input.tenant_id)
    const days = clampDays(Number(input.days ?? DEFAULT_TRIAL_DAYS)) || DEFAULT_TRIAL_DAYS

    try {
      const response = await fetch(`${API_BASE_URL}/licensing/trial/start`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          days,
        }),
      })
      const payload = await parseJsonSafe(response)
      if (!response.ok) {
        throw new Error(`trial start failed (${response.status})`)
      }

      return {
        shell: normalizeLicensingShell(payload),
        source: sourceFromPayload(payload),
        tenant_id: tenantFromPayload(payload, tenantId),
      }
    } catch (error) {
      const fallbackShell = buildFallbackShell('trial')
      fallbackShell.days_remaining = days
      return {
        shell: fallbackShell,
        source: 'fallback',
        tenant_id: tenantId,
        error: error instanceof Error ? error.message : 'trial start failed',
      }
    }
  },

  async updatePlan(input: UpdatePlanInput): Promise<LicensingShellEnvelope> {
    const tenantId = normalizeTenantId(input.tenant_id)
    try {
      const response = await fetch(`${API_BASE_URL}/licensing/plan/update`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          plan: input.plan,
          licensed_modules: input.licensed_modules,
          entitlements: input.entitlements,
        }),
      })
      const payload = await parseJsonSafe(response)
      if (!response.ok) {
        throw new Error(`plan update failed (${response.status})`)
      }

      return {
        shell: normalizeLicensingShell(payload),
        source: sourceFromPayload(payload),
        tenant_id: tenantFromPayload(payload, tenantId),
      }
    } catch (error) {
      return {
        shell: buildFallbackShell(input.plan),
        source: 'fallback',
        tenant_id: tenantId,
        error: error instanceof Error ? error.message : 'plan update failed',
      }
    }
  },

  async checkEntitlement(input: CheckEntitlementInput): Promise<EntitlementCheckResult> {
    const tenantId = normalizeTenantId(input.tenant_id)
    const moduleName = String(input.module || '').trim().toLowerCase()
    if (!moduleName) {
      return {
        tenant_id: tenantId,
        module: moduleName,
        allowed: false,
        reason: 'module_required',
        plan: DEFAULT_LICENSING_SHELL.plan,
        trial_active: DEFAULT_LICENSING_SHELL.trial_active,
        source: 'fallback',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/licensing/check`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          module: moduleName,
        }),
      })
      const payload = await parseJsonSafe(response)
      if (!response.ok) {
        throw new Error(`entitlement check failed (${response.status})`)
      }
      const normalizedPlan = normalizePlan((payload as Record<string, unknown>).plan)
      return {
        tenant_id: tenantFromPayload(payload, tenantId),
        module: String((payload as Record<string, unknown>).module || moduleName),
        allowed: Boolean((payload as Record<string, unknown>).allowed),
        reason: String((payload as Record<string, unknown>).reason || ''),
        plan: normalizedPlan,
        trial_active: normalizeTrialActive((payload as Record<string, unknown>).trial_active, true),
        source: sourceFromPayload(payload),
        feature_enabled: (payload as Record<string, unknown>).feature_enabled as boolean | undefined,
      }
    } catch {
      const fallbackShell = buildFallbackShell('trial')
      return {
        tenant_id: tenantId,
        module: moduleName,
        allowed: Boolean(fallbackShell.entitlements[moduleName]),
        reason: 'fallback_local',
        plan: fallbackShell.plan,
        trial_active: fallbackShell.trial_active,
        source: 'fallback',
      }
    }
  },

  async startSession(input: LicensingSessionStartInput = {}): Promise<LicensingSessionState> {
    const tenantId = normalizeTenantId(input.tenant_id)
    if (useDemoLicensingFallback()) {
      setStoredLicensingSessionId(null)
      return {
        tenant_id: tenantId,
        session_id: null,
        session_expires_at: null,
        device_fingerprint_hash: null,
        valid: true,
        reasons: [],
        plan: DEFAULT_LICENSING_SHELL.plan,
        trial_active: DEFAULT_LICENSING_SHELL.trial_active,
        feature_enabled: true,
        source: 'fallback',
      }
    }
    try {
      const response = await fetch(`${API_BASE_URL}/licensing/session/start`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          ttl_minutes: input.ttl_minutes,
        }),
      })
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`session start failed (${response.status})`)
      }
      const sessionState = normalizeSessionState(payload, tenantId, sourceFromPayload(payload))
      setStoredLicensingSessionId(sessionState.session_id)
      return sessionState
    } catch {
      setStoredLicensingSessionId(null)
      return {
        tenant_id: tenantId,
        session_id: null,
        session_expires_at: null,
        device_fingerprint_hash: null,
        valid: false,
        reasons: ['session_start_failed'],
        plan: DEFAULT_LICENSING_SHELL.plan,
        trial_active: DEFAULT_LICENSING_SHELL.trial_active,
        feature_enabled: false,
        source: 'fallback',
      }
    }
  },

  async validateSession(input: LicensingSessionInput = {}): Promise<LicensingSessionState> {
    const tenantId = normalizeTenantId(input.tenant_id)
    const sessionId = input.session_id || getStoredLicensingSessionId()
    if (useDemoLicensingFallback()) {
      setStoredLicensingSessionId(sessionId || null)
      return {
        tenant_id: tenantId,
        session_id: sessionId || null,
        session_expires_at: null,
        device_fingerprint_hash: null,
        valid: true,
        reasons: [],
        plan: DEFAULT_LICENSING_SHELL.plan,
        trial_active: DEFAULT_LICENSING_SHELL.trial_active,
        feature_enabled: true,
        source: 'fallback',
      }
    }
    try {
      const response = await fetch(`${API_BASE_URL}/licensing/session/validate`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          session_id: sessionId,
        }),
      })
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`session validate failed (${response.status})`)
      }
      const sessionState = normalizeSessionState(payload, tenantId, sourceFromPayload(payload))
      setStoredLicensingSessionId(sessionState.valid ? sessionState.session_id : null)
      return sessionState
    } catch {
      setStoredLicensingSessionId(null)
      return {
        tenant_id: tenantId,
        session_id: null,
        session_expires_at: null,
        device_fingerprint_hash: null,
        valid: false,
        reasons: ['session_validate_failed'],
        plan: DEFAULT_LICENSING_SHELL.plan,
        trial_active: DEFAULT_LICENSING_SHELL.trial_active,
        feature_enabled: false,
        source: 'fallback',
      }
    }
  },

  async createCheckoutSession(input: BillingCheckoutInput): Promise<BillingCheckoutResult> {
    const tenantId = normalizeTenantId(input.tenant_id)
    if (!billingFrontendEnabled()) {
      return {
        status: 'disabled',
        checkout_url: '',
        external_id: '',
        provider: 'asaas',
        tenant_id: tenantId,
        source: 'frontend_flag',
        feature_enabled: false,
        message: 'Frontend billing feature disabled',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/billing/checkout/session`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          plan: input.plan,
          billing_cycle: input.billing_cycle,
          customer: input.customer,
        }),
      })
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`checkout session failed (${response.status})`)
      }
      return normalizeCheckoutResult(payload, tenantId, 'error')
    } catch (error) {
      return {
        status: 'error',
        checkout_url: '',
        external_id: '',
        provider: 'asaas',
        tenant_id: tenantId,
        source: 'fallback',
        feature_enabled: false,
        error: error instanceof Error ? error.message : 'checkout session failed',
      }
    }
  },

  async createSubscription(input: BillingCheckoutInput): Promise<BillingSubscriptionResult> {
    const tenantId = normalizeTenantId(input.tenant_id)
    if (!billingFrontendEnabled()) {
      return {
        status: 'disabled',
        external_subscription_id: '',
        provider: 'asaas',
        tenant_id: tenantId,
        source: 'frontend_flag',
        feature_enabled: false,
        message: 'Frontend billing feature disabled',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/billing/subscriptions/create`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({
          tenant_id: tenantId,
          plan: input.plan,
          billing_cycle: input.billing_cycle,
          customer: input.customer,
        }),
      })
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`subscription create failed (${response.status})`)
      }
      return normalizeSubscriptionResult(payload, tenantId, 'error')
    } catch (error) {
      return {
        status: 'error',
        external_subscription_id: '',
        provider: 'asaas',
        tenant_id: tenantId,
        source: 'fallback',
        feature_enabled: false,
        error: error instanceof Error ? error.message : 'subscription create failed',
      }
    }
  },

  async getCurrentSubscription(tenant_id?: string): Promise<BillingCurrentResult> {
    const tenantId = normalizeTenantId(tenant_id)
    try {
      const response = await fetch(
        `${API_BASE_URL}/billing/subscriptions/current?tenant_id=${encodeURIComponent(tenantId)}`,
        {
          method: 'GET',
          headers: buildHeaders(tenantId),
        }
      )
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`current subscription failed (${response.status})`)
      }
      return normalizeCurrentBilling(payload, tenantId, 'api')
    } catch {
      const shell = buildFallbackShell('trial')
      return {
        tenant_id: tenantId,
        plan: shell.plan,
        pending_plan: null,
        payment_status: shell.payment_status,
        commercial_status: shell.commercial_status,
        billing_cycle: shell.billing_cycle,
        amount: shell.billing_amount,
        currency: shell.billing_currency,
        next_due_date: shell.next_due_date,
        provider: shell.billing_provider,
        external_customer_id: shell.external_customer_id,
        external_subscription_id: shell.external_subscription_id,
        external_checkout_id: shell.external_checkout_id,
        feature_enabled: false,
        source: 'fallback',
      }
    }
  },

  async cancelSubscription(tenant_id?: string): Promise<BillingCancelResult> {
    const tenantId = normalizeTenantId(tenant_id)
    if (!billingFrontendEnabled()) {
      const fallback = await this.getCurrentSubscription(tenantId)
      return {
        ...fallback,
        status: 'disabled',
        message: 'Frontend billing feature disabled',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/billing/subscriptions/cancel`, {
        method: 'POST',
        headers: buildHeaders(tenantId),
        body: JSON.stringify({ tenant_id: tenantId }),
      })
      const payload = (await parseJsonSafe(response)) as Record<string, unknown>
      if (!response.ok) {
        throw new Error(`subscription cancel failed (${response.status})`)
      }
      const normalized = normalizeCurrentBilling(payload, tenantId, 'api')
      const status = String(payload.status || 'canceled').trim().toLowerCase()
      return {
        ...normalized,
        status: status === 'disabled' ? 'disabled' : status === 'canceled' ? 'canceled' : 'error',
        message: payload.message ? String(payload.message) : undefined,
        detail: payload.detail ? String(payload.detail) : undefined,
      }
    } catch (error) {
      const fallback = await this.getCurrentSubscription(tenantId)
      return {
        ...fallback,
        status: 'error',
        error: error instanceof Error ? error.message : 'subscription cancel failed',
      }
    }
  },
}
