<!-- Lo que acompaña al precio: de dónde sale, rango, datos y avisos, sobre el asfalto. -->
<script setup lang="ts">
import { computed, toRef } from "vue";
import { CURRENCIES, formatDate, formatNumber, formatPrice, type CarForm } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import { useCountUp } from "../lib/motion";
import type { ValuationResult } from "../services/api.service";

const props = defineProps<{ result: ValuationResult; car: CarForm; country: CountryInfo; outdated: boolean }>();

const counted = useCountUp(toRef(() => props.result.estimatedPrice));
const money = (value: number) => formatPrice(value, props.country);

const position = computed(() => {
  const { min, max } = props.result.priceRange;
  return max > min ? ((props.result.estimatedPrice - min) / (max - min)) * 100 : 50;
});
const name = computed(() => [props.car.brand, props.car.model, props.car.year].join(" "));

const basis = computed(() => {
  const { source, matches } = props.result.basis;
  const when = formatDate(props.country.date);
  if (source === "table") return `Precio de tabla de esta versión (${when}), ajustado por sus kilómetros.`;
  if (source === "adverts") return `Aprendido de ${formatNumber(matches)} anuncios de este modelo, de ${when}.`;
  if (matches === 0) return "La tabla no trae ese año: el modelo lo estimó a partir de autos parecidos.";
  return `El modelo lo estimó con ${matches === 1 ? "una versión" : `${formatNumber(matches)} versiones`} de ese año (${when}).`;
});

const mileage = computed(() => {
  const extra = Number(props.car.kms) - props.result.usualKm;
  if (Math.abs(extra) < props.result.usualKm * 0.15) return "Normales";
  return extra > 0 ? "Muchos" : "Pocos";
});
const age = computed(() => (props.result.vehicleAge === 1 ? "1 año" : `${props.result.vehicleAge} años`));
</script>

<template>
  <section class="result" aria-labelledby="result-title">
    <p class="name">{{ name }}<template v-if="car.version"> · {{ car.version }}</template></p>
    <h2 id="result-title">Vale cerca de
      <span aria-hidden="true">{{ money(counted) }}</span>
      <span class="sr-only">{{ money(result.estimatedPrice) }}</span>
    </h2>
    <p>En {{ CURRENCIES[country.currency] }}. {{ basis }}</p>
    <p v-if="outdated" class="note">Cambiaste los datos. Calcula otra vez para actualizar el precio.</p>

    <div class="range">
      <div class="line" aria-hidden="true"><i :style="{ left: `${position}%` }"></i></div>
      <p><span>Desde <b>{{ money(result.priceRange.min) }}</b></span>
        <span>hasta <b>{{ money(result.priceRange.max) }}</b></span></p>
    </div>

    <dl>
      <div><dt>Suele fallar</dt><dd>{{ Math.round(result.typicalError) }} %</dd></div>
      <div><dt>Edad</dt><dd>{{ age }}</dd></div>
      <div><dt>Kilómetros</dt><dd>{{ mileage }}</dd></div>
    </dl>

    <ul v-if="result.warnings.length" class="note">
      <li v-for="warning in result.warnings" :key="warning">{{ warning }}</li>
    </ul>
  </section>
</template>

<style scoped>
.result {
  color: #fff;
}
h2 {
  font-size: clamp(1.7rem, 3vw, 2.2rem);
}
.name {
  color: var(--amarillo);
  font: 700 1.35rem/1.2 var(--rotulo);
}
h2 {
  margin: 0.2rem 0 0.5rem;
}
.range {
  margin-top: 1.6rem;
}
.line {
  position: relative;
  height: 14px;
  border: solid #fff;
  border-width: 0 4px;
  background: linear-gradient(#fff, #fff) center / 100% 4px no-repeat;
}
.line {
  animation: stretch 0.7s cubic-bezier(0.2, 0.9, 0.3, 1);
}
dl div {
  animation: rise 0.5s 0.35s cubic-bezier(0.2, 1.3, 0.4, 1) backwards;
}
dl div:nth-child(2) {
  animation-delay: 0.45s;
}
dl div:nth-child(3) {
  animation-delay: 0.55s;
}
@keyframes stretch {
  from {
    transform: scaleX(0);
  }
}
@keyframes rise {
  from {
    opacity: 0;
    transform: translateY(18px);
  }
}
.line i {
  position: absolute;
  top: -7px;
  width: 14px;
  height: 28px;
  margin-left: -7px;
  background: var(--amarillo);
  border-radius: 3px;
  transition: left 0.6s ease-out;
}
.range p {
  display: flex;
  justify-content: space-between;
  margin-top: 0.7rem;
}
dl {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin-top: 1.5rem;
}
dl div {
  padding: 0.2rem 1rem;
  border-left: 4px solid #fff;
}
dd {
  font: 700 1.75rem/1.1 var(--rotulo);
}
.note li + li {
  margin-top: 0.4rem;
}
.note {
  margin-top: 1rem;
  padding: 0.7rem 1rem;
  list-style: none;
  border-radius: 6px;
  background: var(--amarillo);
  color: var(--tinta);
  font-weight: 500;
}
@media (max-width: 480px) {
  dl {
    grid-template-columns: repeat(3, auto);
  }
  dl div {
    padding: 0.2rem 0.6rem;
  }
  dd {
    font-size: 1.45rem;
  }
}
</style>
