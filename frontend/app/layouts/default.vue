<template>
  <div class="min-h-screen bg-gray-50">
    <header class="border-b border-gray-200 bg-white">
      <div class="max-w-5xl mx-auto px-4 py-4 flex items-center gap-3">
        <svg class="w-7 h-7 text-indigo-600" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 3a9 9 0 100 18 9 9 0 000-18zM4 12a8 8 0 1116 0 8 8 0 01-16 0z" />
          <path d="M12 5a1 1 0 011 1v5h3a1 1 0 110 2h-4a1 1 0 01-1-1V6a1 1 0 011-1z" />
        </svg>
        <h1 class="text-xl font-bold text-gray-900">StrumChord</h1>
      </div>
    </header>
    <main class="max-w-5xl mx-auto px-4 py-8 space-y-8">
      <slot />
    </main>
  </div>
</template>
