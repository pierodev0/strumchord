import type { SongResult } from './mockData'

export interface DetectorOption {
  name: string
  available: boolean
  capabilities: string[]
}

export interface BeatResult {
  videoId: string
  title: string
  artist: string
  duration: number
  beatDetector: string
  beats: number[]
  downbeats: number[]
  bpm: number
  timeSignature: string
  beatsCount: number
  measuresCount: number
}

export async function getDetectors(): Promise<DetectorOption[]> {
  const res = await fetch('/api/detectors')
  if (!res.ok) return []
  return res.json()
}

export async function analyzeSong(url: string, detector?: string): Promise<SongResult> {
  const res = await fetch('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, detector: detector ?? 'librosa' }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Error del servidor' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  const data = await res.json()
  return {
    videoId: data.video_id,
    title: data.title,
    artist: data.artist,
    duration: data.duration,
    detector: data.detector,
    chords: data.chords,
  }
}

export async function analyzeSongBeats(url: string, beatDetector?: string): Promise<BeatResult> {
  const res = await fetch('/api/analyze/beats', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, beat_detector: beatDetector ?? 'librosa' }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Error del servidor' }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  const data = await res.json()
  return {
    videoId: data.video_id,
    title: data.title,
    artist: data.artist,
    duration: data.duration,
    beatDetector: data.beat_detector,
    beats: data.beats,
    downbeats: data.downbeats,
    bpm: data.bpm,
    timeSignature: data.time_signature,
    beatsCount: data.beats_count,
    measuresCount: data.measures_count,
  }
}
