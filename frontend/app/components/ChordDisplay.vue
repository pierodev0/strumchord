<script setup lang="ts">
import type { Chord } from '~/services/mockData'

const store = useSongStore()

const chordDisplayRef = ref<HTMLElement | null>(null)
const currentChord = ref<Chord | null>(null)
const beatActive = ref(false)
let beatTimer: ReturnType<typeof setTimeout> | null = null
let hasStarted = false

const activeIndex = computed(() => {
  return store.chords.findIndex(
    c => c.start <= store.currentTime && c.end > store.currentTime
  )
})

const chordProgress = computed(() => {
  if (!currentChord.value) return 0
  const chord = currentChord.value
  const elapsed = store.currentTime - chord.start
  const duration = chord.end - chord.start
  return duration > 0 ? Math.min(elapsed / duration, 1) : 0
})

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

watch(activeIndex, (idx) => {
  const chord = idx >= 0 ? store.chords[idx] : null
  currentChord.value = chord

  if (beatTimer) clearTimeout(beatTimer)
  beatActive.value = true
  beatTimer = setTimeout(() => { beatActive.value = false }, 200)

  const el = document.getElementById(`chord-${idx}`)
  el?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}, { immediate: true })

watch(() => store.currentTime, (t) => {
  if (t > 0 && !hasStarted) {
    hasStarted = true
    nextTick(() => {
      chordDisplayRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }
})
</script>

<template>
  <div v-if="store.chords.length" ref="chordDisplayRef" class="space-y-4">
    <div
      v-if="currentChord"
      class="text-center py-6 px-4 rounded-xl transition-all duration-200"
      :class="[
        beatActive
          ? 'bg-indigo-100 scale-[1.02]'
          : 'bg-gray-50'
      ]"
    >
      <p class="text-xs font-medium text-gray-400 uppercase tracking-widest mb-1">Now Playing</p>
      <p
        class="text-5xl font-bold font-mono transition-all duration-150"
        :class="[
          beatActive ? 'text-indigo-600 scale-110' : 'text-gray-900'
        ]"
      >
        {{ currentChord.chord }}
      </p>
      <div class="mt-3 max-w-xs mx-auto bg-gray-200 rounded-full h-2 overflow-hidden">
        <div
          class="h-full bg-indigo-500 rounded-full transition-all duration-100"
          :style="{ width: `${chordProgress * 100}%` }"
        />
      </div>
      <p class="mt-1 text-xs text-gray-400">
        {{ formatTime(currentChord.start) }} — {{ formatTime(currentChord.end) }}
      </p>
    </div>

    <div class="flex items-center gap-2 text-xs text-gray-400">
      <span>{{ formatTime(0) }}</span>
      <div class="flex-1 bg-gray-200 rounded-full h-1.5 overflow-hidden">
        <div
          class="h-full bg-indigo-400 rounded-full transition-all duration-200"
          :style="{ width: `${(store.currentTime / store.duration) * 100}%` }"
        />
      </div>
      <span>{{ formatTime(store.duration) }}</span>
    </div>

    <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2">
      <ChordItem
        v-for="(chord, i) in store.chords"
        :id="`chord-${i}`"
        :key="i"
        :chord="chord"
        :active="i === activeIndex"
        :progress="i === activeIndex ? chordProgress : 0"
        :label="`${formatTime(chord.start)} - ${formatTime(chord.end)}`"
      />
    </div>
  </div>
</template>
