<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const auth = useAuthStore()

const todayOn = computed(() => route.path === '/today' || route.path.startsWith('/today/'))
const progressOn = computed(
  () => route.path === '/progress' || route.path.startsWith('/report/'),
)
</script>

<template>
  <header class="top">
    <div class="brand">学习打卡</div>
    <nav class="nav">
      <router-link id="nav-today" to="/today" :class="{ 'is-on': todayOn }">今日</router-link>
      <router-link id="nav-progress" to="/progress" :class="{ 'is-on': progressOn }">进度</router-link>
    </nav>
    <div class="who">{{ auth.displayName }}</div>
  </header>
</template>
