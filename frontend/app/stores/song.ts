import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Chord, SongResult } from '~/services/mockData'
import type { DetectorOption, BeatResult } from '~/services/api'

export type Status = 'idle' | 'loading' | 'success' | 'error'
export type ViewMode = 'horizontal' | 'vertical' | 'beatgrid'

export const useSongStore = defineStore('song', () => {
  const url = ref('')
  const status = ref<Status>('idle')
  const videoId = ref('')
  const title = ref('')
  const artist = ref('')
  const duration = ref(0)
  const chords = ref<Chord[]>([])
  const error = ref('')
  const currentTime = ref(0)
  const useMock = ref(false)
  const detector = ref('librosa')
  const availableDetectors = ref<DetectorOption[]>([])
  const viewMode = ref<ViewMode>('horizontal')

  const beats = ref<number[]>([])
  const downbeats = ref<number[]>([])
  const bpm = ref(0)
  const timeSignature = ref('4/4')
  const beatDetector = ref('librosa')

  function extractVideoId(raw: string): string | null {
    const patterns = [
      /(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/,
      /youtube\.com\/embed\/([a-zA-Z0-9_-]{11})/,
    ]
    for (const p of patterns) {
      const m = raw.match(p)
      if (m) return m[1]
    }
    return null
  }

  async function fetchDetectors() {
    const { getDetectors } = await import('~/services/api')
    try {
      availableDetectors.value = await getDetectors()
    } catch {
      availableDetectors.value = [{ name: 'librosa', available: true, capabilities: ['major', 'minor'] }]
    }
  }

  async function submitUrl(inputUrl: string) {
    url.value = inputUrl
    const vid = extractVideoId(inputUrl)
    if (!vid) {
      error.value = 'URL de YouTube inválida. Debe ser youtube.com/watch?v=... o youtu.be/...'
      status.value = 'error'
      return
    }

    status.value = 'loading'
    error.value = ''
    chords.value = []
    videoId.value = vid

    try {
      const { getMockResult } = await import('~/services/mockData')
      const { analyzeSong } = await import('~/services/api')
      let result: SongResult
      if (useMock.value) {
        result = await getMockResult(inputUrl)
      } else {
        result = await analyzeSong(inputUrl, detector.value)
      }
      videoId.value = result.videoId
      title.value = result.title
      artist.value = result.artist
      duration.value = result.duration
      chords.value = result.chords
      if (result.detector) detector.value = result.detector
      currentTime.value = 0
      status.value = 'success'

      analyzeBeats(inputUrl)
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Error inesperado'
      status.value = 'error'
    }
  }

  async function analyzeBeats(inputUrl: string) {
    try {
      const { analyzeSongBeats } = await import('~/services/api')
      if (useMock.value) {
        generateMockBeats()
        return
      }
      const result = await analyzeSongBeats(inputUrl, beatDetector.value)
      beats.value = result.beats
      downbeats.value = result.downbeats
      bpm.value = result.bpm
      timeSignature.value = result.timeSignature
      beatDetector.value = result.beatDetector
    } catch {
      beats.value = []
      downbeats.value = []
      bpm.value = 0
      timeSignature.value = '4/4'
    }
  }

  function generateMockBeats() {
    if (!duration.value) return
    const mockBpms: Record<string, number> = {
      'eVTXPUF4Oz4': 86,
      '1w7OgIMMRc4': 126,
      '6Ejga4kJUts': 115,
    }
    const estimatedBpm = mockBpms[videoId.value] || 120
    const interval = 60 / estimatedBpm
    const count = Math.floor(duration.value / interval)
    const generatedBeats: number[] = []
    for (let i = 0; i < count; i++) {
      generatedBeats.push(i * interval)
    }
    const generatedDownbeats = generatedBeats.filter((_, i) => i % 4 === 0)
    beats.value = generatedBeats
    downbeats.value = generatedDownbeats
    bpm.value = estimatedBpm
    timeSignature.value = '4/4'
    beatDetector.value = 'librosa'
  }

  function toggleView() {
    const modes: ViewMode[] = ['horizontal', 'vertical', 'beatgrid']
    const idx = modes.indexOf(viewMode.value)
    viewMode.value = modes[(idx + 1) % modes.length]
  }

  function setCurrentTime(t: number) {
    currentTime.value = t
  }

  function reset() {
    url.value = ''
    status.value = 'idle'
    videoId.value = ''
    title.value = ''
    artist.value = ''
    duration.value = 0
    chords.value = []
    error.value = ''
    currentTime.value = 0
    viewMode.value = 'horizontal'
    beats.value = []
    downbeats.value = []
    bpm.value = 0
    timeSignature.value = '4/4'
  }

  return {
    url, status, videoId, title, artist, duration, chords, error, currentTime, useMock,
    detector, availableDetectors, viewMode,
    beats, downbeats, bpm, timeSignature, beatDetector,
    submitUrl, analyzeBeats, setCurrentTime, toggleView, reset, extractVideoId, fetchDetectors,
  }
})
