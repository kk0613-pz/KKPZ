import type { ApiEnvelope } from '@/types/api'
import type {
  PracticeAnswerResult,
  PracticeAnswerSubmitRequest,
  PracticeSessionCreateRequest,
  PracticeSessionRead,
} from '@/types/practiceSession'
import {
  mockCompletePracticeSession,
  mockGetTodayPracticeSession,
  mockStartPracticeSession,
  mockSubmitPracticeAnswer,
} from '@/mocks'
import api, { isMockEnabled, unwrapEnvelope } from './api'

export async function getTodayPracticeSession(): Promise<PracticeSessionRead | null> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetTodayPracticeSession())
  }
  const response = await api.get<ApiEnvelope<PracticeSessionRead | null>>(
    '/practice_sessions/today',
  )
  return unwrapEnvelope(response.data)
}

export async function startPracticeSession(
  request: PracticeSessionCreateRequest,
): Promise<PracticeSessionRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockStartPracticeSession(request))
  }
  const response = await api.post<ApiEnvelope<PracticeSessionRead>>(
    '/practice_sessions',
    request,
  )
  return unwrapEnvelope(response.data)
}

export async function submitPracticeAnswer(
  sessionId: number,
  request: PracticeAnswerSubmitRequest,
): Promise<PracticeAnswerResult> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockSubmitPracticeAnswer(sessionId, request))
  }
  const response = await api.post<ApiEnvelope<PracticeAnswerResult>>(
    `/practice_sessions/${sessionId}/answers`,
    request,
  )
  return unwrapEnvelope(response.data)
}

export async function completePracticeSession(sessionId: number): Promise<PracticeSessionRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockCompletePracticeSession(sessionId))
  }
  const response = await api.post<ApiEnvelope<PracticeSessionRead>>(
    `/practice_sessions/${sessionId}/complete`,
  )
  return unwrapEnvelope(response.data)
}
