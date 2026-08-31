<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { getCurrentLearningGoal } from '@/services/learningGoals'
import {
  applyKnowledgeScenarioQuery,
  confirmKnowledgeItems,
  listKnowledgeItems,
  organizeKnowledge,
  patchKnowledgeItem,
  retryOrganizeKnowledge,
} from '@/services/knowledgeItems'
import { useAuthStore } from '@/stores/auth'
import { useSetupStore } from '@/stores/setup'
import type { KnowledgeItemRead, KnowledgeOrganizeStatus } from '@/types/knowledgeItem'

const BANNER_READY = '请剔除不需要的条目后确认。书名结果为公开知识摘要，不是原文。'
const BANNER_FAIL = '整理失败，请重试。尚未完成知识整理。'
const BANNER_INDUSTRY = '行业知识未获取成功，仍可用左侧内容确认。'
const HINT_KEEP = '请至少保留一条后再确认'
const EMPTY_ITEMS = '暂无条目'
const EMPTY_INDUSTRY = '本列无来源条目，故不展示。'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const setup = useSetupStore()

const goalId = ref(3)
const status = ref<KnowledgeOrganizeStatus>('ready')
const industryChannelOk = ref(true)
const items = ref<KnowledgeItemRead[]>([])
const fullbookOpen = ref(false)
const submitting = ref(false)
const loadError = ref('')

const failAll = computed(() => status.value === 'all_failed')
const industryFailed = computed(
  () => !failAll.value && (status.value === 'industry_failed' || !industryChannelOk.value),
)
const documentItems = computed(() => items.value.filter((item) => item.source_type === 'document'))
const bookItems = computed(() => items.value.filter((item) => item.source_type === 'book'))
const industryItems = computed(() => items.value.filter((item) => item.source_type === 'industry'))
const keptItems = computed(() => items.value.filter((item) => item.status === 'pending'))
const confirmDisabled = computed(() => failAll.value || keptItems.value.length === 0 || submitting.value)
const bannerText = computed(() => {
  if (failAll.value) return BANNER_FAIL
  if (industryFailed.value) return BANNER_INDUSTRY
  return BANNER_READY
})
const bannerClass = computed(() => {
  if (failAll.value) return 'banner bad'
  if (industryFailed.value) return 'banner warn'
  return 'banner'
})
const keepHint = computed(() => (keptItems.value.length === 0 ? HINT_KEEP : ''))
const industryEmptyText = computed(() => (industryFailed.value ? EMPTY_INDUSTRY : EMPTY_ITEMS))

async function ensureSession(): Promise<boolean> {
  if (auth.learner) return true
  try {
    const current = await getCurrentLearner()
    if (auth.token) {
      auth.applySession(auth.token, current)
    }
    return true
  } catch {
    auth.clearSession()
    await router.replace({ path: '/login', query: { guard: '1' } })
    return false
  }
}

async function resolveGoalId(): Promise<number> {
  if (setup.goalId) return setup.goalId
  const current = await getCurrentLearningGoal()
  if (current.goal?.id) {
    setup.setGoalId(current.goal.id)
    return current.goal.id
  }
  return 3
}

function applyList(nextStatus: KnowledgeOrganizeStatus, nextIndustryOk: boolean, nextItems: KnowledgeItemRead[]): void {
  status.value = nextStatus
  industryChannelOk.value = nextIndustryOk
  items.value = nextItems
}

async function loadPage(): Promise<void> {
  loadError.value = ''
  applyKnowledgeScenarioQuery(route.query.fail, route.query.industry)
  try {
    goalId.value = await resolveGoalId()
    await organizeKnowledge({ learning_goal_id: goalId.value })
    const listed = await listKnowledgeItems(goalId.value)
    applyList(listed.status, listed.industry_channel_ok, listed.items)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  }
}

async function onToggle(item: KnowledgeItemRead): Promise<void> {
  const nextStatus = item.status === 'excluded' ? 'pending' : 'excluded'
  try {
    const updated = await patchKnowledgeItem(item.id, { status: nextStatus })
    items.value = items.value.map((row) => (row.id === updated.id ? updated : row))
  } catch (error) {
    loadError.value = getErrorMessage(error)
  }
}

