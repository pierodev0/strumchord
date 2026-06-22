<script setup lang="ts">
const store = useSongStore()
const { playerReady, createPlayer, destroyPlayer } = useYouTube()

watch(() => store.videoId, (newId, oldId) => {
  if (newId && newId !== oldId) {
    nextTick(() => createPlayer())
  }
})

onMounted(() => {
  if (store.videoId) {
    createPlayer()
  }
})

onBeforeUnmount(destroyPlayer)
</script>

<template>
  <div v-if="store.videoId" class="aspect-video bg-gray-900 rounded-lg overflow-hidden">
    <div id="youtube-player" class="w-full h-full"></div>
  </div>
</template>

<style scoped>
.aspect-video { aspect-ratio: 16 / 9; }
</style>
