<!-- Bandera sencilla: solo acompaña al nombre del país. -->
<script setup lang="ts">
defineProps<{ code: string }>();
</script>

<template>
  <svg viewBox="0 0 30 20" aria-hidden="true">
    <g v-if="code === 'argentina'">
      <path fill="#74acdf" d="M0 0h30v20H0z" /><path fill="#fff" d="M0 6.7h30v6.6H0z" />
      <circle cx="15" cy="10" r="2" fill="#f6b40e" />
    </g>
    <g v-else-if="code === 'brazil'">
      <path fill="#009739" d="M0 0h30v20H0z" /><path fill="#fedd00" d="m15 2 12 8-12 8L3 10z" />
      <circle cx="15" cy="10" r="4.2" fill="#012169" />
    </g>
    <g v-else-if="code === 'chile'">
      <path fill="#fff" d="M0 0h30v10H0z" /><path fill="#d52b1e" d="M0 10h30v10H0z" />
      <path fill="#0039a6" d="M0 0h10v10H0z" />
      <path fill="#fff" d="m5 2 .8 2.2h2.3L6.300 5.600l.7 2.200L5 6.500 3 7.800l.700-2.200L1.900 4.200h2.300z" />
    </g>
    <g v-else-if="code === 'ecuador'">
      <path fill="#fd0" d="M0 0h30v10H0z" /><path fill="#034ea2" d="M0 10h30v5H0z" />
      <path fill="#ed1c24" d="M0 15h30v5H0z" /><circle cx="15" cy="10" r="2.600" fill="#8a5a2b" />
    </g>
    <g v-else-if="code === 'peru'">
      <path fill="#d91023" d="M0 0h30v20H0z" /><path fill="#fff" d="M10 0h10v20H10z" />
    </g>
  </svg>
</template>

<style scoped>
svg {
  width: 30px;
  height: 20px;
  border-radius: 2px;
  box-shadow: 0 0 0 1px rgb(23 36 42 / 0.25);
}
</style>
