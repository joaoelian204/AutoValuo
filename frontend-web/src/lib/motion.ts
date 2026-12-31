// Animaciones que dependen de lo que se ve o de un valor que cambia.
import { onUnmounted, ref, watch, type Directive, type Ref } from "vue";

export const prefersReducedMotion = () =>
  matchMedia("(prefers-reduced-motion: reduce)").matches;

const observer = new IntersectionObserver(
  (entries) => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting) continue;
      (target as HTMLElement).dataset.enter = "in";
      observer.unobserve(target);
    }
  },
  { rootMargin: "0px 0px -12% 0px" },
);

/** v-enter: espera fuera de escena hasta que la pieza aparece en pantalla. */
export const vEnter: Directive<HTMLElement> = {
  mounted(element) {
    if (prefersReducedMotion()) return;
    element.dataset.enter = "out";
    observer.observe(element);
  },
  unmounted: (element) => observer.unobserve(element),
};

/** Cuenta desde el valor anterior hasta el nuevo. */
export function useCountUp(source: Ref<number>, duration = 900) {
  const shown = ref(prefersReducedMotion() ? source.value : 0);
  let frame = 0;

  function run(target: number) {
    cancelAnimationFrame(frame);
    if (prefersReducedMotion()) {
      shown.value = target;
      return;
    }
    const from = shown.value;
    const start = performance.now();
    const step = (now: number) => {
      const progress = Math.min(Math.max((now - start) / duration, 0), 1);
      shown.value = from + (target - from) * (1 - (1 - progress) ** 3);
      if (progress < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }

  watch(source, run, { immediate: true });
  onUnmounted(() => cancelAnimationFrame(frame));
  return shown;
}
