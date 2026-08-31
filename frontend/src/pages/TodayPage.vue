<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import AbandonPlanDialog from '@/components/AbandonPlanDialog.vue'
import { retryTodayCheckinReport } from '@/services/checkinReports'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import {
  applyTodayScenarioQuery,
  generateTodayQuestions,
  getTodayPlanDay,
  retryTodayQuestions,
} from '@/services/planDays'
import { getActiveStudyPlan } from '@/services/studyPlans'
import { useAuthStore } from '@/stores/auth'
import type { TodayPlanDayStatus } from '@/types/planDay'

type TodayViewMode =
  | 'empty'
  | 'ready'
  | 'loading'
  | 'genfail'
  | 'examoff'
  | 'exam'
  | 'done'
  | 'reportfail'
  | 'draft'

const TITLE_BY_MODE: Record<TodayViewMode, string> = {
  empty: '还没有学习计划',
  ready: '今日尚未练习',
  draft: '今日尚未练习',
  loading: '题目准备中',
  genfail: '出题失败',
  examoff: '今日尚未练习',
  exam: '请完成考试',
  done: '今日已打卡',
  reportfail: '报告未生成',
}

const MAIN_LABEL_BY_MODE: Record<Exclude<TodayViewMode, 'empty'>, string> = {
  ready: '开始今日练习',
  draft: '开始今日练习',
  loading: '开始今日练习',
  genfail: '重试出题',
  examoff: '继续练习',
  exam: '开始今日考试',
  done: '查看今日报告',
  reportfail: '重试生成报告',
}

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const status = ref<TodayPlanDayStatus | null>(null)
const loaded = ref(false)
const submitting = ref(false)
const loadError = ref('')
const abandonOpen = ref(false)
const abandonPlanId = ref(0)

function resolveMode(data: TodayPlanDayStatus): TodayViewMode {
  if (data.plan_status === 'no_plan') return 'empty'
  if (data.checkin_status === 'checked_in' || data.can_view_report) return 'done'
  if (data.checkin_status === 'report_failed' || data.can_retry_report) return 'reportfail'
  if (data.question_status === 'generating') return 'loading'
  if (data.question_status === 'failed' || data.can_retry_questions) return 'genfail'
  if (data.can_start_exam) return 'exam'
  if (data.practice_status === 'in_progress') return 'examoff'
  if (data.plan_status === 'not_started' && !data.can_start_practice) return 'draft'
  return 'ready'
}

const mode = computed<TodayViewMode>(() => (status.value ? resolveMode(status.value) : 'empty'))
const isEmpty = computed(() => mode.value === 'empty')
const pageTitle = computed(() => TITLE_BY_MODE[mode.value])
const mainLabel = computed(() => (mode.value === 'empty' ? '' : MAIN_LABEL_BY_MODE[mode.value]))
const mainDisabled = computed(() => {
  if (!status.value || submitting.value) return true
  if (mode.value === 'loading' || mode.value === 'draft') return true
  if (mode.value === 'ready' && !status.value.can_start_practice) return true
  return false
})
const showExamEntry = computed(
  () => mode.value === 'ready' || mode.value === 'examoff' || mode.value === 'draft',
)
const metricWarn = computed(() => mode.value !== 'done')
const jobTitle = computed(() => status.value?.job_title ?? '')
const knowledgePoints = computed(() => status.value?.knowledge_points ?? [])
const streakText = computed(() => `${status.value?.streak_days ?? 0} 天`)

function hasSceneQuery(): boolean {
  const query = route.query
  return (
    query.fail === '1' ||
    query.loading === '1' ||
    query.examoff === '1' ||
    query.exam === '1' ||
    query.done === '1' ||
    query.reportfail === '1' ||
    query.empty === '1' ||
    query.draft === '1'
  )
}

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

async function loadPage(): Promise<void> {
  loadError.value = ''
  applyTodayScenarioQuery({
    fail: route.query.fail,
    loading: route.query.loading,
    examoff: route.query.examoff,
    exam: route.query.exam,
    done: route.query.done,
    reportfail: route.query.reportfail,
    empty: route.query.empty,
    draft: route.query.draft,
  })
  try {
    status.value = await getTodayPlanDay()
    const current = status.value
    if (
      current.plan_day_id != null &&
      current.plan_status === 'checkinable' &&
      current.question_status === 'pending'
    ) {
      status.value = { ...current, question_status: 'generating' }
      try {
        await generateTodayQuestions()
      } finally {
        status.value = await getTodayPlanDay()
      }
    }
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loaded.value = true
  }
}

