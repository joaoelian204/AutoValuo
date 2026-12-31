<!-- Las ventas con las que aprendió el modelo, su línea y, si se ha calculado, tu auto. -->
<script setup lang="ts">
import { computed, ref } from "vue";
import data from "../data/sales.json";
import { vEnter } from "../lib/motion";

const props = defineProps<{ age?: number; kept?: number }>();

// En el teléfono el dibujo es más estrecho, para que letras y puntos no se encojan.
const small = matchMedia("(max-width: 560px)").matches;
const WIDTH = small ? 360 : 640;
const HEIGHT = small ? 340 : 380;
const LEFT = 52;
const RIGHT = 16;
const TOP = 14;
const BOTTOM = 46;
const LAST_AGE = data.line.length - 1;

const x = (age: number) => LEFT + 12 + (age / LAST_AGE) * (WIDTH - LEFT - RIGHT - 24);
const y = (kept: number) => TOP + (1 - kept / 100) * (HEIGHT - TOP - BOTTOM);

const dots = (data.sales as [number, number][]).map(([age, kept], i) => ({
  age,
  kept,
  // Muchas ventas comparten edad: se separan un poco para que no se tapen.
  cx: x(age) + (((i * 7) % 11) - 5) * (small ? 0.9 : 1.5),
  cy: y(kept),
}));
const line = data.line.map((kept, age) => `${age ? "L" : "M"}${x(age)} ${y(kept)}`).join("");

const mine = computed(() => {
  if (props.age === undefined || props.kept === undefined) return null;
  const cx = x(Math.min(props.age, LAST_AGE));
  return { cx, cy: y(props.kept * 100), left: cx > WIDTH * 0.7 };
});

const hovered = ref<(typeof dots)[number] | null>(null);
function hover(event: PointerEvent) {
  const box = (event.currentTarget as SVGElement).getBoundingClientRect();
  const px = ((event.clientX - box.left) / box.width) * WIDTH;
  const py = ((event.clientY - box.top) / box.height) * HEIGHT;
  let best = 26;
  hovered.value = null;
  for (const dot of dots) {
    const distance = Math.hypot(dot.cx - px, dot.cy - py);
    if (distance < best) {
      best = distance;
      hovered.value = dot;
    }
  }
}
const years = (age: number) => (age === 1 ? "1 año" : `${age} años`);
</script>

<template>
  <figure v-enter>
    <figcaption>
      <b>Parte del precio de nuevo que conserva cada vehículo</b>
      <span class="key"><i class="dot"></i>Venta real</span>
      <span class="key"><i class="stroke"></i>Lo que aprendió el modelo</span>
    </figcaption>
    <div class="plot">
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        role="img"
        aria-label="Gráfico de 299 ventas. Un auto corriente conserva cerca del 57 % de su precio a los 5 años y del 33 % a los 10."
        @pointermove="hover"
        @pointerdown="hover"
        @pointerleave="hovered = null"
      >
        <g v-for="tick in [0, 25, 50, 75, 100]" :key="tick">
          <line :x1="LEFT" :x2="WIDTH - RIGHT" :y1="y(tick)" :y2="y(tick)" :stroke="tick ? '#d5dfe2' : '#75888f'" />
          <text :x="LEFT - 8" :y="y(tick) + 5" text-anchor="end">{{ tick }} %</text>
        </g>
        <text v-for="age in [0, 5, 10, 15]" :key="age" :x="x(age)" :y="HEIGHT - 24" text-anchor="middle">{{ age }}</text>
        <text :x="(LEFT + WIDTH - RIGHT) / 2" :y="HEIGHT - 4" text-anchor="middle">Años de uso</text>

        <circle
          v-for="(dot, i) in dots"
          :key="i"
          class="sale"
          :cx="dot.cx"
          :cy="dot.cy"
          r="4"
          :style="{ '--i': dot.age }"
        />
        <path class="halo" :d="line" />
        <path class="model" :d="line" pathLength="1" />
        <circle v-if="hovered" :cx="hovered.cx" :cy="hovered.cy" r="6" class="focus" />
        <g v-if="mine" :key="`${mine.cx}-${mine.cy}`" class="mine">
          <circle class="ring" :cx="mine.cx" :cy="mine.cy" r="9" />
          <circle :cx="mine.cx" :cy="mine.cy" r="9" />
          <text :x="mine.cx + (mine.left ? -16 : 16)" :y="mine.cy + 6" :text-anchor="mine.left ? 'end' : 'start'">Tu auto</text>
        </g>
      </svg>
      <p
        v-if="hovered"
        class="tip"
        :style="{ left: `${(hovered.cx / WIDTH) * 100}%`, top: `${(hovered.cy / HEIGHT) * 100}%` }"
        :class="{ flip: hovered.cx > WIDTH / 2 }"
      >
        {{ years(hovered.age) }} de uso: conserva el {{ Math.round(hovered.kept) }} %
      </p>
    </div>
  </figure>
</template>

<style scoped>
figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem 1.3rem;
  margin-bottom: 0.8rem;
}
figcaption b {
  flex-basis: 100%;
  font-weight: 600;
}
.key {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}
.dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--dato);
}
.stroke {
  width: 22px;
  height: 3px;
  background: var(--tinta);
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
.sale {
  fill: var(--dato);
  fill-opacity: 0.55;
}
.halo,
.model {
  fill: none;
  stroke-linejoin: round;
}
.halo {
  stroke: var(--papel);
  stroke-width: 7;
  stroke-opacity: 0.8;
}
.model {
  stroke: var(--tinta);
  stroke-width: 3;
  stroke-dasharray: 1;
}
.focus {
  fill: var(--dato);
  stroke: var(--papel);
  stroke-width: 2;
}
.mine circle {
  fill: var(--rojo);
  stroke: var(--papel);
  stroke-width: 3;
}
.mine text {
  font: 700 23px var(--rotulo);
  fill: var(--tinta);
  paint-order: stroke;
  stroke: var(--papel);
  stroke-width: 6px;
}
.mine .ring {
  transform-box: fill-box;
  transform-origin: center;
  animation: ring 1.8s ease-out infinite;
}
.tip {
  position: absolute;
  z-index: 1;
  padding: 0.35rem 0.7rem;
  border-radius: 4px;
  background: var(--tinta);
  color: #fff;
  font-size: 0.92rem;
  white-space: nowrap;
  pointer-events: none;
  transform: translate(12px, -120%);
}
.tip.flip {
  transform: translate(calc(-100% - 12px), -120%);
}
/* Las ventas caen de la más nueva a la más vieja y luego se traza la línea. */
[data-enter="out"] :is(.sale, .model, .halo, .mine) {
  opacity: 0;
}
[data-enter="in"] .sale {
  animation: fall 0.6s calc(var(--i) * 60ms) cubic-bezier(0.3, 1.3, 0.5, 1) both;
}
[data-enter="in"] .model {
  animation: draw 1.3s 0.9s ease-in-out both;
}
[data-enter="in"] :is(.halo, .mine) {
  animation: show 0.4s 1.9s both;
}
@keyframes fall {
  from {
    opacity: 0;
    transform: translateY(-70px);
  }
}
@keyframes draw {
  from {
    stroke-dashoffset: 1;
  }
  to {
    stroke-dashoffset: 0;
  }
}
@keyframes show {
  from {
    opacity: 0;
  }
}
@keyframes ring {
  from {
    opacity: 0.7;
  }
  to {
    opacity: 0;
    transform: scale(2.8);
  }
}
</style>
