import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  KnowledgeConfirmRequest,
  KnowledgeConfirmResponse,
  KnowledgeItemPatchRequest,
  KnowledgeItemRead,
  KnowledgeItemStatus,
  KnowledgeListResponse,
  KnowledgeOrganizeRequest,
  KnowledgeOrganizeResponse,
  KnowledgeOrganizeStatus,
  KnowledgeSourceType,
} from '@/types/knowledgeItem'
import { delay, MockHttpError, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import {
  ensureMockGoalForOrganize,
  listMockMaterials,
  setMockGoalStatus,
  setMockMaterialsStatus,
} from './setup'

export const MOCK_KNOWLEDGE_SCENARIO_KEY = 'mock-knowledge-scenario'

const ORGANIZE_MAX_RETRIES = 20
const ALL_FAILED_MESSAGE = '整理失败，请重试。尚未完成知识整理。'

interface KnowledgeItemEntity {
  id: number
  learner_id: number
  learning_goal_id: number
  source_type: KnowledgeSourceType
  title: string
  summary: string
  source_note: string | null
  status: KnowledgeItemStatus
  material_id: number | null
}

const items = new Map<number, KnowledgeItemEntity>()
const organizeStatusByGoal = new Map<number, KnowledgeOrganizeStatus>()
const industryOkByGoal = new Map<number, boolean>()
const retryCountByGoal = new Map<number, number>()

function readStoredScenario(): KnowledgeOrganizeStatus {
  const stored = localStorage.getItem(MOCK_KNOWLEDGE_SCENARIO_KEY)
  if (stored === 'all_failed' || stored === 'industry_failed' || stored === 'ready') {
    return stored
  }
  return 'ready'
}

export function setMockKnowledgeScenario(scenario: KnowledgeOrganizeStatus): void {
  if (scenario === 'ready') {
    localStorage.removeItem(MOCK_KNOWLEDGE_SCENARIO_KEY)
    return
  }
  localStorage.setItem(MOCK_KNOWLEDGE_SCENARIO_KEY, scenario)
}

export function applyMockKnowledgeQuery(failQuery?: unknown, industryQuery?: unknown): void {
  if (failQuery === '1') {
    setMockKnowledgeScenario('all_failed')
    return
  }
  if (industryQuery === '1') {
    setMockKnowledgeScenario('industry_failed')
    return
  }
  setMockKnowledgeScenario('ready')
}

function toKnowledgeItemRead(entity: KnowledgeItemEntity): KnowledgeItemRead {
  return {
    id: entity.id,
    source_type: entity.source_type,
    title: entity.title,
    summary: entity.summary,
    source_note: entity.source_note,
    status: entity.status,
    material_id: entity.material_id,
  }
}

function clearItemsForGoal(goalId: number): void {
  for (const [id, item] of items) {
    if (item.learning_goal_id === goalId) {
      items.delete(id)
    }
  }
}

function visibleItemsForGoal(goalId: number): KnowledgeItemRead[] {
  return [...items.values()]
    .filter((item) => item.learning_goal_id === goalId)
    .filter((item) => item.source_type !== 'industry' || Boolean(item.source_note))
    .map(toKnowledgeItemRead)
}

function putItem(entity: KnowledgeItemEntity): void {
  items.set(entity.id, entity)
}

function seedReadyItems(learnerId: number, goalId: number, materials: { id: number; material_type: string }[]): void {
  const documentMaterial = materials.find((item) => item.material_type === 'document')
  const bookMaterial = materials.find((item) => item.material_type === 'book')

  putItem({
    id: 21,
    learner_id: learnerId,
    learning_goal_id: goalId,
    source_type: 'document',
    title: '贷前调查要覆盖借款人、担保和用途三方面',
    summary: '来自对公客户经理岗位说明书.pdf',
    source_note: null,
    status: 'pending',
    material_id: documentMaterial?.id ?? null,
  })
  putItem({
    id: 22,
    learner_id: learnerId,
    learning_goal_id: goalId,
    source_type: 'book',
    title: '《商业银行风险管理》指出信用风险是对公业务的核心风险',
    summary: '这本书讲了什么：信用、市场、操作三类风险及管控框架。',
    source_note: '公开知识摘要，非原文',
    status: 'pending',
    material_id: bookMaterial?.id ?? null,
  })
  putItem({
    id: 23,
    learner_id: learnerId,
    learning_goal_id: goalId,
    source_type: 'industry',
    title: '2026 年对公房地产贷款集中度监管仍在收紧',
    summary: '监管政策检索摘要。',
    source_note: '监管政策检索摘要',
    status: 'pending',
    material_id: null,
  })
}

function seedIndustryFailedItems(
  learnerId: number,
  goalId: number,
  materials: { id: number; material_type: string }[],
): void {
  const documentMaterial = materials.find((item) => item.material_type === 'document')
  const bookMaterial = materials.find((item) => item.material_type === 'book')

  putItem({
    id: 21,
    learner_id: learnerId,
    learning_goal_id: goalId,
    source_type: 'document',
    title: '贷前调查要覆盖借款人、担保和用途三方面',
    summary: '来自对公客户经理岗位说明书.pdf',
    source_note: null,
    status: 'pending',
    material_id: documentMaterial?.id ?? null,
  })
  putItem({
    id: 22,
    learner_id: learnerId,
    learning_goal_id: goalId,
    source_type: 'book',
    title: '《商业银行风险管理》指出信用风险是对公业务的核心风险',
    summary: '这本书讲了什么：信用、市场、操作三类风险及管控框架。',
    source_note: '公开知识摘要，非原文',
    status: 'pending',
    material_id: bookMaterial?.id ?? null,
  })
}

function rebuildItems(learnerId: number, goalId: number, scenario: KnowledgeOrganizeStatus): void {
  clearItemsForGoal(goalId)
  const materials = listMockMaterials(goalId)
  if (scenario === 'all_failed') {
    return
  }
  if (scenario === 'industry_failed') {
    seedIndustryFailedItems(learnerId, goalId, materials)
    return
  }
  seedReadyItems(learnerId, goalId, materials)
}

function currentStatus(goalId: number): KnowledgeOrganizeStatus {
  return organizeStatusByGoal.get(goalId) ?? 'ready'
}

export function ensureIncludedKnowledgeItems(learnerId: number, goalId: number): number {
  const owned = [...items.values()].filter(
    (item) => item.learning_goal_id === goalId && item.learner_id === learnerId,
  )
  const included = owned.filter((item) => item.status === 'included')
  if (included.length > 0) return included.length
  if (owned.length > 0) return 0

  const resolved = ensureMockGoalForOrganize(learnerId, goalId)
  rebuildItems(learnerId, resolved.goalId, 'ready')
  let count = 0
  for (const item of items.values()) {
    if (item.learning_goal_id === resolved.goalId && item.learner_id === learnerId) {
      item.status = 'included'
      count += 1
    }
  }
  setMockGoalStatus(resolved.goalId, 'confirmed')
  return count
}

async function runOrganize(
  request: KnowledgeOrganizeRequest,
  fromRetry: boolean,
): Promise<ApiSuccessEnvelope<KnowledgeOrganizeResponse>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const resolved = ensureMockGoalForOrganize(learnerId, request.learning_goal_id)
  const goalId = resolved.goalId

  if (resolved.materials.length === 0) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请填写岗位目标并上传文档或填写书名')
  }

  if (fromRetry) {
    const used = (retryCountByGoal.get(goalId) ?? 0) + 1
    if (used > ORGANIZE_MAX_RETRIES) {
      throw new MockHttpError(409, 'CONFLICT', '重试次数已用尽')
    }
    retryCountByGoal.set(goalId, used)
    setMockKnowledgeScenario('ready')
  }

  const scenario = fromRetry ? 'ready' : readStoredScenario()
  const materialStatus = scenario === 'all_failed' ? 'failed' : 'organized'
  setMockMaterialsStatus(goalId, materialStatus)
  rebuildItems(learnerId, goalId, scenario)
  organizeStatusByGoal.set(goalId, scenario)
  industryOkByGoal.set(goalId, scenario === 'ready')

  const itemsDto = visibleItemsForGoal(goalId)
  const data: KnowledgeOrganizeResponse = {
    status: scenario,
    industry_channel_ok: scenario === 'ready',
    message: scenario === 'all_failed' ? ALL_FAILED_MESSAGE : null,
    materials: listMockMaterials(goalId),
    items: itemsDto,
  }
  return successEnvelope(data)
}

