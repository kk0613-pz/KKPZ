import type { ApiEnvelope } from '@/types/api'
import type {
  KnowledgeConfirmRequest,
  KnowledgeConfirmResponse,
  KnowledgeItemPatchRequest,
  KnowledgeItemRead,
  KnowledgeListResponse,
  KnowledgeOrganizeRequest,
  KnowledgeOrganizeResponse,
} from '@/types/knowledgeItem'
import {
  applyMockKnowledgeQuery,
  mockConfirmKnowledgeItems,
  mockListKnowledgeItems,
  mockOrganizeKnowledge,
  mockPatchKnowledgeItem,
  mockRetryOrganizeKnowledge,
} from '@/mocks'
import api, { shouldUseMock, unwrapEnvelope } from './api'

export function applyKnowledgeScenarioQuery(failQuery?: unknown, industryQuery?: unknown): void {
  if (shouldUseMock('organizeKnowledge')) {
    applyMockKnowledgeQuery(failQuery, industryQuery)
  }
}

export async function organizeKnowledge(
  request: KnowledgeOrganizeRequest,
): Promise<KnowledgeOrganizeResponse> {
  if (shouldUseMock('organizeKnowledge')) {
    return unwrapEnvelope(await mockOrganizeKnowledge(request))
  }
  const response = await api.post<ApiEnvelope<KnowledgeOrganizeResponse>>(
    '/knowledge_items/organize',
    request,
  )
  return unwrapEnvelope(response.data)
}

export async function listKnowledgeItems(learningGoalId: number): Promise<KnowledgeListResponse> {
  if (shouldUseMock('listKnowledgeItems')) {
    return unwrapEnvelope(await mockListKnowledgeItems(learningGoalId))
  }
  const response = await api.get<ApiEnvelope<KnowledgeListResponse>>('/knowledge_items', {
    params: { learning_goal_id: learningGoalId },
  })
  return unwrapEnvelope(response.data)
}

export async function patchKnowledgeItem(
  itemId: number,
  request: KnowledgeItemPatchRequest,
): Promise<KnowledgeItemRead> {
  if (shouldUseMock('patchKnowledgeItem')) {
    return unwrapEnvelope(await mockPatchKnowledgeItem(itemId, request))
  }
  const response = await api.patch<ApiEnvelope<KnowledgeItemRead>>(
    `/knowledge_items/${itemId}`,
    request,
  )
  return unwrapEnvelope(response.data)
}

export async function confirmKnowledgeItems(
  request: KnowledgeConfirmRequest,
): Promise<KnowledgeConfirmResponse> {
  if (shouldUseMock('confirmKnowledgeItems')) {
    return unwrapEnvelope(await mockConfirmKnowledgeItems(request))
  }
  const response = await api.post<ApiEnvelope<KnowledgeConfirmResponse>>(
    '/knowledge_items/confirm',
    request,
  )
  return unwrapEnvelope(response.data)
}

export async function retryOrganizeKnowledge(
  request: KnowledgeOrganizeRequest,
): Promise<KnowledgeOrganizeResponse> {
  if (shouldUseMock('retryOrganizeKnowledge')) {
    return unwrapEnvelope(await mockRetryOrganizeKnowledge(request))
  }
  const response = await api.post<ApiEnvelope<KnowledgeOrganizeResponse>>(
    '/knowledge_items/organize/retry',
    request,
  )
  return unwrapEnvelope(response.data)
}
