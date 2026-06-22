import type { SongResult } from './mockData'

export interface DetectorOption {
  name: string
  available: boolean
  capabilities: string[]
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