export async function mockOrganizeKnowledge(
  request: KnowledgeOrganizeRequest,
): Promise<ApiSuccessEnvelope<KnowledgeOrganizeResponse>> {
  return runOrganize(request, false)
}

export async function mockRetryOrganizeKnowledge(
  request: KnowledgeOrganizeRequest,
): Promise<ApiSuccessEnvelope<KnowledgeOrganizeResponse>> {
  return runOrganize(request, true)
}

export async function mockListKnowledgeItems(
  learningGoalId: number,
): Promise<ApiSuccessEnvelope<KnowledgeListResponse>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const resolved = ensureMockGoalForOrganize(learnerId, learningGoalId)
  const goalId = resolved.goalId
  const status = currentStatus(goalId)
  const data: KnowledgeListResponse = {
    status,
    industry_channel_ok: industryOkByGoal.get(goalId) ?? status === 'ready',
    items: visibleItemsForGoal(goalId),
  }
  return successEnvelope(data)
}

export async function mockPatchKnowledgeItem(
  itemId: number,
  request: KnowledgeItemPatchRequest,
): Promise<ApiSuccessEnvelope<KnowledgeItemRead>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const entity = items.get(itemId)
  if (!entity) {
    throw new MockHttpError(404, 'NOT_FOUND', '知识条目不存在')
  }
  if (entity.learner_id !== learnerId) {
    throw new MockHttpError(403, 'FORBIDDEN', '不能操作他人的知识条目')
  }
  if (request.status !== 'excluded' && request.status !== 'pending') {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请至少保留一条后再确认')
  }
  entity.status = request.status
  return successEnvelope(toKnowledgeItemRead(entity))
}