async function onMain(): Promise<void> {
  if (mainDisabled.value || submitting.value || !status.value) return
  if (mode.value === 'genfail') {
    submitting.value = true
    loadError.value = ''
    try {
      await retryTodayQuestions()
      if (hasSceneQuery()) {
        await router.replace({ path: '/today' })
        return
      }
      await loadPage()
    } catch (error) {
      loadError.value = getErrorMessage(error)
    } finally {
      submitting.value = false
    }
    return
  }
  if (mode.value === 'ready' || mode.value === 'examoff') {
    await router.push('/today/practice')
    return
  }
  if (mode.value === 'exam') {
    await router.push('/today/exam')
    return
  }
  if (mode.value === 'reportfail') {
    submitting.value = true
    loadError.value = ''
    try {
      await retryTodayCheckinReport()
      await router.push('/today/report')
    } catch (error) {
      loadError.value = getErrorMessage(error)
    } finally {
      submitting.value = false
    }
    return
  }
  if (mode.value === 'done') {
    await router.push('/today/report')
  }
}

async function onSetGoal(): Promise<void> {
  await router.push('/setup')
}

async function onAbandon(): Promise<void> {
  loadError.value = ''
  try {
    const active = await getActiveStudyPlan()
    abandonPlanId.value = active?.id ?? 10
    abandonOpen.value = true
  } catch (error) {
    loadError.value = getErrorMessage(error)
  }
}

function onAbandonCancel(): void {
  abandonOpen.value = false
}

function onAbandoned(): void {
  abandonOpen.value = false
  void router.push('/setup')
}

onMounted(async () => {
  const ok = await ensureSession()
  if (!ok) return
  await loadPage()
})

watch(
  () => [
    route.query.fail,
    route.query.loading,
    route.query.examoff,
    route.query.exam,
    route.query.done,
    route.query.reportfail,
    route.query.empty,
    route.query.draft,
  ],
  async () => {
    if (!auth.learner && !auth.token) return
    await loadPage()
  },
)
</script>

<template>
  <AppHeader />
  <main class="wrap">
    <p v-if="loaded && loadError && !status" class="err">{{ loadError }}</p>
    <div v-else-if="loaded && isEmpty" class="card">
      <h1 style="font-size:20px;margin-bottom:8px">还没有学习计划</h1>
      <p class="hint">设定岗位目标并导入资料后，才能开始每日打卡。</p>
      <div class="row-actions">
        <button id="set-goal" type="button" class="btn" @click="onSetGoal">设定学习目标</button>
      </div>
    </div>
    <div v-else-if="loaded" class="grid-2">
      <div class="card">
        <p class="hint">{{ jobTitle }}</p>
        <h1 style="font-size:20px;margin:8px 0 16px">{{ pageTitle }}</h1>
        <p v-if="mode === 'loading'" class="hint">题目还在生成，请稍候。</p>
        <p v-else-if="mode === 'genfail'" class="err">题目还没准备好，请重试。今日尚未打卡。</p>
        <p v-else-if="mode === 'reportfail'" class="err">报告未生成，今日尚未打卡。</p>
        <div class="row-actions">
          <button
            id="main-btn"
            type="button"
            class="btn"
            :disabled="mainDisabled"
            @click="onMain"
          >
            {{ mainLabel }}
          </button>
          <template v-if="showExamEntry">
            <button id="exam-btn" type="button" class="btn" disabled>开始今日考试</button>
            <span class="hint">请先完成今日练习</span>
          </template>
        </div>
        <p class="footer-note">
          <button id="ab" type="button" class="linkish" @click="onAbandon">放弃当前计划</button>
        </p>
        <p class="err" :class="{ hidden: !loadError }">{{ loadError }}</p>
      </div>
      <div>
        <div class="metric" :class="{ warn: metricWarn }">
          <div class="cap">连续打卡</div>
          <div class="num">{{ streakText }}</div>
        </div>
        <div class="card" style="margin-top:16px">
          <h2 style="font-size:16px;margin-bottom:12px">今日知识范围</h2>
          <p v-for="point in knowledgePoints" :key="point">{{ point }}</p>
        </div>
      </div>
    </div>
  </main>
  <AbandonPlanDialog
    :open="abandonOpen"
    :plan-id="abandonPlanId"
    @cancel="onAbandonCancel"
    @abandoned="onAbandoned"
  />
</template>
