<!-- Cabecera: marca y botón para darle una estrella al proyecto en GitHub. -->
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { LINKS } from "../config/links";
import BrandIcon from "./BrandIcon.vue";

const stars = ref(0);

// El número es el real de GitHub. Si no responde, el botón funciona igual sin número.
onMounted(async () => {
  try {
    const response = await fetch(LINKS.repoApi);
    if (response.ok) stars.value = (await response.json()).stargazers_count ?? 0;
  } catch {
    stars.value = 0;
  }
});
</script>

<template>
  <header>
    <a class="brand" href="/"><img src="/favicon.svg" alt="" width="36" height="36" />AutoValúo</a>
    <a class="how" href="#modelo">Cómo funciona el modelo</a>
    <a class="star" :href="LINKS.repo" target="_blank" rel="noopener">
      <BrandIcon name="star" />Dar estrella
      <b v-if="stars" :aria-label="`${stars} estrellas`">{{ stars }}</b>
    </a>
  </header>
</template>

<style scoped>
header {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  min-height: 4.2rem;
  padding-inline: max(1.25rem, (100vw - 1200px) / 2);
  background: var(--papel);
}
a {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
}
.brand {
  gap: 0.5rem;
  margin-right: auto;
  font: 800 1.8rem/1 var(--rotulo);
  text-decoration: none;
}
.star {
  gap: 0.45rem;
  padding: 0 0.95rem;
  border-radius: 6px;
  background: var(--tinta);
  color: #fff;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
}
.star svg {
  color: var(--amarillo);
  fill-opacity: 0;
  transition: transform 0.5s cubic-bezier(0.2, 1.6, 0.4, 1), fill-opacity 0.2s;
}
.star:hover svg,
.star:focus-visible svg {
  transform: rotate(72deg) scale(1.2);
  fill-opacity: 1;
}
.star:active svg {
  transform: rotate(144deg) scale(0.85);
}
.star b {
  padding-left: 0.6rem;
  border-left: 1px solid #5b6b70;
}
@media (max-width: 640px) {
  .how {
    display: none;
  }
  header {
    gap: 0.75rem;
  }
}
@media (max-width: 360px) {
  .brand {
    font-size: 1.5rem;
  }
  .star {
    padding: 0 0.7rem;
  }
}
</style>
