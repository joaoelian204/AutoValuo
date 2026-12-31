<!-- Pie: autoría, perfiles y código. -->
<script setup lang="ts">
import { LINKS } from "../config/links";
import { currentYear } from "../lib/car";
import BrandIcon from "./BrandIcon.vue";
</script>

<template>
  <footer>
    <div class="who">
      <p class="role">Desarrollador</p>
      <p class="name">Joao Moreira</p>
    </div>
    <nav aria-label="Perfiles y código">
      <a :href="LINKS.github" target="_blank" rel="noopener"><BrandIcon name="github" />GitHub</a>
      <a :href="LINKS.linkedin" target="_blank" rel="noopener"><BrandIcon name="linkedin" />LinkedIn</a>
      <a class="code" :href="LINKS.repo" target="_blank" rel="noopener"><BrandIcon name="github" />Ver código</a>
    </nav>
    <p class="rights">© {{ currentYear }} Joao Moreira. Todos los derechos reservados. Las marcas y emblemas pertenecen a sus dueños.</p>
  </footer>
</template>

<style scoped>
footer {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: space-between;
  gap: 1.5rem 3rem;
  padding: 3rem max(1.25rem, (100vw - 1200px) / 2) 1.5rem;
  background: var(--tinta);
  color: #fff;
}
.role {
  color: #b9c7ca;
}
.name {
  font: 800 clamp(2.2rem, 5vw, 3.4rem) / 1 var(--rotulo);
}
nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.7rem;
}
a {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  min-height: 2.9rem;
  padding: 0 1rem;
  border: 2px solid #75888f;
  border-radius: 6px;
  font-weight: 600;
  text-decoration: none;
  transition: background 0.2s, color 0.2s, border-color 0.2s;
}
a :deep(svg) {
  transition: transform 0.35s cubic-bezier(0.2, 1.6, 0.4, 1);
}
a:hover {
  background: #fff;
  border-color: #fff;
  color: var(--tinta);
}
a:hover :deep(svg) {
  transform: translateY(-3px) scale(1.1);
}
.code {
  background: var(--amarillo);
  border-color: var(--amarillo);
  color: var(--tinta);
}
.rights {
  flex-basis: 100%;
  padding-top: 1.2rem;
  border-top: 1px solid #46565c;
  color: #b9c7ca;
}
</style>
