import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  LearningGoalCreateRequest,
  LearningGoalCurrentResponse,
  LearningGoalRead,
  LearningIntent,
} from '@/types/learningGoal'
import type {
  BookMaterialCreateRequest,
  BookMaterialRead,
  DocumentMaterialRead,
  MaterialListItem,
  MaterialStatus,
  MaterialType,
} from '@/types/material'
import { delay, MockHttpError, nowIso, successEnvelope } from './envelope'
import { peekMockLearnerId, requireMockLearnerId } from './learners'

const JOB_TITLE_MAX_LENGTH = 100
const DESIRED_OUTCOME_MAX_LENGTH = 500
const BOOK_TITLE_MAX_LENGTH = 200
const MAX_DOCUMENTS_PER_GOAL = 5
const MAX_BOOK_TITLES_PER_GOAL = 5
const DOC_MAX_SIZE_BYTES = 20 * 1024 * 1024
const DOC_ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt']

export const MOCK_SETUP_BLOCKED_KEY = 'mock-setup-blocked'
const MOCK_SETUP_BLOCKED_LEARNER_KEY = 'mock-setup-blocked-learner'
const SEED_LEARNER_ID = 1

interface LearningGoalEntity {
  id: number
  learner_id: number
  intent: LearningIntent
  job_title: string
  desired_outcome: string
  status: 'draft' | 'confirmed'
  created_at: string
}

interface MaterialEntity {
  id: number
  learner_id: number
  learning_goal_id: number
  material_type: MaterialType
  filename: string | null
  book_title: string | null
  status: MaterialStatus
  created_at: string
}

const goals = new Map<number, LearningGoalEntity>()
const materials = new Map<number, MaterialEntity>()
let nextGoalId = 3
let nextMaterialId = 7

export function setMockSetupBlocked(on: boolean): void {
  if (on) {
    localStorage.setItem(MOCK_SETUP_BLOCKED_KEY, '1')
    const learnerId = peekMockLearnerId()
    if (learnerId != null) {
      localStorage.setItem(MOCK_SETUP_BLOCKED_LEARNER_KEY, String(learnerId))
    }
    return
  }
  localStorage.removeItem(MOCK_SETUP_BLOCKED_KEY)
  localStorage.removeItem(MOCK_SETUP_BLOCKED_LEARNER_KEY)
}

export function isMockSetupBlocked(): boolean {
  if (localStorage.getItem(MOCK_SETUP_BLOCKED_KEY) !== '1') return false
  const learnerId = peekMockLearnerId()
  const owner = localStorage.getItem(MOCK_SETUP_BLOCKED_LEARNER_KEY)
  if (owner == null) return learnerId === SEED_LEARNER_ID
  return learnerId != null && String(learnerId) === owner
}

export function getMockGoalJobTitle(goalId: number): string | null {
  return goals.get(goalId)?.job_title ?? null
}

function toLearningGoalRead(entity: LearningGoalEntity): LearningGoalRead {
  return {
    id: entity.id,
    intent: entity.intent,
    job_title: entity.job_title,
    desired_outcome: entity.desired_outcome,
    status: entity.status,
    created_at: entity.created_at,
  }
}

function toDocumentMaterialRead(entity: MaterialEntity): DocumentMaterialRead {
  return {
    id: entity.id,
    learning_goal_id: entity.learning_goal_id,
    material_type: 'document',
    filename: entity.filename ?? '',
    status: entity.status,
    created_at: entity.created_at,
  }
}

function toBookMaterialRead(entity: MaterialEntity): BookMaterialRead {
  return {
    id: entity.id,
    learning_goal_id: entity.learning_goal_id,
    material_type: 'book',
    filename: null,
    book_title: entity.book_title ?? '',
    status: entity.status,
    created_at: entity.created_at,
  }
}

function toMaterialListItem(entity: MaterialEntity): MaterialListItem {
  return {
    id: entity.id,
    learning_goal_id: entity.learning_goal_id,
    material_type: entity.material_type,
    filename: entity.filename,
    book_title: entity.book_title,
    status: entity.status,
    created_at: entity.created_at,
  }
}

function latestGoalForLearner(learnerId: number): LearningGoalEntity | undefined {
  const owned = [...goals.values()].filter((goal) => goal.learner_id === learnerId)
  if (owned.length === 0) return undefined
  return owned[owned.length - 1]
}

function materialsForGoal(goalId: number): MaterialEntity[] {
  return [...materials.values()].filter((item) => item.learning_goal_id === goalId)
}

function fileExtension(filename: string): string {
  const index = filename.lastIndexOf('.')
  if (index < 0) return ''
  return filename.slice(index).toLowerCase()
}

export async function mockCreateLearningGoal(
  request: LearningGoalCreateRequest,
): Promise<ApiSuccessEnvelope<LearningGoalRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  if (isMockSetupBlocked()) {
    throw new MockHttpError(409, 'CONFLICT', '请先放弃当前计划')
  }

  const jobTitle = request.job_title.trim()
  const desiredOutcome = request.desired_outcome.trim()
  if (
    !jobTitle ||
    !desiredOutcome ||
    jobTitle.length > JOB_TITLE_MAX_LENGTH ||
    desiredOutcome.length > DESIRED_OUTCOME_MAX_LENGTH ||
    (request.intent !== 'on_job' && request.intent !== 'career_switch')
  ) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请填写岗位目标')
  }

  const entity: LearningGoalEntity = {
    id: nextGoalId,
    learner_id: learnerId,
    intent: request.intent,
    job_title: jobTitle,
    desired_outcome: desiredOutcome,
    status: 'draft',
    created_at: nowIso(),
  }
  nextGoalId += 1
  goals.set(entity.id, entity)

  return successEnvelope(toLearningGoalRead(entity))
}

