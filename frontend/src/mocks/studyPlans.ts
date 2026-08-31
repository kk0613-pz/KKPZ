import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  PlanDayPreview,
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
import { delay, MockHttpError, nowIso, successEnvelope } from './envelope'
import { ensureIncludedKnowledgeItems } from './knowledgeItems'
import { peekMockLearnerId, requireMockLearnerId } from './learners'
import {
  ensureMockGoalForOrganize,
  getMockGoalJobTitle,
  isMockSetupBlocked,
  setMockGoalStatus,
  setMockSetupBlocked,
} from './setup'

export const MOCK_PLAN_STATUS_KEY = 'mock-plan-status'
const MOCK_PLAN_LEARNER_KEY = 'mock-plan-learner-id'
const SEED_LEARNER_ID = 1
const DAILY_PROGRESS_KEYS = [
  'mock-practice-status',
  'mock-practice-session',
  'mock-checkin-status',
  'mock-exam-session',
  'mock-exam-scene',
]

const PLAN_DAYS_MIN = 1
const PLAN_DAYS_MAX = 90
const PLAN_DAYS_DEFAULT = 14
const PRACTICE_QUESTIONS_MIN = 5
const PRACTICE_QUESTIONS_MAX = 20
const PRACTICE_QUESTIONS_DEFAULT = 8
const EXAM_QUESTIONS_MIN = 3
const EXAM_QUESTIONS_MAX = 10
const EXAM_QUESTIONS_DEFAULT = 5
const DEFAULT_START_DATE = '2026-08-31'
const QUANTITY_OUT_OF_RANGE = '题量超出允许范围，不能确认'
const ACTIVE_CONFLICT = '请先放弃当前计划'
const NO_INCLUDED_ITEMS = '没有可拆计划的知识条目'
const DEFAULT_JOB_TITLE = '银行对公客户经理'

const SCOPE_TEMPLATES: string[][] = [
  ['贷前调查三要素', '信用风险定义'],
  ['担保与押品', '集中度监管'],
]

interface PlanDayEntity {
  day_index: number
  calendar_date: string
  knowledge_scope: string[]
  status: 'not_started' | 'checkinable' | 'checked_in' | 'closed'
}

interface StudyPlanEntity {
  id: number
  learner_id: number
  learning_goal_id: number
  job_title: string
  status: 'draft' | 'active' | 'abandoned'
  total_days: number
  daily_practice_count: number
  daily_exam_count: number
  started_at: string | null
  plan_days: PlanDayEntity[]
}

const plans = new Map<number, StudyPlanEntity>()
let nextPlanId = 10

function readStoredStatus(): 'draft' | 'active' | 'abandoned' | null {
  const stored = localStorage.getItem(MOCK_PLAN_STATUS_KEY)
  if (stored === 'draft' || stored === 'active' || stored === 'abandoned') return stored
  return null
}

function storedStatusFor(learnerId: number): 'draft' | 'active' | 'abandoned' | null {
  const stored = readStoredStatus()
  if (!stored) return null
  const ownerRaw = localStorage.getItem(MOCK_PLAN_LEARNER_KEY)
  if (ownerRaw == null) return learnerId === SEED_LEARNER_ID ? stored : null
  return Number(ownerRaw) === learnerId ? stored : null
}

function writeStoredStatus(status: 'draft' | 'active' | 'abandoned', learnerId: number): void {
  localStorage.setItem(MOCK_PLAN_STATUS_KEY, status)
  localStorage.setItem(MOCK_PLAN_LEARNER_KEY, String(learnerId))
}

function resetMockDailyProgress(): void {
  for (const key of DAILY_PROGRESS_KEYS) {
    localStorage.removeItem(key)
  }
}

export function setMockPlanStoredStatus(status: 'draft' | 'active' | 'abandoned'): void {
  const learnerId = peekMockLearnerId() ?? SEED_LEARNER_ID
  writeStoredStatus(status, learnerId)
}

export function getMockPlanStatus(): 'none' | 'draft' | 'active' | 'abandoned' {
  const learnerId = peekMockLearnerId()
  if (learnerId != null) {
    const owned = plansForLearner(learnerId)
    if (owned.some((plan) => plan.status === 'active')) return 'active'
    if (owned.some((plan) => plan.status === 'draft')) return 'draft'
    const stored = storedStatusFor(learnerId)
    if (stored) return stored
    if (owned.some((plan) => plan.status === 'abandoned')) return 'abandoned'
    return 'none'
  }
  return readStoredStatus() ?? 'none'
}

export function isMockPlanPendingConfirm(): boolean {
  return getMockPlanStatus() === 'draft'
}

function addDays(isoDate: string, offset: number): string {
  const [year, month, day] = isoDate.split('-').map(Number)
  const date = new Date(Date.UTC(year, month - 1, day + offset))
  const yyyy = String(date.getUTCFullYear())
  const mm = String(date.getUTCMonth() + 1).padStart(2, '0')
  const dd = String(date.getUTCDate()).padStart(2, '0')
  return `${yyyy}-${mm}-${dd}`
}

