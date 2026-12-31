<!-- Hoja de datos del auto: cada lista depende de la anterior. -->
<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import {
  LABELS,
  checkCar,
  emptyCar,
  formatDate,
  formatNumber,
  onlyDigits,
  type CarErrors,
  type CarForm,
} from "../lib/car";
import type { Body } from "../lib/bodies";
import {
  bodyOf,
  brandGroups,
  loadCatalog,
  modelsOf,
  optionsOf,
  versionsOf,
  yearsOf,
  type Catalog,
  type CountryInfo,
} from "../lib/catalog";
import CountryFlag from "./CountryFlag.vue";

const car = defineModel<CarForm>({ required: true });
/** Tipo del auto elegido, para dibujarlo. */
const body = defineModel<Body | null>("body");
const props = defineProps<{ countries: CountryInfo[]; loading: boolean; slow: boolean; error: string }>();
const emit = defineEmits<{ submit: [] }>();

const errors = ref<CarErrors>({});
const form = ref<HTMLFormElement>();
const catalog = ref<Catalog | null>(null);
const failed = ref(false);

const country = computed(() => props.countries.find((c) => c.code === car.value.country));
const brands = computed(() => brandGroups(catalog.value ?? {}));
const models = computed(() => modelsOf(catalog.value ?? {}, car.value.brand));
const rows = computed(() => catalog.value?.[car.value.brand]?.[car.value.model] ?? []);
const years = computed(() => (country.value ? yearsOf(rows.value, country.value) : []));
const versions = computed(() =>
  country.value && car.value.year ? versionsOf(rows.value, Number(car.value.year), country.value, car.value.model) : [],
);
watch(
  [rows, () => car.value.year, () => car.value.version],
  () => (body.value = bodyOf(rows.value, Number(car.value.year), car.value.version)),
);
/** Si no se sabe la versión, estos datos ayudan a acercarse. */
const extras = computed(() =>
  !car.value.year || car.value.version
    ? []
    : ([
        { field: "gearbox", label: "Transmisión", options: optionsOf(rows.value, Number(car.value.year), 5) },
        { field: "fuel", label: "Combustible", options: optionsOf(rows.value, Number(car.value.year), 4) },
      ] as const).filter((extra) => extra.options.length > 1),
);

async function openCatalog() {
  const code = car.value.country;
  catalog.value = null;
  failed.value = false;
  try {
    const cars = await loadCatalog(code);
    if (code === car.value.country) catalog.value = cars;
  } catch {
    if (code === car.value.country) failed.value = true;
  }
}
watch(() => car.value.country, openCatalog, { immediate: true });

/** Al cambiar algo, se borra lo que dependía de ello y ya no vale. */
const AFTER: Partial<Record<keyof CarForm, (keyof CarForm)[]>> = {
  brand: ["model", "year", "version", "gearbox", "fuel"],
  model: ["year", "version", "gearbox", "fuel"],
  year: ["version", "gearbox", "fuel"],
  version: ["gearbox", "fuel"],
};

function set(field: keyof CarForm, value: string) {
  if (field === "country") {
    errors.value = {};
    car.value = { ...emptyCar(value), kms: car.value.kms };
    return;
  }
  const next = { ...car.value, [field]: value };
  for (const later of AFTER[field] ?? []) next[later] = "";
  car.value = next;
  delete errors.value[field];
  // Un modelo con un solo año no obliga a elegirlo.
  if (field === "model" && years.value.length === 1) set("year", String(years.value[0]));
}

const pick = (field: keyof CarForm, event: Event) => set(field, (event.target as HTMLSelectElement).value);

/** Deja solo cifras y mantiene el cursor detrás de la misma cifra. */
async function typeKms(event: Event) {
  const input = event.target as HTMLInputElement;
  const after = onlyDigits(input.value.slice(input.selectionStart ?? 0)).length;
  set("kms", onlyDigits(input.value).slice(0, 7));
  await nextTick();
  input.value = shownKms.value;
  let position = input.value.length;
  for (let left = after; left > 0 && position > 0; position--) {
    if (/\d/.test(input.value[position - 1]!)) left--;
  }
  input.setSelectionRange(position, position);
}
const shownKms = computed(() => (car.value.kms ? formatNumber(Number(car.value.kms)) : ""));

async function submit() {
  errors.value = checkCar(car.value);
  if (Object.keys(errors.value).length === 0) return emit("submit");
  await nextTick();
  form.value?.querySelector<HTMLElement>("[aria-invalid=true]:not(:disabled)")?.focus();
}
</script>

