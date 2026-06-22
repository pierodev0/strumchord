<script setup lang="ts">
import type { Chord } from '~/services/mockData'

const PIXELS_PER_SECOND = 80

const store = useSongStore()

const chordDisplayRef = ref<HTMLElement | null>(null)
const scrollRef = ref<HTMLElement | null>(null)
const currentChord = ref<Chord | null>(null)
const beatActive = ref(false)
let beatTimer: ReturnType<typeof setTimeout> | null = null
let hasStarted = false
let scrollRaf: number | null = null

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

const totalWidth = computed(() => store.duration * PIXELS_PER_SECOND)

const playheadLeft = computed(() => store.currentTime * PIXELS_PER_SECOND)

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

function getChordWidth(chord: Chord): number {
  return (chord.end - chord.start) * PIXELS_PER_SECOND
}

function getChordLeft(chord: Chord): number {
  return chord.start * PIXELS_PER_SECOND
}

function scrollToPlayhead() {
  if (!scrollRef.value) return
  const container = scrollRef.value
  const target = playheadLeft.value - container.clientWidth / 2
  container.scrollLeft = Math.max(0, target)
}

watch(activeIndex, (idx) => {
  const chord = idx >= 0 ? store.chords[idx] : null
  currentChord.value = chord

  if (beatTimer) clearTimeout(beatTimer)
  beatActive.value = true
  beatTimer = setTimeout(() => { beatActive.value = false }, 200)
}, { immediate: true })

watch(playheadLeft, () => {
  if (store.currentTime <= 0) return
  if (scrollRaf) cancelAnimationFrame(scrollRaf)
  scrollRaf = requestAnimationFrame(scrollToPlayhead)
})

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
  <div v-if="store.chords.length" ref="chordDisplayRef" class="space-y-3">
    <div
      v-if="currentChord"
      class="text-center py-4 px-4 rounded-xl transition-all duration-200"
      :class="[
        beatActive
          ? 'bg-indigo-100 scale-[1.02]'
          : 'bg-gray-50'
      ]"
    >
      <p class="text-xs font-medium text-gray-400 uppercase tracking-widest mb-1">Now Playing</p>
      <p
        class="text-4xl font-bold font-mono transition-all duration-150"
        :class="[
          beatActive ? 'text-indigo-600 scale-110' : 'text-gray-900'
        ]"
      >
        {{ currentChord.chord }}
      </p>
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

    <div
      ref="scrollRef"
      class="overflow-x-auto rounded-lg border border-gray-200 bg-white relative select-none"
      style="scroll-behavior: smooth;"
    >
      <div
        class="relative flex h-14"
        :style="{ width: `${totalWidth}px` }"
      >
        <div
          v-for="(chord, i) in store.chords"
          :key="i"
          class="absolute top-0 h-full flex items-center justify-center border-r border-gray-100 text-sm font-bold font-mono transition-colors duration-150"
          :class="[
            i === activeIndex
              ? 'bg-indigo-600 text-white z-10'
              : 'bg-white text-gray-700 hover:bg-gray-50'
          ]"
          :style="{
            left: `${getChordLeft(chord)}px`,
            width: `${getChordWidth(chord)}px`,
          }"
        >
          {{ chord.chord }}
        </div>

        <div
          class="absolute top-0 bottom-0 w-0.5 bg-red-500 z-20 pointer-events-none transition-none"
          :style="{ left: `${playheadLeft}px` }"
        />
      </div>
    </div>

    <div class="flex items-center gap-2 text-xs text-gray-400">
      <span>{{ formatTime(Math.max(0, store.currentTime - 5)) }}</span>
      <span class="font-mono font-semibold text-indigo-600">{{ formatTime(store.currentTime) }}</span>
      <span>{{ formatTime(Math.min(store.duration, store.currentTime + 5)) }}</span>
    </div>
  </div>
</template>
