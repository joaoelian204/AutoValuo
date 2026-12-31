<!-- Camino del precio: cuánto baja en cada parada, de nuevo a hoy. -->
<script setup lang="ts">
import { computed } from "vue";
import { formatNumber, formatPrice, type CarForm } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import { vEnter } from "../lib/motion";
import type { ValuationResult } from "../services/api.service";

const props = defineProps<{ result: ValuationResult; car: CarForm; country: CountryInfo }>();

const percent = (value: number) =>
  `${value > 0 ? "+" : "−"}${Math.abs(value).toLocaleString("es-EC", { maximumFractionDigits: 1 })} %`;

const stops = computed(() => {
  const { car, result, country } = props;
  const { newestYear, newestPrice, years, km } = result.steps;
  const model = `${car.brand} ${car.model}`;
  const between = [
    { value: years, label: `Por ser de ${car.year} y no de ${newestYear}` },
    {
      value: km,
      label: `Por sus ${formatNumber(Number(car.kms))} km: lo normal a esa edad son ${formatNumber(result.usualKm)}`,
    },
  ];
  return [
    { label: `${model} de ${newestYear}, con km normales`, value: formatPrice(newestPrice, country), end: true },
    // Lo que no cambia el precio no ocupa una parada.
    ...between
      .filter((stop) => Math.abs(stop.value) >= 0.1)
      .map((stop) => ({ label: stop.label, value: percent(stop.value), end: false })),
    { label: `Tu ${car.model} de ${car.year}`, value: formatPrice(result.estimatedPrice, country), end: true },
  ];
});
</script>

<template>
  <section aria-labelledby="road-title">
    <h2 id="road-title">Así llegó el modelo a este precio</h2>
    <div :key="result.estimatedPrice" v-enter class="road">
      <div class="lane" aria-hidden="true">
        <svg viewBox="0 0 96 48">
          <path d="M14 2h12v6H14zM66 2h12v6H66zM14 40h12v6H14zM66 40h12v6H66z" fill="#0d1416" />
          <rect x="3" y="5" width="90" height="38" rx="13" fill="#d23a25" />
          <path d="M62 10c8 3 8 25 0 28l-8-4V14zM22 11l8 4v18l-8 4c-4-6-4-20 0-26Z" fill="#17353f" />
          <path d="M87 9c4 2 5 5 5 8h-5zM87 39c4-2 5-5 5-8h-5z" fill="#ffe9a8" />
        </svg>
      </div>
      <ol :style="{ '--n': stops.length }">
        <li v-for="(stop, i) in stops" :key="stop.label" :class="{ end: stop.end }" :style="{ '--i': i }">
          <b>{{ stop.value }}</b>
          <span>{{ stop.label }}</span>
        </li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
section {
  color: #fff;
}
h2 {
  font-size: clamp(2rem, 4vw, 3rem);
}
.road {
  position: relative;
  margin-top: 2rem;
  --time: 1.8s;
}
.lane {
  position: relative;
  height: 78px;
  border-block: 3px solid #fff;
  background: repeating-linear-gradient(90deg, #f6b81a 0 34px, transparent 34px 62px) 0 50% / 100% 4px no-repeat;
}
.lane svg {
  position: absolute;
  top: 12px;
  right: 0;
  width: 96px;
}
.lane::after {
  content: "";
  position: absolute;
  inset: 0;
}
ol {
  display: grid;
  grid-template-columns: repeat(var(--n), minmax(0, 1fr));
  margin-top: 1.2rem;
  list-style: none;
}
li {
  display: grid;
  gap: 0.2rem;
  align-content: start;
  padding-right: 1rem;
}
li:last-child {
  text-align: right;
  padding-right: 0;
}
b {
  font: 700 clamp(1.4rem, 2.6vw, 2rem) / 1.1 var(--rotulo);
}
.end b {
  color: var(--amarillo);
}
/* El auto recorre la calle y cada parada aparece a su paso. */
[data-enter="in"] .lane svg {
  animation: drive var(--time) cubic-bezier(0.45, 0, 0.25, 1) both;
}
[data-enter="out"] :is(li, .lane svg) {
  opacity: 0;
}
[data-enter="in"] li {
  animation: stop 0.45s calc(var(--time) / var(--n) * var(--i)) cubic-bezier(0.2, 1.4, 0.4, 1) both;
}
@keyframes drive {
  from {
    right: calc(100% - 96px);
  }
}
@keyframes stop {
  from {
    opacity: 0;
    transform: translateY(16px);
  }
}
@media (max-width: 760px) {
  .road {
    display: grid;
    grid-template-columns: 58px 1fr;
    gap: 1.2rem;
  }
  .lane {
    height: auto;
    border-block: 0;
    border-inline: 3px solid #fff;
    background: repeating-linear-gradient(#f6b81a 0 22px, transparent 22px 42px) 50% 0 / 4px 100% no-repeat;
  }
  .lane svg {
    top: auto;
    right: auto;
    bottom: 17px;
    left: -10px;
    width: 72px;
    transform: rotate(90deg);
  }
  ol {
    grid-template-columns: 1fr;
    gap: 1.1rem;
    margin: 0;
  }
  li,
  li:last-child {
    padding: 0;
    text-align: left;
  }
  @keyframes drive {
    from {
      bottom: calc(100% - 53px);
    }
  }
}
</style>
