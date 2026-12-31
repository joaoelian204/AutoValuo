<!-- Cuerda de banderines que se mece con el viento. -->
<template>
  <div class="string" aria-hidden="true">
    <i v-for="n in 48" :key="n" :style="{ '--i': n % 7 }"></i>
  </div>
</template>

<style scoped>
.string {
  display: flex;
  justify-content: center;
  gap: 10px;
  height: 48px;
  overflow: hidden;
  border-top: 3px solid var(--tinta);
}
i {
  flex: none;
  width: 42px;
  height: 38px;
  background: var(--rojo);
  clip-path: polygon(0 0, 100% 0, 50% 100%);
  transform-origin: top;
  animation: sway 2.6s calc(var(--i) * -0.37s) ease-in-out infinite alternate;
}
i:nth-child(4n + 2) {
  background: var(--amarillo);
}
i:nth-child(4n + 3) {
  background: var(--azul);
}
i:nth-child(4n) {
  background: #fff;
}
@keyframes sway {
  from {
    transform: skewX(-9deg);
  }
  to {
    transform: skewX(9deg) scaleY(0.94);
  }
}
</style>
