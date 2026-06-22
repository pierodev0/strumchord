import { ref, onBeforeUnmount } from 'vue'
import { useSongStore } from '~/stores/song'

let apiLoaded = false
let loadCallbacks: Array<() => void> = []

function loadYouTubeAPI() {
  if (apiLoaded) {
    loadCallbacks.forEach(cb => cb())
    loadCallbacks = []
    return
  }
  const tag = document.createElement('script')
  tag.src = 'https://www.youtube.com/iframe_api'
  tag.async = true
  document.head.appendChild(tag)
  ;(window as any).onYouTubeIframeAPIReady = () => {
    apiLoaded = true
    loadCallbacks.forEach(cb => cb())
    loadCallbacks = []
  }
}

function onAPIReady(cb: () => void) {
  if (apiLoaded) {
    cb()
  } else {
    loadCallbacks.push(cb)
  }
}

export function useYouTube() {
  const store = useSongStore()
  const playerReady = ref(false)
  let player: YT.Player | null = null
  let pollInterval: ReturnType<typeof setInterval> | null = null
  let currentVideoId = ''

  function createPlayer() {
    if (!store.videoId || store.videoId === currentVideoId) return
    currentVideoId = store.videoId
    playerReady.value = false

    if (player && typeof player.destroy === 'function') {
      player.destroy()
      player = null
    }

    loadYouTubeAPI()
    onAPIReady(() => {
      player = new YT.Player('youtube-player', {
        videoId: store.videoId,
        height: '100%',
        width: '100%',
        playerVars: { autoplay: 1, mute: 1, rel: 0 },
        events: {
          onReady: () => { playerReady.value = true },
          onStateChange: (e: YT.OnStateChangeEvent) => {
            if (e.data === YT.PlayerState.PLAYING) startPolling()
            else if (e.data !== YT.PlayerState.BUFFERING) stopPolling()
          },
        },
      })
    })
  }

  function startPolling() {
    stopPolling()
    pollInterval = setInterval(() => {
      if (player && typeof player.getCurrentTime === 'function') {
        store.setCurrentTime(player.getCurrentTime())
      }
    }, 200)
  }

  function stopPolling() {
    if (pollInterval) {
      clearInterval(pollInterval)
      pollInterval = null
    }
  }

  function destroyPlayer() {
    stopPolling()
    if (player && typeof player.destroy === 'function') {
      player.destroy()
      player = null
    }
    playerReady.value = false
    currentVideoId = ''
  }

  onBeforeUnmount(destroyPlayer)

  return { playerReady, createPlayer, destroyPlayer }
}
