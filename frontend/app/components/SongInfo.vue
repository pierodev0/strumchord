<script setup lang="ts">
const store = useSongStore()

function formatDuration(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}
</script>

<template>
  <div v-if="store.title" class="text-center">
    <h1 class="text-2xl font-bold text-gray-900">{{ store.title }}</h1>
    <p class="text-lg text-gray-500">{{ store.artist }}</p>
    <span class="inline-block mt-1 text-sm text-gray-400">{{ formatDuration(store.duration) }}</span>
  </div>
</template>
