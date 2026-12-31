<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from "vue";
import CarForm from "./components/CarForm.vue";
import CarScene from "./components/CarScene.vue";
import CountryData from "./components/CountryData.vue";
import FutureValue from "./components/FutureValue.vue";
import HowItWorks from "./components/HowItWorks.vue";
import PennantString from "./components/PennantString.vue";
import PriceRoad from "./components/PriceRoad.vue";
import ResultPanel from "./components/ResultPanel.vue";
import SiteFooter from "./components/SiteFooter.vue";
import SiteHeader from "./components/SiteHeader.vue";
import { emptyCar, formatPrice, toSubmit, type CarForm as Car } from "./lib/car";
import type { Body } from "./lib/bodies";
import { likelyCountry, loadCountries, type CountryInfo } from "./lib/catalog";
import { prefersReducedMotion } from "./lib/motion";
import { predictPrice, wakeServer, type ValuationResult } from "./services/api.service";

const countries = ref<CountryInfo[]>([]);
const car = ref(emptyCar(likelyCountry()));
const result = ref<ValuationResult | null>(null);
const body = ref<Body | null>(null);
/** Datos con los que se calculó el precio que se está viendo. */
const valued = ref<Car>(emptyCar(""));
const loading = ref(false);
const slow = ref(false);
const error = ref("");
const scene = ref<HTMLElement>();

const outdated = computed(
  () =>
    !!result.value &&
    !loading.value &&
    JSON.stringify(car.value) !== JSON.stringify(valued.value),
);
const find = (code: string) => countries.value.find((country) => country.code === code);
/** País del precio que se está viendo: puede no ser el del formulario. */
const valuedCountry = computed(() => find(valued.value.country));
/** Un precio solo se deja pintado en el auto para el que se calculó. */
const sameCar = computed(() =>
  (["country", "brand", "model"] as const).every((field) => car.value[field] === valued.value[field]),
);
const price = computed(() =>
  result.value && valuedCountry.value && sameCar.value ? formatPrice(result.value.estimatedPrice, valuedCountry.value) : "",
);

onMounted(async () => {
  wakeServer();
  try {
    countries.value = await loadCountries();
  } catch {
    error.value = "No se pudieron cargar los países. Vuelve a abrir la página.";
  }
});

/** En el teléfono el auto queda por encima de la hoja: hay que volver a él. */
function showScene() {
  const box = scene.value?.getBoundingClientRect();
  if (!box || (box.top >= 0 && box.top < innerHeight / 2)) return;
  scene.value?.scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth" });
}

