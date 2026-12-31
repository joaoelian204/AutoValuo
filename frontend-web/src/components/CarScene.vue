<!-- El auto de frente: cambia con el tipo elegido y lleva el emblema de su marca. -->
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { SHAPES, outline, priceSpot, type Body } from "../lib/bodies";
import { prefersReducedMotion } from "../lib/motion";
import CarFront from "./CarFront.vue";

const props = defineProps<{
  price: string;
  year: string;
  brand: string;
  body: Body | null;
  loading: boolean;
  outdated: boolean;
}>();

const type = computed<Body>(() => props.body ?? "sedan");
const shape = computed(() => SHAPES[type.value]);
const paths = computed(() => outline(shape.value));
const letters = computed(() => [...props.price]);
const spot = computed(() => priceSpot(shape.value, letters.value.length));
const bounce = ref<SVGGElement>();

// Al pintar el precio, el auto rebota sobre la suspensión.
watch(
  () => props.loading,
  (loading) => {
    if (loading || !props.price || prefersReducedMotion()) return;
    bounce.value?.animate(
      { transform: ["none", "translateY(9px)", "translateY(-6px)", "translateY(2px)", "none"] },
      { duration: 650, easing: "ease-out" },
    );
  },
);
</script>

<template>
  <svg viewBox="0 -24 760 524" :class="{ loading, outdated, priced: !!price }" :data-body="type" aria-hidden="true">
    <ellipse cx="380" cy="478" :rx="shape.faceW + 14" ry="20" fill="#20292b" opacity=".55" />
    <g :key="type" class="car">
      <g fill="#171d1f">
        <rect v-for="x in [380 - shape.faceW + 26, 354 + shape.faceW - shape.wheelW]" :key="x"
          :x="x" :y="shape.wheelTop" :width="shape.wheelW" :height="484 - shape.wheelTop" rx="20" />
      </g>
      <g ref="bounce">
        <!-- Lo que asoma por detrás de la cabina -->
        <g v-if="type === 'pickup'">
          <path d="M58 212q0-14 14-14h616q14 0 14 14v100H58z" fill="#a92313" />
          <path d="M176 190v-70q0-14 14-14h380q14 0 14 14v70" fill="none" stroke="#171d1f" stroke-width="13" />
        </g>
        <g v-else-if="type === 'suv'" fill="none" stroke="#171d1f" stroke-width="9" stroke-linecap="round">
          <path d="M196 14v-20h34M564 14v-20h-34" />
          <path d="M222-6h316" stroke-width="6" />
        </g>
        <g v-else-if="type === 'coupe'" fill="#a92313">
          <path d="M112 214q268-22 536 0l-8 16H120z" />
        </g>
        <g v-else-if="type === 'cabrio'" fill="#17242a">
          <rect x="222" y="82" width="104" height="96" rx="34" /><rect x="434" y="82" width="104" height="96" rx="34" />
        </g>

        <!-- Espejos -->
        <g v-for="side in [1, -1]" :key="side" :transform="side < 0 ? 'matrix(-1 0 0 1 760 0)' : undefined">
          <path :transform="`translate(${288 - shape.beltW} ${shape.belt - 258})`" fill="#a92313"
            :d="type === 'van'
              ? 'M122 232 62 214v-46q0-16-16-16H30q-16 0-16 16v62q0 16 16 16h92z'
              : 'M112 214 58 206c-16-2-22 6-22 18v16c0 12 8 16 20 16h50z'" />
        </g>

        <!-- Cabina y parabrisas -->
        <path :d="paths.cabin" :fill="type === 'cabrio' ? '#8c1f10' : '#c8301c'" />
        <path :d="paths.shine" fill="none" stroke="#e8674f" stroke-width="5" stroke-linecap="round" />
        <path :d="paths.glass" :fill="type === 'cabrio' ? '#2b5663' : '#17353f'" />
        <path :transform="`translate(0 ${shape.belt - 258}) translate(0 246) scale(1 ${(shape.belt - shape.roof - 40) / 184}) translate(0 -246)`"
          d="m262 61-84 180 50-4 92-180zM346 56l-90 178 22-1 90-178z" fill="#fff" opacity=".07" />

        <text v-if="price" :key="price" x="380" :y="spot.y" text-anchor="middle" class="price" :font-size="spot.size">
          <tspan v-for="(letter, i) in letters" :key="i" :style="{ '--i': i }">{{ letter }}</tspan>
        </text>
        <text v-else x="380" :y="spot.y" text-anchor="middle" class="price empty" :font-size="spot.size">$ ?</text>

        <!-- Limpiaparabrisas -->
        <g :transform="`translate(${380 - (380 * shape.beltW) / 288} ${shape.belt - 258}) scale(${shape.beltW / 288} 1)`"
          stroke="#0b1214" stroke-linecap="round" fill="none">
          <g class="wiper" style="transform-origin: 196px 244px">
            <path d="M196 244h172" stroke-width="6" /><path d="M236 238h146" stroke-width="5" />
          </g>
          <g class="wiper" style="transform-origin: 400px 240px">
            <path d="M400 240h172" stroke-width="6" /><path d="M440 234h146" stroke-width="5" />
          </g>
        </g>

        <path :d="paths.hood" fill="#d23a25" />
        <path :d="paths.creases" fill="none" stroke="#a92313" stroke-width="4" stroke-linecap="round" />
        <path :d="paths.face" fill="#c8301c" />
        <CarFront :shape="shape" :brand="brand" :year="year" />
      </g>
    </g>
  </svg>
</template>

<style scoped>
svg {
  display: block;
  width: 100%;
  height: auto;
  overflow: visible;
}
.price {
  font-family: var(--pincel);
  fill: #fff6d2;
  transition: opacity 0.25s;
}
.price tspan {
  animation: paint 0.12s calc(var(--i) * 70ms + 0.15s) both;
}
/* El auto nuevo entra desde el fondo y se asienta. */
.car {
  transform-origin: 380px 480px;
  animation: park 0.6s cubic-bezier(0.2, 1.3, 0.4, 1);
}
@keyframes park {
  from {
    opacity: 0;
    transform: scale(0.72);
  }
}
.empty {
  opacity: 0.45;
}
.loading .price {
  opacity: 0.12;
}
.outdated .price {
  opacity: 0.4;
}
.wiper {
  transition: transform 0.5s ease-out;
}
.loading .wiper {
  animation: wipe 0.75s ease-in-out infinite alternate;
}
@keyframes wipe {
  to {
    transform: rotate(-112deg);
  }
}
@keyframes paint {
  from {
    fill-opacity: 0;
  }
}
</style>
