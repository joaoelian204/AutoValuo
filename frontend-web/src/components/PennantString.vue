<!-- Guirnaldas de banderines: cuelgan en curva y se mecen con el viento. -->
<script setup lang="ts">
const SWAG = 320; // ancho de cada tramo
const DROP = 30; // cuánto cuelga en el centro
const SWAGS = 9;
const FLAGS = 7;
const COLORS = ["var(--rojo)", "#fff", "var(--azul)", "var(--amarillo)"];

const height = (t: number) => 4 * DROP * t * (1 - t);
const rope = Array.from(
  { length: SWAGS },
  (_, i) => `M${i * SWAG} 0Q${(i + 0.5) * SWAG} ${DROP * 2} ${(i + 1) * SWAG} 0`,
).join("");
const flags = Array.from({ length: SWAGS * FLAGS }, (_, i) => {
  const t = ((i % FLAGS) + 0.5) / FLAGS;
  const slope = (Math.atan((4 * DROP * (1 - 2 * t)) / SWAG) * 180) / Math.PI;
  return {
    place: `translate(${(Math.floor(i / FLAGS) + t) * SWAG} ${height(t)}) rotate(${slope})`,
    color: COLORS[i % COLORS.length],
    delay: `${(i % 5) * -0.55}s`,
  };
});
</script>

<template>
  <div class="string" aria-hidden="true">
    <svg :width="SWAG * SWAGS" height="84">
      <g v-for="(flag, i) in flags" :key="i" :transform="flag.place">
        <path d="M-15 0h30L0 37z" :fill="flag.color" :style="{ animationDelay: flag.delay }" />
      </g>
      <path class="rope" :d="rope" />
    </svg>
  </div>
</template>

<style scoped>
.string {
  display: flex;
  justify-content: center;
  height: 84px;
  overflow: hidden;
}
svg {
  flex: none;
}
g path {
  animation: sway 2.4s ease-in-out infinite alternate;
}
.rope {
  fill: none;
  stroke: var(--tinta);
  stroke-width: 3;
}
@keyframes sway {
  from {
    transform: skewX(-8deg);
  }
  to {
    transform: skewX(8deg) scaleY(0.93);
  }
}
</style>