function buildPlanDays(totalDays: number): PlanDayEntity[] {
  const count = totalDays === PLAN_DAYS_DEFAULT ? 2 : totalDays
  return Array.from({ length: count }, (_, index) => ({
    day_index: index + 1,
    calendar_date: addDays(DEFAULT_START_DATE, index),
    knowledge_scope: [...SCOPE_TEMPLATES[index % SCOPE_TEMPLATES.length]],
    status: 'not_started',
  }))
}

function toPlanDayPreview(entity: PlanDayEntity): PlanDayPreview {
  return {
    day_index: entity.day_index,
    calendar_date: entity.calendar_date,
    knowledge_scope: [...entity.knowledge_scope],
  }
}

function toDraftRead(entity: StudyPlanEntity): StudyPlanDraftRead {
  return {
    id: entity.id,
    status: 'draft',
    total_days: entity.total_days,
    daily_practice_count: entity.daily_practice_count,
    daily_exam_count: entity.daily_exam_count,
    plan_days: entity.plan_days.map(toPlanDayPreview),
  }
}

function toConfirmResponse(entity: StudyPlanEntity): StudyPlanConfirmResponse {
  return {
    id: entity.id,
    status: 'active',
    total_days: entity.total_days,
    daily_practice_count: entity.daily_practice_count,
    daily_exam_count: entity.daily_exam_count,
    started_at: entity.started_at ?? nowIso(),
  }
}

function toActiveSummary(entity: StudyPlanEntity): StudyPlanActive {
  return {
    id: entity.id,
    status: entity.status,
    job_title: entity.job_title,
    started_at: entity.started_at,
  }
}

function reconstructedActive(): StudyPlanActive {
  return {
    id: 10,
    status: 'active',
    job_title: DEFAULT_JOB_TITLE,
    started_at: '2026-08-31T06:00:00Z',
  }
}

function plansForLearner(learnerId: number): StudyPlanEntity[] {
  return [...plans.values()].filter((plan) => plan.learner_id === learnerId)
}

function draftForLearner(learnerId: number): StudyPlanEntity | undefined {
  return plansForLearner(learnerId).find((plan) => plan.status === 'draft')
}

function activeForLearner(learnerId: number): StudyPlanEntity | undefined {
  return plansForLearner(learnerId).find((plan) => plan.status === 'active')
}

function hasActiveConflict(learnerId: number): boolean {
  return Boolean(activeForLearner(learnerId)) || isMockSetupBlocked() || storedStatusFor(learnerId) === 'active'
}

function isQuantityOutOfRange(practice: number, exam: number): boolean {
  return (
    !Number.isInteger(practice) ||
    !Number.isInteger(exam) ||
    practice < PRACTICE_QUESTIONS_MIN ||
    practice > PRACTICE_QUESTIONS_MAX ||
    exam < EXAM_QUESTIONS_MIN ||
    exam > EXAM_QUESTIONS_MAX
  )
}

function isDaysOutOfRange(days: number): boolean {
  return !Number.isInteger(days) || days < PLAN_DAYS_MIN || days > PLAN_DAYS_MAX
}

export async function mockGetActiveStudyPlan(): Promise<ApiSuccessEnvelope<StudyPlanActive | null>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const active = activeForLearner(learnerId)
  if (active) {
    return successEnvelope(toActiveSummary(active))
  }
  if (isMockSetupBlocked() || storedStatusFor(learnerId) === 'active') {
    return successEnvelope(reconstructedActive())
  }
  return successEnvelope(null)
}

export async function mockCreateStudyPlanDraft(
  request: StudyPlanDraftCreateRequest,
): Promise<ApiSuccessEnvelope<StudyPlanDraftRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  if (hasActiveConflict(learnerId)) {
    throw new MockHttpError(409, 'CONFLICT', ACTIVE_CONFLICT)
  }

  const existing = draftForLearner(learnerId)
  if (existing) {
    return successEnvelope(toDraftRead(existing))
  }

  const resolved = ensureMockGoalForOrganize(learnerId, request.learning_goal_id)
  const includedCount = ensureIncludedKnowledgeItems(learnerId, resolved.goalId)
  if (includedCount < 1) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', NO_INCLUDED_ITEMS)
  }

  const jobTitle = getMockGoalJobTitle(resolved.goalId) ?? DEFAULT_JOB_TITLE
  const entity: StudyPlanEntity = {
    id: nextPlanId,
    learner_id: learnerId,
    learning_goal_id: resolved.goalId,
    job_title: jobTitle,
    status: 'draft',
    total_days: PLAN_DAYS_DEFAULT,
    daily_practice_count: PRACTICE_QUESTIONS_DEFAULT,
    daily_exam_count: EXAM_QUESTIONS_DEFAULT,
    started_at: null,
    plan_days: buildPlanDays(PLAN_DAYS_DEFAULT),
  }
  nextPlanId += 1
  plans.set(entity.id, entity)
  writeStoredStatus('draft', learnerId)
  return successEnvelope(toDraftRead(entity))
}