async function onConfirm(): Promise<void> {
  if (confirmDisabled.value) return
  submitting.value = true
  loadError.value = ''
  try {
    await confirmKnowledgeItems({
      learning_goal_id: goalId.value,
      included_item_ids: keptItems.value.map((item) => item.id),
    })
    await router.push('/plan')
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

async function onRetry(): Promise<void> {
  submitting.value = true
  loadError.value = ''
  try {
    const organized = await retryOrganizeKnowledge({ learning_goal_id: goalId.value })
    applyList(organized.status, organized.industry_channel_ok, organized.items)
    if (route.query.fail === '1' || route.query.industry === '1') {
      await router.replace({ path: '/knowledge' })
      return
    }
    const listed = await listKnowledgeItems(goalId.value)
    applyList(listed.status, listed.industry_channel_ok, listed.items)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  const ok = await ensureSession()
  if (!ok) return
  await loadPage()
})

watch(
  () => [route.query.fail, route.query.industry],
  async () => {
    if (!auth.learner && !auth.token) return
    await loadPage()
  },
)
</script>

<template>
  <main class="wrap">
    <h1 style="font-size:20px;margin-bottom:16px">确认知识要点</h1>
    <div class="card">
      <div :class="bannerClass">{{ bannerText }}</div>
      <div class="grid-3">
        <div class="col">
          <h2>文档要点</h2>
          <p v-if="documentItems.length === 0" class="hint">{{ EMPTY_ITEMS }}</p>
          <div
            v-for="item in documentItems"
            :id="item.id === 21 ? 'd-item' : `d-item-${item.id}`"
            :key="item.id"
            class="item"
            :class="{ off: item.status === 'excluded' }"
          >
            <strong>{{ item.title }}</strong>
            <p class="hint">{{ item.summary }}</p>
            <button type="button" class="ghost" @click="onToggle(item)">剔除</button>
          </div>
        </div>
        <div class="col">
          <h2>书名核心观点</h2>
          <p v-if="bookItems.length === 0" class="hint">{{ EMPTY_ITEMS }}</p>
          <div
            v-for="item in bookItems"
            :id="item.id === 22 ? 'b-item' : `b-item-${item.id}`"
            :key="item.id"
            class="item"
            :class="{ off: item.status === 'excluded' }"
          >
            <strong>{{ item.title }}</strong>
            <span class="tag">{{ item.source_note }}</span>
            <p class="hint">{{ item.summary }}</p>
            <div class="row-actions">
              <button type="button" class="ghost" @click="onToggle(item)">剔除</button>
              <button id="fullbook" type="button" class="ghost" @click="fullbookOpen = true">查看全书</button>
            </div>
          </div>
        </div>
        <div class="col">
          <h2>行业知识</h2>
          <p v-if="industryItems.length === 0" class="hint">{{ industryEmptyText }}</p>
          <div
            v-for="item in industryItems"
            :id="item.id === 23 ? 'n-item' : `n-item-${item.id}`"
            :key="item.id"
            class="item"
            :class="{ off: item.status === 'excluded' }"
          >
            <strong>{{ item.title }}</strong>
            <p class="hint">来源：{{ item.source_note }}</p>
            <button type="button" class="ghost" @click="onToggle(item)">剔除</button>
          </div>
        </div>
      </div>
      <div class="row-actions">
        <button
          id="confirm-k"
          type="button"
          class="btn"
          :disabled="confirmDisabled"
          @click="onConfirm"
        >
          确认纳入，去拆计划
        </button>
        <template v-if="failAll">
          <button id="retry-k" type="button" class="ghost" :disabled="submitting" @click="onRetry">
            重试
          </button>
          <span class="hint">请先重试，不能拆计划</span>
        </template>
        <span v-else id="k-hint" class="hint">{{ keepHint }}</span>
      </div>
      <p class="err" :class="{ hidden: !loadError }">{{ loadError }}</p>
    </div>
  </main>
  <div v-if="fullbookOpen" id="modal" class="mask">
    <div class="card" style="max-width:420px">
      <h2 style="font-size:16px;margin-bottom:12px">不提供全书原文</h2>
      <p>书名通道只整理公开知识摘要与核心观点，不提供全书或大段原文。</p>
      <div class="row-actions">
        <button id="close-full" type="button" class="btn" @click="fullbookOpen = false">知道了</button>
      </div>
    </div>
  </div>
</template>
