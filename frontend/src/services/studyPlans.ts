import type { ApiEnvelope } from '@/types/api'
import type {
  StudyPlanAbandonPreview,
  StudyPlanAbandonRequest,
  StudyPlanAbandonResponse,
  StudyPlanActive,
  StudyPlanConfirmRequest,
  StudyPlanConfirmResponse,
  StudyPlanDraftCreateRequest,
  StudyPlanDraftRead,
  StudyPlanDraftUpdateRequest,
} from '@/types/studyPlan'
import {
  mockAbandonStudyPlan,
  mockAdjustStudyPlanDraft,
  mockConfirmStudyPlan,
  mockCreateStudyPlanDraft,
  mockGetAbandonPreview,
  mockGetActiveStudyPlan,
  mockGetStudyPlanDraft,
  setMockSetupBlocked,
} from '@/mocks'
import api, { isMockEnabled, shouldUseMock, unwrapEnvelope } from './api'

export async function getActiveStudyPlan(blockedQuery?: unknown): Promise<StudyPlanActive | null> {
  if (shouldUseMock('activePlan')) {
    if (blockedQuery === '1') setMockSetupBlocked(true)
    if (blockedQuery === '0') setMockSetupBlocked(false)
    return unwrapEnvelope(await mockGetActiveStudyPlan())
  }
  const response = await api.get<ApiEnvelope<StudyPlanActive | null>>('/study_plans/active')
  return unwrapEnvelope(response.data)
}

export async function getStudyPlanDraft(): Promise<StudyPlanDraftRead | null> {
  if (shouldUseMock('getPlanDraft')) {
    return unwrapEnvelope(await mockGetStudyPlanDraft())
  }
  const response = await api.get<ApiEnvelope<StudyPlanDraftRead | null>>('/study_plans/draft')
  return unwrapEnvelope(response.data)
}

export async function createStudyPlanDraft(
  request: StudyPlanDraftCreateRequest,
): Promise<StudyPlanDraftRead> {
  if (shouldUseMock('createPlanDraft')) {
    return unwrapEnvelope(await mockCreateStudyPlanDraft(request))
  }
  const response = await api.post<ApiEnvelope<StudyPlanDraftRead>>('/study_plans/draft', request)
  return unwrapEnvelope(response.data)
}

export async function adjustStudyPlanDraft(
  request: StudyPlanDraftUpdateRequest,
): Promise<StudyPlanDraftRead> {
  if (shouldUseMock('adjustPlanDraft')) {
    return unwrapEnvelope(await mockAdjustStudyPlanDraft(request))
  }
  const response = await api.patch<ApiEnvelope<StudyPlanDraftRead>>('/study_plans/draft', request)
  return unwrapEnvelope(response.data)
}

export async function confirmStudyPlan(
  request: StudyPlanConfirmRequest,
): Promise<StudyPlanConfirmResponse> {
  if (shouldUseMock('confirmPlan')) {
    return unwrapEnvelope(await mockConfirmStudyPlan(request))
  }
  const response = await api.post<ApiEnvelope<StudyPlanConfirmResponse>>('/study_plans/confirm', request)
  return unwrapEnvelope(response.data)
}

export async function getAbandonPreview(planId: number): Promise<StudyPlanAbandonPreview> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetAbandonPreview(planId))
  }
  const response = await api.get<ApiEnvelope<StudyPlanAbandonPreview>>(
    `/study_plans/${planId}/abandon-preview`,
  )
  return unwrapEnvelope(response.data)
}

export async function abandonStudyPlan(
  planId: number,
  request: StudyPlanAbandonRequest,
): Promise<StudyPlanAbandonResponse> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockAbandonStudyPlan(planId, request))
  }
  const response = await api.post<ApiEnvelope<StudyPlanAbandonResponse>>(
    `/study_plans/${planId}/abandon`,
    request,
  )
  return unwrapEnvelope(response.data)
}
