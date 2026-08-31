import type { ApiSuccessEnvelope } from '@/types/api'
import type { QuestionGenerationStatus, TodayPlanDayStatus } from '@/types/planDay'
import { delay, MockHttpError, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import { isMockSetupBlocked } from './setup'
import { getMockPlanStatus, isMockPlanPendingConfirm, setMockPlanStoredStatus } from './studyPlans'

export type TodayMockScene =
  | 'ready'
  | 'loading'
  | 'genfail'
  | 'examoff'
  | 'exam'
  | 'done'
  | 'reportfail'
  | 'empty'
  | 'draft'

export const MOCK_PRACTICE_STATUS_KEY = 'mock-practice-status'
export type MockPracticeProgress = 'not_started' | 'in_progress' | 'completed'

export const MOCK_CHECKIN_STATUS_KEY = 'mock-checkin-status'
export type MockCheckinProgress = 'not_checked_in' | 'checked_in' | 'report_failed'

const DEFAULT_DATE = '2026-08-31'
const DEFAULT_PLAN_DAY_ID = 101
const DEFAULT_JOB_TITLE = '银行对公客户经理'
const DEFAULT_KNOWLEDGE = ['贷前调查三要素', '信用风险与市场风险的区别']
const DEFAULT_STREAK = 3
const REQUIRED_PRACTICE = 8
const REQUIRED_EXAM = 5
const NO_TODAY_PLAN_DAY = '今日没有可出题的计划日'
const CHECKED_IN_CONFLICT = '已打卡日不能重新出题'

let overrideScene: TodayMockScene | null = null

interface TodayQueryFlags {
  fail?: unknown
  loading?: unknown
  examoff?: unknown
  exam?: unknown
  done?: unknown
  reportfail?: unknown
  empty?: unknown
  draft?: unknown
}

export function applyMockTodayQuery(query: TodayQueryFlags): void {
  if (query.fail === '1') {
    overrideScene = 'genfail'
    return
  }
  if (query.loading === '1') {
    overrideScene = 'loading'
    return
  }
  if (query.examoff === '1') {
    overrideScene = 'examoff'
    return
  }
  if (query.exam === '1') {
    overrideScene = 'exam'
    return
  }
  if (query.done === '1') {
    overrideScene = 'done'
    return
  }
  if (query.reportfail === '1') {
    overrideScene = 'reportfail'
    return
  }
  if (query.empty === '1') {
    overrideScene = 'empty'
    return
  }
  if (query.draft === '1') {
    setMockPlanStoredStatus('draft')
    overrideScene = 'draft'
    return
  }
  overrideScene = null
}

export function getMockPracticeProgress(): MockPracticeProgress {
  const stored = localStorage.getItem(MOCK_PRACTICE_STATUS_KEY)
  if (stored === 'in_progress' || stored === 'completed') return stored
  return 'not_started'
}

export function setMockPracticeProgress(status: MockPracticeProgress): void {
  if (status === 'not_started') {
    localStorage.removeItem(MOCK_PRACTICE_STATUS_KEY)
    return
  }
  localStorage.setItem(MOCK_PRACTICE_STATUS_KEY, status)
}

export function getMockCheckinProgress(): MockCheckinProgress {
  const stored = localStorage.getItem(MOCK_CHECKIN_STATUS_KEY)
  if (stored === 'checked_in' || stored === 'report_failed') return stored
  return 'not_checked_in'
}

export function setMockCheckinProgress(status: MockCheckinProgress): void {
  if (status === 'not_checked_in') {
    localStorage.removeItem(MOCK_CHECKIN_STATUS_KEY)
    return
  }
  localStorage.setItem(MOCK_CHECKIN_STATUS_KEY, status)
}

export function getMockTodaySnapshot(): TodayPlanDayStatus {
  return buildTodayStatus(resolveScene())
}

function hasActivePlan(): boolean {
  return getMockPlanStatus() === 'active' || isMockSetupBlocked()
}

function resolveScene(): TodayMockScene {
  if (overrideScene) return overrideScene
  if (isMockPlanPendingConfirm()) return 'draft'
  if (!hasActivePlan()) return 'empty'
  const checkin = getMockCheckinProgress()
  if (checkin === 'checked_in') return 'done'
  if (checkin === 'report_failed') return 'reportfail'
  const practice = getMockPracticeProgress()
  if (practice === 'completed') return 'exam'
  if (practice === 'in_progress') return 'examoff'
  return 'ready'
}

function toTodayStatus(fields: TodayPlanDayStatus): TodayPlanDayStatus {
  return {
    plan_day_id: fields.plan_day_id,
    calendar_date: fields.calendar_date,
    plan_status: fields.plan_status,
    question_status: fields.question_status,
    practice_status: fields.practice_status,
    exam_status: fields.exam_status,
    checkin_status: fields.checkin_status,
    streak_days: fields.streak_days,
    knowledge_points: [...fields.knowledge_points],
    job_title: fields.job_title,
    can_start_practice: fields.can_start_practice,
    can_start_exam: fields.can_start_exam,
    can_view_report: fields.can_view_report,
    can_retry_questions: fields.can_retry_questions,
    can_retry_report: fields.can_retry_report,
  }
}

function withPlanScope(overrides: Partial<TodayPlanDayStatus> & Pick<TodayPlanDayStatus, 'plan_status'>): TodayPlanDayStatus {
  return toTodayStatus({
    plan_day_id: overrides.plan_day_id === undefined ? DEFAULT_PLAN_DAY_ID : overrides.plan_day_id,
    calendar_date: DEFAULT_DATE,
    plan_status: overrides.plan_status,
    question_status: overrides.question_status ?? 'ready',
    practice_status: overrides.practice_status ?? 'not_started',
    exam_status: overrides.exam_status ?? 'locked',
    checkin_status: overrides.checkin_status ?? 'not_checked_in',
    streak_days: overrides.streak_days ?? DEFAULT_STREAK,
    knowledge_points: overrides.knowledge_points ?? [...DEFAULT_KNOWLEDGE],
    job_title: overrides.job_title ?? DEFAULT_JOB_TITLE,
    can_start_practice: overrides.can_start_practice ?? false,
    can_start_exam: overrides.can_start_exam ?? false,
    can_view_report: overrides.can_view_report ?? false,
    can_retry_questions: overrides.can_retry_questions ?? false,
    can_retry_report: overrides.can_retry_report ?? false,
  })
}

function buildTodayStatus(scene: TodayMockScene): TodayPlanDayStatus {
  if (scene === 'empty') {
    return toTodayStatus({
      plan_day_id: null,
      calendar_date: DEFAULT_DATE,
      plan_status: 'no_plan',
      question_status: null,
      practice_status: null,
      exam_status: null,
      checkin_status: null,
      streak_days: 0,
      knowledge_points: [],
      job_title: null,
      can_start_practice: false,
      can_start_exam: false,
      can_view_report: false,
      can_retry_questions: false,
      can_retry_report: false,
    })
  }

  if (scene === 'draft') {
    return withPlanScope({
      plan_day_id: null,
      plan_status: 'not_started',
      question_status: 'pending',
      can_start_practice: false,
      can_start_exam: false,
    })
  }

  if (scene === 'loading') {
    return withPlanScope({
      plan_status: 'checkinable',
      question_status: 'generating',
      can_start_practice: false,
    })
  }

  if (scene === 'genfail') {
    return withPlanScope({
      plan_status: 'checkinable',
      question_status: 'failed',
      can_start_practice: false,
      can_retry_questions: true,
    })
  }

  if (scene === 'examoff') {
    return withPlanScope({
      plan_status: 'checkinable',
      practice_status: 'in_progress',
      can_start_practice: true,
      can_start_exam: false,
    })
  }

  if (scene === 'exam') {
    return withPlanScope({
      plan_status: 'checkinable',
      practice_status: 'completed',
      exam_status: 'available',
      can_start_practice: false,
      can_start_exam: true,
    })
  }

  if (scene === 'done') {
    return withPlanScope({
      plan_status: 'checked_in',
      practice_status: 'completed',
      exam_status: 'submitted',
      checkin_status: 'checked_in',
      can_start_practice: false,
      can_view_report: true,
    })
  }

  if (scene === 'reportfail') {
    return withPlanScope({
      plan_status: 'checkinable',
      practice_status: 'completed',
      exam_status: 'submitted',
      checkin_status: 'report_failed',
      can_start_practice: false,
      can_retry_report: true,
    })
  }

  return withPlanScope({
    plan_status: 'checkinable',
    can_start_practice: true,
    can_start_exam: false,
  })
}

function toGenerationStatus(status: QuestionGenerationStatus['status']): QuestionGenerationStatus {
  const readyCount = status === 'ready' ? REQUIRED_PRACTICE : 0
  const examReady = status === 'ready' ? REQUIRED_EXAM : 0
  return {
    status,
    practice_ready_count: readyCount,
    exam_ready_count: examReady,
    required_practice_count: REQUIRED_PRACTICE,
    required_exam_count: REQUIRED_EXAM,
  }
}

export async function mockGetTodayPlanDay(): Promise<ApiSuccessEnvelope<TodayPlanDayStatus>> {
  await delay(80)
  requireMockLearnerId()
  return successEnvelope(buildTodayStatus(resolveScene()))
}

export async function mockGenerateTodayQuestions(): Promise<ApiSuccessEnvelope<QuestionGenerationStatus>> {
  await delay(80)
  requireMockLearnerId()
  const scene = resolveScene()
  if (scene === 'empty' || scene === 'draft') {
    throw new MockHttpError(404, 'NOT_FOUND', NO_TODAY_PLAN_DAY)
  }
  if (scene === 'done') {
    throw new MockHttpError(409, 'CONFLICT', CHECKED_IN_CONFLICT)
  }
  overrideScene = 'ready'
  return successEnvelope(toGenerationStatus('ready'))
}

export async function mockRetryTodayQuestions(): Promise<ApiSuccessEnvelope<QuestionGenerationStatus>> {
  await delay(80)
  requireMockLearnerId()
  const scene = resolveScene()
  if (scene === 'empty' || scene === 'draft') {
    throw new MockHttpError(404, 'NOT_FOUND', NO_TODAY_PLAN_DAY)
  }
  if (scene === 'done') {
    throw new MockHttpError(409, 'CONFLICT', CHECKED_IN_CONFLICT)
  }
  overrideScene = 'ready'
  return successEnvelope(toGenerationStatus('ready'))
}
