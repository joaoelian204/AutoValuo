<!-- Qué modelo se usa, con qué datos aprendió y qué no puede saber. -->
<script setup lang="ts">
import { vEnter } from "../lib/motion";
import SalesChart from "./SalesChart.vue";

defineProps<{ age?: number; kept?: number }>();
</script>

<template>
  <section aria-labelledby="how-title">
    <div class="intro">
      <div>
        <h2 id="how-title">Un modelo que aprendió de 299 ventas</h2>
        <p class="lead">
          AutoValúo usa un modelo predictivo de aprendizaje automático: una regresión Ridge. Primero
          estudió ventas reales y ahora estima qué parte de su precio de nuevo conserva tu auto.
        </p>
        <p>
          Para ponerlo a prueba, se le pidió el precio de ventas que no había visto. En la mitad de
          los casos se alejó menos de un 12&nbsp;% del precio real.
        </p>
      </div>
      <SalesChart :age="age" :kept="kept" />
    </div>

    <div v-enter class="lists">
      <div>
        <h3>Tiene en cuenta</h3>
        <ul>
          <li>Precio de nuevo y años de uso</li>
          <li>Kilómetros y dueños anteriores</li>
          <li>Combustible, transmisión y vendedor</li>
        </ul>
      </div>
      <div>
        <h3>No puede saber</h3>
        <ul>
          <li>Marca, modelo o equipamiento</li>
          <li>Choques, pintura o estado del motor</li>
          <li>Cómo está hoy el mercado de tu ciudad</li>
        </ul>
      </div>
    </div>
    <p>
      Las ventas son de la India y llegan hasta 2018. Es un proyecto académico: úsalo para
      orientarte, no como un avalúo oficial.
    </p>
  </section>
</template>

<style scoped>
.intro {
  display: grid;
  grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  gap: 2.5rem 4rem;
  align-items: center;
}
h2 {
  font-size: clamp(2.2rem, 4.4vw, 3.4rem);
  margin-bottom: 1rem;
}
h3 {
  font-size: 1.4rem;
  margin-bottom: 0.4rem;
}
p {
  max-width: 62ch;
}
.lead {
  font-size: 1.2rem;
  margin-bottom: 1rem;
}
.lists {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.5rem 4rem;
  margin: 3rem 0 2rem;
}
ul {
  list-style: none;
}
li {
  padding: 0.6rem 0;
  border-top: 1px solid #a9bcc2;
}
/* Cada línea se despliega desde la izquierda, como una lista que se va marcando. */
[data-enter] li {
  transition: clip-path 0.7s ease-out;
}
[data-enter] li:nth-child(2) {
  transition-delay: 0.12s;
}
[data-enter] li:nth-child(3) {
  transition-delay: 0.24s;
}
[data-enter="out"] li {
  clip-path: inset(0 100% 0 0);
}
[data-enter="in"] li {
  clip-path: inset(0);
}
@media (max-width: 860px) {
  .intro {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
