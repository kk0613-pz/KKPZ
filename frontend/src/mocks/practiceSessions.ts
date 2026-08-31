import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  PracticeAnswerResult,
  PracticeAnswerSubmitRequest,
  PracticeQuestionRead,
  PracticeQuestionType,
  PracticeSessionCreateRequest,
  PracticeSessionRead,
  PracticeSessionStatus,
} from '@/types/practiceSession'
import { delay, MockHttpError, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import {
  getMockTodaySnapshot,
  setMockPracticeProgress,
} from './planDays'

const SESSION_STORAGE_KEY = 'mock-practice-session'
const NOT_TODAY = '只能完成今天的练习'
const ALREADY_ANSWERED = '该题已提交'
const INCOMPLETE = '请先完成今日练习'
const CANNOT_START = '今日不能开始练习'
const DEFAULT_SESSION_ID = 50

interface QuestionOptionEntity {
  key: string
  text: string
}

interface PracticeQuestionEntity {
  id: number
  order_index: number
  question_type: PracticeQuestionType
  stem: string
  options: QuestionOptionEntity[]
  correct_answer: string[]
  explanation: string
}

interface PracticeAnswerEntity {
  answer: string[]
  is_correct: boolean
}

interface PracticeSessionEntity {
  id: number
  plan_day_id: number
  status: PracticeSessionStatus
  answers: Record<number, PracticeAnswerEntity>
}

const PRACTICE_QUESTIONS: PracticeQuestionEntity[] = [
  {
    id: 801,
    order_index: 1,
    question_type: 'single_choice',
    stem: '对公贷前调查通常需要覆盖哪些方面？',
    options: [
      { key: 'A', text: '借款人资信、担保与押品、贷款用途' },
      { key: 'B', text: '仅利率水平' },
      { key: 'C', text: '仅客户经理个人判断' },
    ],
    correct_answer: ['A'],
    explanation: '贷前调查覆盖借款人、担保和用途，不能只看利率。',
  },
  {
    id: 802,
    order_index: 2,
    question_type: 'single_choice',
    stem: '信用风险与市场风险的主要差别是什么？',
    options: [
      { key: 'A', text: '信用风险来自对手方履约，市场风险来自价格波动' },
      { key: 'B', text: '两者含义相同' },
      { key: 'C', text: '市场风险只存在于零售业务' },
    ],
    correct_answer: ['A'],
    explanation: '信用风险是履约失败，市场风险是市场价格变动。',
  },
]

function readSession(): PracticeSessionEntity | null {
  const raw = localStorage.getItem(SESSION_STORAGE_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as PracticeSessionEntity
    if (!parsed?.id || !parsed.plan_day_id || !parsed.answers) return null
    return parsed
  } catch {
    return null
  }
}

function writeSession(session: PracticeSessionEntity): void {
  localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(session))
  setMockPracticeProgress(session.status === 'completed' ? 'completed' : 'in_progress')
}

function sameKeys(left: string[], right: string[]): boolean {
  if (left.length !== right.length) return false
  const a = [...left].sort()
  const b = [...right].sort()
  return a.every((key, index) => key === b[index])
}

function toQuestionRead(
  question: PracticeQuestionEntity,
  answer: PracticeAnswerEntity | undefined,
): PracticeQuestionRead {
  return {
    id: question.id,
    order_index: question.order_index,
    question_type: question.question_type,
    stem: question.stem,
    options: question.options.map((option) => ({ key: option.key, text: option.text })),
    user_answer: answer ? [...answer.answer] : null,
    is_correct: answer ? answer.is_correct : null,
    explanation: answer ? question.explanation : null,
  }
}

function toSessionRead(session: PracticeSessionEntity): PracticeSessionRead {
  return {
    id: session.id,
    plan_day_id: session.plan_day_id,
    status: session.status,
    total_questions: PRACTICE_QUESTIONS.length,
    answered_count: Object.keys(session.answers).length,
    questions: PRACTICE_QUESTIONS.map((question) =>
      toQuestionRead(question, session.answers[question.id]),
    ),
  }
}

function toAnswerResult(
  session: PracticeSessionEntity,
  question: PracticeQuestionEntity,
  isCorrect: boolean,
): PracticeAnswerResult {
  return {
    question_id: question.id,
    is_correct: isCorrect,
    explanation: question.explanation,
    answered_count: Object.keys(session.answers).length,
    total_questions: PRACTICE_QUESTIONS.length,
    session_status: session.status,
  }
}

function requireSession(sessionId: number): PracticeSessionEntity {
  const session = readSession()
  if (!session || session.id !== sessionId) {
    throw new MockHttpError(404, 'NOT_FOUND', '练习记录不存在')
  }
  return session
}

export async function mockStartPracticeSession(
  request: PracticeSessionCreateRequest,
): Promise<ApiSuccessEnvelope<PracticeSessionRead>> {
  await delay(80)
  requireMockLearnerId()

  const existing = readSession()
  if (existing && existing.plan_day_id === request.plan_day_id) {
    return successEnvelope(toSessionRead(existing))
  }

  const today = getMockTodaySnapshot()
  if (today.plan_day_id == null || today.plan_day_id !== request.plan_day_id) {
    throw new MockHttpError(403, 'FORBIDDEN', NOT_TODAY)
  }
  if (today.question_status !== 'ready' || today.checkin_status === 'checked_in') {
    throw new MockHttpError(409, 'CONFLICT', CANNOT_START)
  }

  const session: PracticeSessionEntity = {
    id: DEFAULT_SESSION_ID,
    plan_day_id: request.plan_day_id,
    status: 'in_progress',
    answers: {},
  }
  writeSession(session)
  return successEnvelope(toSessionRead(session))
}

export async function mockGetTodayPracticeSession(): Promise<
  ApiSuccessEnvelope<PracticeSessionRead | null>
> {
  await delay(80)
  requireMockLearnerId()
  const session = readSession()
  return successEnvelope(session ? toSessionRead(session) : null)
}

export async function mockSubmitPracticeAnswer(
  sessionId: number,
  request: PracticeAnswerSubmitRequest,
): Promise<ApiSuccessEnvelope<PracticeAnswerResult>> {
  await delay(80)
  requireMockLearnerId()
  const session = requireSession(sessionId)
  const question = PRACTICE_QUESTIONS.find((item) => item.id === request.question_id)
  if (!question) {
    throw new MockHttpError(404, 'NOT_FOUND', '题目不存在')
  }
  if (!request.answer?.length) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请选择答案')
  }
  if (session.answers[question.id]) {
    throw new MockHttpError(409, 'CONFLICT', ALREADY_ANSWERED)
  }

  const isCorrect = sameKeys(request.answer, question.correct_answer)
  session.answers[question.id] = {
    answer: [...request.answer],
    is_correct: isCorrect,
  }
  if (Object.keys(session.answers).length >= PRACTICE_QUESTIONS.length) {
    session.status = 'completed'
  }
  writeSession(session)
  return successEnvelope(toAnswerResult(session, question, isCorrect))
}

export async function mockCompletePracticeSession(
  sessionId: number,
): Promise<ApiSuccessEnvelope<PracticeSessionRead>> {
  await delay(80)
  requireMockLearnerId()
  const session = requireSession(sessionId)
  if (session.status === 'completed') {
    return successEnvelope(toSessionRead(session))
  }
  if (Object.keys(session.answers).length < PRACTICE_QUESTIONS.length) {
    throw new MockHttpError(409, 'CONFLICT', INCOMPLETE)
  }
  session.status = 'completed'
  writeSession(session)
  return successEnvelope(toSessionRead(session))
}
