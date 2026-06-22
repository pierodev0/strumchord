<script setup lang="ts">
const store = useSongStore()
</script>

<template>
  <div class="space-y-8">
    <SearchBar />

    <LoadingSpinner v-if="store.status === 'loading'" />

    <ErrorMessage v-if="store.status === 'error' && store.error" />

    <template v-if="store.status === 'success'">
      <SongInfo />
      <ClientOnly>
        <VideoPlayer />
        <template #fallback>
          <div class="aspect-video bg-gray-200 rounded-lg flex items-center justify-center text-gray-400 text-sm">
            Loading player…
          </div>
        </template>
      </ClientOnly>
      <ChordDisplay />
    </template>

    <div
      v-if="store.status === 'idle'"
      class="text-center py-16 text-gray-400"
    >
      <p class="text-lg">Paste a YouTube link above to get the chords</p>
      <p class="text-sm mt-2">Try: <strong>In the End</strong> (Linkin Park), <strong>Sweet Child O' Mine</strong> (Guns N' Roses), or <strong>Smoke on the Water</strong> (Deep Purple)</p>
    </div>
  </div>
</template>
