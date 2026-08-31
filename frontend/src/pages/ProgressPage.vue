<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AbandonPlanDialog from '@/components/AbandonPlanDialog.vue'
import AppHeader from '@/components/AppHeader.vue'
import {
  applyProgressScenarioQuery,
  getProgressCalendar,
} from '@/services/checkinRecords'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { useAuthStore } from '@/stores/auth'
import type { ProgressCalendarRead, ProgressDayRead, ProgressDisplayStatus } from '@/types/checkinRecord'

const STATUS_LABEL: Record<ProgressDisplayStatus, string> = {
  not_started: '未开始',
  checkinable: '可打卡',
  checked_in: '已打卡',
  missed: '已漏打',
  closed: '已关闭',
}

const STATUS_CLASS: Record<ProgressDisplayStatus, string> = {
  not_started: '',
  checkinable: 'today',
  checked_in: 'done',
  missed: 'miss',
  closed: 'closed',
}

const MONTH_TITLES = ['', '一月', '二月', '三月', '四月', '五月', '六月', '七月', '八月', '九月', '十月', '十一月', '十二月']

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const calendar = ref<ProgressCalendarRead | null>(null)
const selected = ref<ProgressDayRead | null>(null)
const loaded = ref(false)
const loadError = ref('')
const abandonOpen = ref(false)
const year = 2026
const month = 8

const closed = computed(() => calendar.value?.plan_status === 'abandoned')
const canAbandon = computed(() => Boolean(calendar.value?.can_abandon))
const planId = computed(() => calendar.value?.plan_id ?? 0)
const pageTitle = computed(() => `${MONTH_TITLES[month]}进度`)
const streakText = computed(() => `${calendar.value?.streak_days ?? 0} 天`)
const days = computed(() => calendar.value?.days ?? [])

function formatZhDate(iso: string): string {
  const parts = iso.split('-')
  const monthNum = Number(parts[1])
  const dayNum = Number(parts[2])
  if (!monthNum || !dayNum) return iso
  return `${monthNum} 月 ${dayNum} 日`
}

function dayNumber(iso: string): string {
  return String(Number(iso.split('-')[2]))
}

function dayCaption(day: ProgressDayRead): string {
  return STATUS_LABEL[day.display_status]
}

function dayClass(day: ProgressDayRead): string {
  return STATUS_CLASS[day.display_status]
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
  selected.value = null
  applyProgressScenarioQuery({ closed: route.query.closed })
  try {
    calendar.value = await getProgressCalendar(year, month)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loaded.value = true
  }
}

function onSelectDay(day: ProgressDayRead): void {
  selected.value = day
}

function onOpenReport(): void {
  if (!selected.value?.has_report) return
  void router.push(`/report/${selected.value.calendar_date}`)
}

function onGoToday(): void {
  void router.push('/today')
}

function onAbandon(): void {
  abandonOpen.value = true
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
  () => route.query.closed,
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
    <p v-if="loaded && loadError && !calendar" class="err">{{ loadError }}</p>
    <template v-else-if="loaded && calendar">
      <div v-if="closed" class="metric miss" style="margin-bottom:16px">
        <div class="cap">计划状态</div>
        <div class="num">已放弃</div>
        <div class="cap">历史报告仍可打开</div>
      </div>
      <div v-else class="metric" style="margin-bottom:16px">
        <div class="cap">连续打卡</div>
        <div class="num">{{ streakText }}</div>
        <div class="cap">因 8 月 29 日漏打中断</div>
      </div>
      <div class="card">
        <h1 style="font-size:20px;margin-bottom:16px">{{ pageTitle }}</h1>
        <div id="cal" class="grid-4">
          <button
            v-for="day in days"
            :key="day.calendar_date"
            type="button"
            class="day"
            :class="dayClass(day)"
            :data-day="dayNumber(day.calendar_date)"
            :data-cap="day.display_status === 'not_started' ? '' : dayCaption(day)"
            @click="onSelectDay(day)"
          >
            {{ dayNumber(day.calendar_date) }}
            <small>{{ dayCaption(day) }}</small>
          </button>
        </div>
        <div id="day-detail" class="card" style="margin-top:16px">
          <template v-if="!selected">
            <p v-if="closed">未完成日已关闭。已打卡日仍可查看报告。</p>
            <p v-else>点选日期查看状态。已漏打日不能补记，也没有补做练习。</p>
          </template>
          <template v-else-if="selected.display_status === 'checked_in'">
            <p>{{ formatZhDate(selected.calendar_date) }}已打卡。</p>
            <div class="row-actions">
              <button id="open-r" type="button" class="btn" @click="onOpenReport">打开该日报告</button>
            </div>
          </template>
          <template v-else-if="selected.display_status === 'missed'">
            <p>
              {{ formatZhDate(selected.calendar_date) }}未打卡，不能补记。没有打卡报告，也没有补打卡或补做练习。
            </p>
          </template>
          <template v-else-if="selected.display_status === 'closed'">
            <p>{{ formatZhDate(selected.calendar_date) }}已关闭，不能再练习或考试。</p>
          </template>
          <template v-else-if="selected.display_status === 'checkinable'">
            <p>今天可打卡。请到今日任务完成练习和考试。</p>
            <div class="row-actions">
              <button id="to-t" type="button" class="btn" @click="onGoToday">前往今日</button>
            </div>
          </template>
          <template v-else>
            <p>{{ formatZhDate(selected.calendar_date) }}尚未开始。</p>
          </template>
        </div>
        <p v-if="canAbandon" class="footer-note">
          <button id="ab2" type="button" class="linkish" @click="onAbandon">放弃当前计划</button>
        </p>
      </div>
    </template>
  </main>
  <AbandonPlanDialog
    :open="abandonOpen"
    :plan-id="planId"
    @cancel="onAbandonCancel"
    @abandoned="onAbandoned"
  />
</template>
