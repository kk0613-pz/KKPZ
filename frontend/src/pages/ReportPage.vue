<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import { getCheckinReportByDate, getTodayCheckinReport, retryTodayCheckinReport } from '@/services/checkinReports'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { useAuthStore } from '@/stores/auth'
import type { CheckinReportRead, ReportQuestionResult } from '@/types/checkinReport'

const HISTORY_ENTRY_DATE = '2026-08-30'
const ACCURACY_CAPTION = '考试 4 对 1 错'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const report = ref<CheckinReportRead | null>(null)
const loaded = ref(false)
const loadError = ref('')
const retrying = ref(false)

const isHistoryRoute = computed(() => route.name === 'report-date')
const badgeText = computed(() => (report.value?.is_historical ? '历史回看' : '今日已打卡'))
const backLabel = computed(() => (report.value?.is_historical ? '返回进度' : '返回今日'))
const titleText = computed(() => `打卡报告 · ${formatCalendarDate(report.value?.calendar_date)}`)
const accuracyText = computed(() => `${Math.round((report.value?.accuracy_rate ?? 0) * 100)}%`)
const streakText = computed(() => `${report.value?.streak_days ?? 0} 天`)
const checkinText = computed(() => (report.value?.is_checked_in ? '已打卡' : ''))
const results = computed(() => report.value?.question_results ?? [])
const weakPoints = computed(() => report.value?.weak_points ?? [])
const tomorrowPreview = computed(() => report.value?.tomorrow_preview ?? '')
const showHistoryEntry = computed(() => Boolean(report.value) && !report.value?.is_historical)

function routeDate(): string {
  const raw = route.params.date
  return Array.isArray(raw) ? (raw[0] ?? '') : String(raw ?? '')
}

function formatCalendarDate(iso: string | undefined): string {
  if (!iso) return ''
  const parts = iso.split('-')
  const month = Number(parts[1])
  const day = Number(parts[2])
  if (!month || !day) return ''
  return `${month} 月 ${day} 日`
}

function resultLine(item: ReportQuestionResult): string {
  return `第 ${item.order_index} 题\u3000${item.is_correct ? '正确' : '错误'}`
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
  report.value = null
  try {
    if (isHistoryRoute.value) {
      report.value = await getCheckinReportByDate(routeDate())
    } else {
      report.value = await getTodayCheckinReport()
    }
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loaded.value = true
  }
}

function onBack(): void {
  if (report.value?.is_historical) {
    void router.push('/progress')
    return
  }
  void router.push('/today')
}

async function onRetryReport(): Promise<void> {
  if (retrying.value) return
  retrying.value = true
  loadError.value = ''
  try {
    report.value = await retryTodayCheckinReport()
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    retrying.value = false
  }
}

onMounted(async () => {
  const ok = await ensureSession()
  if (!ok) return
  await loadPage()
})

watch(
  () => [route.name, route.params.date],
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
    <div v-if="loaded && !report && !isHistoryRoute" class="card" style="max-width:720px;margin:0 auto">
      <div class="banner bad">报告未生成，今日尚未打卡。</div>
      <p>试卷已提交，但打卡报告还没有生成成功，不能记为今日打卡。</p>
      <div class="row-actions">
        <button id="retry-r" type="button" class="btn" :disabled="retrying" @click="onRetryReport">
          重试生成报告
        </button>
      </div>
      <p class="err" :class="{ hidden: !loadError }">{{ loadError }}</p>
    </div>
    <p v-else-if="loaded && loadError && !report" class="err">{{ loadError }}</p>
    <div v-else-if="loaded && report" class="card">
      <span class="tag">{{ badgeText }}</span>
      <h1 style="font-size:20px;margin:12px 0 16px">{{ titleText }}</h1>
      <div class="grid-3">
        <div class="metric">
          <div class="cap">正确率</div>
          <div class="num">{{ accuracyText }}</div>
          <div class="cap">{{ ACCURACY_CAPTION }}</div>
        </div>
        <div class="metric">
          <div class="cap">连续天数</div>
          <div class="num">{{ streakText }}</div>
        </div>
        <div class="metric">
          <div class="cap">打卡</div>
          <div class="num">{{ checkinText }}</div>
        </div>
      </div>
      <h2 style="font-size:16px;margin:24px 0 12px">对错清单</h2>
      <div v-for="item in results" :key="item.question_id" class="item">{{ resultLine(item) }}</div>
      <h2 style="font-size:16px;margin:24px 0 12px">薄弱点</h2>
      <p v-for="point in weakPoints" :key="point">{{ point }}</p>
      <h2 style="font-size:16px;margin:24px 0 12px">明日预告</h2>
      <p>{{ tomorrowPreview }}</p>
      <div class="row-actions">
        <button id="back" type="button" class="ghost" @click="onBack">{{ backLabel }}</button>
      </div>
      <p v-if="showHistoryEntry" class="footer-note">
        <router-link id="open-r" :to="`/report/${HISTORY_ENTRY_DATE}`">打开该日报告</router-link>
      </p>
    </div>
  </main>
</template>
