<script setup>
defineProps({ name: { type: String, default: 'compass' } })
const paths = {
  compass: ['M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z', 'm16 8-2.5 5.5L8 16l2.5-5.5L16 8Z'],
  plus: ['M12 5v14M5 12h14'],
  arrow: ['M4 12h15m-6-6 6 6-6 6'],
  sparkles: ['m12 3 2.4 6.6L21 12l-6.6 2.4L12 21l-2.4-6.6L3 12l6.6-2.4L12 3ZM20 2v4m-2-2h4'],
  route: ['M5 5a2 2 0 1 0 0 .1M19 19a2 2 0 1 0 0 .1M7 5h9a4 4 0 0 1 0 8H8a3 3 0 0 0 0 6h9'],
  pin: ['M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z', 'M15 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z'],
  sun: [
    'M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
    'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  ],
  people: [
    'M15 8a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM6 21v-3a6 6 0 0 1 12 0v3M18 4a3 3 0 0 1 0 6m2 4a5 5 0 0 1 3 5M6 4a3 3 0 0 0 0 6m-2 4a5 5 0 0 0-3 5',
  ],
  wallet: ['M4 5h15v4H4a2 2 0 0 1 0-4Zm-2 2v12a2 2 0 0 0 2 2h17V9h-2M21 13h-6v4h6'],
  calendar: ['M4 5h16v16H4V5ZM8 2v6m8-6v6M4 11h16m-11 4h.1m5 0h.1'],
  lock: ['M6 11h12v10H6V11Zm2 0V7a4 4 0 0 1 8 0v4m-4 4v2'],
  leaf: ['M20 3C9 1 1 9 5 17S23 18 20 3ZM3 22 15 10'],
  copy: ['M8 8h13v13H8V8ZM16 5V2H2v14h3'],
  check: ['m5 12 4 4L19 6'],
  info: ['M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM12 11v6m0-10v.1'],
}
</script>
<template>
  <svg
    class="icon"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.6"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path v-for="(path, index) in paths[name] || paths.compass" :key="index" :d="path" />
  </svg>
</template>
