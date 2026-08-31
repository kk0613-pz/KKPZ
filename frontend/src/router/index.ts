import { createRouter, createWebHistory } from 'vue-router'
import ExamPage from '@/pages/ExamPage.vue'
import KnowledgeConfirmPage from '@/pages/KnowledgeConfirmPage.vue'
import LoginPage from '@/pages/LoginPage.vue'
import PlanConfirmPage from '@/pages/PlanConfirmPage.vue'
import PracticePage from '@/pages/PracticePage.vue'
import ProgressPage from '@/pages/ProgressPage.vue'
import RegisterPage from '@/pages/RegisterPage.vue'
import ReportPage from '@/pages/ReportPage.vue'
import SetupPage from '@/pages/SetupPage.vue'
import TodayPage from '@/pages/TodayPage.vue'
import { useAuthStore } from '@/stores/auth'

const authMeta = { requiresAuth: true }

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/register',
    },
    {
      path: '/register',
      name: 'register',
      component: RegisterPage,
    },
    {
      path: '/login',
      name: 'login',
      component: LoginPage,
    },
    {
      path: '/setup',
      name: 'setup',
      component: SetupPage,
      meta: authMeta,
    },
    {
      path: '/knowledge',
      name: 'knowledge',
      component: KnowledgeConfirmPage,
      meta: authMeta,
    },
    {
      path: '/plan',
      name: 'plan',
      component: PlanConfirmPage,
      meta: authMeta,
    },
    {
      path: '/today',
      name: 'today',
      component: TodayPage,
      meta: authMeta,
    },
    {
      path: '/today/practice',
      name: 'today-practice',
      component: PracticePage,
      meta: authMeta,
    },
    {
      path: '/today/exam',
      name: 'today-exam',
      component: ExamPage,
      meta: authMeta,
    },
    {
      path: '/today/report',
      name: 'today-report',
      component: ReportPage,
      meta: authMeta,
    },
    {
      path: '/report/:date',
      name: 'report-date',
      component: ReportPage,
      meta: authMeta,
    },
    {
      path: '/progress',
      name: 'progress',
      component: ProgressPage,
      meta: authMeta,
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!to.meta.requiresAuth) {
    return true
  }
  if (!auth.token) {
    return { path: '/login', query: { guard: '1' } }
  }
  if (!auth.learner) {
    const ok = await auth.restoreSession()
    if (!ok) {
      return { path: '/login', query: { guard: '1' } }
    }
  }
  return true
})

export default router
