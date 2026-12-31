<!-- El frente del auto: faros, parrilla, emblema de la marca y placa con el año. -->
<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { SHAPES } from "../lib/bodies";

const props = defineProps<{ shape: (typeof SHAPES)["sedan"]; brand: string; year: string }>();

// Los emblemas pesan: se piden al elegir la primera marca.
const emblems = ref<Record<string, string>>({});
watch(
  () => props.brand,
  async (brand) => {
    if (!brand || Object.keys(emblems.value).length) return;
    emblems.value = await import("../data/emblems.json").then((file) => file.default, () => ({}));
  },
  { immediate: true },
);
const emblem = computed(() => emblems.value[props.brand]);
/** Sin emblema libre, la marca va escrita en una plaquita. */
const badge = computed(() => {
  const text = props.brand.toUpperCase();
  const size = Math.min(30, 250 / Math.max(text.length, 1));
  return { text, size, width: Math.max(80, text.length * size * 0.56 + 30) };
});
const outer = computed(() => 380 - props.shape.faceW);
const plate = computed(() => props.shape.bottom - 52);
</script>

<template>
  <g>
    <!-- Parrilla -->
    <g :transform="`translate(0 ${shape.sill})`">
      <g v-if="shape.grille === 'bar'">
        <path d="M232 14h296l-18 48H250z" fill="#171d1f" />
        <path d="M242 26h276M246 38h268M251 50h258" stroke="#5b6b70" stroke-width="3" />
      </g>
      <g v-else-if="shape.grille === 'big'">
        <path d="M236 6h288l14 24-26 64H248l-26-64z" fill="#171d1f" stroke="#c9d4d6" stroke-width="7" stroke-linejoin="round" />
        <path d="M236 32h288M244 52h272M252 72h256" stroke="#5b6b70" stroke-width="4" />
      </g>
      <g v-else-if="shape.grille === 'mouth'">
        <path d="M196 58q184-16 368 0l-34 50H230z" fill="#171d1f" />
        <path d="M214 74h332M222 90h316" stroke="#5b6b70" stroke-width="3" />
      </g>
      <g v-else>
        <rect x="262" y="18" width="236" height="16" rx="8" fill="#171d1f" />
        <path d="M250 74h260l-12 40H262z" fill="#171d1f" />
      </g>
    </g>

    <!-- Faros: el izquierdo y su reflejo -->
    <g v-for="side in [1, -1]" :key="side" :transform="side < 0 ? 'matrix(-1 0 0 1 760 0)' : undefined">
      <g :transform="`translate(${outer} ${shape.sill})`" stroke="#7d1a0e" stroke-width="4" stroke-linejoin="round">
        <g v-if="shape.lamp === 'wide'">
          <path d="M16 10c46-7 92-9 134-7l14 45c-48 8-100 8-146 0-6-12-6-26-2-38Z" fill="#f3f7f5" />
          <circle cx="82" cy="28" r="18" fill="#ffe9a8" stroke="#b9c7ca" /><circle class="beam" cx="82" cy="28" r="46" />
        </g>
        <g v-else-if="shape.lamp === 'round'">
          <circle cx="62" cy="36" r="38" fill="#f3f7f5" />
          <circle cx="62" cy="36" r="20" fill="#ffe9a8" stroke="#b9c7ca" /><circle class="beam" cx="62" cy="36" r="48" />
        </g>
        <g v-else-if="shape.lamp === 'slim'">
          <path d="M8 6 150 24q8 2 4 12l-6 12Q70 50 18 36 6 24 8 6Z" fill="#f3f7f5" />
          <path d="m36 20 92 14" stroke="#ffe9a8" stroke-width="11" stroke-linecap="round" />
          <circle class="beam" cx="78" cy="28" r="44" />
        </g>
        <g v-else>
          <path d="M12 12q0-6 6-6h84q8 0 8 8v58q0 8-8 8H24q-8 0-10-8Z" fill="#f3f7f5" />
          <circle cx="40" cy="42" r="17" fill="#ffe9a8" stroke="#b9c7ca" /><circle cx="82" cy="42" r="15" fill="#ffe9a8" stroke="#b9c7ca" />
          <circle class="beam" cx="60" cy="42" r="50" />
        </g>
      </g>
      <path :d="`M${outer + 34} ${shape.bottom - 28}h112`" stroke="#8c1f10" stroke-width="12" stroke-linecap="round" />
    </g>

    <!-- Marca -->
    <g v-if="brand" :key="brand" class="emblem" :style="{ transformOrigin: `380px ${shape.sill + shape.emblem}px` }">
      <g :transform="`translate(380 ${shape.sill + shape.emblem})`">
        <template v-if="emblem">
          <circle r="33" fill="#f6f9f9" stroke="#b9c7ca" stroke-width="4" />
          <path :d="emblem" fill="#17242a" transform="translate(-22 -22) scale(1.8333)" />
        </template>
        <template v-else>
          <rect :x="-badge.width / 2" y="-20" :width="badge.width" height="40" rx="8" fill="#f6f9f9" stroke="#b9c7ca" stroke-width="4" />
          <text :y="badge.size * 0.35" text-anchor="middle" class="badge" :font-size="badge.size">{{ badge.text }}</text>
        </template>
      </g>
    </g>

    <!-- Placa -->
    <rect x="292" :y="plate" width="176" height="62" rx="7" fill="#fbfcfa" stroke="#17242a" stroke-width="4" />
    <text x="380" :y="plate + 49" text-anchor="middle" class="plate">{{ year || "AÑO" }}</text>
  </g>
</template>

<style scoped>
.plate {
  font: 700 50px var(--rotulo);
  letter-spacing: 0.08em;
  fill: #17242a;
}
.badge {
  font-family: var(--rotulo);
  font-weight: 700;
  letter-spacing: 0.03em;
  fill: #17242a;
}
/* El emblema se encaja con un giro, como una pieza a presión. */
.emblem {
  animation: snap 0.55s cubic-bezier(0.2, 1.7, 0.4, 1);
}
@keyframes snap {
  from {
    opacity: 0;
    transform: scale(1.9) rotate(-25deg);
  }
}
.beam {
  fill: #ffe9a8;
  stroke: none;
  opacity: 0;
  transition: opacity 0.4s;
}
.priced:not(.loading) .beam {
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
</style>
