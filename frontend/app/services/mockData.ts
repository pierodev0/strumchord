export interface Chord {
  start: number
  end: number
  chord: string
}

export interface SongResult {
  videoId: string
  title: string
  artist: string
  duration: number
  detector?: string
  chords: Chord[]
}

const mockSongs: Record<string, SongResult> = {
  'https://www.youtube.com/watch?v=eVTXPUF4Oz4': {
    videoId: 'eVTXPUF4Oz4',
    title: 'In the End',
    artist: 'Linkin Park',
    duration: 216,
    chords: [
      { start: 0.0, end: 8.5, chord: 'Em' },
      { start: 8.5, end: 12.3, chord: 'C' },
      { start: 12.3, end: 16.7, chord: 'G' },
      { start: 16.7, end: 21.1, chord: 'D' },
      { start: 21.1, end: 24.8, chord: 'Em' },
      { start: 24.8, end: 28.4, chord: 'C' },
      { start: 28.4, end: 32.0, chord: 'G' },
      { start: 32.0, end: 35.6, chord: 'D' },
      { start: 35.6, end: 43.0, chord: 'Em' },
      { start: 43.0, end: 50.5, chord: 'C' },
      { start: 50.5, end: 58.0, chord: 'G' },
      { start: 58.0, end: 65.5, chord: 'D' },
      { start: 65.5, end: 73.0, chord: 'Em' },
      { start: 73.0, end: 80.5, chord: 'C' },
      { start: 80.5, end: 88.0, chord: 'G' },
      { start: 88.0, end: 95.5, chord: 'D' },
      { start: 95.5, end: 108.0, chord: 'Am' },
      { start: 108.0, end: 120.0, chord: 'C' },
      { start: 120.0, end: 132.0, chord: 'G' },
      { start: 132.0, end: 144.0, chord: 'D' },
      { start: 144.0, end: 156.0, chord: 'Am' },
      { start: 156.0, end: 168.0, chord: 'C' },
      { start: 168.0, end: 180.0, chord: 'G' },
      { start: 180.0, end: 192.0, chord: 'D' },
      { start: 192.0, end: 204.0, chord: 'Em' },
      { start: 204.0, end: 216.0, chord: 'C' },
    ],
  },
  'https://www.youtube.com/watch?v=1w7OgIMMRc4': {
    videoId: '1w7OgIMMRc4',
    title: "Sweet Child O' Mine",
    artist: "Guns N' Roses",
    duration: 356,
    chords: [
      { start: 0.0, end: 48.0, chord: 'D' },
      { start: 48.0, end: 56.0, chord: 'C' },
      { start: 56.0, end: 64.0, chord: 'G' },
      { start: 64.0, end: 72.0, chord: 'D' },
      { start: 72.0, end: 88.0, chord: 'C' },
      { start: 88.0, end: 104.0, chord: 'G' },
      { start: 104.0, end: 112.0, chord: 'D' },
      { start: 112.0, end: 120.0, chord: 'C' },
      { start: 120.0, end: 128.0, chord: 'G' },
      { start: 128.0, end: 144.0, chord: 'D' },
      { start: 144.0, end: 160.0, chord: 'C' },
      { start: 160.0, end: 176.0, chord: 'G' },
      { start: 176.0, end: 192.0, chord: 'D' },
      { start: 192.0, end: 208.0, chord: 'C' },
      { start: 208.0, end: 224.0, chord: 'G' },
      { start: 224.0, end: 240.0, chord: 'D' },
      { start: 240.0, end: 256.0, chord: 'C' },
      { start: 256.0, end: 272.0, chord: 'G' },
      { start: 272.0, end: 288.0, chord: 'D' },
      { start: 288.0, end: 304.0, chord: 'C' },
      { start: 304.0, end: 320.0, chord: 'G' },
      { start: 320.0, end: 336.0, chord: 'D' },
      { start: 336.0, end: 356.0, chord: 'C' },
    ],
  },
  'https://www.youtube.com/watch?v=6Ejga4kJUts': {
    videoId: '6Ejga4kJUts',
    title: 'Smoke on the Water',
    artist: 'Deep Purple',
    duration: 300,
    chords: [
      { start: 0.0, end: 12.0, chord: 'G' },
      { start: 12.0, end: 24.0, chord: 'B' },
      { start: 24.0, end: 36.0, chord: 'C' },
      { start: 36.0, end: 48.0, chord: 'G' },
      { start: 48.0, end: 60.0, chord: 'B' },
      { start: 60.0, end: 72.0, chord: 'C' },
      { start: 72.0, end: 84.0, chord: 'G' },
      { start: 84.0, end: 96.0, chord: 'B' },
      { start: 96.0, end: 108.0, chord: 'C' },
      { start: 108.0, end: 120.0, chord: 'G' },
      { start: 120.0, end: 132.0, chord: 'B' },
      { start: 132.0, end: 144.0, chord: 'C' },
      { start: 144.0, end: 156.0, chord: 'G' },
      { start: 156.0, end: 168.0, chord: 'B' },
      { start: 168.0, end: 180.0, chord: 'C' },
      { start: 180.0, end: 192.0, chord: 'G' },
      { start: 192.0, end: 204.0, chord: 'B' },
      { start: 204.0, end: 216.0, chord: 'C' },
      { start: 216.0, end: 228.0, chord: 'G' },
      { start: 228.0, end: 240.0, chord: 'B' },
      { start: 240.0, end: 252.0, chord: 'C' },
      { start: 252.0, end: 264.0, chord: 'G' },
      { start: 264.0, end: 276.0, chord: 'B' },
      { start: 276.0, end: 288.0, chord: 'C' },
      { start: 288.0, end: 300.0, chord: 'G' },
    ],
  },
}

export function getMockResult(url: string): Promise<SongResult> {
  const result = mockSongs[url]
  if (!result) {
    return Promise.reject(new Error('URL de YouTube no reconocida. Prueba con "In the End", "Sweet Child O\' Mine" o "Smoke on the Water".'))
  }
  return new Promise((resolve) => {
    setTimeout(() => resolve(structuredClone({ ...result, detector: 'librosa' })), 2000 + Math.random() * 2000)
  })
}