export async function mockGetStudyPlanDraft(): Promise<ApiSuccessEnvelope<StudyPlanDraftRead | null>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const draft = draftForLearner(learnerId)
  if (!draft) {
    return successEnvelope(null)
  }
  return successEnvelope(toDraftRead(draft))
}

export async function mockAdjustStudyPlanDraft(
  request: StudyPlanDraftUpdateRequest,
): Promise<ApiSuccessEnvelope<StudyPlanDraftRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const draft = draftForLearner(learnerId)
  if (!draft) {
    throw new MockHttpError(404, 'NOT_FOUND', '学习计划不存在')
  }

  if (isQuantityOutOfRange(request.daily_practice_count, request.daily_exam_count) || isDaysOutOfRange(request.total_days)) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', QUANTITY_OUT_OF_RANGE)
  }

  const daysChanged = request.total_days !== draft.total_days
  draft.total_days = request.total_days
  draft.daily_practice_count = request.daily_practice_count
  draft.daily_exam_count = request.daily_exam_count
  if (daysChanged) {
    draft.plan_days = buildPlanDays(request.total_days)
  }
  writeStoredStatus('draft', learnerId)
  return successEnvelope(toDraftRead(draft))
}

export async function mockConfirmStudyPlan(
  request: StudyPlanConfirmRequest,
): Promise<ApiSuccessEnvelope<StudyPlanConfirmResponse>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  if (activeForLearner(learnerId) || isMockSetupBlocked()) {
    throw new MockHttpError(409, 'CONFLICT', ACTIVE_CONFLICT)
  }

  const entity = plans.get(request.study_plan_id)
  if (!entity || entity.learner_id !== learnerId || entity.status !== 'draft') {
    throw new MockHttpError(404, 'NOT_FOUND', '学习计划不存在')
  }

  if (isQuantityOutOfRange(entity.daily_practice_count, entity.daily_exam_count)) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', QUANTITY_OUT_OF_RANGE)
  }

  entity.status = 'active'
  entity.started_at = '2026-08-31T06:00:00Z'
  entity.plan_days = entity.plan_days.map((day) => ({ ...day, status: 'not_started' }))
  setMockGoalStatus(entity.learning_goal_id, 'confirmed')
  writeStoredStatus('active', learnerId)
  resetMockDailyProgress()
  return successEnvelope(toConfirmResponse(entity))
}

function toAbandonPreview(planId: number): StudyPlanAbandonPreview {
  return {
    plan_id: planId,
    will_close_dates: ['2026-09-01', '2026-09-02'],
    will_keep_report_dates: ['2026-08-30'],
  }
}

function toAbandonResponse(planId: number, closedDaysCount: number): StudyPlanAbandonResponse {
  return {
    plan_id: planId,
    status: 'abandoned',
    closed_days_count: closedDaysCount,
  }
}

function resolveAbandonablePlan(
  learnerId: number,
  planId: number,
): StudyPlanEntity | 'reconstructed' {
  const entity = plans.get(planId)
  if (entity && entity.learner_id === learnerId) {
    if (entity.status === 'abandoned') {
      throw new MockHttpError(409, 'CONFLICT', '计划已放弃')
    }
    if (entity.status !== 'active') {
      throw new MockHttpError(404, 'NOT_FOUND', '学习计划不存在')
    }
    return entity
  }
  if (planId === 10) {
    if (readStoredStatus() === 'abandoned' && storedStatusFor(learnerId) === 'abandoned') {
      throw new MockHttpError(409, 'CONFLICT', '计划已放弃')
    }
    return 'reconstructed'
  }
  throw new MockHttpError(404, 'NOT_FOUND', '学习计划不存在')
}

export async function mockGetAbandonPreview(
  planId: number,
): Promise<ApiSuccessEnvelope<StudyPlanAbandonPreview>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const resolved = resolveAbandonablePlan(learnerId, planId)
  const id = resolved === 'reconstructed' ? 10 : resolved.id
  return successEnvelope(toAbandonPreview(id))
}

export async function mockAbandonStudyPlan(
  planId: number,
  request: StudyPlanAbandonRequest,
): Promise<ApiSuccessEnvelope<StudyPlanAbandonResponse>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  if (request.confirmed !== true) {
    throw new MockHttpError(409, 'CONFLICT', '未确认，计划未放弃')
  }

  const resolved = resolveAbandonablePlan(learnerId, planId)
  let closedDaysCount = 12

  if (resolved !== 'reconstructed') {
    resolved.status = 'abandoned'
    resolved.plan_days = resolved.plan_days.map((day) =>
      day.status === 'checked_in' ? day : { ...day, status: 'closed' },
    )
    closedDaysCount = resolved.plan_days.filter((day) => day.status === 'closed').length
  }

  setMockSetupBlocked(false)
  writeStoredStatus('abandoned', learnerId)
  const id = resolved === 'reconstructed' ? 10 : resolved.id
  return successEnvelope(toAbandonResponse(id, closedDaysCount))
}
