import type { ApiEnvelope } from '@/types/api'
import type { LearningGoalCreateRequest, LearningGoalCurrentResponse, LearningGoalRead } from '@/types/learningGoal'
import { mockCreateLearningGoal, mockGetCurrentLearningGoal } from '@/mocks'
import api, { shouldUseMock, unwrapEnvelope } from './api'

export async function createLearningGoal(
  request: LearningGoalCreateRequest,
): Promise<LearningGoalRead> {
  if (shouldUseMock('createGoal')) {
    return unwrapEnvelope(await mockCreateLearningGoal(request))
  }
  const response = await api.post<ApiEnvelope<LearningGoalRead>>('/learning_goals', request)
  return unwrapEnvelope(response.data)
}

export async function getCurrentLearningGoal(): Promise<LearningGoalCurrentResponse> {
  if (shouldUseMock('currentGoal')) {
    return unwrapEnvelope(await mockGetCurrentLearningGoal())
  }
  const response = await api.get<ApiEnvelope<LearningGoalCurrentResponse>>('/learning_goals/current')
  return unwrapEnvelope(response.data)
}
