<!-- Cuánto conserva cada marca con los años, frente al promedio del país. -->
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { CountryInfo } from "../lib/catalog";
import { vEnter } from "../lib/motion";

const props = defineProps<{ country: CountryInfo; brand: string }>();

// En el teléfono el dibujo es más estrecho, para que las letras no se encojan.
const small = matchMedia("(max-width: 560px)").matches;
const WIDTH = small ? 360 : 640;
const HEIGHT = small ? 320 : 370;
const LEFT = 52;
const RIGHT = 14;
const TOP = 14;
const BOTTOM = 46;
const LAST = 15;

const x = (age: number) => LEFT + (age / LAST) * (WIDTH - LEFT - RIGHT);
const y = (kept: number) => TOP + (1 - kept / 100) * (HEIGHT - TOP - BOTTOM);
const path = (line: number[]) => line.map((kept, age) => `${age ? "L" : "M"}${x(age)} ${y(kept)}`).join("");

const names = computed(() => Object.keys(props.country.curves.brands).sort((a, b) => a.localeCompare(b, "es")));
const first = ref("");
const second = ref("");

/** Empieza por la marca del formulario y la compara con otra conocida. */
watch(
  [names, () => props.brand],
  () => {
    const has = (name: string) => names.value.includes(name);
    const popular = ["Toyota", "Chevrolet", "Volkswagen", ...names.value].filter(has);
    first.value = has(props.brand) ? props.brand : (popular[0] ?? "");
    if (!has(second.value) || second.value === first.value) {
      second.value = popular.find((name) => name !== first.value) ?? "";
    }
  },
  { immediate: true },
);

const lines = computed(() => [
  { id: "all", name: `Promedio de ${props.country.name}`, points: props.country.curves.all },
  { id: "second", name: second.value, points: props.country.curves.brands[second.value] ?? [] },
  { id: "first", name: first.value, points: props.country.curves.brands[first.value] ?? [] },
]);

const age = ref<number | null>(null);
function hover(event: PointerEvent) {
  const box = (event.currentTarget as SVGElement).getBoundingClientRect();
  const px = ((event.clientX - box.left) / box.width) * WIDTH;
  const near = Math.round(((px - LEFT) / (WIDTH - LEFT - RIGHT)) * LAST);
  age.value = near >= 0 && near <= LAST ? near : null;
}
const read = computed(() =>
  age.value === null
    ? []
    : lines.value
        .filter((line) => line.points[age.value!] !== undefined)
        .map((line) => ({ ...line, kept: line.points[age.value!]! }))
        .reverse(),
);
const summary = computed(() =>
  lines.value
    .filter((line) => line.points.length > 10)
    .map((line) => `${line.name}: ${Math.round(line.points[5]!)} % a los 5 años y ${Math.round(line.points[10]!)} % a los 10`)
    .join(". "),
);
</script>

<template>
  <figure v-enter>
    <figcaption>
      <b>Parte de su valor que conserva un auto con los años</b>
      <span class="keys">
        <label class="key first"><i></i><span class="sr-only">Primera marca</span>
          <select v-model="first"><option v-for="name in names" :key="name" :disabled="name === second">{{ name }}</option></select>
        </label>
        <label class="key second"><i></i><span class="sr-only">Segunda marca</span>
          <select v-model="second"><option v-for="name in names" :key="name" :disabled="name === first">{{ name }}</option></select>
        </label>
        <span class="key all"><i></i>Promedio de {{ country.name }}</span>
      </span>
    </figcaption>
    <div class="plot">
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        role="img"
        :aria-label="`Gráfico. ${summary}.`"
        @pointermove="hover"
        @pointerdown="hover"
        @pointerleave="age = null"
      >
        <g v-for="tick in [0, 25, 50, 75, 100]" :key="tick">
          <line :x1="LEFT" :x2="WIDTH - RIGHT" :y1="y(tick)" :y2="y(tick)" :stroke="tick ? '#d5dfe2' : '#75888f'" />
          <text :x="LEFT - 8" :y="y(tick) + 5" text-anchor="end">{{ tick }} %</text>
        </g>
        <text v-for="tick in [0, 5, 10, 15]" :key="tick" :x="x(tick)" :y="HEIGHT - 24" text-anchor="middle">{{ tick }}</text>
        <text :x="(LEFT + WIDTH - RIGHT) / 2" :y="HEIGHT - 4" text-anchor="middle">Años de uso</text>
        <line v-if="age !== null" :x1="x(age)" :x2="x(age)" :y1="TOP" :y2="HEIGHT - BOTTOM" stroke="#75888f" />
        <path v-for="line in lines" :key="`${line.id}-${line.name}`" :class="line.id" :d="path(line.points)" pathLength="1" />
        <circle v-for="point in read" :key="point.id" :class="point.id" :cx="x(age!)" :cy="y(point.kept)" r="5" />
      </svg>
      <div v-if="age !== null && read.length" class="tip" :class="{ flip: age > 7 }" :style="{ left: `${(x(age) / WIDTH) * 100}%` }">
        <b>{{ age === 0 ? "Recién comprado" : age === 1 ? "1 año" : `${age} años` }}</b>
        <span v-for="point in read" :key="point.id">{{ point.name }}: {{ Math.round(point.kept) }} %</span>
      </div>
    </div>
  </figure>
</template>

<style scoped>
figcaption b {
  display: block;
  margin-bottom: 0.6rem;
  font-weight: 600;
}
.keys {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1.3rem;
  margin-bottom: 0.8rem;
}
.key {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}
.key i {
  width: 22px;
  height: 4px;
  border-radius: 2px;
  background: var(--line);
}
.key select {
  min-height: 2.75rem;
  max-width: 10rem;
  padding: 0 0.5rem;
  border: 2px solid var(--borde);
  border-radius: 6px;
  background: #fff;
  color: var(--tinta);
  font: 600 1rem/1 "Barlow", sans-serif;
}
.first {
  --line: var(--dato);
}
.second {
  --line: var(--rojo);
}
.all {
  --line: #75888f;
}
.plot {
  position: relative;
}
svg {
  display: block;
  width: 100%;
  height: auto;
  touch-action: pan-y;
}
text {
  font: 500 15px "Barlow", sans-serif;
  fill: #465a62;
}
path {
  fill: none;
  stroke: var(--line);
  stroke-width: 3;
  stroke-linejoin: round;
  stroke-dasharray: 1;
}
circle {
  fill: var(--line);
  stroke: var(--papel);
  stroke-width: 2;
}
.tip {
  position: absolute;
  top: 6%;
  z-index: 1;
  display: grid;
  padding: 0.5rem 0.8rem;
  border-radius: 4px;
  background: var(--tinta);
  color: #fff;
  font-size: 0.92rem;
  white-space: nowrap;
  pointer-events: none;
  transform: translateX(12px);
}
.tip.flip {
  transform: translateX(calc(-100% - 12px));
}
/* Las líneas se trazan de nuevo a viejo, y otra vez al cambiar de marca. */
[data-enter="out"] path {
  opacity: 0;
}
[data-enter="in"] path {
  animation: draw 1.2s ease-in-out both;
}
@keyframes draw {
  from {
    stroke-dashoffset: 1;
  }
  to {
    stroke-dashoffset: 0;
  }
}
</style>
