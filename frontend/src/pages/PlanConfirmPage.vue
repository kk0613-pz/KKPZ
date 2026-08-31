<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { getCurrentLearningGoal } from '@/services/learningGoals'
import {
  adjustStudyPlanDraft,
  confirmStudyPlan,
  createStudyPlanDraft,
  getStudyPlanDraft,
} from '@/services/studyPlans'
import { useAuthStore } from '@/stores/auth'
import { useSetupStore } from '@/stores/setup'
import type { PlanDayPreview } from '@/types/studyPlan'

const PRACTICE_MIN = 5
const PRACTICE_MAX = 20
const EXAM_MIN = 3
const EXAM_MAX = 10
const DAYS_MIN = 1
const DAYS_MAX = 90
const QUANTITY_HINT = '题量超出允许范围，不能确认'

const router = useRouter()
const auth = useAuthStore()
const setup = useSetupStore()

const planId = ref<number | null>(null)
const daysInput = ref('14')
const practiceInput = ref('8')
const examInput = ref('5')
const planDays = ref<PlanDayPreview[]>([])
const ready = ref(false)
const submitting = ref(false)
const loadError = ref('')

const practiceCount = computed(() => Number(practiceInput.value))
const examCount = computed(() => Number(examInput.value))
const daysCount = computed(() => Number(daysInput.value))

const quantityOutOfRange = computed(() => {
  const practice = practiceCount.value
  const exam = examCount.value
  return practice < PRACTICE_MIN || practice > PRACTICE_MAX || exam < EXAM_MIN || exam > EXAM_MAX
})

const confirmDisabled = computed(() => quantityOutOfRange.value || submitting.value || planId.value === null)

function formatCalendarDate(isoDate: string): string {
  const parts = isoDate.split('-').map(Number)
  const month = parts[1]
  const day = parts[2]
  return `${month} 月 ${day} 日`
}

function applyDraft(draft: {
  id: number
  total_days: number
  daily_practice_count: number
  daily_exam_count: number
  plan_days: PlanDayPreview[]
}): void {
  planId.value = draft.id
  daysInput.value = String(draft.total_days)
  practiceInput.value = String(draft.daily_practice_count)
  examInput.value = String(draft.daily_exam_count)
  planDays.value = draft.plan_days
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

async function resolveGoalId(): Promise<number> {
  if (setup.goalId) return setup.goalId
  const current = await getCurrentLearningGoal()
  if (current.goal?.id) {
    setup.setGoalId(current.goal.id)
    return current.goal.id
  }
  return 3
}

async function loadPage(): Promise<void> {
  loadError.value = ''
  ready.value = false
  try {
    const existing = await getStudyPlanDraft()
    if (existing) {
      applyDraft(existing)
      ready.value = true
      return
    }
    const goalId = await resolveGoalId()
    const created = await createStudyPlanDraft({ learning_goal_id: goalId })
    applyDraft(created)
    ready.value = true
  } catch (error) {
    loadError.value = getErrorMessage(error)
  }
}

async function persistAdjust(): Promise<void> {
  if (!ready.value || quantityOutOfRange.value || planId.value === null) return
  const days = daysCount.value
  if (!Number.isInteger(days) || days < DAYS_MIN || days > DAYS_MAX) return
  try {
    const updated = await adjustStudyPlanDraft({
      total_days: days,
      daily_practice_count: practiceCount.value,
      daily_exam_count: examCount.value,
    })
    planDays.value = updated.plan_days
    planId.value = updated.id
    loadError.value = ''
  } catch (error) {
    loadError.value = getErrorMessage(error)
  }
}

async function onConfirm(): Promise<void> {
  if (confirmDisabled.value || planId.value === null) return
  submitting.value = true
  loadError.value = ''
  try {
    await persistAdjust()
    await confirmStudyPlan({ study_plan_id: planId.value })
    await router.push('/today')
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

watch([daysInput, practiceInput, examInput], () => {
  void persistAdjust()
})
</script>

<template>
  <main class="wrap">
    <h1 style="font-size:20px;margin-bottom:16px">确认学习计划</h1>
    <div class="grid-2">
      <div class="card">
        <h2 style="font-size:16px;margin-bottom:12px">按日安排</h2>
        <div v-for="day in planDays" :key="day.day_index" class="item">
          <strong>第 {{ day.day_index }} 天 · {{ formatCalendarDate(day.calendar_date) }}</strong>
          <p class="hint">{{ day.knowledge_scope.join('、') }}</p>
        </div>
      </div>
      <div class="card">
        <label class="label">计划天数</label>
        <input id="days" v-model="daysInput" class="field" type="number" />
        <label class="label">每日练习题量（5～20）</label>
        <input id="pn" v-model="practiceInput" class="field" type="number" />
        <label class="label">每日考试题量（3～10）</label>
        <input id="en" v-model="examInput" class="field" type="number" />
        <p id="plan-err" class="err" :class="{ hidden: !quantityOutOfRange }">{{ QUANTITY_HINT }}</p>
        <div class="row-actions">
          <button
            id="go-plan"
            type="button"
            class="btn"
            :disabled="confirmDisabled"
            @click="onConfirm"
          >
            确认开始学习
          </button>
        </div>
        <p class="err" :class="{ hidden: !loadError }">{{ loadError }}</p>
      </div>
    </div>
  </main>
</template>
