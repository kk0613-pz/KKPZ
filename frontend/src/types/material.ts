export type MaterialType = 'document' | 'book'

export type MaterialStatus = 'submitted' | 'organizing' | 'organized' | 'failed'

export interface DocumentMaterialRead {
  id: number
  learning_goal_id: number
  material_type: 'document'
  filename: string
  status: MaterialStatus
  created_at: string
}

export interface BookMaterialCreateRequest {
  learning_goal_id: number
  book_title: string
}

export interface BookMaterialRead {
  id: number
  learning_goal_id: number
  material_type: 'book'
  filename: null
  book_title: string
  status: MaterialStatus
  created_at: string
}

export interface MaterialListItem {
  id: number
  learning_goal_id: number
  material_type: MaterialType
  filename: string | null
  book_title: string | null
  status: MaterialStatus
  created_at: string
}
