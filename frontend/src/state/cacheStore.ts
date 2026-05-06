import { create } from 'zustand'
import type { CacheState, QuantitiesResponse, BudgetResponse, SceneSummary } from '@/types'

interface CacheStore extends CacheState {
  // Actions
  setQuantities: (quantities: QuantitiesResponse) => void
  setBudget: (budget: BudgetResponse) => void
  setSceneSummary: (summary: SceneSummary) => void
  clearCache: () => void
  invalidateQuantities: () => void
  invalidateBudget: () => void
  invalidateSceneSummary: () => void
}

export const useCacheStore = create<CacheStore>((set) => ({
  // Initial state
  quantities: undefined,
  budget: undefined,
  sceneSummary: undefined,

  // Actions
  setQuantities: (quantities) => set({ quantities }),
  setBudget: (budget) => set({ budget }),
  setSceneSummary: (sceneSummary) => set({ sceneSummary }),

  clearCache: () => set({
    quantities: undefined,
    budget: undefined,
    sceneSummary: undefined
  }),

  invalidateQuantities: () => set({ quantities: undefined }),
  invalidateBudget: () => set({ budget: undefined }),
  invalidateSceneSummary: () => set({ sceneSummary: undefined })
}))