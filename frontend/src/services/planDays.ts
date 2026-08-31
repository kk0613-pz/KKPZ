import type { ApiEnvelope } from '@/types/api'
import type { QuestionGenerationStatus, TodayPlanDayStatus } from '@/types/planDay'
import {
  applyMockTodayQuery,
  mockGenerateTodayQuestions,
  mockGetTodayPlanDay,
  mockRetryTodayQuestions,
} from '@/mocks'
import api, { shouldUseMock, unwrapEnvelope } from './api'

export function applyTodayScenarioQuery(query: {
  fail?: unknown
  loading?: unknown
  examoff?: unknown
  exam?: unknown
  done?: unknown
  reportfail?: unknown
  empty?: unknown
  draft?: unknown
}): void {
  if (shouldUseMock('todayStatus')) {
    applyMockTodayQuery(query)
  }
}

export async function getTodayPlanDay(): Promise<TodayPlanDayStatus> {
  if (shouldUseMock('todayStatus')) {
    return unwrapEnvelope(await mockGetTodayPlanDay())
  }
  const response = await api.get<ApiEnvelope<TodayPlanDayStatus>>('/plan_days/today')
  return unwrapEnvelope(response.data)
}

const GENERATE_TIMEOUT_MS = 120000

export async function generateTodayQuestions(): Promise<QuestionGenerationStatus> {
  if (shouldUseMock('generateQuestions')) {
    return unwrapEnvelope(await mockGenerateTodayQuestions())
  }
  const response = await api.post<ApiEnvelope<QuestionGenerationStatus>>(
    '/plan_days/today/generate_questions',
    undefined,
    { timeout: GENERATE_TIMEOUT_MS },
  )
  return unwrapEnvelope(response.data)
}

export async function retryTodayQuestions(): Promise<QuestionGenerationStatus> {
  if (shouldUseMock('retryQuestions')) {
    return unwrapEnvelope(await mockRetryTodayQuestions())
  }
  const response = await api.post<ApiEnvelope<QuestionGenerationStatus>>(
    '/plan_days/today/generate_questions/retry',
    undefined,
    { timeout: GENERATE_TIMEOUT_MS },
  )
  return unwrapEnvelope(response.data)
}
