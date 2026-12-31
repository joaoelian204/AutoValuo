<!-- Cómo funciona el modelo en general: el auto se va montando con cada paso. -->
<script setup lang="ts">
import { computed } from "vue";
import { SHAPES, outline } from "../lib/bodies";
import { formatNumber } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import { vEnter } from "../lib/motion";

const props = defineProps<{ countries: CountryInfo[] }>();
const total = computed(() => props.countries.reduce((sum, country) => sum + country.rows, 0));
const car = outline(SHAPES.sedan);

const steps = computed(() => [
  {
    title: "Reúne precios",
    text: `Junta ${formatNumber(total.value)} precios de ${props.countries.length} países, de tablas oficiales y anuncios de carros usados.`,
  },
  {
    title: "Los limpia",
    text: "Quita repetidos y errores. Los anuncios que piden mucho de más casi no cuentan.",
  },
  {
    title: "Aprende",
    text: "300 árboles de decisión, uno tras otro, corrigen lo que falló el anterior. Así aprende cuánto pesan la marca, el modelo, el año y el motor.",
  },
  {
    title: "Se examina",
    text: "Se le esconden precios y tiene que adivinarlos. De ahí sale cuánto suele fallar.",
  },
  {
    title: "Valora tu auto",
    text: "Parte de tu marca, modelo y año, ajusta por los kilómetros y te da un precio con su rango.",
  },
]);
</script>

<template>
  <section aria-labelledby="how-title">
    <h2 id="how-title">Cómo funciona el modelo</h2>
    <p class="lead">
      Es un modelo de aprendizaje automático: mira miles de autos con su precio y aprende a ponérselo al tuyo.
      Cada país tiene el suyo, pero todos se construyen igual.
    </p>

    <ol v-enter class="steps">
      <li v-for="(step, i) in steps" :key="step.title" :style="{ '--i': i }">
        <svg viewBox="30 0 700 500" aria-hidden="true">
          <g v-if="i === 0" class="plan">
            <path :d="car.cabin" /><path :d="car.glass" /><path :d="car.hood" /><path :d="car.face" />
          </g>
          <template v-else>
            <g v-if="i > 1" fill="#171d1f">
              <rect x="92" y="372" width="86" height="112" rx="20" /><rect x="582" y="372" width="86" height="112" rx="20" />
            </g>
            <path :d="car.cabin" fill="#c8301c" /><path :d="car.glass" fill="#17353f" />
            <path :d="car.hood" fill="#d23a25" /><path :d="car.face" fill="#c8301c" />
            <path v-if="i > 1" d="M232 340h296l-18 48H250z" fill="#171d1f" />
            <g v-if="i > 2" fill="#ffe9a8" stroke="#7d1a0e" stroke-width="5">
              <path d="M80 336c46-7 92-9 134-7l14 45c-48 8-100 8-146 0-6-12-6-26-2-38Z" />
              <path d="M680 336c-46-7-92-9-134-7l-14 45c48 8 100 8 146 0 6-12 6-26 2-38Z" />
            </g>
            <path v-if="i === 3" class="tick" d="M300 150c26 20 46 42 62 70 34-66 76-112 128-146" />
            <text v-if="i === 4" x="380" y="205" text-anchor="middle">$</text>
          </template>
        </svg>
        <div>
          <h3>{{ i + 1 }}. {{ step.title }}</h3>
          <p>{{ step.text }}</p>
        </div>
      </li>
    </ol>

    <div v-enter class="lists">
      <div>
        <h3>Tiene en cuenta</h3>
        <ul>
          <li>Marca, modelo, versión y año</li>
          <li>Kilómetros frente a lo normal a esa edad</li>
          <li>Motor, transmisión, combustible y tracción</li>
        </ul>
      </div>
      <div>
        <h3>No puede saber</h3>
        <ul>
          <li>Choques, pintura o estado del motor</li>
          <li>Extras, mantenimiento o papeles al día</li>
          <li>Qué tan rápido quieres venderlo</li>
        </ul>
      </div>
    </div>
    <p>
      Cada mes, el proyecto busca tablas nuevas, vuelve a entrenar y solo las publica si pasan las pruebas.
      Es una orientación, no un avalúo oficial.
    </p>
    <a class="more" href="#paises">Ver los datos de cada país</a>
  </section>
</template>

<style scoped>
h2 {
  font-size: clamp(2.2rem, 4.4vw, 3.4rem);
  margin-bottom: 0.8rem;
}
h3 {
  font-size: 1.4rem;
  margin-bottom: 0.4rem;
}
p {
  max-width: 62ch;
}
.lead {
  font-size: 1.2rem;
}
.steps {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 1.8rem;
  margin-top: 2.5rem;
  list-style: none;
}
.steps svg {
  display: block;
  width: 100%;
  max-width: 190px;
  margin-bottom: 0.8rem;
  border-bottom: 4px solid var(--asfalto);
}
.plan path {
  fill: none;
  stroke: var(--azul);
  stroke-width: 6;
  stroke-dasharray: 18 12;
}
.tick {
  fill: none;
  stroke: var(--amarillo);
  stroke-width: 34;
  stroke-linecap: round;
  stroke-linejoin: round;
}
text {
  font: 160px var(--pincel);
  fill: #fff6d2;
}
/* Los pasos llegan uno detrás de otro, como en una cadena de montaje. */
.steps[data-enter] li {
  transition: transform 0.6s calc(var(--i) * 0.14s) cubic-bezier(0.2, 1, 0.3, 1), opacity 0.4s calc(var(--i) * 0.14s);
}
.steps[data-enter="out"] li {
  opacity: 0;
  transform: translateX(60px);
}
.more {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  margin-top: 0.6rem;
  font-weight: 600;
}
.lists {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.5rem 4rem;
  margin: 3rem 0 2rem;
}
.lists ul {
  list-style: none;
}
.lists li {
  padding: 0.6rem 0;
  border-top: 1px solid #a9bcc2;
}
/* Cada línea se despliega desde la izquierda, como una lista que se va marcando. */
.lists[data-enter] li {
  transition: clip-path 0.7s ease-out;
}
.lists[data-enter] li:nth-child(2) {
  transition-delay: 0.12s;
}
.lists[data-enter] li:nth-child(3) {
  transition-delay: 0.24s;
}
.lists[data-enter="out"] li {
  clip-path: inset(0 100% 0 0);
}
.lists[data-enter="in"] li {
  clip-path: inset(0);
}
@media (max-width: 960px) {
  .steps {
    grid-template-columns: 1fr;
    gap: 1.4rem;
  }
  .steps li {
    display: grid;
    grid-template-columns: minmax(88px, 130px) 1fr;
    gap: 1.2rem;
    align-items: center;
  }
  .steps svg {
    margin: 0;
  }
}
</style>
