<!-- Marca: un auto de frente con la V pintada en el parabrisas, como el precio. -->
<template>
  <a class="logo" href="/" aria-label="AutoValúo, inicio">
    <svg viewBox="0 0 64 64" aria-hidden="true">
      <path fill="#0b1214" d="M9 46h12v10a3 3 0 0 1-3 3h-6a3 3 0 0 1-3-3zM43 46h12v10a3 3 0 0 1-3 3h-6a3 3 0 0 1-3-3z" />
      <path fill="#d8331d" d="M20 11h24c3.200 0 5.400 1.600 6.500 4.500L56 30c3.700 1.500 5 4.500 5 8.500V48c0 2.500-1.500 4-4 4H7c-2.500 0-4-1.500-4-4v-9.500c0-4 1.300-7 5-8.500l5.500-14.500C14.600 12.600 16.800 11 20 11Z" />
      <path fill="#12303a" d="M21.500 16h21c1.700 0 2.800.8 3.400 2.400L50 30H14l4.100-11.600c.600-1.600 1.700-2.400 3.400-2.400Z" />
      <path class="lights" fill="#ffe9a8" d="M7.500 36 21 38.500V44H10.500a3 3 0 0 1-3-3zM56.500 36 43 38.500V44h10.500a3 3 0 0 0 3-3z" />
      <path fill="#12303a" d="M26 41h12v3H26z" />
      <path class="paint" pathLength="1" d="M23 17.500c2.500 2.500 5 5.500 7 9C34.500 18 40.500 11 49 4.500" />
    </svg>
    <span aria-hidden="true">Auto<b>Valúo</b></span>
  </a>
</template>

<style scoped>
.logo {
  display: inline-flex;
  align-items: center;
  gap: 0.7rem;
  color: #fff;
  text-decoration: none;
}
svg {
  width: 52px;
  height: 52px;
  overflow: visible;
}
span {
  display: inline-flex;
  align-items: baseline;
  font: 800 2.1rem/1 var(--rotulo);
  letter-spacing: 0.005em;
}
b {
  margin-left: 0.06em;
  color: var(--amarillo);
  font: 400 1.95rem/1 var(--pincel);
  transform: rotate(-3deg);
  transform-origin: left bottom;
}
.paint {
  fill: none;
  stroke: var(--amarillo);
  stroke-width: 6.5;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 1;
  animation: paint 0.7s 0.5s cubic-bezier(0.5, 0, 0.2, 1) backwards;
}
/* Al pasar por encima, guiña las luces y vuelve a pintar la V. */
.logo:hover .paint,
.logo:focus-visible .paint {
  animation: repaint 0.6s cubic-bezier(0.5, 0, 0.2, 1);
}
.logo:hover .lights,
.logo:focus-visible .lights {
  animation: flash 0.6s steps(1);
}
@keyframes paint {
  from {
    stroke-dashoffset: 1;
    opacity: 0;
  }
  1% {
    opacity: 1;
  }
}
@keyframes repaint {
  from {
    stroke-dashoffset: 1;
  }
}
@keyframes flash {
  0%,
  50% {
    fill: #fff;
  }
  25%,
  75% {
    fill: #8c6a2a;
  }
}
@media (max-width: 480px) {
  .logo {
    gap: 0.5rem;
  }
  svg {
    width: 42px;
    height: 42px;
  }
  span {
    font-size: 1.65rem;
  }
  b {
    font-size: 1.5rem;
  }
}
</style>
