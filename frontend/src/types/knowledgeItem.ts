import type { MaterialListItem } from './material'

export type KnowledgeSourceType = 'document' | 'book' | 'industry'

export type KnowledgeItemStatus = 'pending' | 'excluded' | 'included'

export type KnowledgeOrganizeStatus =
  | 'organizing'
  | 'partial_failed'
  | 'industry_failed'
  | 'all_failed'
  | 'ready'

export interface KnowledgeItemRead {
  id: number
  source_type: KnowledgeSourceType
  title: string
  summary: string
  source_note: string | null
  status: KnowledgeItemStatus
  material_id: number | null
}

export interface KnowledgeOrganizeRequest {
  learning_goal_id: number
}

export interface KnowledgeOrganizeResponse {
  status: KnowledgeOrganizeStatus
  industry_channel_ok: boolean
  message: string | null
  materials: MaterialListItem[]
  items: KnowledgeItemRead[]
}

export interface KnowledgeListResponse {
  status: KnowledgeOrganizeStatus
  industry_channel_ok: boolean
  items: KnowledgeItemRead[]
}

export interface KnowledgeItemPatchRequest {
  status: 'excluded' | 'pending'
}

export interface KnowledgeConfirmRequest {
  learning_goal_id: number
  included_item_ids: number[]
}

export interface KnowledgeConfirmResponse {
  included_count: number
  learning_goal_status: 'confirmed'
  can_generate_plan: boolean
}
