import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  ExamAnswerItem,
  ExamCheckinStatus,
  ExamCreateRequest,
  ExamQuestionRead,
  ExamQuestionType,
  ExamRead,
  ExamReportStatus,
  ExamStatus,
  ExamSubmitRequest,
  ExamSubmitResult,
} from '@/types/exam'
import { delay, MockHttpError, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import {
  getMockCheckinProgress,
  getMockPracticeProgress,
  getMockTodaySnapshot,
  setMockCheckinProgress,
} from './planDays'

const SESSION_STORAGE_KEY = 'mock-exam-session'
const SCENE_STORAGE_KEY = 'mock-exam-scene'
const PRACTICE_INCOMPLETE = '请先完成今日练习'
const INCOMPLETE_ANSWERS = '请答完所有题目'
const EXAM_NOT_FOUND = '考试记录不存在'
const DEFAULT_EXAM_ID = 70
const DEFAULT_REPORT_ID = 80

export type ExamMockScene = 'default' | 'reportfail' | 'done'

interface QuestionOptionEntity {
  key: string
  text: string
}

interface ExamQuestionEntity {
  id: number
  order_index: number
  question_type: ExamQuestionType
  stem: string
  options: QuestionOptionEntity[]
  correct_answer: string[]
}

interface ExamAnswerEntity {
  answer: string[]
  is_correct: boolean
}

interface ExamEntity {
  id: number
  plan_day_id: number
  status: ExamStatus
  report_status: ExamReportStatus | 'pending'
  checkin_status: ExamCheckinStatus
  checkin_report_id: number | null
  answers: Record<number, ExamAnswerEntity>
}

interface ExamQueryFlags {
  fail?: unknown
  done?: unknown
}

const EXAM_QUESTIONS: ExamQuestionEntity[] = [
  {
    id: 901,
    order_index: 1,
    question_type: 'single_choice',
    stem: '信用风险主要指什么？',
    options: [
      { key: 'A', text: '借款人不能按时履约造成损失的风险' },
      { key: 'B', text: '利率波动风险' },
      { key: 'C', text: '操作人员舞弊风险' },
    ],
    correct_answer: ['A'],
  },
  {
    id: 902,
    order_index: 2,
    question_type: 'single_choice',
    stem: '贷款用途调查的目的是？',
    options: [
      { key: 'A', text: '确认资金用于约定经营用途' },
      { key: 'B', text: '提高利息收入' },
      { key: 'C', text: '缩短审批时间' },
    ],
    correct_answer: ['A'],
  },
]

function readScene(): ExamMockScene {
  const stored = localStorage.getItem(SCENE_STORAGE_KEY)
  if (stored === 'reportfail' || stored === 'done') return stored
  return 'default'
}

export function applyMockExamQuery(query: ExamQueryFlags): void {
  if (query.fail === '1') {
    localStorage.setItem(SCENE_STORAGE_KEY, 'reportfail')
    return
  }
  if (query.done === '1') {
    localStorage.setItem(SCENE_STORAGE_KEY, 'done')
    return
  }
  localStorage.removeItem(SCENE_STORAGE_KEY)
}

function readExam(): ExamEntity | null {
  const raw = localStorage.getItem(SESSION_STORAGE_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as ExamEntity
    if (!parsed?.id || !parsed.plan_day_id || !parsed.answers) return null
    return parsed
  } catch {
    return null
  }
}

function writeExam(exam: ExamEntity): void {
  localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(exam))
}

function sameKeys(left: string[], right: string[]): boolean {
  if (left.length !== right.length) return false
  const a = [...left].sort()
  const b = [...right].sort()
  return a.every((key, index) => key === b[index])
}

function toQuestionRead(
  question: ExamQuestionEntity,
  answer: ExamAnswerEntity | undefined,
): ExamQuestionRead {
  return {
    id: question.id,
    order_index: question.order_index,
    question_type: question.question_type,
    stem: question.stem,
    options: question.options.map((option) => ({ key: option.key, text: option.text })),
    user_answer: answer ? [...answer.answer] : null,
  }
}

function toExamRead(exam: ExamEntity): ExamRead {
  return {
    id: exam.id,
    plan_day_id: exam.plan_day_id,
    status: exam.status,
    total_questions: EXAM_QUESTIONS.length,
    questions: EXAM_QUESTIONS.map((question) =>
      toQuestionRead(question, exam.answers[question.id]),
    ),
  }
}

function toSubmitResult(exam: ExamEntity): ExamSubmitResult {
  return {
    exam_id: exam.id,
    status: 'submitted',
    report_status: exam.report_status === 'pending' ? 'generating' : exam.report_status,
    checkin_status: exam.checkin_status,
    checkin_report_id: exam.checkin_report_id,
  }
}

function seedAnswers(): Record<number, ExamAnswerEntity> {
  const answers: Record<number, ExamAnswerEntity> = {}
  for (const question of EXAM_QUESTIONS) {
    answers[question.id] = {
      answer: [...question.correct_answer],
      is_correct: true,
    }
  }
  return answers
}

