<!-- Cabecera: marca y botón para darle una estrella al proyecto en GitHub. -->
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { LINKS } from "../config/links";
import BrandIcon from "./BrandIcon.vue";
import SiteLogo from "./SiteLogo.vue";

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
    <SiteLogo class="logo" />
    <a class="how" href="#modelo">Cómo funciona</a>
    <a class="how" href="#paises">Por país</a>
    <a class="star" :href="LINKS.repo" target="_blank" rel="noopener">
      <BrandIcon name="star" /><span><i>Dar </i>estrella</span>
      <b v-if="stars" :aria-label="`${stars} estrellas`">{{ stars }}</b>
    </a>
  </header>
</template>

<style scoped>
header {
  display: flex;
  align-items: center;
  gap: 1.75rem;
  min-height: 5rem;
  padding-inline: max(1.25rem, (100vw - 1200px) / 2);
  background: var(--tinta);
  color: #fff;
}
.logo {
  margin-right: auto;
}
.how,
.star {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  font-weight: 600;
  text-decoration: none;
}
/* La línea de la calle se pinta debajo al pasar por encima. */
.how {
  background: repeating-linear-gradient(90deg, var(--amarillo) 0 14px, transparent 14px 22px) 0 85% / 0 3px no-repeat;
  transition: background-size 0.35s ease-out;
}
.how:hover,
.how:focus-visible {
  background-size: 100% 3px;
}
header a:focus-visible {
  outline-color: var(--amarillo);
}
.star {
  gap: 0.45rem;
  padding: 0 0.95rem;
  border-radius: 6px;
  background: var(--amarillo);
  box-shadow: inset 0 -4px 0 rgb(0 0 0 / 0.18);
  color: var(--tinta);
  white-space: nowrap;
  transition: background 0.15s;
}
.star:hover {
  background: #ffcb45;
}
.star svg {
  color: var(--tinta);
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
.star span {
  display: inline-block;
  white-space: pre;
}
.star span::first-letter {
  text-transform: uppercase;
}
.star i {
  font-style: normal;
}
.star b {
  padding-left: 0.6rem;
  border-left: 1px solid rgb(23 36 42 / 0.4);
}
@media (max-width: 720px) {
  .how {
    display: none;
  }
}
@media (max-width: 480px) {
  header {
    gap: 0.6rem;
    min-height: 4.2rem;
  }
  .star {
    padding: 0 0.75rem;
  }
}
@media (max-width: 370px) {
  .star i {
    display: none;
  }
}
</style>
