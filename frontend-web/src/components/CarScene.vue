<!-- El auto de frente, con el precio pintado en el parabrisas y el año en la placa. -->
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { prefersReducedMotion } from "../lib/motion";

const props = defineProps<{ price: string; year: string; loading: boolean; outdated: boolean }>();
const letters = computed(() => [...props.price]);
const size = computed(() => Math.min(98, 640 / letters.value.length));
const body = ref<SVGGElement>();

// Al pintar el precio, el auto rebota sobre la suspensión.
watch(
  () => props.loading,
  (loading) => {
    if (loading || !props.price || prefersReducedMotion()) return;
    body.value?.animate(
      { transform: ["none", "translateY(9px)", "translateY(-6px)", "translateY(2px)", "none"] },
      { duration: 650, easing: "ease-out" },
    );
  },
);
</script>

<template>
  <svg viewBox="0 0 760 500" :class="{ loading, outdated, priced: !!price }" aria-hidden="true">
    <ellipse cx="380" cy="478" rx="330" ry="20" fill="#20292b" opacity=".55" />
    <!-- Ruedas -->
    <g fill="#171d1f">
      <rect x="92" y="372" width="86" height="112" rx="20" />
      <rect x="582" y="372" width="86" height="112" rx="20" />
    </g>
    <g ref="body">
    <!-- Espejos -->
    <g fill="#a92313">
      <path d="M112 214 58 206c-16-2-22 6-22 18v16c0 12 8 16 20 16h50z" />
      <path d="m648 214 54-8c16-2 22 6 22 18v16c0 12-8 16-20 16h-50z" />
    </g>
    <!-- Techo y cabina -->
    <path d="M218 34c40-14 284-14 324 0 16 6 26 18 34 34l92 190H92l92-190c8-16 18-28 34-34Z" fill="#c8301c" />
    <path d="M230 40c60-10 240-10 300 0" fill="none" stroke="#e8674f" stroke-width="5" stroke-linecap="round" />
    <!-- Parabrisas -->
    <path d="M226 62c60-9 248-9 308 0 9 2 14 7 18 15l78 170c-90-13-410-13-500 0l78-170c4-8 9-13 18-15Z" fill="#17353f" />
    <path d="m262 61-84 180 50-4 92-180zM346 56l-90 178 22-1 90-178z" fill="#fff" opacity=".07" />

    <!-- Precio pintado -->
    <text v-if="price" :key="price" x="380" y="190" text-anchor="middle" class="price" :font-size="size">
      <tspan v-for="(letter, i) in letters" :key="i" :style="{ '--i': i }">{{ letter }}</tspan>
    </text>
    <text v-else x="380" y="190" text-anchor="middle" class="price empty" font-size="104">$ ?</text>

    <!-- Limpiaparabrisas -->
    <g stroke="#0b1214" stroke-linecap="round" fill="none">
      <g class="wiper" style="transform-origin: 196px 244px">
        <path d="M196 244h172" stroke-width="6" /><path d="M236 238h146" stroke-width="5" />
      </g>
      <g class="wiper" style="transform-origin: 400px 240px">
        <path d="M400 240h172" stroke-width="6" /><path d="M440 234h146" stroke-width="5" />
      </g>
    </g>

    <!-- Capó -->
    <path d="M92 258c96-26 480-26 576 0 16 20 26 46 28 74H64c2-28 12-54 28-74Z" fill="#d23a25" />
    <path d="M206 262c-16 20-26 42-30 66M554 262c16 20 26 42 30 66" fill="none" stroke="#a92313" stroke-width="4" stroke-linecap="round" />
    <!-- Frente -->
    <path d="M64 326c100-16 532-16 632 0 8 26 8 70 2 100-3 14-12 20-26 20H88c-14 0-23-6-26-20-6-30-6-74 2-100Z" fill="#c8301c" />
    <path d="M232 340h296l-18 48H250z" fill="#171d1f" />
    <path d="M242 352h276M246 364h268M251 376h258" stroke="#5b6b70" stroke-width="3" />
    <!-- Faros -->
    <g stroke="#7d1a0e" stroke-width="4">
      <path d="M80 336c46-7 92-9 134-7l14 45c-48 8-100 8-146 0-6-12-6-26-2-38Z" fill="#f3f7f5" />
      <path d="M680 336c-46-7-92-9-134-7l-14 45c48 8 100 8 146 0 6-12 6-26 2-38Z" fill="#f3f7f5" />
    </g>
    <g fill="#ffe9a8" stroke="#b9c7ca" stroke-width="4">
      <circle cx="146" cy="354" r="18" /><circle cx="614" cy="354" r="18" />
    </g>
    <path d="M96 418h118M546 418h118" stroke="#8c1f10" stroke-width="12" stroke-linecap="round" />
    <g class="beams" fill="#ffe9a8">
      <circle cx="146" cy="354" r="46" /><circle cx="614" cy="354" r="46" />
    </g>
    <!-- Placa -->
    <g>
      <rect x="292" y="394" width="176" height="62" rx="7" fill="#fbfcfa" stroke="#17242a" stroke-width="4" />
      <text x="380" y="443" text-anchor="middle" class="plate">{{ year || "AÑO" }}</text>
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
.empty {
  opacity: 0.45;
}
.loading .price {
  opacity: 0.12;
}
.outdated .price {
  opacity: 0.4;
}
.plate {
  font: 700 50px var(--rotulo);
  letter-spacing: 0.08em;
  fill: #17242a;
}
.beams {
  opacity: 0;
  transition: opacity 0.4s;
}
.priced:not(.loading) .beams {
  opacity: 0.35;
  animation: flash 0.9s;
}
@keyframes flash {
  0%,
  35%,
  70% {
    opacity: 0;
  }
  15%,
  50% {
    opacity: 0.7;
  }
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
