import axios from 'axios'
import type { ApiEnvelope } from '@/types/api'
import type {
  LearnerCreateRequest,
  LearnerLoginRequest,
  LearnerLoginResponse,
  LearnerPublic,
} from '@/types/learner'
import { MockHttpError, mockGetCurrentLearner, mockLoginLearner, mockRegisterLearner } from '@/mocks'
import api, { shouldUseMock, unwrapEnvelope } from './api'

export function getErrorMessage(error: unknown): string {
  if (error instanceof MockHttpError) {
    return error.envelope.message
  }
  if (axios.isAxiosError(error)) {
    const envelope = error.response?.data as ApiEnvelope<null> | undefined
    return envelope?.message ?? error.message
  }
  if (error instanceof Error) return error.message
  return '请求失败'
}

export async function registerLearner(request: LearnerCreateRequest): Promise<LearnerPublic> {
  if (shouldUseMock('register')) {
    return unwrapEnvelope(await mockRegisterLearner(request))
  }
  const response = await api.post<ApiEnvelope<LearnerPublic>>('/learners', request)
  return unwrapEnvelope(response.data)
}

export async function loginLearner(request: LearnerLoginRequest): Promise<LearnerLoginResponse> {
  if (shouldUseMock('login')) {
    return unwrapEnvelope(await mockLoginLearner(request))
  }
  const response = await api.post<ApiEnvelope<LearnerLoginResponse>>('/learners/login', request)
  return unwrapEnvelope(response.data)
}

export async function getCurrentLearner(): Promise<LearnerPublic> {
  if (shouldUseMock('me')) {
    return unwrapEnvelope(await mockGetCurrentLearner())
  }
  const response = await api.get<ApiEnvelope<LearnerPublic>>('/learners/me')
  return unwrapEnvelope(response.data)
}