export async function mockConfirmKnowledgeItems(
  request: KnowledgeConfirmRequest,
): Promise<ApiSuccessEnvelope<KnowledgeConfirmResponse>> {
  await delay(80)
  const learnerId = requireMockLearnerId()
  const resolved = ensureMockGoalForOrganize(learnerId, request.learning_goal_id)
  const goalId = resolved.goalId
  const status = currentStatus(goalId)

  if (status === 'all_failed' || visibleItemsForGoal(goalId).length === 0) {
    throw new MockHttpError(409, 'CONFLICT', '请先重试，不能拆计划')
  }

  const includedIds = request.included_item_ids
  if (!includedIds.length) {
    throw new MockHttpError(400, 'VALIDATION_ERROR', '请至少保留一条后再确认')
  }

  const owned = [...items.values()].filter((item) => item.learning_goal_id === goalId)
  for (const id of includedIds) {
    const entity = items.get(id)
    if (!entity || entity.learning_goal_id !== goalId) {
      throw new MockHttpError(404, 'NOT_FOUND', '知识条目不存在')
    }
    if (entity.learner_id !== learnerId) {
      throw new MockHttpError(403, 'FORBIDDEN', '不能操作他人的知识条目')
    }
    if (entity.source_type === 'industry' && !entity.source_note) {
      throw new MockHttpError(400, 'VALIDATION_ERROR', '无来源的行业知识不能纳入')
    }
  }

  for (const entity of owned) {
    entity.status = includedIds.includes(entity.id) ? 'included' : 'excluded'
  }
  setMockGoalStatus(goalId, 'confirmed')

  const data: KnowledgeConfirmResponse = {
    included_count: includedIds.length,
    learning_goal_status: 'confirmed',
    can_generate_plan: true,
  }
  return successEnvelope(data)
}
