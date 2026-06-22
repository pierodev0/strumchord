<script setup lang="ts">
import type { DetectorOption } from '~/services/api'

const store = useSongStore()
const input = ref('')

const selectedDetector = computed({
  get: () => store.detector,
  set: (val: string) => { store.detector = val },
})

const detectorOptions = computed(() => {
  return store.availableDetectors
})

onMounted(() => {
  store.fetchDetectors()
})

function onSubmit() {
  if (!input.value.trim()) return
  const det = store.availableDetectors.find(d => d.name === store.detector)
  if (det && !det.available) {
    store.error = `Detector "${store.detector}" no está disponible en este sistema. Usá "librosa".`
    store.status = 'error'
    return
  }
  store.submitUrl(input.value.trim())
}

function detectorLabel(opt: DetectorOption): string {
  const caps = opt.capabilities?.join(', ') ?? ''
  return `${opt.name}${!opt.available ? ' (not available)' : ''}${caps ? ` — ${caps}` : ''}`
}
</script>

<template>
  <div class="w-full max-w-2xl mx-auto space-y-3">
    <form @submit.prevent="onSubmit" class="flex gap-2">
      <input
        v-model="input"
        type="text"
        placeholder="Paste a YouTube URL… e.g. https://youtube.com/watch?v=..."
        class="flex-1 px-4 py-3 rounded-lg border border-gray-300 bg-white text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-shadow"
        :disabled="store.status === 'loading'"
      />
      <button
        type="submit"
        class="px-6 py-3 bg-indigo-600 text-white font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors whitespace-nowrap"
        :disabled="!input.trim() || store.status === 'loading'"
      >
        <span v-if="store.status === 'loading'" class="flex items-center gap-2">
          <svg class="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
          </svg>
          Analyzing…
        </span>
        <span v-else>Analyze</span>
      </button>
    </form>

    <div class="flex items-center gap-2 text-sm text-gray-500">
      <span class="font-medium">Detector:</span>
      <select
        v-model="selectedDetector"
        class="px-3 py-1.5 rounded-lg border border-gray-300 bg-white text-gray-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 text-sm"
        :disabled="store.status === 'loading'"
      >
        <option
          v-for="opt in detectorOptions"
          :key="opt.name"
          :value="opt.name"
          :disabled="!opt.available"
        >
          {{ detectorLabel(opt) }}
        </option>
      </select>
    </div>
  </div>
</template>
