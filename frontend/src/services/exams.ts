import type { ApiEnvelope } from '@/types/api'
import type {
  ExamCreateRequest,
  ExamRead,
  ExamSubmitRequest,
  ExamSubmitResult,
} from '@/types/exam'
import { applyMockExamQuery, mockGetTodayExam, mockStartExam, mockSubmitExam } from '@/mocks'
import api, { isMockEnabled, unwrapEnvelope } from './api'

export function applyExamScenarioQuery(query: { fail?: unknown; done?: unknown }): void {
  if (isMockEnabled()) {
    applyMockExamQuery(query)
  }
}

export async function getTodayExam(): Promise<ExamRead | null> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetTodayExam())
  }
  const response = await api.get<ApiEnvelope<ExamRead | null>>('/exams/today')
  return unwrapEnvelope(response.data)
}

export async function startExam(request: ExamCreateRequest): Promise<ExamRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockStartExam(request))
  }
  const response = await api.post<ApiEnvelope<ExamRead>>('/exams', request)
  return unwrapEnvelope(response.data)
}

export async function submitExam(
  examId: number,
  request: ExamSubmitRequest,
): Promise<ExamSubmitResult> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockSubmitExam(examId, request))
  }
  const response = await api.post<ApiEnvelope<ExamSubmitResult>>(
    `/exams/${examId}/submit`,
    request,
  )
  return unwrapEnvelope(response.data)
}