async function calculate() {
  if (loading.value) return;
  const snapshot = { ...car.value };
  loading.value = true;
  error.value = "";
  const slowTimer = setTimeout(() => (slow.value = true), 4000);
  try {
    // Un momento como mínimo, para que los limpiaparabrisas den una pasada.
    const [valuation] = await Promise.all([
      predictPrice(toSubmit(snapshot)),
      new Promise((resolve) => setTimeout(resolve, 750)),
    ]);
    result.value = valuation;
    valued.value = snapshot;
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
  <SiteHeader />

  <main>
    <div class="lot">
      <PennantString class="pennants" />
      <div class="clouds" aria-hidden="true"><i></i><i></i><i></i></div>
      <div class="title">
        <h1 aria-label="¿Cuánto vale tu auto?">
          <span
            v-for="(word, i) in ['¿Cuánto', 'vale', 'tu', 'auto?']"
            :key="word"
            aria-hidden="true"
            :style="{ '--i': i }"
            >{{ word }}</span
          >
        </h1>
        <p>Elige país, marca y modelo. Un <a href="#modelo">modelo predictivo</a> estima el precio.</p>
      </div>
      <div ref="scene" class="scene">
        <CarScene :price="price" :year="car.year" :brand="car.brand" :body="body" :loading="loading" :outdated="outdated" />
      </div>
      <div class="ground" aria-live="polite">
        <ResultPanel v-if="result && valuedCountry" :result="result" :car="valued" :country="valuedCountry" :outdated="outdated" />
      </div>
      <div class="form">
        <CarForm v-model="car" v-model:body="body" :countries="countries" :loading="loading" :slow="slow" :error="error" @submit="calculate" />
      </div>
    </div>

    <div v-if="result && valuedCountry" class="band asphalt">
      <PriceRoad :result="result" :car="valued" :country="valuedCountry" />
    </div>
    <div v-if="result?.projection.length && valuedCountry" class="band sky">
      <FutureValue :projection="result.projection" :country="valuedCountry" />
    </div>
    <div id="modelo" class="band paper">
      <HowItWorks v-if="countries.length" :countries="countries" />
    </div>
    <div id="paises" class="band sky">
      <CountryData v-if="countries.length" :countries="countries" :selected="car.country" :brand="car.brand" />
    </div>
  </main>

  <SiteFooter />
</template>

<style scoped>
.lot {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 430px;
  grid-template-rows: auto auto 1fr;
  column-gap: clamp(2rem, 5vw, 5rem);
  padding: 5.75rem max(1.25rem, (100vw - 1200px) / 2) 0;
  overflow: clip;
}
.pennants {
  position: absolute;
  inset: 0 0 auto;
}
.clouds {
  position: absolute;
  inset: 0;
}
.clouds i {
  position: absolute;
  top: 330px;
  left: -3%;
  width: 190px;
  height: 46px;
  border-radius: 46px;
  background: #e6f1f4;
  animation: drift 46s ease-in-out infinite alternate;
}
.clouds i::before {
  content: "";
  position: absolute;
  left: 42px;
  bottom: 12px;
  width: 84px;
  height: 66px;
  border-radius: 50% 50% 0 0;
  background: inherit;
}
.clouds i:nth-child(2) {
  top: 300px;
  left: 46%;
  scale: 0.7;
  animation-duration: 62s;
  animation-direction: alternate-reverse;
}
.clouds i:nth-child(3) {
  top: 210px;
  left: 84%;
  scale: 1.2;
  animation-duration: 54s;
}
.title {
  position: relative;
  grid-column: 1;
}
h1 {
  font-size: clamp(2.6rem, 5.4vw, 4.6rem);
}
h1 span {
  display: inline-block;
  margin-right: 0.22em;
  transform-origin: 50% 100%;
  animation: word 0.7s calc(var(--i) * 90ms + 0.1s) cubic-bezier(0.2, 1.5, 0.4, 1) both;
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
  transform-origin: 50% 84%;
  animation: arrive 1.3s 0.15s cubic-bezier(0.2, 0.85, 0.25, 1) both;
}
/* El asfalto ocupa todo el ancho y empieza bajo las ruedas. */
.ground {
  grid-column: 1;
  position: relative;
  margin: -5rem -100vw 0;
  padding: 6.5rem 100vw 3rem;
  background: var(--asfalto);
}
.ground::before {
  content: "";
  position: absolute;
  inset: auto 0 100%;
  height: 120px;
  background: url("./assets/ciudad.svg") center bottom / 720px 120px repeat-x;
}
.form {
  grid-column: 2;
  grid-row: 1 / 4;
  position: relative;
  z-index: 2;
  padding-bottom: 2.5rem;
}
.band {
  padding: clamp(3rem, 7vw, 5.5rem) max(1.25rem, (100vw - 1200px) / 2);
  overflow: clip;
}
.asphalt {
  padding-top: 2rem;
  background: var(--asfalto);
}
.sky {
  background: var(--cielo);
}
.paper {
  background: var(--papel);
}
@keyframes drift {
  to {
    transform: translateX(150px);
  }
}
@keyframes word {
  from {
    opacity: 0;
    transform: translateY(40px) rotate(6deg);
  }
}
/* El auto llega desde el fondo de la calle hasta su plaza. */
@keyframes arrive {
  from {
    opacity: 0;
    transform: scale(0.25);
  }
  25% {
    opacity: 1;
  }
  80% {
    transform: scale(1.03);
  }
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
  .ground::before {
    height: 80px;
    background-size: 480px 80px;
  }
  .form {
    margin: -5rem -1.25rem 0;
    padding: 0 1.25rem 2rem;
    background: linear-gradient(var(--asfalto), var(--asfalto));
    z-index: 1;
  }
  .asphalt {
    padding-top: 1.5rem;
  }
}
</style>
