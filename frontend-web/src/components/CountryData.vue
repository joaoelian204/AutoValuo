<!-- Con qué aprendió el modelo en cada país y cuánto falla. Se navega sin tocar el formulario. -->
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { formatDate, formatNumber } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import CountryFlag from "./CountryFlag.vue";
import DepreciationChart from "./DepreciationChart.vue";

const props = defineProps<{ countries: CountryInfo[]; selected: string; brand: string }>();

// Empieza en el país del formulario y lo sigue si cambia; aquí se puede mirar otro.
const code = ref(props.selected);
watch(() => props.selected, (selected) => (code.value = selected));

const country = computed(() => props.countries.find((c) => c.code === code.value) ?? props.countries[0]!);
const adverts = computed(() => country.value.kind === "adverts");
const oldest = computed(() => Math.max(...(country.value.errors.groups ?? []).map((group) => group.typical), 0));
const percent = (share: number) => `${Math.round(share * 100)} %`;
</script>

<template>
  <section aria-labelledby="countries-title">
    <h2 id="countries-title">Lo que sabe de cada país</h2>
    <fieldset>
      <legend class="sr-only">País que quieres mirar</legend>
      <label v-for="option in countries" :key="option.code">
        <input v-model="code" type="radio" name="country-data" :value="option.code" />
        <span><CountryFlag :code="option.code" />{{ option.name }}</span>
      </label>
    </fieldset>

    <div :key="country.code" class="panel" :class="{ alone: country.curves.all.length <= 5 }">
      <div aria-live="polite">
        <h3>{{ country.name }}: {{ formatNumber(country.rows) }} {{ adverts ? "anuncios" : "precios" }}</h3>
        <dl>
          <div><dt>Marcas</dt><dd>{{ country.brands }}</dd></div>
          <div><dt>Modelos</dt><dd>{{ formatNumber(country.models) }}</dd></div>
          <div><dt>Suele fallar</dt><dd>{{ percent(country.errors.known.typical) }}</dd></div>
        </dl>
        <p v-if="adverts">
          Aprendió de anuncios de carros usados. En la mitad de los que se le escondieron, se alejó menos de un
          {{ percent(country.errors.known.typical) }} de lo que pedía el vendedor. Con autos de más de 20 años y pocos
          anuncios, el fallo sube al {{ percent(oldest) }}.
        </p>
        <p v-else>
          Si sabes la versión, parte de su precio de tabla. Si no, la estima: en versiones que nunca había visto se
          alejó un {{ percent(country.errors.versions!.typical) }}.
          <template v-if="country.code === 'argentina'">El fallo total se midió con miles de anuncios reales.</template>
          <template v-else>El fallo total se midió con anuncios de Argentina, porque aquí no hay suficientes de uso libre.</template>
        </p>
        <p v-if="country.code === 'chile'">
          La tabla es para impuestos, así que se ajusta con anuncios reales de Mazda, los únicos de uso libre que encontramos.
        </p>
        <p v-if="country.fiscal">La tabla es para impuestos y solo cubre los tres últimos años de fabricación.</p>
        <p>
          Fuente: <a :href="country.url" target="_blank" rel="noopener">{{ country.sourceName }}</a>,
          {{ formatDate(country.date) }}.
        </p>
      </div>
      <DepreciationChart v-if="country.curves.all.length > 5" :country="country" :brand="brand" />
    </div>
  </section>
</template>

<style scoped>
h2 {
  font-size: clamp(2.2rem, 4.4vw, 3.4rem);
}
h3 {
  font-size: 1.9rem;
}
fieldset {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 1.5rem 0 2.2rem;
  border: 0;
}
label {
  position: relative;
}
input {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}
label span {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-height: 2.9rem;
  padding: 0 1rem;
  border: 2px solid var(--borde);
  border-radius: 6px;
  background: var(--papel);
  font-weight: 600;
  transition: background 0.2s, color 0.2s;
}
input:hover + span {
  background: #fff;
}
input:active + span {
  transform: scale(0.96);
}
input:checked + span {
  border-color: var(--tinta);
  background: var(--tinta);
  color: #fff;
}
input:focus-visible + span {
  outline: 3px solid var(--azul);
  outline-offset: 3px;
}
.panel {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: 2rem 4rem;
  align-items: center;
  animation: change 0.45s ease-out;
}
.alone {
  grid-template-columns: minmax(0, 62ch);
}
dl {
  display: flex;
  gap: 1.8rem;
  margin: 1rem 0 0.4rem;
}
dd {
  font: 700 1.9rem/1.1 var(--rotulo);
}
.panel p {
  max-width: 62ch;
  margin-top: 0.8rem;
}
@keyframes change {
  from {
    opacity: 0;
    transform: translateX(24px);
  }
}
@media (max-width: 860px) {
  .panel {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-width: 480px) {
  label span {
    padding: 0 0.75rem;
  }
}
</style>
