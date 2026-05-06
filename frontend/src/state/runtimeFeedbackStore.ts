import { create } from 'zustand'

export type RuntimeFeedbackLevel = 'info' | 'success' | 'warning' | 'error'

export interface RuntimeFeedbackEntry {
  id: string
  source: string
  message: string
  level: RuntimeFeedbackLevel
  createdAt: string
}

interface RuntimeFeedbackStore {
  logs: RuntimeFeedbackEntry[]
  toasts: RuntimeFeedbackEntry[]
  pushLog: (entry: Omit<RuntimeFeedbackEntry, 'id' | 'createdAt'>) => RuntimeFeedbackEntry
  pushToast: (entry: Omit<RuntimeFeedbackEntry, 'id' | 'createdAt'>) => RuntimeFeedbackEntry
  dismissToast: (id: string) => void
  clearLogs: () => void
}

function makeEntry(
  entry: Omit<RuntimeFeedbackEntry, 'id' | 'createdAt'>
): RuntimeFeedbackEntry {
  return {
    ...entry,
    id: `runtime_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`,
    createdAt: new Date().toISOString(),
  }
}

export const useRuntimeFeedbackStore = create<RuntimeFeedbackStore>((set) => ({
  logs: [],
  toasts: [],
  pushLog: (entry) => {
    const next = makeEntry(entry)
    set((current) => ({
      logs: [next, ...current.logs].slice(0, 80),
    }))
    return next
  },
  pushToast: (entry) => {
    const next = makeEntry(entry)
    set((current) => ({
      toasts: [next, ...current.toasts].slice(0, 6),
      logs: [next, ...current.logs].slice(0, 80),
    }))
    return next
  },
  dismissToast: (id) =>
    set((current) => ({
      toasts: current.toasts.filter((item) => item.id !== id),
    })),
  clearLogs: () => set({ logs: [] }),
}))
