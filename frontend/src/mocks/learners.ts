import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  LearnerCreateRequest,
  LearnerLoginRequest,
  LearnerLoginResponse,
  LearnerPublic,
} from '@/types/learner'
import { delay, MockHttpError, nowIso, successEnvelope } from './envelope'

const PASSWORD_MIN_LENGTH = 6
const USERNAME_MIN_LENGTH = 2
const USERNAME_MAX_LENGTH = 32
const MOCK_TOKEN_EXPIRES_IN = 604800

interface LearnerEntity {
  id: number
  username: string
  password: string
  display_name: string | null
  created_at: string
}

const learners = new Map<string, LearnerEntity>()
const learnersById = new Map<number, LearnerEntity>()
let nextId = 2

function remember(entity: LearnerEntity): void {
  learners.set(entity.username, entity)
  learnersById.set(entity.id, entity)
}

remember({
  id: 1,
  username: 'wangli',
  password: '123456',
  display_name: '王立',
  created_at: '2026-08-31T04:00:00Z',
})

function toLearnerPublic(entity: LearnerEntity): LearnerPublic {
  return {
    id: entity.id,
    username: entity.username,
    display_name: entity.display_name,
    created_at: entity.created_at,
  }
}

function issueMockToken(learnerId: number): string {
  return `mock-token-${learnerId}`
}

function learnerIdFromJwt(token: string): number | null {
  const parts = token.split('.')
  if (parts.length !== 3) return null
  try {
    const padded = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const pad = '='.repeat((4 - (padded.length % 4)) % 4)
    const json = JSON.parse(atob(padded + pad)) as { sub?: unknown }
    const id = Number(json.sub)
    if (!Number.isInteger(id) || id < 1) return null
    return id
  } catch {
    return null
  }
}

function learnerIdFromToken(token: string): number | null {
  const match = /^mock-token-(\d+)$/.exec(token)
  if (match) return Number(match[1])
  return learnerIdFromJwt(token)
}

export function peekMockLearnerId(): number | null {
  const token = localStorage.getItem('token')
  if (!token) return null
  return learnerIdFromToken(token)
}

export function requireMockLearnerId(): number {
  const learnerId = peekMockLearnerId()
  if (learnerId == null) {
    throw new MockHttpError(401, 'UNAUTHORIZED', '请先登录后查看学习数据')
  }
  return learnerId
}

export async function mockRegisterLearner(
  request: LearnerCreateRequest,
): Promise<ApiSuccessEnvelope<LearnerPublic>> {
  await delay(80)

  const username = request.username.trim()
  const password = request.password

  if (
    !username ||
    !password ||
    username.length < USERNAME_MIN_LENGTH ||
    username.length > USERNAME_MAX_LENGTH ||
    password.length < PASSWORD_MIN_LENGTH
  ) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请填写账号和密码')
  }

  if (learners.has(username)) {
    throw new MockHttpError(409, 'CONFLICT', '该账号已注册，请直接登录')
  }

  const entity: LearnerEntity = {
    id: nextId,
    username,
    password,
    display_name: null,
    created_at: nowIso(),
  }
  nextId += 1
  remember(entity)

  return successEnvelope(toLearnerPublic(entity))
}

export async function mockLoginLearner(
  request: LearnerLoginRequest,
): Promise<ApiSuccessEnvelope<LearnerLoginResponse>> {
  await delay(80)

  const username = request.username.trim()
  const password = request.password
  const entity = learners.get(username)

  if (!entity || entity.password !== password) {
    throw new MockHttpError(401, 'UNAUTHORIZED', '账号或密码不正确')
  }

  const data: LearnerLoginResponse = {
    access_token: issueMockToken(entity.id),
    token_type: 'bearer',
    expires_in: MOCK_TOKEN_EXPIRES_IN,
    learner: toLearnerPublic(entity),
  }
  return successEnvelope(data)
}

export async function mockGetCurrentLearner(): Promise<ApiSuccessEnvelope<LearnerPublic>> {
  await delay(80)

  const token = localStorage.getItem('token')
  const learnerId = token ? learnerIdFromToken(token) : null
  const entity = learnerId == null ? undefined : learnersById.get(learnerId)

  if (!entity) {
    throw new MockHttpError(401, 'UNAUTHORIZED', '请先登录后查看学习数据')
  }

  return successEnvelope(toLearnerPublic(entity))
}
