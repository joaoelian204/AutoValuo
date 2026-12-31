<!-- De dónde sale el precio y qué no puede saber. -->
<template>
  <section class="how" aria-labelledby="how-title">
    <h2 id="how-title">De dónde sale el precio</h2>
    <p class="lead">
      Un modelo de aprendizaje automático comparó 299 ventas reales de vehículos usados y aprendió
      qué parte de su precio de nuevo conserva cada uno. En las pruebas, la mitad de
      sus estimaciones se alejó menos de un 12&nbsp;% del precio real.
    </p>
    <div class="lists">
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
h2 {
  font-size: clamp(2rem, 4vw, 3rem);
  margin-bottom: 0.8rem;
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
}
.lists {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.5rem 4rem;
  margin: 2rem 0;
}
ul {
  list-style: none;
}
li {
  padding: 0.6rem 0;
  border-top: 1px solid #a9bcc2;
}
</style>
