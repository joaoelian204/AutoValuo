<!-- Hoja de datos del auto. Comprueba lo escrito antes de pedir el precio. -->
<script setup lang="ts">
import { nextTick, ref } from "vue";
import {
  CHOICES,
  checkCar,
  formatNumber,
  onlyDigits,
  type CarErrors,
  type CarForm,
} from "../lib/car";

const car = defineModel<CarForm>({ required: true });
defineProps<{ loading: boolean; slow: boolean; error: string }>();
const emit = defineEmits<{ submit: [] }>();

const errors = ref<CarErrors>({});
const form = ref<HTMLFormElement>();

const TEXTS = [
  { field: "year", label: "Año", placeholder: "2015", max: 4 },
  { field: "kms", label: "Kilómetros", placeholder: "60.000", max: 7 },
  { field: "price", label: "Precio cuando era nuevo, en dólares", placeholder: "15.000", max: 6 },
] as const;

const shown = (field: keyof CarForm) =>
  field === "year" || !car.value[field]
    ? car.value[field]
    : formatNumber(Number(car.value[field]));

function set(field: keyof CarForm, value: string) {
  car.value = { ...car.value, [field]: value };
  delete errors.value[field];
}

/** Deja solo cifras y mantiene el cursor detrás de la misma cifra. */
async function type(field: keyof CarForm, max: number, event: Event) {
  const input = event.target as HTMLInputElement;
  const after = onlyDigits(input.value.slice(input.selectionStart ?? 0)).length;
  set(field, onlyDigits(input.value).slice(0, max));
  await nextTick();
  input.value = shown(field);
  let position = input.value.length;
  for (let left = after; left > 0 && position > 0; position--) {
    if (/\d/.test(input.value[position - 1]!)) left--;
  }
  input.setSelectionRange(position, position);
}

async function submit() {
  errors.value = checkCar(car.value);
  if (Object.keys(errors.value).length === 0) return emit("submit");
  await nextTick();
  form.value?.querySelector<HTMLElement>("[aria-invalid=true], [data-invalid] input")?.focus();
}
</script>

<template>
  <form ref="form" class="sheet" novalidate @submit.prevent="submit">
    <h2>Datos del auto</h2>

    <div class="texts">
      <div v-for="text in TEXTS" :key="text.field" class="field" :class="text.field">
        <label :for="text.field">{{ text.label }}</label>
        <input
          :id="text.field"
          :value="shown(text.field)"
          type="text"
          inputmode="numeric"
          autocomplete="off"
          :placeholder="text.placeholder"
          :aria-invalid="!!errors[text.field]"
          :aria-describedby="errors[text.field] ? `${text.field}-error` : undefined"
          @input="type(text.field, text.max, $event)"
        />
        <p v-if="errors[text.field]" :id="`${text.field}-error`" class="error">
          {{ errors[text.field] }}
        </p>
      </div>
    </div>

    <fieldset
      v-for="choice in CHOICES"
      :key="choice.field"
      :data-invalid="errors[choice.field] ? '' : undefined"
      :aria-describedby="errors[choice.field] ? `${choice.field}-error` : undefined"
    >
      <legend>{{ choice.label }}</legend>
      <div class="options">
        <label v-for="option in choice.options" :key="option.value">
          <input
            type="radio"
            :name="choice.field"
            :value="option.value"
            :checked="car[choice.field] === option.value"
            @change="set(choice.field, option.value)"
          />
          <span>{{ option.label }}</span>
        </label>
      </div>
      <p v-if="errors[choice.field]" :id="`${choice.field}-error`" class="error">
        {{ errors[choice.field] }}
      </p>
    </fieldset>

    <button type="submit" :disabled="loading">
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
  grid-template-columns: 2fr 3fr;
  gap: 1rem;
  align-items: start;
}
.price {
  grid-column: 1 / -1;
}
label,
legend {
  font-weight: 600;
  font-size: 0.95rem;
}
input[type="text"] {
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
input[aria-invalid="true"] {
  border-color: var(--rojo);
}
fieldset {
  border: 0;
  margin-top: 1rem;
}
.options {
  display: flex;
  margin-top: 0.3rem;
  border: 2px solid var(--borde);
  border-radius: 6px;
  background: #fff;
}
[data-invalid] .options {
  border-color: var(--rojo);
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
button {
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
button:hover {
  background: #a92313;
}
button:active {
  box-shadow: inset 0 3px 0 rgb(0 0 0 / 0.25);
}
button:disabled {
  background: #5b6b70;
  cursor: progress;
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
</style>
