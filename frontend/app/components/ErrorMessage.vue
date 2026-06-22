<script setup lang="ts">
const store = useSongStore()
</script>

<template>
  <div v-if="store.error" class="flex flex-col items-center gap-3 py-8">
    <div class="bg-red-50 border border-red-200 rounded-lg px-6 py-4 max-w-lg text-center">
      <p class="text-red-700 text-sm">{{ store.error }}</p>
    </div>
    <button
      @click="store.reset()"
      class="text-sm text-indigo-600 hover:text-indigo-800 underline"
    >
      Try another song
    </button>
  </div>
</template>
