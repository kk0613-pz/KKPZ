import axios from 'axios'
import type { ApiEnvelope } from '@/types/api'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      const url = error.config?.url ?? ''
      const skipRedirect =
        url.includes('/learners/login') || url.includes('/learners/me')
      if (!skipRedirect) {
        localStorage.removeItem('token')
        window.location.assign('/login?guard=1')
      }
    }
    return Promise.reject(error)
  },
)

const REAL_API_READY = new Set([
  'register',
  'login',
  'me',
  'createGoal',
  'currentGoal',
  'uploadDocument',
  'addBook',
  'activePlan',
  'organizeKnowledge',
  'listKnowledgeItems',
  'patchKnowledgeItem',
  'confirmKnowledgeItems',
  'retryOrganizeKnowledge',
  'createPlanDraft',
  'getPlanDraft',
  'adjustPlanDraft',
  'confirmPlan',
  'todayStatus',
  'generateQuestions',
  'retryQuestions',
])

export function shouldUseMock(feature: string): boolean {
  if (import.meta.env.VITE_USE_MOCK !== 'false') {
    return true
  }
  return !REAL_API_READY.has(feature)
}

export function isMockEnabled(): boolean {
  return shouldUseMock('pending')
}

export function unwrapEnvelope<T>(envelope: ApiEnvelope<T>): T {
  if (envelope.code !== 200) {
    const message = envelope.message || '请求失败'
    throw new Error(message)
  }
  return envelope.data
}

export default api
