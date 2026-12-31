// Medidas de cada tipo de auto visto de frente. Con ellas se dibuja la escena.

export const BODIES = ["sedan", "hatchback", "suv", "pickup", "van", "coupe", "cabrio"] as const;
export type Body = (typeof BODIES)[number];

interface Shape {
  /** Alturas: techo, base del parabrisas, borde del capó y parachoques. */
  roof: number;
  belt: number;
  sill: number;
  bottom: number;
  /** Medio ancho del techo, de la base del parabrisas y del frente. */
  roofW: number;
  beltW: number;
  faceW: number;
  wheelW: number;
  wheelTop: number;
  lamp: "wide" | "round" | "slim" | "tall";
  grille: "bar" | "big" | "mouth" | "flat";
  emblem: number;
}

export const SHAPES: Record<Body, Shape> = {
  sedan: { roof: 34, belt: 258, sill: 326, bottom: 446, roofW: 162, beltW: 288, faceW: 316, wheelW: 86, wheelTop: 372, lamp: "wide", grille: "bar", emblem: 34 },
  hatchback: { roof: 28, belt: 250, sill: 316, bottom: 444, roofW: 168, beltW: 252, faceW: 278, wheelW: 76, wheelTop: 380, lamp: "round", grille: "flat", emblem: 26 },
  suv: { roof: 8, belt: 226, sill: 288, bottom: 424, roofW: 198, beltW: 284, faceW: 318, wheelW: 98, wheelTop: 340, lamp: "tall", grille: "big", emblem: 42 },
  pickup: { roof: 6, belt: 206, sill: 262, bottom: 418, roofW: 176, beltW: 250, faceW: 330, wheelW: 108, wheelTop: 330, lamp: "tall", grille: "big", emblem: 50 },
  van: { roof: -14, belt: 246, sill: 300, bottom: 440, roofW: 238, beltW: 288, faceW: 300, wheelW: 78, wheelTop: 376, lamp: "tall", grille: "flat", emblem: 26 },
  coupe: { roof: 108, belt: 274, sill: 332, bottom: 448, roofW: 146, beltW: 290, faceW: 338, wheelW: 100, wheelTop: 360, lamp: "slim", grille: "mouth", emblem: 18 },
  cabrio: { roof: 122, belt: 274, sill: 332, bottom: 448, roofW: 176, beltW: 286, faceW: 330, wheelW: 92, wheelTop: 366, lamp: "slim", grille: "mouth", emblem: 18 },
};

const C = 380; // centro del dibujo

export function outline(shape: Shape) {
  const { roof, belt, sill, bottom, roofW, beltW, faceW } = shape;
  const l = (half: number) => C - half;
  const r = (half: number) => C + half;
  const edge = roofW + 34;
  const glass = roofW - 8;
  const middle = (sill + bottom) / 2;
  return {
    cabin: `M${l(roofW)} ${roof}Q${C} ${roof - 14} ${r(roofW)} ${roof}Q${r(edge - 12)} ${roof + 6} ${r(edge)} ${roof + 34}L${r(beltW)} ${belt}H${l(beltW)}L${l(edge)} ${roof + 34}Q${l(edge - 12)} ${roof + 6} ${l(roofW)} ${roof}Z`,
    shine: `M${l(roofW - 12)} ${roof + 7}Q${C} ${roof - 5} ${r(roofW - 12)} ${roof + 7}`,
    glass: `M${l(glass)} ${roof + 28}Q${C} ${roof + 17} ${r(glass)} ${roof + 28}Q${r(glass + 13)} ${roof + 30} ${r(glass + 19)} ${roof + 43}L${r(beltW - 38)} ${belt - 11}Q${C} ${belt - 24} ${l(beltW - 38)} ${belt - 11}L${l(glass + 19)} ${roof + 43}Q${l(glass + 13)} ${roof + 30} ${l(glass)} ${roof + 28}Z`,
    hood: `M${l(beltW)} ${belt}Q${C} ${belt - 38} ${r(beltW)} ${belt}Q${r(faceW - 4)} ${belt + 26} ${r(faceW)} ${sill + 6}H${l(faceW)}Q${l(faceW - 4)} ${belt + 26} ${l(beltW)} ${belt}Z`,
    creases: `M${l(beltW * 0.6)} ${belt + 4}q-16 ${(sill - belt) * 0.35}-30 ${sill - belt - 4}M${r(beltW * 0.6)} ${belt + 4}q16 ${(sill - belt) * 0.35} 30 ${sill - belt - 4}`,
    face: `M${l(faceW)} ${sill}Q${C} ${sill - 24} ${r(faceW)} ${sill}Q${r(faceW + 10)} ${middle} ${r(faceW)} ${bottom - 18}Q${r(faceW - 5)} ${bottom} ${r(faceW - 26)} ${bottom}H${l(faceW - 26)}Q${l(faceW - 5)} ${bottom} ${l(faceW)} ${bottom - 18}Q${l(faceW + 10)} ${middle} ${l(faceW)} ${sill}Z`,
  };
}

/** Sitio y tamaño de lo que se pinta en el parabrisas. */
export function priceSpot(shape: Shape, letters: number) {
  const top = shape.roof + 24;
  const low = shape.belt - 22;
  const width = shape.roofW + shape.beltW - 60;
  const size = Math.min(98, (low - top) * 0.62, (width * 1.55) / Math.max(letters, 4));
  return { size, y: (top + low) / 2 + size * 0.36 };
}
