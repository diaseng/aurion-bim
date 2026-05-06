import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { mercurioAPI, saturnoAPI, vestaAPI } from '@/api'
import { useCacheStore } from '@/state/cacheStore'

export const useSceneSummary = () => {
  const setSceneSummary = useCacheStore((state) => state.setSceneSummary)

  return useQuery({
    queryKey: ['scene', 'summary'],
    queryFn: async () => {
      const result = await vestaAPI.getSceneSummary()
      if (result.error) {
        throw new Error(result.error)
      }
      if (result.data) {
        setSceneSummary(result.data)
      }
      return result.data
    },
    staleTime: 1000 * 60 * 5,
  })
}

export const useQuantities = () => {
  const setQuantities = useCacheStore((state) => state.setQuantities)

  return useQuery({
    queryKey: ['scene', 'quantities'],
    queryFn: async () => {
      const result = await vestaAPI.getQuantities()
      if (result.error) {
        throw new Error(result.error)
      }
      if (result.data) {
        setQuantities(result.data)
      }
      return result.data
    },
    staleTime: 1000 * 60 * 5,
  })
}

export const useBudget = (payload?: Record<string, unknown>, enabled = false) => {
  const setBudget = useCacheStore((state) => state.setBudget)

  return useQuery({
    queryKey: ['budget', 'from_vesta', payload],
    queryFn: async () => {
      if (!payload) {
        return undefined
      }
      const result = await saturnoAPI.budgetFromVesta(payload)
      if (result.error) {
        throw new Error(result.error)
      }
      if (result.data) {
        setBudget(result.data)
      }
      return result.data
    },
    enabled: enabled && !!payload,
    staleTime: 1000 * 60 * 10,
  })
}

export const useSaturnoBudget = useBudget

export const useSINAPISearch = (query: string, month: string, uf: string, enabled = false) => {
  return useQuery({
    queryKey: ['sinapi', 'search', query, month, uf],
    queryFn: async () => {
      const result = await saturnoAPI.searchSINAPI(query, month, uf)
      if (result.error) {
        throw new Error(result.error)
      }
      return result.data
    },
    enabled: enabled && query.length > 2,
    staleTime: 1000 * 60 * 30,
  })
}

export const useIFCImport = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (file: File) => {
      const result = await mercurioAPI.importIFC(file)
      if (result.error) {
        throw new Error(result.error)
      }
      return result.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scene'] })
      queryClient.invalidateQueries({ queryKey: ['quantities'] })
    },
  })
}

export const useMercurioImport = useIFCImport

export const useImportStatus = (importId: string, enabled = false) => {
  return useQuery({
    queryKey: ['mercurio', 'import', importId],
    queryFn: async () => {
      const result = await mercurioAPI.getImport(importId)
      if (result.error) {
        throw new Error(result.error)
      }
      return result.data
    },
    enabled: enabled && !!importId,
    refetchInterval: (query) => {
      const status = query.state.data?.import?.convert_status
      return status === 'pending' ? 2000 : false
    },
  })
}
