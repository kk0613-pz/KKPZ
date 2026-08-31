<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import { retryTodayCheckinReport } from '@/services/checkinReports'
import { applyExamScenarioQuery, getTodayExam, startExam, submitExam } from '@/services/exams'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { getTodayPlanDay } from '@/services/planDays'
import { useAuthStore } from '@/stores/auth'
import type { ExamQuestionRead, ExamRead } from '@/types/exam'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const exam = ref<ExamRead | null>(null)
const picked = ref<Record<number, string>>({})
const loaded = ref(false)
const submitting = ref(false)
const loadError = ref('')
const actionError = ref('')

const isFailView = computed(() => route.query.fail === '1')
const questions = computed(() => exam.value?.questions ?? [])
const allAnswered = computed(
  () =>
    questions.value.length > 0 &&
    questions.value.every((question) => Boolean(picked.value[question.id])),
)
const submitDisabled = computed(() => !allAnswered.value || submitting.value)

function applyExamQuery(): void {
  applyExamScenarioQuery({
    fail: route.query.fail,
    done: route.query.done,
  })
}

function hydratePicks(next: ExamRead): void {
  const nextPicks: Record<number, string> = {}
  for (const question of next.questions) {
    const key = question.user_answer?.[0]
    if (key) nextPicks[question.id] = key
  }
  picked.value = nextPicks
}

async function ensureSession(): Promise<boolean> {
  if (auth.learner) return true
  try {
    const currentLearner = await getCurrentLearner()
    if (auth.token) {
      auth.applySession(auth.token, currentLearner)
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
  actionError.value = ''
  applyExamQuery()
  if (isFailView.value) {
    exam.value = null
    loaded.value = true
    return
  }
  try {
    let next = await getTodayExam()
    if (!next) {
      const today = await getTodayPlanDay()
      next = await startExam({ plan_day_id: today.plan_day_id ?? 101 })
    }
    exam.value = next
    hydratePicks(next)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loaded.value = true
  }
}

function questionTitle(question: ExamQuestionRead): string {
  return `第 ${question.order_index} 题\u3000${question.stem}`
}

function onPick(question: ExamQuestionRead, key: string): void {
  if (submitting.value) return
  picked.value = { ...picked.value, [question.id]: key }
}

async function onSubmit(): Promise<void> {
  if (submitDisabled.value || !exam.value) return
  submitting.value = true
  actionError.value = ''
  try {
    const result = await submitExam(exam.value.id, {
      answers: exam.value.questions.map((question) => ({
        question_id: question.id,
        answer: [picked.value[question.id]],
      })),
    })
    if (result.report_status === 'failed' || result.checkin_status === 'not_checked_in') {
      await router.replace({ path: '/today/exam', query: { fail: '1' } })
      return
    }
    await router.push('/today/report')
  } catch (error) {
    actionError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

async function onRetryReport(): Promise<void> {
  if (submitting.value) return
  submitting.value = true
  actionError.value = ''
  try {
    await retryTodayCheckinReport()
    await router.push('/today/report')
  } catch (error) {
    actionError.value = getErrorMessage(error)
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
  () => [route.query.fail, route.query.done],
  async () => {
    if (!auth.learner && !auth.token) return
    loaded.value = false
    await loadPage()
  },
)
</script>

<template>
  <AppHeader />
  <main class="wrap">
    <p v-if="loaded && loadError && !exam && !isFailView" class="err">{{ loadError }}</p>
    <div v-else-if="loaded && isFailView" class="card" style="max-width:720px;margin:0 auto">
      <div class="banner bad">报告未生成，今日尚未打卡。</div>
      <p>试卷已提交，但打卡报告还没有生成成功，不能记为今日打卡。</p>
      <div class="row-actions">
        <button id="retry-r" type="button" class="btn" :disabled="submitting" @click="onRetryReport">
          重试生成报告
        </button>
      </div>
      <p class="err" :class="{ hidden: !actionError }">{{ actionError }}</p>
    </div>
    <div v-else-if="loaded && exam" class="card" style="max-width:720px;margin:0 auto">
      <p class="hint">考试 · 提交前看不到对错与解释</p>
      <div id="exam-box">
        <template v-for="question in questions" :key="question.id">
          <h2 style="font-size:16px;margin:16px 0 8px">{{ questionTitle(question) }}</h2>
          <button
            v-for="option in question.options"
            :key="option.key"
            type="button"
            class="opt"
            :class="{ 'is-on': picked[question.id] === option.key }"
            :data-q="question.order_index - 1"
            @click="onPick(question, option.key)"
          >
            {{ option.text }}
          </button>
        </template>
      </div>
      <div class="row-actions">
        <button
          id="submit-e"
          type="button"
          class="btn"
          :disabled="submitDisabled"
          @click="onSubmit"
        >
          提交试卷
        </button>
        <span id="exam-need" class="hint" :class="{ hidden: allAnswered }">请答完所有题目</span>
      </div>
      <p class="err" :class="{ hidden: !actionError }">{{ actionError }}</p>
    </div>
  </main>
</template>
