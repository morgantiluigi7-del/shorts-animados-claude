// Hoja del reparto para revisar personajes (no forma parte de ningún Short).
import React, { useEffect, useRef } from "react";
import { AbsoluteFill } from "remotion";
import { FAMILIA, dibujaPersona } from "./familia";
import { dibujaTestigo, POSE0, ANCHO } from "./personaje";

export const Reparto: React.FC = () => {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const g = ref.current!.getContext("2d")!;
    g.fillStyle = "#efe6d6"; g.fillRect(0, 0, 2400, 1100);
    const items: (() => void)[] = [];
    const nombres = Object.keys(FAMILIA);
    const caras = ["normal", "sonrisa", "sorpresa", "duda", "picaro", "sonrisa", "sorpresa"] as const;
    nombres.forEach((n, i) => items.push(() => dibujaPersona(g, FAMILIA[n], { ...POSE0, cara: caras[i], brazoI: [20, 10], brazoD: [i % 2 ? 80 : 20, 30] })));
    items.push(() => dibujaTestigo(g, { ...POSE0, cara: "sonrisa", brazoD: [100, 40] }));
    items.forEach((fn, i) => { g.save(); g.translate(i * 290 - 60, 60); g.scale(0.5, 0.5); fn(); g.restore(); });
    g.save(); g.translate(0, 0); g.restore();
  }, []);
  return <AbsoluteFill><canvas ref={ref} width={2400} height={600} /></AbsoluteFill>;
};
