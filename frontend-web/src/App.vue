<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import CarForm from "./components/CarForm.vue";
import CarScene from "./components/CarScene.vue";
import FutureValue from "./components/FutureValue.vue";
import HowItWorks from "./components/HowItWorks.vue";
import ResultPanel from "./components/ResultPanel.vue";
import { emptyCar, formatPrice, toSubmit } from "./lib/car";
import { predictPrice, wakeServer, type ValuationResult } from "./services/api.service";

const car = ref(emptyCar());
const result = ref<ValuationResult | null>(null);
const calculatedFor = ref("");
const loading = ref(false);
const slow = ref(false);
const error = ref("");
const scene = ref<HTMLElement>();

const outdated = computed(
  () => !!result.value && !loading.value && JSON.stringify(car.value) !== calculatedFor.value,
);
const price = computed(() => (result.value ? formatPrice(result.value.estimatedPrice) : ""));

onMounted(wakeServer);

/** En el teléfono el auto queda por encima de la hoja: hay que volver a él. */
function showScene() {
  const box = scene.value?.getBoundingClientRect();
  if (!box || (box.top >= 0 && box.top < innerHeight / 2)) return;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  scene.value?.scrollIntoView({ behavior: reduced ? "auto" : "smooth" });
}

async function calculate() {
  if (loading.value) return;
  const snapshot = JSON.stringify(car.value);
  loading.value = true;
  error.value = "";
  const slowTimer = setTimeout(() => (slow.value = true), 4000);
  try {
    // Medio segundo como mínimo, para que el limpiaparabrisas dé una pasada.
    const [valuation] = await Promise.all([
      predictPrice(toSubmit(car.value)),
      new Promise((resolve) => setTimeout(resolve, 750)),
    ]);
    result.value = valuation;
    calculatedFor.value = snapshot;
    await nextTick();
    showScene();
  } catch (reason) {
    error.value = reason instanceof Error ? reason.message : "No se pudo calcular el precio.";
  } finally {
    clearTimeout(slowTimer);
    slow.value = false;
    loading.value = false;
  }
}
</script>

<template>
  <header class="top">
    <p class="brand">AutoValúo</p>
    <a href="#como">Cómo se calcula</a>
  </header>
  <div class="pennants" aria-hidden="true"></div>

  <main>
    <div class="lot">
      <div class="title">
        <h1>¿Cuánto vale tu auto?</h1>
        <p>Llena los datos y mira el precio en el parabrisas.</p>
      </div>
      <div ref="scene" class="scene">
        <CarScene :price="price" :year="car.year" :loading="loading" :outdated="outdated" />
      </div>
      <div class="ground" aria-live="polite">
        <ResultPanel v-if="result" :result="result" :outdated="outdated" />
      </div>
      <div class="form">
        <CarForm v-model="car" :loading="loading" :slow="slow" :error="error" @submit="calculate" />
      </div>
    </div>

    <div v-if="result?.projection?.length" class="band">
      <FutureValue :projection="result.projection" />
    </div>
    <div id="como" class="band how">
      <HowItWorks />
    </div>
  </main>

  <footer>
    <p>Minería de Datos 2026</p>
    <a href="https://github.com/joaoelian204/AutoValuo">Ver el código en GitHub</a>
  </footer>
</template>

<style scoped>
.top,
footer,
.band {
  padding-inline: max(1.25rem, (100vw - 1200px) / 2);
}
.top,
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.top {
  min-height: 4rem;
  background: var(--papel);
}
.brand {
  font: 800 1.8rem/1 var(--rotulo);
}
.top a,
footer a {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
}
/* Una cuerda de banderines: cuatro colores que se repiten sin cortarse. */
.pennants {
  height: 46px;
  background: url("./assets/banderines.svg") left top / 208px 46px round;
  background-repeat: round no-repeat;
}
.lot {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 430px;
  grid-template-rows: auto auto 1fr;
  column-gap: clamp(2rem, 5vw, 5rem);
  padding: 1.5rem max(1.25rem, (100vw - 1200px) / 2) 0;
  overflow: clip;
}
.title {
  grid-column: 1;
}
h1 {
  font-size: clamp(2.6rem, 5.4vw, 4.6rem);
}
.title p {
  font-size: 1.2rem;
  margin-top: 0.4rem;
}
.scene {
  grid-column: 1;
  position: relative;
  z-index: 1;
  max-width: 640px;
  width: 100%;
  margin: 1.5rem auto 0;
  scroll-margin-top: 1rem;
}
/* El asfalto ocupa todo el ancho y empieza bajo las ruedas. */
.ground {
  grid-column: 1;
  margin: -5rem -100vw 0;
  padding: 6.5rem 100vw 3rem;
  background: var(--asfalto);
}
.form {
  grid-column: 2;
  grid-row: 1 / -1;
  position: relative;
  z-index: 2;
  padding-bottom: 2.5rem;
}
.band {
  padding-block: clamp(3rem, 7vw, 5.5rem);
}
.band.how {
  background: var(--papel);
}
.band:not(.how) {
  background: var(--cielo);
}
footer {
  flex-wrap: wrap;
  padding-block: 1rem;
  background: var(--tinta);
  color: #fff;
}
footer a {
  color: #fff;
}
@media (max-width: 960px) {
  .lot {
    display: block;
  }
  .scene {
    margin-top: 1rem;
  }
  .ground {
    margin-top: -3rem;
    padding-top: 4rem;
    padding-bottom: 7rem;
  }
  .form {
    margin: -5rem -1.25rem 0;
    padding: 0 1.25rem 2rem;
    background: linear-gradient(var(--asfalto), var(--asfalto));
    z-index: 1;
  }
}
</style>
