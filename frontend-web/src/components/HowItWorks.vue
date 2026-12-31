<!-- Qué modelo se usa, con qué datos aprendió en cada país y qué no puede saber. -->
<script setup lang="ts">
import { computed } from "vue";
import { formatDate, formatNumber } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import { vEnter } from "../lib/motion";
import DepreciationChart from "./DepreciationChart.vue";

const props = defineProps<{ country: CountryInfo; brand: string }>();
const percent = (share: number) => `${Math.round(share * 100)} %`;
const oldest = computed(() => Math.max(...(props.country.errors.groups ?? []).map((group) => group.typical), 0));
const adverts = computed(() => props.country.kind === "adverts");
</script>

<template>
  <section aria-labelledby="how-title">
    <div class="intro">
      <div>
        <h2 id="how-title">
          {{ country.name }}: aprendió de {{ formatNumber(country.rows) }} {{ adverts ? "anuncios" : "precios" }}
        </h2>
        <p class="lead">
          AutoValúo usa un modelo de aprendizaje automático (árboles de decisión con refuerzo de gradiente).
          Se entrena por separado en cada país con {{ country.brands }} marcas y {{ formatNumber(country.models) }} modelos.
        </p>
        <p v-if="adverts">
          Para probarlo, se le escondieron anuncios y se le pidió su precio. En la mitad de los casos se
          alejó menos de un {{ percent(country.errors.known.typical) }} de lo que pedía el vendedor. Con autos de
          más de 20 años y pocos anuncios, el fallo sube al {{ percent(oldest) }}. Son anuncios de carros usados: sus
          dueños piden de más a menudo, así que los precios exagerados casi no cuentan.
        </p>
        <p v-else>
          Si sabes la versión, parte de su precio de tabla. Si no, la estima: en versiones que nunca había
          visto se alejó un {{ percent(country.errors.versions!.typical) }} de la tabla. Frente a miles de
          anuncios reales de Argentina, el conjunto suele fallar un {{ percent(country.errors.known.typical) }};
          en los demás países con tabla usamos ese mismo margen.
        </p>
        <p class="origin">
          Fuente: <a :href="country.url" target="_blank" rel="noopener">{{ country.sourceName }}</a>,
          {{ formatDate(country.date) }}.
          <template v-if="country.code === 'chile'">
            Es un valor para impuestos, así que lo ajustamos con anuncios reales de Mazda, los únicos que encontramos con uso libre.
          </template>
          <template v-if="country.fiscal">
            Es un valor para impuestos y solo cubre los tres últimos años de fabricación.
          </template>
        </p>
      </div>
      <DepreciationChart v-if="country.curves.all.length > 5" :key="country.code" :country="country" :brand="brand" />
    </div>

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
  </section>
</template>

<style scoped>
.intro {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: 2.5rem 4rem;
  align-items: center;
}
h2 {
  font-size: clamp(2.2rem, 4.4vw, 3.4rem);
  margin-bottom: 1rem;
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
  margin-bottom: 1rem;
}
.origin {
  margin-top: 1rem;
}
.lists {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.5rem 4rem;
  margin: 3rem 0 2rem;
}
ul {
  list-style: none;
}
li {
  padding: 0.6rem 0;
  border-top: 1px solid #a9bcc2;
}
/* Cada línea se despliega desde la izquierda, como una lista que se va marcando. */
[data-enter] li {
  transition: clip-path 0.7s ease-out;
}
[data-enter] li:nth-child(2) {
  transition-delay: 0.12s;
}
[data-enter] li:nth-child(3) {
  transition-delay: 0.24s;
}
[data-enter="out"] li {
  clip-path: inset(0 100% 0 0);
}
[data-enter="in"] li {
  clip-path: inset(0);
}
@media (max-width: 860px) {
  .intro {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