export async function mockUploadDocument(
  learningGoalId: number,
  file: File,
): Promise<ApiSuccessEnvelope<DocumentMaterialRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  const goal = goals.get(learningGoalId)
  if (!goal || goal.learner_id !== learnerId) {
    throw new MockHttpError(404, 'NOT_FOUND', '学习目标不存在')
  }

  const extension = fileExtension(file.name)
  if (!DOC_ALLOWED_EXTENSIONS.includes(extension) || file.size > DOC_MAX_SIZE_BYTES) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '该文件不能用于整理')
  }

  const documentCount = materialsForGoal(learningGoalId).filter(
    (item) => item.material_type === 'document',
  ).length
  if (documentCount >= MAX_DOCUMENTS_PER_GOAL) {
    throw new MockHttpError(409, 'CONFLICT', '文档数量已达上限')
  }

  const entity: MaterialEntity = {
    id: nextMaterialId,
    learner_id: learnerId,
    learning_goal_id: learningGoalId,
    material_type: 'document',
    filename: file.name,
    book_title: null,
    status: 'submitted',
    created_at: nowIso(),
  }
  nextMaterialId += 1
  materials.set(entity.id, entity)

  return successEnvelope(toDocumentMaterialRead(entity))
}

export async function mockAddBookMaterial(
  request: BookMaterialCreateRequest,
): Promise<ApiSuccessEnvelope<BookMaterialRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()

  const goal = goals.get(request.learning_goal_id)
  if (!goal || goal.learner_id !== learnerId) {
    throw new MockHttpError(404, 'NOT_FOUND', '学习目标不存在')
  }

  const bookTitle = request.book_title.trim()
  if (!bookTitle || bookTitle.length > BOOK_TITLE_MAX_LENGTH) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请填写书名')
  }

  const bookCount = materialsForGoal(request.learning_goal_id).filter(
    (item) => item.material_type === 'book',
  ).length
  if (bookCount >= MAX_BOOK_TITLES_PER_GOAL) {
    throw new MockHttpError(409, 'CONFLICT', '书名数量已达上限')
  }

  const entity: MaterialEntity = {
    id: nextMaterialId,
    learner_id: learnerId,
    learning_goal_id: request.learning_goal_id,
    material_type: 'book',
    filename: null,
    book_title: bookTitle,
    status: 'submitted',
    created_at: nowIso(),
  }
  nextMaterialId += 1
  materials.set(entity.id, entity)

  return successEnvelope(toBookMaterialRead(entity))
}

export async function mockGetCurrentLearningGoal(): Promise<
  ApiSuccessEnvelope<LearningGoalCurrentResponse>
> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const goal = latestGoalForLearner(learnerId)
  const goalMaterials = goal ? materialsForGoal(goal.id) : []
  const hasMaterial = goalMaterials.length > 0
  const canStart =
    Boolean(goal) &&
    hasMaterial &&
    !isMockSetupBlocked()

  const data: LearningGoalCurrentResponse = {
    goal: goal ? toLearningGoalRead(goal) : null,
    materials: goalMaterials.map(toMaterialListItem),
    can_start_organize: canStart,
  }
  return successEnvelope(data)
}

function seedDefaultMaterials(learnerId: number, goalId: number): void {
  const documentEntity: MaterialEntity = {
    id: nextMaterialId,
    learner_id: learnerId,
    learning_goal_id: goalId,
    material_type: 'document',
    filename: '对公客户经理岗位说明书.pdf',
    book_title: null,
    status: 'submitted',
    created_at: nowIso(),
  }
  nextMaterialId += 1
  materials.set(documentEntity.id, documentEntity)

  const bookEntity: MaterialEntity = {
    id: nextMaterialId,
    learner_id: learnerId,
    learning_goal_id: goalId,
    material_type: 'book',
    filename: null,
    book_title: '商业银行风险管理',
    status: 'submitted',
    created_at: nowIso(),
  }
  nextMaterialId += 1
  materials.set(bookEntity.id, bookEntity)
}

export function ensureMockGoalForOrganize(
  learnerId: number,
  learningGoalId: number,
): { goalId: number; materials: MaterialListItem[] } {
  let goal = goals.get(learningGoalId)
  if (goal && goal.learner_id !== learnerId) {
    throw new MockHttpError(403, 'FORBIDDEN', '不能操作他人的知识条目')
  }

  if (!goal) {
    const latest = latestGoalForLearner(learnerId)
    if (latest) {
      goal = latest
    } else {
      goal = {
        id: learningGoalId,
        learner_id: learnerId,
        intent: 'on_job',
        job_title: '银行对公客户经理',
        desired_outcome: '能讲清贷前调查要点和近期对公信贷政策变化',
        status: 'draft',
        created_at: nowIso(),
      }
      goals.set(goal.id, goal)
      if (nextGoalId <= goal.id) nextGoalId = goal.id + 1
    }
  }

  let goalMaterials = materialsForGoal(goal.id)
  if (goalMaterials.length === 0) {
    seedDefaultMaterials(learnerId, goal.id)
    goalMaterials = materialsForGoal(goal.id)
  }

  return {
    goalId: goal.id,
    materials: goalMaterials.map(toMaterialListItem),
  }
}

export function listMockMaterials(goalId: number): MaterialListItem[] {
  return materialsForGoal(goalId).map(toMaterialListItem)
}

export function setMockMaterialsStatus(goalId: number, status: MaterialStatus): void {
  for (const item of materials.values()) {
    if (item.learning_goal_id === goalId) {
      item.status = status
    }
  }
}

export function setMockGoalStatus(goalId: number, status: 'draft' | 'confirmed'): void {
  const goal = goals.get(goalId)
  if (goal) {
    goal.status = status
  }
}