function createExam(planDayId: number, scene: ExamMockScene): ExamEntity {
  if (scene === 'done') {
    return {
      id: DEFAULT_EXAM_ID,
      plan_day_id: planDayId,
      status: 'submitted',
      report_status: 'ready',
      checkin_status: 'checked_in',
      checkin_report_id: DEFAULT_REPORT_ID,
      answers: seedAnswers(),
    }
  }
  if (scene === 'reportfail') {
    return {
      id: DEFAULT_EXAM_ID,
      plan_day_id: planDayId,
      status: 'submitted',
      report_status: 'failed',
      checkin_status: 'not_checked_in',
      checkin_report_id: null,
      answers: seedAnswers(),
    }
  }
  return {
    id: DEFAULT_EXAM_ID,
    plan_day_id: planDayId,
    status: 'in_progress',
    report_status: 'pending',
    checkin_status: 'not_checked_in',
    checkin_report_id: null,
    answers: {},
  }
}

function canStartExam(): boolean {
  const scene = readScene()
  if (scene === 'done' || scene === 'reportfail') return true
  const today = getMockTodaySnapshot()
  if (today.can_start_exam) return true
  if (today.checkin_status === 'checked_in' || today.checkin_status === 'report_failed') return true
  if (getMockPracticeProgress() === 'completed' && today.question_status === 'ready') return true
  if (getMockCheckinProgress() === 'checked_in' || getMockCheckinProgress() === 'report_failed') {
    return true
  }
  return false
}

function resolvePlanDayId(requested?: number): number {
  const today = getMockTodaySnapshot()
  if (today.plan_day_id != null) {
    if (requested != null && requested !== today.plan_day_id) {
      throw new MockHttpError(409, 'CONFLICT', PRACTICE_INCOMPLETE)
    }
    return today.plan_day_id
  }
  if (readScene() === 'done' || readScene() === 'reportfail') {
    return requested ?? 101
  }
  throw new MockHttpError(409, 'CONFLICT', PRACTICE_INCOMPLETE)
}

function requireExam(examId: number): ExamEntity {
  const exam = readExam()
  if (!exam || exam.id !== examId) {
    throw new MockHttpError(404, 'NOT_FOUND', EXAM_NOT_FOUND)
  }
  return exam
}

export async function mockStartExam(
  request: ExamCreateRequest,
): Promise<ApiSuccessEnvelope<ExamRead>> {
  await delay(80)
  requireMockLearnerId()

  const existing = readExam()
  if (existing) {
    return successEnvelope(toExamRead(existing))
  }

  if (!canStartExam()) {
    throw new MockHttpError(409, 'CONFLICT', PRACTICE_INCOMPLETE)
  }
  const planDayId = resolvePlanDayId(request.plan_day_id)
  const exam = createExam(planDayId, readScene())
  writeExam(exam)
  if (exam.checkin_status === 'checked_in') {
    setMockCheckinProgress('checked_in')
  } else if (readScene() === 'reportfail') {
    setMockCheckinProgress('report_failed')
  }
  return successEnvelope(toExamRead(exam))
}

export async function mockGetTodayExam(): Promise<ApiSuccessEnvelope<ExamRead | null>> {
  await delay(80)
  requireMockLearnerId()

  const existing = readExam()
  if (existing) {
    return successEnvelope(toExamRead(existing))
  }

  const scene = readScene()
  if (scene === 'done' || scene === 'reportfail') {
    const planDayId = resolvePlanDayId()
    const exam = createExam(planDayId, scene)
    writeExam(exam)
    if (scene === 'done') setMockCheckinProgress('checked_in')
    if (scene === 'reportfail') setMockCheckinProgress('report_failed')
    return successEnvelope(toExamRead(exam))
  }

  return successEnvelope(null)
}

export async function mockSubmitExam(
  examId: number,
  request: ExamSubmitRequest,
): Promise<ApiSuccessEnvelope<ExamSubmitResult>> {
  await delay(80)
  requireMockLearnerId()
  const exam = requireExam(examId)
  const scene = readScene()

  if (exam.status === 'submitted' && exam.checkin_status === 'checked_in') {
    return successEnvelope(toSubmitResult(exam))
  }

  const items = request.answers ?? []
  const byQuestion = new Map<number, ExamAnswerItem>()
  for (const item of items) {
    byQuestion.set(item.question_id, item)
  }
  if (EXAM_QUESTIONS.some((question) => !byQuestion.get(question.id)?.answer?.length)) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', INCOMPLETE_ANSWERS)
  }

  const answers: Record<number, ExamAnswerEntity> = {}
  for (const question of EXAM_QUESTIONS) {
    const submitted = byQuestion.get(question.id)
    const answer = submitted ? [...submitted.answer] : []
    answers[question.id] = {
      answer,
      is_correct: sameKeys(answer, question.correct_answer),
    }
  }

  exam.answers = answers
  exam.status = 'submitted'

  if (scene === 'reportfail') {
    exam.report_status = 'failed'
    exam.checkin_status = 'not_checked_in'
    exam.checkin_report_id = null
    setMockCheckinProgress('report_failed')
  } else {
    exam.report_status = 'ready'
    exam.checkin_status = 'checked_in'
    exam.checkin_report_id = exam.checkin_report_id ?? DEFAULT_REPORT_ID
    setMockCheckinProgress('checked_in')
  }

  writeExam(exam)
  return successEnvelope(toSubmitResult(exam))
}
