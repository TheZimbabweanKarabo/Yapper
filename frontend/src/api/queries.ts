import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch, API_BASE } from './client'
import type { AppConfig, RecordingDetail, RecordingList, Stats } from './types'

export function useConfig() {
  return useQuery({
    queryKey: ['config'],
    queryFn: () => apiFetch<AppConfig>('/config'),
  })
}

export function useStats() {
  return useQuery({
    queryKey: ['stats'],
    queryFn: () => apiFetch<Stats>('/stats'),
  })
}

type ListParams = {
  search?: string
  category?: string
  sort?: 'newest' | 'oldest'
  limit?: number
  offset?: number
}

export function useRecordings(params: ListParams) {
  const search = new URLSearchParams()
  if (params.search) search.set('search', params.search)
  if (params.category && params.category !== 'All') search.set('category', params.category)
  if (params.sort) search.set('sort', params.sort)
  if (params.limit != null) search.set('limit', String(params.limit))
  if (params.offset != null) search.set('offset', String(params.offset))
  const qs = search.toString()
  return useQuery({
    queryKey: ['recordings', params],
    queryFn: () => apiFetch<RecordingList>(`/recordings${qs ? `?${qs}` : ''}`),
    placeholderData: (prev) => prev,
  })
}

export function useRecording(id: string | null) {
  return useQuery({
    queryKey: ['recording', id],
    queryFn: () => apiFetch<RecordingDetail>(`/recordings/${id}`),
    enabled: !!id,
  })
}

export type TranscribeInput = {
  file: File
  title?: string
  category?: string
  dialect?: string
  language?: string
  translate?: boolean
}

export function useTranscribe() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async (input: TranscribeInput) => {
      const form = new FormData()
      form.append('file', input.file)
      if (input.title) form.append('title', input.title)
      if (input.category) form.append('category', input.category)
      if (input.dialect) form.append('dialect', input.dialect)
      if (input.language) form.append('language', input.language)
      form.append('translate', String(!!input.translate))
      const res = await fetch(`${API_BASE}/transcribe`, { method: 'POST', body: form })
      if (!res.ok) {
        let detail = `Request failed (${res.status})`
        try {
          const data = (await res.json()) as { detail?: string }
          if (typeof data.detail === 'string') detail = data.detail
        } catch {
          // ignore JSON parse error
        }
        throw new Error(detail)
      }
      return (await res.json()) as RecordingDetail
    },
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ['recordings'] })
      qc.invalidateQueries({ queryKey: ['stats'] })
      qc.setQueryData(['recording', data.id], data)
    },
  })
}
