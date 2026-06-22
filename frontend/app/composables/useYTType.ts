export {}

declare global {
  namespace YT {
    class Player {
      constructor(elementId: string, options: PlayerOptions)
      getCurrentTime(): number
      playVideo(): void
      pauseVideo(): void
      destroy(): void
    }

    interface PlayerOptions {
      videoId: string
      height?: string | number
      width?: string | number
      playerVars?: PlayerVars
      events?: Events
    }

    interface PlayerVars { autoplay?: 0 | 1; rel?: 0 | 1 }

    interface Events {
      onReady?: (event: { target: Player }) => void
      onStateChange?: (event: OnStateChangeEvent) => void
    }

    interface OnStateChangeEvent { data: number }

    enum PlayerState {
      UNSTARTED = -1,
      ENDED = 0,
      PLAYING = 1,
      PAUSED = 2,
      BUFFERING = 3,
      CUED = 5,
    }
  }

  interface Window {
    onYouTubeIframeAPIReady: () => void
  }
}