<template>
  <form ref="form" class="sheet" novalidate @submit.prevent="submit">
    <h2>Datos del auto</h2>

    <fieldset class="countries">
      <legend>País</legend>
      <div>
        <label v-for="option in countries" :key="option.code">
          <input
            type="radio"
            name="country"
            :value="option.code"
            :checked="car.country === option.code"
            @change="set('country', option.code)"
          />
          <span><CountryFlag :code="option.code" />{{ option.name }}</span>
        </label>
      </div>
      <p v-if="country" class="source">Precios de {{ formatDate(country.date) }}</p>
    </fieldset>

    <p v-if="failed" class="error failure" role="alert">
      No se pudo cargar la lista de autos.
      <button type="button" class="again" @click="openCatalog">Volver a intentar</button>
    </p>

    <div class="texts">
      <div class="field">
        <label for="brand">Marca</label>
        <select id="brand" :value="car.brand" :disabled="!catalog" :aria-invalid="!!errors.brand"
          :aria-describedby="errors.brand ? 'brand-error' : undefined" @change="pick('brand', $event)">
          <option value="" disabled>{{ catalog || failed ? "Elige" : "Cargando…" }}</option>
          <optgroup label="Más comunes">
            <option v-for="brand in brands.common" :key="brand" :value="brand">{{ brand }}</option>
          </optgroup>
          <optgroup label="Todas">
            <option v-for="brand in brands.all.filter((b) => !brands.common.includes(b))" :key="brand" :value="brand">{{ brand }}</option>
          </optgroup>
        </select>
        <p v-if="errors.brand" id="brand-error" class="error">{{ errors.brand }}</p>
      </div>

      <div class="field">
        <label for="model">Modelo</label>
        <select id="model" :value="car.model" :disabled="!car.brand" :aria-invalid="!!errors.model"
          :aria-describedby="errors.model ? 'model-error' : undefined" @change="pick('model', $event)">
          <option value="" disabled>Elige</option>
          <option v-for="model in models" :key="model" :value="model">{{ model }}</option>
        </select>
        <p v-if="errors.model" id="model-error" class="error">{{ errors.model }}</p>
      </div>

      <div class="field">
        <label for="year">Año</label>
        <select id="year" :value="car.year" :disabled="!car.model" :aria-invalid="!!errors.year"
          :aria-describedby="errors.year ? 'year-error' : undefined" @change="pick('year', $event)">
          <option value="" disabled>Elige</option>
          <option v-for="year in years" :key="year" :value="String(year)">{{ year }}</option>
        </select>
        <p v-if="errors.year" id="year-error" class="error">{{ errors.year }}</p>
      </div>

      <div class="field">
        <label for="kms">Kilómetros</label>
        <input id="kms" :value="shownKms" type="text" inputmode="numeric" autocomplete="off" placeholder="60.000"
          :aria-invalid="!!errors.kms" :aria-describedby="errors.kms ? 'kms-error' : undefined" @input="typeKms" />
        <p v-if="errors.kms" id="kms-error" class="error">{{ errors.kms }}</p>
      </div>

      <div class="field wide">
        <label for="version">Versión <small>(si la sabes, acierta más)</small></label>
        <select id="version" :value="car.version" :disabled="!car.year || !versions.length" @change="pick('version', $event)">
          <option value="">{{ car.year && !versions.length ? "Sin versiones para este modelo" : "No la sé" }}</option>
          <option v-for="version in versions" :key="version.name" :value="version.name">{{ version.label }}</option>
        </select>
      </div>
    </div>

    <fieldset v-for="extra in extras" :key="extra.field">
      <legend>{{ extra.label }}</legend>
      <div class="options">
        <label v-for="option in ['', ...extra.options]" :key="option">
          <input type="radio" :name="extra.field" :value="option" :checked="car[extra.field] === option"
            @change="set(extra.field, option)" />
          <span>{{ option ? LABELS[option] : "No sé" }}</span>
        </label>
      </div>
    </fieldset>

    <button type="submit" class="go" :disabled="loading">
      {{ loading ? "Calculando…" : "Calcular precio" }}
    </button>
    <p class="status" role="status">
      <template v-if="loading && slow">
        El servidor estaba dormido y está arrancando. Puede tardar cerca de un minuto.
      </template>
    </p>
    <p v-if="error" class="error failure" role="alert">{{ error }}</p>
  </form>
</template>

