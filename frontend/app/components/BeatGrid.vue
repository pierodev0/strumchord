<script setup lang="ts">
import type { Chord } from '~/services/mockData'

const store = useSongStore()

interface BeatCell {
  chord: string
  span: number
  startTime: number
  endTime: number
  beatIndex: number
}

interface Measure {
  number: number
  cells: BeatCell[]
  startTime: number
  endTime: number
}

const cellRefs = ref<Map<number, HTMLElement>>(new Map())
const scrollRef = ref<HTMLElement | null>(null)
const isHovered = ref(false)
let scrollRaf: number | null = null

function parseBeatsPerBar(ts: string): number {
  const map: Record<string, number> = { '2/4': 2, '3/4': 3, '4/4': 4, '6/8': 6 }
  return map[ts] || 4
}

const beatsPerBar = computed(() => parseBeatsPerBar(store.timeSignature))

function findChordAtTime(time: number, chords: Chord[]): string {
  for (const c of chords) {
    if (c.start <= time && c.end > time) return c.chord
  }
  if (chords.length > 0 && time >= chords[chords.length - 1].end) {
    return chords[chords.length - 1].chord
  }
  return '—'
}

const measures = computed<Measure[]>(() => {
  const bpb = beatsPerBar.value
  const result: Measure[] = []
  const beatCount = store.beats.length
  if (beatCount === 0) return []

  let m = 0
  for (let i = 0; i < beatCount; i += bpb) {
    const groupBeats = store.beats.slice(i, i + bpb)
    if (groupBeats.length === 0) break

    const groupChords = groupBeats.map((t) => findChordAtTime(t, store.chords))

    const cells: BeatCell[] = []
    for (let j = 0; j < groupBeats.length; j++) {
      const prev = cells[cells.length - 1]
      if (prev && prev.chord === groupChords[j]) {
        prev.span++
        prev.endTime = groupBeats[j]
      } else {
        cells.push({
          chord: groupChords[j],
          span: 1,
          startTime: groupBeats[j],
          endTime: groupBeats[j],
          beatIndex: i + j,
        })
      }
    }

    result.push({
      number: m + 1,
      cells,
      startTime: groupBeats[0],
      endTime: groupBeats[groupBeats.length - 1],
    })
    m++
  }
  return result
})

const currentBeatIndex = computed(() => {
  const t = store.currentTime
  for (let i = 0; i < store.beats.length; i++) {
    const next = store.beats[i + 1] ?? Infinity
    if (store.beats[i] <= t && t < next) return i
  }
  return -1
})

const currentMeasure = computed(() => {
  if (currentBeatIndex.value < 0) return -1
  return Math.floor(currentBeatIndex.value / beatsPerBar.value)
})

function scrollToActive() {
  if (!scrollRef.value || currentBeatIndex.value < 0) return
  for (const [beatIdx, el] of cellRefs.value) {
    if (beatIdx === currentBeatIndex.value) {
      const container = scrollRef.value
      const scrollLeft = el.offsetLeft - container.clientWidth / 2
      container.scrollLeft = Math.max(0, scrollLeft)
      break
    }
  }
}

watch(currentBeatIndex, () => {
  if (scrollRaf) cancelAnimationFrame(scrollRaf)
  scrollRaf = requestAnimationFrame(scrollToActive)
})

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, '0')}`
}

function beatLabel(beatIndex: number): string {
  return `${(beatIndex % beatsPerBar.value) + 1}`
}

function setCellRef(beatIndex: number, el: HTMLElement | null) {
  if (el) {
    cellRefs.value.set(beatIndex, el)
  }
}
</script>

<template>
  <div
    v-if="store.beats.length > 0"
    class="space-y-3"
  >
    <div class="flex items-center gap-3 text-xs text-gray-500">
      <div class="flex items-center gap-1.5">
        <span class="font-semibold text-indigo-600">{{ store.timeSignature }}</span>
        <span class="text-gray-300">|</span>
        <span class="font-mono">♩ = {{ store.bpm }}</span>
      </div>
      <div class="flex-1" />
      <span class="text-gray-400">
        {{ store.beats.length }} beats · {{ measures.length }} measures
      </span>
    </div>

    <div
      ref="scrollRef"
      class="overflow-x-auto rounded-lg border border-gray-200 bg-white select-none"
      :class="{ 'shadow-md': isHovered }"
      @mouseenter="isHovered = true"
      @mouseleave="isHovered = false"
    >
      <div class="inline-flex gap-0.5 p-2">
        <div
          v-for="(measure, mi) in measures"
          :key="mi"
          class="flex"
        >
          <div class="flex flex-col">
            <div
              class="grid auto-cols-fr gap-px"
              :style="{ gridTemplateColumns: `repeat(${measure.cells.length}, 1fr)` }"
            >
              <div
                v-for="(cell, ci) in measure.cells"
                :key="ci"
                :ref="(el: any) => setCellRef(cell.beatIndex, el as HTMLElement | null)"
                class="relative px-3 py-2.5 text-center font-mono font-bold text-sm rounded
                       transition-all duration-75 border cursor-default select-none"
                :class="[
                  cell.beatIndex === currentBeatIndex
                    ? 'bg-indigo-600 text-white z-10 border-indigo-500 ring-2 ring-indigo-300 scale-105'
                    : [
                        'bg-white text-gray-700 border-gray-200 hover:bg-gray-50 hover:border-gray-300',
                        mi === currentMeasure ? 'bg-gray-50/50' : ''
                      ]
                ]"
              >
                {{ cell.chord }}
                <div
                  class="text-[10px] font-normal mt-0.5"
                  :class="[
                    cell.beatIndex === currentBeatIndex ? 'text-indigo-200' : 'text-gray-400'
                  ]"
                >
                  {{ beatLabel(cell.beatIndex) }}
                </div>
              </div>
            </div>

            <div class="flex justify-between mt-1 px-1">
              <span class="text-[10px] text-gray-400 font-medium">{{ measure.number }}</span>
              <span class="text-[10px] text-gray-300">{{ formatTime(measure.startTime) }}</span>
            </div>
          </div>

          <div
            v-if="mi < measures.length - 1"
            class="w-px mx-1.5 self-stretch bg-gray-200 shrink-0"
          />
        </div>
      </div>

      <div
        class="relative h-1 bg-gray-100 mx-2 mb-2 rounded-full overflow-hidden"
      >
        <div
          class="h-full bg-indigo-400 rounded-full transition-all duration-200"
          :style="{ width: `${(store.currentTime / store.duration) * 100}%` }"
        />
      </div>
    </div>
  </div>

  <div
    v-else
    class="text-center py-8 text-gray-400 text-sm border border-dashed border-gray-300 rounded-lg"
  >
    <p class="mb-1">Beat data not available for this song</p>
    <p class="text-xs">Try switching to horizontal or vertical view</p>
  </div>
</template>
