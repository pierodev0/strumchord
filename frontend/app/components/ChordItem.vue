<script setup lang="ts">
import type { Chord } from '~/services/mockData'

defineProps<{
  chord: Chord
  active: boolean
  progress: number
  label: string
}>()
</script>

<template>
  <div
    :class="[
      'rounded-lg px-3 py-3 border text-center transition-all duration-150 relative overflow-hidden',
      active
        ? 'bg-indigo-600 border-indigo-600 text-white shadow-md scale-105'
        : 'bg-white border-gray-200 text-gray-800 hover:border-gray-300'
    ]"
  >
    <div
      v-if="active"
      class="absolute bottom-0 left-0 h-1 bg-indigo-300 transition-all duration-100"
      :style="{ width: `${progress * 100}%` }"
    />
    <p class="text-lg font-bold font-mono relative z-10">{{ chord.chord }}</p>
    <p class="text-xs mt-0.5 opacity-70 relative z-10">{{ label }}</p>
  </div>
</template>
