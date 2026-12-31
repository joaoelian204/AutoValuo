<!-- Valor estimado del auto en los próximos cinco años. -->
<script setup lang="ts">
import { formatPrice } from "../lib/car";
import type { CountryInfo } from "../lib/catalog";
import { vEnter } from "../lib/motion";

const props = defineProps<{ projection: { years: number; price: number }[]; country: CountryInfo }>();
const share = (price: number) => `${(price / props.projection[0]!.price) * 100}%`;
</script>

<template>
  <section class="future" aria-labelledby="future-title">
    <div>
      <h2 id="future-title">Si te lo quedas</h2>
      <p>Así bajaría su valor si recorres unos 12.000 km cada año, a precios de hoy y sin contar la inflación.</p>
    </div>
    <ol v-enter>
      <li v-for="(point, i) in projection" :key="point.years" :style="{ '--i': i }">
        <b>{{ formatPrice(point.price, country) }}</b>
        <div class="track" aria-hidden="true">
          <i :class="{ now: i === 0 }" :style="{ '--share': share(point.price) }"></i>
        </div>
        <span>{{ i === 0 ? "Hoy" : point.years === 1 ? "1 año" : `${point.years} años` }}</span>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.future {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 2rem 4rem;
  align-items: end;
}
h2 {
  font-size: clamp(2rem, 4vw, 3rem);
  margin-bottom: 0.6rem;
}
ol {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: clamp(0.4rem, 1.5vw, 1.2rem);
  list-style: none;
  text-align: center;
}
b {
  font: 700 clamp(0.95rem, 1.55vw, 1.35rem) / 1 var(--rotulo);
}
.track {
  display: flex;
  align-items: end;
  height: 180px;
  margin: 0.5rem 0;
  border-bottom: 3px solid var(--tinta);
}
i {
  width: 100%;
  height: var(--share);
  background: var(--azul);
  border-radius: 4px 4px 0 0;
  transform-origin: bottom;
  transition: height 0.5s ease-out, transform 0.7s calc(var(--i) * 90ms) cubic-bezier(0.2, 1.25, 0.4, 1);
}
[data-enter="out"] i {
  transform: scaleY(0);
}
i.now {
  background: var(--rojo);
}
@media (max-width: 860px) {
  .future {
    grid-template-columns: 1fr;
  }
}
/* En el teléfono las barras van tumbadas: así caben precios de seis cifras. */
@media (max-width: 560px) {
  ol {
    grid-template-columns: 1fr;
    gap: 0.6rem;
  }
  li {
    display: grid;
    grid-template-columns: 3.4rem 1fr auto;
    align-items: center;
    gap: 0.7rem;
    text-align: left;
  }
  li span {
    order: -1;
  }
  b {
    order: 1;
    min-width: 6.6rem;
    font-size: 1.35rem;
    text-align: right;
  }
  .track {
    height: 1.9rem;
    margin: 0;
    border: solid var(--tinta);
    border-width: 0 0 0 3px;
  }
  i {
    width: var(--share);
    height: 100%;
    border-radius: 0 4px 4px 0;
    transform-origin: left;
  }
  [data-enter="out"] i {
    transform: scaleX(0);
  }
}
</style>
