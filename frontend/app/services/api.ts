import type { SongResult } from './mockData'

export async function analyzeSong(url: string): Promise<SongResult> {
  const res = await fetch('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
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
    chords: data.chords,
  }
}