<style scoped>
.sheet {
  background: var(--papel);
  border-radius: 6px;
  padding: 1.5rem;
  box-shadow: 0 2px 0 #9fb4bb, 0 18px 36px -18px rgb(20 40 48 / 0.55);
}
h2 {
  font-size: 1.6rem;
  margin-bottom: 1rem;
}
.texts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-top: 1rem;
  gap: 1rem;
  align-items: start;
}
.wide {
  grid-column: 1 / -1;
}
label,
legend {
  font-weight: 600;
  font-size: 0.95rem;
}
small {
  font-weight: 400;
  font-size: 0.88rem;
}
input[type="text"],
select {
  width: 100%;
  height: 3rem;
  margin-top: 0.3rem;
  padding: 0 0.8rem;
  border: 2px solid var(--borde);
  border-radius: 6px;
  background: #fff;
  font: 600 1.35rem/1 var(--rotulo);
  letter-spacing: 0.02em;
  color: var(--tinta);
}
input::placeholder {
  color: #687a80;
  font-weight: 500;
}
[aria-invalid="true"] {
  border-color: var(--rojo);
}
select {
  appearance: none;
  padding-right: 2.2rem;
  text-overflow: ellipsis;
  cursor: pointer;
  background: #fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 8'%3E%3Cpath d='m1 1 5 5 5-5' fill='none' stroke='%2317242a' stroke-width='2'/%3E%3C/svg%3E") right 0.8rem center / 12px no-repeat;
}
select:disabled {
  color: #5b6b70;
  background-color: #e6edef;
  border-color: #b3c1c6;
  cursor: not-allowed;
}
fieldset {
  border: 0;
  margin-top: 1rem;
}
.countries > div {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 0.2rem;
  margin-top: 0.3rem;
}
.countries label {
  position: relative;
}
.countries input {
  position: absolute;
  inset: 0;
  z-index: 1;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}
.countries span {
  display: grid;
  justify-items: center;
  gap: 0.35rem;
  padding: 0.6rem 0.1rem 0.45rem;
  border: 2px solid transparent;
  border-radius: 6px;
  font-size: 0.88rem;
  font-weight: 500;
  line-height: 1.1;
  transition: background 0.2s, transform 0.25s cubic-bezier(0.2, 1.6, 0.4, 1);
}
.countries input:hover + span {
  background: #e6eff1;
}
.countries input:active + span {
  transform: scale(0.94);
}
.countries input:checked + span {
  border-color: var(--tinta);
  background: #fff;
  font-weight: 600;
  transform: translateY(-2px);
}
.countries input:focus-visible + span {
  outline: 3px solid var(--azul);
  outline-offset: 2px;
}
.source {
  margin-top: 0.5rem;
  font-size: 0.95rem;
}
.options {
  display: flex;
  margin-top: 0.3rem;
  border: 2px solid var(--borde);
  border-radius: 6px;
  background: #fff;
}
.options label {
  flex: 1 1 auto;
  position: relative;
}
.options label + label {
  border-left: 1px solid #c3d0d4;
}
.options input {
  position: absolute;
  inset: 0;
  z-index: 1;
  opacity: 0;
  cursor: pointer;
}
.options span {
  display: grid;
  place-items: center;
  min-height: 2.75rem;
  padding: 0 0.5rem;
  font-weight: 500;
  border-radius: 3px;
}
.options input:hover + span {
  background: #e6eff1;
}
.options span {
  transition: background 0.2s, color 0.2s;
}
.options input:active + span {
  transform: scale(0.95);
}
.options input:checked + span {
  background: var(--tinta);
  color: #fff;
}
.options input:focus-visible + span {
  outline: 3px solid var(--azul);
  outline-offset: 3px;
}
.go {
  width: 100%;
  min-height: 3.5rem;
  margin-top: 1.4rem;
  border: 0;
  border-radius: 6px;
  background: var(--rojo);
  box-shadow: inset 0 -5px 0 rgb(0 0 0 / 0.22);
  color: #fff;
  font: 700 1.5rem/1 var(--rotulo);
  cursor: pointer;
  transition: background 0.15s;
}
.go:hover {
  background: #a92313;
}
.go:active {
  box-shadow: inset 0 3px 0 rgb(0 0 0 / 0.25);
}
.go:disabled {
  background: #5b6b70;
  cursor: progress;
}
.again {
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}
.status:not(:empty) {
  margin-top: 0.7rem;
}
.error {
  margin-top: 0.3rem;
  color: #a92313;
  font-size: 0.92rem;
  font-weight: 500;
}
.failure {
  margin-top: 0.8rem;
  font-size: 1rem;
}
@media (max-width: 480px) {
  .countries > div {
    gap: 0;
  }
  .countries span {
    padding-inline: 0;
    font-size: 0.8rem;
  }
}
@media (max-width: 370px) {
  .countries > div {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
</style>
