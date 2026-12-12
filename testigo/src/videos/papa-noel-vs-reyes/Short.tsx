// Short «Papá Noel vs Reyes Magos» (Testigo del Pasado). 1080x1920, 30 fps, voz Enzo (64,37 s).
// Guion y planos: /mnt/project-files/shorts/papa-noel-vs-reyes/GUION.md (v2). Tiempos de frase: tiempos_voz.json.
// Un solo lienzo 3D con varios decorados que se encienden por plano; personajes y atrezo en tarjetas 2D.
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, Audio, continueRender, delayRender, getInputProps, interpolate, staticFile, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { BlendFunction, BloomEffect, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { InkPass, noInkFallback } from "../puente/ink";
import { LensBlur } from "../puente/lensblur";
import { GradeEffect, GRADES } from "../puente/grade";
import { TONE, CHAR, twoTone } from "../puente/shade";
import { ctex } from "../puente/paint";
import { Mundo } from "../testigo/mundo";
import { POSE0, Pose, dibujaTestigo, ANCHO, ROJO, DORADO } from "../testigo/personaje";
import { FAMILIA, dibujaPersona } from "../testigo/familia";
import { Tarjeta } from "../testigo/tarjeta";
import * as A from "../testigo/atrezo";
import { modelo, CAMELLOS, NombreModelo } from "../testigo/modelos";

export const FPS = 30;
export const DURACION = 64.45;
export const SHORT_FRAMES = Math.ceil(DURACION * FPS);

// ---------------- utilidades ----------------
type V3 = [number, number, number];
const cl = (x: number) => Math.max(0, Math.min(1, x));
const sm = (x: number) => { const u = cl(x); return u * u * u * (u * (u * 6 - 15) + 10); };
const seg = (t: number, a: number, b: number) => cl((t - a) / (b - a));
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const mix3 = (a: V3, b: V3, t: number): V3 => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
const P = (o: Partial<Pose> = {}): Pose => ({ ...POSE0, brazoI: [8, 6], brazoD: [8, 6], ...o });
const habla = (f: number, on: boolean) => (on ? 7 * Math.abs(Math.sin(f / 3.2)) : 0);
const pestaneo = (f: number, k = 0) => (f + k * 31) % 97 < 2;

// ---------------- ambientes de luz ----------------
type Amb = "interior" | "azul" | "noche" | "atardecer" | "dia" | "polar";
type AmbDef = { lit: V3; shade: V3; lift: V3; sol: string; solI: number; solP: V3; hemiA: string; hemiB: string; hemiI: number; fog: string; fogN: number; fogF: number; bg: string; grade: "golden" | "day"; tint: V3 };
const AMB: Record<Amb, AmbDef> = {
  interior: { lit: [1.45, 1.12, 0.82], shade: [0.34, 0.27, 0.5], lift: [0.04, 0.03, 0.08], sol: "#ffd9a8", solI: 2.4, solP: [-4, 7, 6], hemiA: "#ffe3c0", hemiB: "#5a3f6a", hemiI: 0.6, fog: "#3a2440", fogN: 12, fogF: 60, bg: "#1a1020", grade: "golden", tint: [1.0, 0.86, 0.7] },
  azul: { lit: [0.75, 0.9, 1.45], shade: [0.16, 0.18, 0.45], lift: [0.02, 0.03, 0.09], sol: "#9fb4ff", solI: 1.6, solP: [-4, 7, 6], hemiA: "#90a8ff", hemiB: "#20183a", hemiI: 0.45, fog: "#141a3a", fogN: 10, fogF: 50, bg: "#0b1028", grade: "golden", tint: [0.8, 0.88, 1.1] },
  noche: { lit: [1.3, 1.3, 1.6], shade: [0.3, 0.3, 0.6], lift: [0.05, 0.06, 0.13], sol: "#d0d8ff", solI: 2.6, solP: [5, 9, 6], hemiA: "#8a96d8", hemiB: "#3a2a44", hemiI: 0.8, fog: "#101a3a", fogN: 18, fogF: 80, bg: "#0b1430", grade: "golden", tint: [0.9, 0.92, 1.05] },
  atardecer: { lit: [1.6, 1.1, 0.72], shade: [0.45, 0.3, 0.52], lift: [0.06, 0.03, 0.06], sol: "#ffb070", solI: 2.6, solP: [-8, 5, 4], hemiA: "#ffcf9a", hemiB: "#6a3f5a", hemiI: 0.6, fog: "#e59a6a", fogN: 25, fogF: 110, bg: "#f2a26e", grade: "golden", tint: [1.05, 0.88, 0.72] },
  dia: { lit: [1.4, 1.32, 1.15], shade: [0.42, 0.44, 0.66], lift: [0.05, 0.05, 0.08], sol: "#fff2d8", solI: 2.8, solP: [5, 10, 6], hemiA: "#dfefff", hemiB: "#8a7a6a", hemiI: 0.7, fog: "#bcd2ee", fogN: 30, fogF: 140, bg: "#9cc4ee", grade: "day", tint: [1.0, 0.95, 0.88] },
  polar: { lit: [0.95, 1.2, 1.45], shade: [0.2, 0.28, 0.5], lift: [0.03, 0.05, 0.1], sol: "#a8e4ff", solI: 2.0, solP: [-5, 9, 5], hemiA: "#7fd6c8", hemiB: "#1a2240", hemiI: 0.6, fog: "#0a1a30", fogN: 20, fogF: 90, bg: "#061226", grade: "day", tint: [0.88, 0.95, 1.08] },
};

// ---------------- planos (tiempos en segundos de la voz) ----------------
type Key = { t: number; pos: V3; look: V3; fov?: number };
type Plano = { id: string; ini: number; fin: number; amb: Amb; amb2?: [Amb, number, number]; ver: string[]; cam: Key[]; foco?: V3; act: (c: Ctx) => void };
type Ctx = { T: number; t: number; f: number; cam: THREE.PerspectiveCamera };

const camAt = (keys: Key[], t: number) => {
  let i = 0; while (i < keys.length - 2 && t > keys[i + 1].t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)];
  const u = b === a ? 0 : sm((t - a.t) / (b.t - a.t));
  return { pos: mix3(a.pos, b.pos, u), look: mix3(a.look, b.look, u), fov: mix(a.fov ?? 40, b.fov ?? 40, u) };
};

// mesa del comedor (dentro del salón de Mundo): x -1,3..1,3; z -0,95..0,15; tablero a 0,775 m
const MESA_Y = 0.775;
const lam = (p: THREE.MeshLambertMaterialParameters) => twoTone(new THREE.MeshLambertMaterial(p));
const mantel = () => ctex("mantel", 512, 256, (g) => {
  g.fillStyle = "#f6efe2"; g.fillRect(0, 0, 512, 256);
  g.fillStyle = ROJO; g.fillRect(0, 0, 512, 22); g.fillRect(0, 234, 512, 22); g.fillRect(0, 0, 22, 256); g.fillRect(490, 0, 22, 256);
  g.fillStyle = DORADO; for (let x = 40; x < 480; x += 40) { g.beginPath(); g.arc(x, 11, 5, 0, 7); g.fill(); g.beginPath(); g.arc(x, 245, 5, 0, 7); g.fill(); }
});
function construyeMesa() {
  const m = new THREE.Group();
  const tela = lam({ map: mantel() });
  const tab = new THREE.Mesh(new THREE.BoxGeometry(2.7, 0.04, 1.2), tela); tab.position.set(0, MESA_Y - 0.02, -0.4);
  const falda = new THREE.Mesh(new THREE.BoxGeometry(2.72, 0.32, 1.22), lam({ color: "#efe4d0" })); falda.position.set(0, MESA_Y - 0.2, -0.4);
  const patas = lam({ color: "#5a3a22" });
  for (const x of [-1.25, 1.25]) for (const z of [-0.92, 0.12]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.07, MESA_Y - 0.35, 0.07), patas); p.position.set(x, (MESA_Y - 0.35) / 2, z); m.add(p); }
  m.add(tab, falda);
  const loza = lam({ color: "#fbf8f1" }), vidrio = lam({ color: "#cfe6f2" }), vino = lam({ color: "#7a1626" });
  [[-0.9, -0.15], [-0.3, -0.2], [0.35, -0.2], [0.95, -0.15], [-0.9, -0.7], [0.9, -0.7]].forEach(([x, z]) => {
    const pl = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.1, 0.018, 24), loza); pl.position.set(x, MESA_Y + 0.009, z); m.add(pl);
  });
  [[-0.6, -0.05], [0.65, -0.05], [-0.1, -0.75], [0.3, -0.7]].forEach(([x, z]) => {
    const pie = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.035, 0.1, 12), vidrio); pie.position.set(x, MESA_Y + 0.05, z);
    const copa = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.03, 0.09, 16), vidrio); copa.position.set(x, MESA_Y + 0.145, z);
    const v = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.03, 0.05, 16), vino); v.position.set(x, MESA_Y + 0.13, z);
    m.add(pie, copa, v);
  });
  m.traverse((o) => { const me = o as THREE.Mesh; if (me.isMesh) { me.castShadow = true; me.receiveShadow = true; } });
  return m;
}

type Modelos = Record<string, { objeto: THREE.Object3D; pon: (t: number, porClip?: Record<string, number>) => void }>;
const LISTA: [string, NombreModelo, Record<string, string> | null][] = [
  ["calle", "calle_espanola_noche", null], ["desierto", "desierto_oriente", null], ["palacio", "palacio_oriental", null],
  ["cam1", "camello", CAMELLOS.melchor], ["cam2", "camello", CAMELLOS.gaspar], ["cam3", "camello", CAMELLOS.baltasar],
  ["carroza", "carroza_cabalgata", null], ["balcon", "balcon_espanol", null], ["antorcha1", "fuego_chimenea", null], ["antorcha2", "fuego_chimenea", null],
  ["aurora", "aurora_boreal", null], ["taller", "polo_norte_taller", null], ["trineo", "trineo_papanoel", null], ["sol", "puerta_del_sol_reloj", null],
  ["regalos1", "kit_regalos", null], ["regalos2", "kit_regalos", null], ["regalos3", "kit_regalos", null], ["cartera", "cartera", null],
  ["estrella", "estrella_belen", null], ["copos", "copos_nieve", null],
];

function crearReparto() {
  const persona = (n: string) => new Tarjeta<Pose>(ANCHO, 1000, (g, p) => dibujaPersona(g, FAMILIA[n], p), { base: 975, sombra: 0.9 });
  return {
    testigo: new Tarjeta<Pose>(ANCHO, 1000, (g, p) => dibujaTestigo(g, p), { base: 975, sombra: 0.9, k: 1.6 }),
    abuelo: persona("abuelo"), primo: persona("primo"), tia: persona("tia"), cunado: persona("cunado"), padre: persona("padre"),
    nina: persona("nina"), nino: persona("nino"), melchor: persona("melchor"), gaspar: persona("gaspar"), baltasar: persona("baltasar"), obispo: persona("obispo"),
    turron: new Tarjeta<0>(360, 170, (g) => A.turron(g)),
    movil: new Tarjeta<{ hoja: number }>(260, 440, A.movil),
    cartelViejo: new Tarjeta<0>(520, 720, (g) => A.cartelViejo(g)),
    cartel1931: new Tarjeta<0>(560, 760, (g) => A.cartel1931(g), { sombra: 1.0 }),
    reloj: new Tarjeta<{ ang: number }>(420, 420, A.reloj),
    cartaA: new Tarjeta<{ color: string; dibujo: "estrella" | "arbol" }>(240, 300, A.carta),
    cartaB: new Tarjeta<{ color: string; dibujo: "estrella" | "arbol" }>(240, 300, A.carta),
    lupa: new Tarjeta<0>(300, 440, (g) => A.lupa(g)),
    bolsa: new Tarjeta<0>(220, 240, (g) => A.bolsa(g)),
    periodico: new Tarjeta<0>(900, 1150, (g) => A.periodico(g), { k: 0.9 }),
    fig: [0, 1, 2, 3].map(() => new Tarjeta<{ brilla: boolean }>(160, 260, A.figurita)),
    silbato: new Tarjeta<0>(160, 110, (g) => A.silbato(g)),
  };
}
type Reparto = ReturnType<typeof crearReparto>;

function crearPlanos(R: Reparto, M: Modelos, mundo: Mundo, extra: { aceituna: THREE.Mesh; semaforo: THREE.Group; nieve: THREE.Mesh }): Plano[] {
  const C = ["comedor"]; // decorado del comedor (salón de Mundo + mesa)
  const fam = (f: number, hablaQuien = "", gestos: Record<string, Partial<Pose>> = {}) => {
    const base: [keyof Reparto, V3, number][] = [["abuelo", [-0.95, 0, -1.2], -0.3], ["tia", [-0.32, 0, -1.25], 0.2], ["cunado", [0.32, 0, -1.25], -0.2], ["primo", [0.95, 0, -1.2], 0.3]];
    base.forEach(([n, pos, mira], i) => (R[n] as Tarjeta<Pose>).pon(P({ mira, rebote: habla(f, hablaQuien === n), parpadeo: pestaneo(f, i), ...gestos[n as string] }), pos, ctxCam, { escala: 1.25 }));
  };
  let ctxCam: THREE.Camera = new THREE.PerspectiveCamera();
  const T0 = (c: Ctx) => { ctxCam = c.cam; };
  const mini = 0.17; // Testigo en miniatura sobre la mesa
  const olivaPos = (T: number): V3 => {
    const u = seg(T, 6.5, 8.0), v = seg(T, 8.0, 8.9);
    return [mix(0.1, 0.55, u), MESA_Y + 0.025 - 0.78 * v * v, mix(-0.25, 0.22, u) + 0.1 * v];
  };
  return [
    { id: "1 gancho", ini: 0, fin: 5.62, amb: "interior", ver: C, foco: [0.3, 0.8, 0.0],
      cam: [{ t: 0, pos: [0.7, 1.1, 2.3], look: [-0.15, 1.0, -1.0], fov: 44 }, { t: 5.62, pos: [0.35, 1.0, 1.35], look: [-0.15, 0.98, -1.0], fov: 42 }],
      act: (c) => { T0(c); const { T, f } = c;
        fam(f, T > 3.4 ? "tia" : "", { abuelo: { brazoD: [155 + 10 * Math.sin(f / 4), 20], cara: "duda", inclina: -8 }, tia: { brazoD: [95, 0], cara: "picaro" }, cunado: { brazoI: [95, 0], cara: "duda" } });
        R.turron.pon(0, [-0.15, MESA_Y, -0.05], c.cam, { escala: 0.9 });
        M.cartera.objeto.visible = true; M.cartera.objeto.position.set(0.33, MESA_Y, 0.0); M.cartera.objeto.scale.setScalar(0.5); M.cartera.objeto.rotation.set(0, -0.35, 0); M.cartera.pon(0, { abrir: 0, polilla_vuela: 0 });
        const asoma = Math.max(sm(seg(T, 0.6, 1.0)) * (1 - sm(seg(T, 2.0, 2.4))), sm(seg(T, 2.9, 3.3)) * (1 - sm(seg(T, 4.4, 4.8))));
        const lado = T < 2.6 ? -1 : 1;
        R.testigo.pon(P({ cara: "picaro", mira: lado, inclina: 10 * lado, parpadeo: pestaneo(f) }), [-0.15 + lado * 0.45 * asoma, MESA_Y, -0.08], c.cam, { escala: 0.2 });
      } },
    { id: "2 abuelo", ini: 5.62, fin: 9.9, amb: "interior", ver: C, foco: [-0.6, 1.2, -1.0],
      cam: [{ t: 5.62, pos: [0.2, 1.3, 1.5], look: [-0.6, 1.25, -1.1], fov: 40 }, { t: 6.6, pos: [0.2, 1.25, 1.35], look: [-0.5, 1.15, -1.0], fov: 40 }, { t: 8.0, pos: [0.65, 1.05, 1.1], look: [0.45, 0.8, 0.0], fov: 42 }, { t: 9.9, pos: [0.75, 0.55, 1.15], look: [0.55, 0.2, 0.35], fov: 44 }],
      act: (c) => { T0(c); const { T, f } = c;
        const golpe = seg(T, 6.25, 6.45);
        fam(f, T < 9.8 && T > 7.5 ? "abuelo" : "", { abuelo: { brazoD: [mix(160, 55, golpe), mix(20, 70, golpe)], cara: T > 7.5 ? "sorpresa" : "duda", inclina: -6 } });
        R.turron.pon(0, [-0.15, MESA_Y, -0.05], c.cam, { escala: 0.9 });
        M.cartera.objeto.visible = true; M.cartera.objeto.position.set(0.33, MESA_Y, 0.0); M.cartera.pon(0, { abrir: 0, polilla_vuela: 0 });
        const ol = olivaPos(T); extra.aceituna.visible = true; extra.aceituna.position.set(...ol); extra.aceituna.rotation.z = -T * 8;
        const salto = sm(seg(T, 7.7, 8.1)) * (1 - sm(seg(T, 8.5, 9.0)));
        const tx = mix(-0.1, Math.min(ol[0], 0.5) - 0.12, sm(seg(T, 6.6, 7.9)));
        R.testigo.pon(P({ cara: T > 7.9 ? "sorpresa" : "duda", brazoI: [100 * salto + 20, 30], brazoD: [100 * salto + 20, 30], rebote: 120 * salto, mira: 1, sombrero: 40 * salto, parpadeo: pestaneo(f) }), [tx, MESA_Y, mix(-0.15, 0.08, sm(seg(T, 6.6, 7.9)))], c.cam, { escala: mini, rotZ: -0.5 * salto });
      } },
    { id: "3 primo", ini: 9.9, fin: 14.5, amb: "interior", ver: C, foco: [0.85, 1.2, -1.0],
      cam: [{ t: 9.9, pos: [0.55, 1.15, 0.25], look: [0.9, 1.1, -1.15], fov: 38 }, { t: 14.5, pos: [0.65, 1.3, -0.05], look: [0.85, 1.2, -1.15], fov: 36 }],
      act: (c) => { T0(c); const { T, f } = c;
        fam(f, "primo", { primo: { brazoI: [70, 80], cara: "sonrisa", mira: -0.6 } });
        R.movil.pon({ hoja: 3.2 * seg(T, 11.5, 13.6) }, [0.76, 1.0, -0.98], c.cam, { escala: 0.42 });
        R.testigo.pon(P({ cara: T > 13.4 ? "sorpresa" : "duda", mira: -1, inclina: -12, brazoI: [40, 30], parpadeo: pestaneo(f) }), [1.1, 1.3, -1.12], c.cam, { escala: 0.2 });
      } },
    { id: "4 tía", ini: 14.5, fin: 18.55, amb: "interior", ver: C, foco: [-2.3, 1.9, -3.4],
      cam: [{ t: 14.5, pos: [0.4, 1.5, 0.4], look: [0.9, 1.3, -1.15], fov: 40 }, { t: 14.9, pos: [0.1, 1.55, 0.3], look: [-2.3, 2.0, -3.6], fov: 40 }, { t: 18.55, pos: [-1.3, 1.85, -0.65], look: [-2.3, 1.95, -3.6], fov: 34 }],
      act: (c) => { T0(c); const { T, f } = c;
        R.cartelViejo.pon(0, [-2.4, 1.72, -3.52], c.cam, { escala: 0.95, yaw: 0 });
        const mira = sm(seg(T, 15.6, 16.2));
        R.testigo.pon(P({ cara: T > 17 ? "duda" : "normal", mira: -1, inclina: 10 * mira, brazoD: [60 + 30 * mira, 60], parpadeo: pestaneo(f) }), [-1.85, 1.62, -3.25], c.cam, { escala: 0.3 });
        R.lupa.pon(0, [-1.72 + 0.03 * Math.sin(f / 5), 1.72, -3.2], c.cam, { escala: 0.28, rotZ: -0.4 });
      } },
    { id: "5a cuñado", ini: 18.55, fin: 20.1, amb: "interior", ver: C, foco: [0.38, 1.2, -0.8],
      cam: [{ t: 18.55, pos: [0.3, 1.55, 0.2], look: [0.32, 1.35, -1.2], fov: 38 }, { t: 19.4, pos: [0.33, 1.4, -0.1], look: [0.36, 1.22, -0.85], fov: 36 }, { t: 20.1, pos: [0.37, 1.24, -0.62], look: [0.38, 1.22, -0.85], fov: 30 }],
      act: (c) => { T0(c); const { T, f } = c;
        fam(f, "cunado", { cunado: { brazoD: [60, 90], brazoI: [55, 95], cara: "picaro", mira: 0.3 } });
        R.reloj.pon({ ang: T * 9 }, [0.38, 1.08, -0.85], c.cam, { escala: 0.5 });
      } },
    { id: "5b semáforo", ini: 20.1, fin: 22.55, amb: "noche", ver: ["calle", "cam1", "cam2", "cam3", "semaforo"], foco: [0.6, 1.3, 2.0],
      cam: [{ t: 20.1, pos: [0.3, 1.6, 6.6], look: [0.4, 1.3, 0.5], fov: 44 }, { t: 22.55, pos: [0.5, 1.45, 5.6], look: [0.6, 1.25, 0.8], fov: 42 }],
      act: (c) => { T0(c); const { T, f } = c;
        ([["cam1", [-0.9, 0, -0.2]], ["cam2", [0.1, 0, -1.6]], ["cam3", [-0.4, 0, -3.0]]] as [string, V3][]).forEach(([n, p], i) => { const o = M[n].objeto; o.position.set(...p); o.rotation.set(0, 0, 0); o.scale.setScalar(1); M[n].pon(0.2 * i); });
        extra.semaforo.position.set(1.9, 0, 1.0);
        R.testigo.pon(P({ cara: "picaro", brazoD: [170, 10 + 15 * Math.sin(f / 3)], brazoI: [30, 10], mira: -0.8, parpadeo: pestaneo(f) }), [1.0, 0, 2.4], c.cam, { escala: 1 });
        R.silbato.pon(0, [0.85, 1.12, 2.5], c.cam, { escala: 0.35 });
        void T;
      } },
    { id: "6 niños", ini: 22.55, fin: 25.65, amb: "interior", ver: C, foco: [-1.2, 0.8, 0.3],
      cam: [{ t: 22.55, pos: [-0.3, 1.3, 3.0], look: [-1.1, 0.9, 0.2], fov: 42 }, { t: 25.65, pos: [-0.5, 1.2, 2.5], look: [-1.1, 0.88, 0.2], fov: 40 }],
      act: (c) => { T0(c); const { T, f } = c;
        R.nina.pon(P({ cara: "sonrisa", brazoD: [80, 40], parpadeo: pestaneo(f, 2) }), [-1.9, 0, 0.35], c.cam, { escala: 1.25 });
        R.nino.pon(P({ cara: "sonrisa", brazoI: [80, 40], parpadeo: pestaneo(f, 5) }), [-0.95, 0, 0.45], c.cam, { escala: 1.25 });
        R.cartaA.pon({ color: ROJO, dibujo: "arbol" }, [-1.7, 0.62, 0.45], c.cam, { escala: 0.45, rotZ: 0.15 });
        R.cartaB.pon({ color: "#2f6fb5", dibujo: "estrella" }, [-0.8, 0.6, 0.55], c.cam, { escala: 0.45, rotZ: -0.15 });
        const cuenta = Math.floor(seg(T, 23.6, 25.3) * 6) % 2;
        R.testigo.pon(P({ cara: T > 24.6 ? "sorpresa" : "duda", brazoD: [cuenta ? 120 : 90, 60], brazoI: [50, 40], mira: -1, sombrero: T > 24.6 ? 25 * Math.sin(seg(T, 24.6, 25.1) * Math.PI) : 0, parpadeo: pestaneo(f) }), [-0.7, MESA_Y, 0.02], c.cam, { escala: mini });
        R.turron.pon(0, [-0.15, MESA_Y, -0.05], c.cam, { escala: 0.9 });
      } },
    { id: "7 pregunta", ini: 25.65, fin: 29.9, amb: "interior", amb2: ["azul", 25.8, 26.8], ver: C, foco: [0, 0.85, -0.1],
      cam: [{ t: 25.65, pos: [0.1, 1.35, 1.3], look: [0, 0.82, -0.2], fov: 40 }, { t: 28.4, pos: [0.05, 1.12, 0.62], look: [0, 0.86, -0.1], fov: 38 }, { t: 29.9, pos: [0.02, 0.92, 0.12], look: [0.0, 0.9, -0.12], fov: 30 }],
      act: (c) => { T0(c); const { T, f } = c;
        R.cartaA.pon({ color: ROJO, dibujo: "arbol" }, [-0.16, MESA_Y, -0.22], c.cam, { escala: 0.4, rotZ: 0.1 });
        R.cartaB.pon({ color: "#2f6fb5", dibujo: "estrella" }, [0.16, MESA_Y, -0.22], c.cam, { escala: 0.4, rotZ: -0.1 });
        const sube = sm(seg(T, 27.0, 28.2));
        R.testigo.pon(P({ cara: T > 27.2 ? "picaro" : "duda", brazoD: [mix(20, 120, sube), 30], mira: 0, parpadeo: pestaneo(f) }), [0.13, MESA_Y, 0.0], c.cam, { escala: 0.2 });
        R.lupa.pon(0, [mix(0.32, 0.0, sube), MESA_Y + mix(0.02, 0.06, sube), mix(-0.04, -0.12, sube)], c.cam, { escala: mix(0.15, 0.3, sube), rotZ: mix(-0.5, 0, sube) });
      } },
    { id: "8 magos", ini: 29.9, fin: 35.15, amb: "atardecer", ver: ["desierto", "palacio", "cam1", "cam2", "cam3", "estrella"], foco: [1.4, 1.2, 2.8],
      cam: [{ t: 29.9, pos: [2.4, 1.6, 8.8], look: [0.2, 1.3, 0], fov: 46 }, { t: 35.15, pos: [2.0, 1.5, 7.4], look: [0.3, 1.3, 0.5], fov: 44 }],
      act: (c) => { T0(c); const { T, f } = c;
        M.palacio.objeto.position.set(0, 0, -16); M.estrella.objeto.position.set(-2, 7.5, -10); M.estrella.pon(T);
        const avance = seg(T, 29.9, 35.15);
        (["melchor", "gaspar", "baltasar"] as const).forEach((n, i) => {
          const z = mix(-2.0 - i * 0.5, 1.2 - i * 0.5, avance), x = -1.3 + i * 1.0;
          (R[n] as Tarjeta<Pose>).pon(P({ paso: Math.sin(f / 5 + i), rebote: 4 * Math.abs(Math.sin(f / 5 + i)), mira: 0.3, parpadeo: pestaneo(f, i) }), [x, 0, z], c.cam, { escala: 1.2 });
          const cm = M["cam" + (i + 1)]; cm.objeto.position.set(x - 0.7, 0, z - 0.4); cm.objeto.rotation.set(0, 0, 0); cm.objeto.scale.setScalar(1); cm.pon(T + i * 0.3);
        });
        const dedos = T < 32.4 ? 0 : T < 32.9 ? 1 : 2;
        R.testigo.pon(P({ cara: T > 33.0 ? "duda" : "normal", brazoD: [120 + dedos * 12, 30], brazoI: [10, 10], mira: -1, inclina: T > 33 ? 12 : 0, parpadeo: pestaneo(f) }), [2.0, 0, 4.0], c.cam, { escala: 1 });
      } },
    { id: "9 Alcoy", ini: 35.15, fin: 39.2, amb: "noche", ver: ["calle", "carroza", "cam1", "cam2", "cam3", "antorcha1", "antorcha2"], foco: [0, 1.6, 0],
      cam: [{ t: 35.15, pos: [-1.2, 1.5, 6.8], look: [0.3, 1.5, -1], fov: 46 }, { t: 39.2, pos: [0.2, 1.7, 6.0], look: [0.6, 1.3, 0], fov: 44 }],
      act: (c) => { T0(c); const { T, f } = c;
        const z = mix(-5, 0.5, seg(T, 35.15, 39.2));
        M.carroza.objeto.position.set(-0.3, 0, z - 2.2);
        M.antorcha1.objeto.position.set(-1.3, 2.2, z - 2.2); M.antorcha2.objeto.position.set(0.7, 2.2, z - 2.2); M.antorcha1.pon(T); M.antorcha2.pon(T + 0.4);
        ["cam1", "cam2", "cam3"].forEach((n, i) => { const o = M[n].objeto; o.position.set(-1.0 + i * 0.9, 0, z + 0.8 - i * 0.4); o.rotation.set(0, 0, 0); M[n].pon(T + i * 0.25); });
        M.balcon.objeto.position.set(2.5, 2.2, 0.8); M.balcon.objeto.rotation.set(0, -Math.PI / 2, 0);
        R.testigo.pon(P({ cara: "sonrisa", brazoD: [150 + 15 * Math.sin(f / 3), 30], mira: -1, rebote: 8 * Math.abs(Math.sin(f / 4)), parpadeo: pestaneo(f) }), [0.5, 0, 3.0], c.cam, { escala: 1 });
      } },
    { id: "10 Nicolás", ini: 39.2, fin: 44.02, amb: "dia", ver: ["calle"], foco: [0.5, 1.2, 0.5],
      cam: [{ t: 39.2, pos: [0.3, 1.5, 4.6], look: [0.4, 1.2, 0], fov: 42 }, { t: 44.02, pos: [0.6, 1.35, 3.6], look: [0.6, 1.15, 0.2], fov: 38 }],
      act: (c) => { T0(c); const { T, f } = c;
        const da = sm(seg(T, 40.8, 41.6));
        R.obispo.pon(P({ cara: "sonrisa", brazoD: [mix(20, 85, da), 20], mira: 0.6, rebote: habla(f, false), parpadeo: pestaneo(f, 3) }), [-0.2, 0, 0], c.cam, { escala: 1.25 });
        const vuelo = sm(seg(T, 41.6, 42.4));
        R.bolsa.pon(0, [mix(0.45, 0.95, vuelo), mix(1.05, 0.95, vuelo) + 0.25 * Math.sin(vuelo * Math.PI), mix(0.1, 0.95, vuelo)], c.cam, { escala: 0.4 });
        R.testigo.pon(P({ cara: T > 42.4 ? "sorpresa" : "normal", brazoI: [70, 60], brazoD: [70, 60], mira: -1, sombrero: T > 42.4 ? 30 * Math.sin(seg(T, 42.4, 42.9) * Math.PI) : 0, parpadeo: pestaneo(f) }), [1.15, 0, 0.9], c.cam, { escala: 1 });
      } },
    { id: "11 Coca-Cola", ini: 44.02, fin: 49.4, amb: "polar", ver: ["aurora", "taller", "trineo", "nieve"], foco: [1.4, 1.2, 2.0],
      cam: [{ t: 44.02, pos: [0.2, 1.6, 6.5], look: [-1.0, 3.2, -3], fov: 46 }, { t: 46.2, pos: [0.8, 1.5, 6.0], look: [0.6, 2.2, -1], fov: 44 }, { t: 49.4, pos: [1.1, 1.4, 5.0], look: [1.1, 1.35, 0.4], fov: 40 }],
      act: (c) => { T0(c); const { T, f } = c;
        M.aurora.objeto.position.set(0, 2.5, -12); M.aurora.objeto.scale.setScalar(2.2); M.aurora.pon(T);
        M.taller.objeto.position.set(-2.5, 0, -6);
        const v = seg(T, 44.0, 46.6);
        M.trineo.objeto.position.set(mix(-6, 2.6, v), mix(5.5, 0.05, sm(v)), mix(-4, 0.4, v)); M.trineo.objeto.rotation.set(-0.25 * (1 - v), Math.PI / 2, 0);
        R.cartel1931.pon(0, [1.55, 0, -0.6], c.cam, { escala: 1.4, yaw: -0.15 });
        const niega = T > 44.2;
        R.testigo.pon(P({ cara: "picaro", brazoD: niega ? [150, 25 + 18 * Math.sin(f / 2.2)] : [10, 10], mira: 0, inclina: niega ? 8 * Math.sin(f / 4.4) : 0, parpadeo: pestaneo(f) }), [0.6, 0, 2.1], c.cam, { escala: 1 });
      } },
    { id: "12 Madrid", ini: 49.4, fin: 52.15, amb: "dia", ver: ["sol"], foco: [0, 1.4, 1.6],
      cam: [{ t: 49.4, pos: [0.4, 2.2, 6.0], look: [0, 3.0, -3], fov: 46 }, { t: 52.15, pos: [0.2, 1.5, 4.4], look: [0, 1.35, 1.3], fov: 40 }],
      act: (c) => { T0(c); const { T, f } = c;
        M.sol.objeto.position.set(0, 0, -9);
        const cae = sm(seg(T, 49.6, 50.6));
        R.periodico.pon(0, [0, mix(7, 0, cae), 1.75], c.cam, { escala: 0.95, rotZ: 0.6 * (1 - cae), yaw: 0 });
        const asoma = sm(seg(T, 50.9, 51.3));
        R.testigo.pon(P({ cara: "sorpresa", mira: 0, sombrero: 35 * Math.sin(asoma * Math.PI), brazoI: [140 * asoma, 20], brazoD: [140 * asoma, 20], parpadeo: pestaneo(f) }), [0, mix(0, 0.62, asoma), 1.6], c.cam, { escala: 1 });
      } },
    { id: "13 resultado", ini: 52.15, fin: 57.9, amb: "interior", ver: C, foco: [0, 0.85, -0.3],
      cam: [{ t: 52.15, pos: [0.0, 1.3, 1.25], look: [0, 0.85, -0.35], fov: 40 }, { t: 57.9, pos: [0.0, 1.12, 0.75], look: [0, 0.85, -0.35], fov: 38 }],
      act: (c) => { T0(c); const { T, f } = c;
        const brilla = T > 54.9;
        R.fig.forEach((fg, i) => fg.pon({ brilla: brilla && i === 2 }, [-0.45 + i * 0.3, MESA_Y, -0.35], c.cam, { escala: 0.5 }));
        if (brilla) { const s = sm(seg(T, 54.9, 55.4)) * 0.28; [M.regalos1, M.regalos2].forEach((r, k) => { r.objeto.visible = true; r.objeto.position.set(0.1 + k * 0.26, MESA_Y, -0.2); r.objeto.scale.setScalar(s * 0.7); r.objeto.rotation.y = 0.4 * k; }); }
        R.testigo.pon(P({ cara: brilla ? "sonrisa" : "duda", brazoD: brilla ? [100, 10] : [20, 10], mira: 1, parpadeo: pestaneo(f) }), [-0.62, MESA_Y, -0.18], c.cam, { escala: 0.2 });
      } },
    { id: "14 no elegir", ini: 57.9, fin: 60.25, amb: "interior", ver: C, foco: [0, 1.0, -0.6],
      cam: [{ t: 57.9, pos: [0, 1.5, 2.6], look: [-0.1, 1.05, -0.7], fov: 50 }, { t: 60.25, pos: [0, 1.4, 2.2], look: [-0.1, 1.0, -0.7], fov: 48 }],
      act: (c) => { T0(c); const { T, f } = c;
        const junta = sm(seg(T, 58.9, 59.7));
        fam(f, "", { abuelo: { brazoD: [mix(20, 80, junta), 10], cara: junta > 0.5 ? "sonrisa" : "duda", inclina: 8 * junta }, tia: { brazoI: [mix(20, 80, junta), 10], cara: junta > 0.5 ? "sonrisa" : "duda", inclina: -8 * junta } });
        ([[M.regalos1, -0.95], [M.regalos2, -0.75], [M.regalos3, 0.9]] as [Modelos[string], number][]).forEach(([r, x], k) => { r.objeto.visible = true; r.objeto.position.set(x, MESA_Y, -0.35 + 0.1 * k); r.objeto.scale.setScalar(0.35); r.objeto.rotation.y = k; });
        R.testigo.pon(P({ cara: "sonrisa", brazoI: [125, 20], brazoD: [125, 20], rebote: 10 * Math.abs(Math.sin(f / 4)), parpadeo: pestaneo(f) }), [-0.0, MESA_Y, -0.45], c.cam, { escala: 0.22 });
        void T;
      } },
    { id: "15 remate", ini: 60.25, fin: 70, amb: "interior", ver: C, foco: [1.65, 1.1, -0.3],
      cam: [{ t: 60.25, pos: [0.75, 1.55, 1.6], look: [1.72, 1.25, -0.4], fov: 42 }, { t: 64.45, pos: [1.05, 1.42, 0.95], look: [1.75, 1.2, -0.35], fov: 38 }],
      act: (c) => { T0(c); const { T, f } = c;
        const abre = T - 62.95, vuela = T - 63.3;
        R.padre.pon(P({ cara: abre > 0.3 ? "sorpresa" : "duda", brazoI: [45, 70], brazoD: [45, 70], mira: -0.3, parpadeo: pestaneo(f, 4) }), [1.75, 0, -0.45], c.cam, { escala: 1.25 });
        const cw = M.cartera; cw.objeto.visible = true; cw.objeto.position.set(1.72, 0.98, -0.22); cw.objeto.scale.setScalar(0.55); cw.objeto.rotation.set(0.35, -0.5, 0);
        cw.pon(0, { abrir: Math.min(1.19, Math.max(0, abre)), polilla_vuela: Math.min(1.95, Math.max(0, vuela)) });
        const palmada = T > 63.6 ? 40 * Math.abs(Math.sin((T - 63.6) * 9)) : 0;
        R.testigo.pon(P({ cara: T > 63.4 ? "duda" : "picaro", brazoI: [60 + palmada, 70], mira: -1, inclina: -10, parpadeo: pestaneo(f) }), [2.0, 1.22, -0.38], c.cam, { escala: 0.2 });
      } },
  ];
}

// ---------------- escena ----------------
const Inner: React.FC<{ M: Modelos }> = ({ M }) => {
  const frame = useCurrentFrame();
  const { camera, scene, advance } = useThree();
  const cam = camera as THREE.PerspectiveCamera;
  const fx = useMemo(() => ({
    ink: new InkPass(scene, cam),
    lens: new LensBlur({ maxCoC: 24, nearScale: 1.2 }),
    bloom: new BloomEffect({ blendFunction: BlendFunction.ADD, intensity: 0.6, luminanceThreshold: 1.0, luminanceSmoothing: 0.2, mipmapBlur: true, levels: 6, radius: 0.6 }),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
    gradeG: new GradeEffect(GRADES.golden, 0.8), gradeD: new GradeEffect(GRADES.day, 0.8),
  }), [cam, scene]);
  useEffect(() => () => fx.ink.dispose(), [fx]);
  const w = useMemo(() => {
    const root = new THREE.Group();
    const mundo = new Mundo();
    const luces: THREE.Object3D[] = []; mundo.root.traverse((o) => { if ((o as THREE.Light).isLight) luces.push(o); }); luces.forEach((l) => l.removeFromParent());
    mundo.testigo.visible = false; mundo.sombra.visible = false;
    const comedor = new THREE.Group(); comedor.add(mundo.root, construyeMesa());
    const sol = new THREE.DirectionalLight("#ffffff", 2); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048);
    const sc = sol.shadow.camera; sc.left = -12; sc.right = 12; sc.top = 12; sc.bottom = -12; sc.near = 1; sc.far = 60; sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.02;
    const hemi = new THREE.HemisphereLight("#ffffff", "#444444", 0.6);
    root.add(sol, sol.target, hemi, comedor);
    const deco: Record<string, THREE.Object3D> = { comedor };
    for (const [n, m] of Object.entries(M)) { deco[n] = m.objeto; root.add(m.objeto); }
    const aceituna = new THREE.Mesh(new THREE.SphereGeometry(0.025, 16, 12), lam({ color: "#6b7a2a" })); aceituna.scale.set(1, 0.8, 0.8); aceituna.castShadow = true; root.add(aceituna);
    const semaforo = new THREE.Group();
    const poste = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, 2.6, 12), lam({ color: "#2b2f36" })); poste.position.y = 1.3;
    const caja = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.8, 0.25), lam({ color: "#23262c" })); caja.position.y = 2.75;
    semaforo.add(poste, caja);
    [["#ff3b30", 3.0, 4], ["#4a3a10", 2.75, 0], ["#0f3a1a", 2.5, 0]].forEach(([c, y, e]) => { const l = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(c as string).multiplyScalar(1 + (e as number)) })); l.position.set(0, y as number, 0.13); semaforo.add(l); });
    semaforo.traverse((o) => { o.castShadow = true; }); root.add(semaforo); deco.semaforo = semaforo;
    const nieve = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), lam({ color: "#eef3f8" })); nieve.rotation.x = -Math.PI / 2; nieve.receiveShadow = true; root.add(nieve); deco.nieve = nieve;
    const R = crearReparto();
    const tarjetas: Tarjeta<never>[] = [];
    for (const v of Object.values(R)) (Array.isArray(v) ? v : [v]).forEach((t) => { root.add((t as Tarjeta<never>).grupo); tarjetas.push(t as Tarjeta<never>); });
    const planos = crearPlanos(R, M, mundo, { aceituna, semaforo, nieve });
    noInkFallback(root);
    return { root, mundo, sol, hemi, deco, aceituna, tarjetas, planos };
  }, [M]);

  // el compositor de post necesita unas pasadas antes de la primera captura
  const montado = React.useRef(false);
  useEffect(() => {
    if (montado.current) return; montado.current = true;
    const h = delayRender("pasadas de post"); let k = 0;
    const tick = () => { advance(performance.now()); if (++k < 3) setTimeout(tick, 30); else continueRender(h); };
    setTimeout(tick, 30);
  }, [advance]);

  const T = frame / FPS;
  const pl = w.planos.find((p) => T >= p.ini && T < p.fin) ?? w.planos[w.planos.length - 1];
  // apaga todo y enciende lo del plano
  for (const [n, o] of Object.entries(w.deco)) o.visible = pl.ver.includes(n);
  w.aceituna.visible = false; w.tarjetas.forEach((t) => (t.grupo.visible = false));
  // luz del ambiente (con transición opcional)
  const a = AMB[pl.amb], b = pl.amb2 ? AMB[pl.amb2[0]] : a, k = pl.amb2 ? sm(seg(T, pl.amb2[1], pl.amb2[2])) : 0;
  const c3 = (x: V3, y: V3) => mix3(x, y, k);
  const col = (x: string, y: string) => new THREE.Color(x).lerp(new THREE.Color(y), k);
  TONE.uLitCol.value.set(...c3(a.lit, b.lit)); TONE.uShadeCol.value.set(...c3(a.shade, b.shade)); TONE.uShadeLift.value.set(...c3(a.lift, b.lift));
  TONE.uLambert.value = 0.35; TONE.uSideK.value = 0.85; TONE.uTerm.value = 0.15; TONE.uBounce.value.set(0.05, 0.025, 0); TONE.uSat.value = 1.1;
  CHAR.uCharTint.value.set(...c3(a.tint, b.tint)); CHAR.uCharShade.value = 0.88; CHAR.uGrad.value = 0.08; CHAR.uBodyGrad.value = 0.2; CHAR.uSideTint.value.set(0.86, 0.82, 0.96);
  w.sol.color.copy(col(a.sol, b.sol)); w.sol.intensity = mix(a.solI, b.solI, k); w.sol.position.set(...a.solP); w.sol.target.position.set(0, 0, -1);
  w.hemi.color.copy(col(a.hemiA, b.hemiA)); w.hemi.groundColor.copy(col(a.hemiB, b.hemiB)); w.hemi.intensity = mix(a.hemiI, b.hemiI, k);
  scene.fog = new THREE.Fog(col(a.fog, b.fog), a.fogN, a.fogF); scene.background = col(a.bg, b.bg);

  // cámara con sacudida tras el puñetazo del abuelo (7 cuadros)
  const cm = camAt(pl.cam, T);
  const golpe = frame - Math.round(6.43 * FPS);
  const sac = golpe >= 0 && golpe < 7 ? (7 - golpe) / 7 : 0;
  cam.fov = cm.fov; cam.position.set(cm.pos[0] + 0.03 * sac * Math.sin(golpe * 2.7), cm.pos[1] + 0.03 * sac * Math.cos(golpe * 3.1), cm.pos[2]);
  cam.lookAt(...cm.look); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  w.mundo.pon(frame, POSE0, [0, -50, 0], cam); w.mundo.testigo.visible = false; w.mundo.sombra.visible = false;
  pl.act({ T, t: T - pl.ini, f: frame, cam });

  const fwd = new THREE.Vector3(); cam.getWorldDirection(fwd);
  const foco = new THREE.Vector3(...(pl.foco ?? cm.look));
  fx.lens.focus = Math.max(0.2, foco.sub(cam.position).dot(fwd)); fx.lens.cInf = 12;
  const grade = AMB[pl.amb].grade === "day" ? fx.gradeD : fx.gradeG;
  return (
    <>
      <primitive object={w.root} dispose={null} />
      <EffectComposer multisampling={(getInputProps() as { msaa?: number }).msaa ?? 4}>
        <primitive object={fx.ink} dispose={null} />
        <primitive object={fx.lens.pre} dispose={null} />
        <primitive object={fx.lens.main} dispose={null} />
        <primitive object={fx.bloom} dispose={null} />
        <primitive object={fx.tone} dispose={null} />
        <primitive object={grade} dispose={null} />
      </EffectComposer>
    </>
  );
};

// ---------------- capa 2D: transiciones y rótulos ----------------
const ROTULOS: { txt: string; ini: number; fin: number }[] = [
  { txt: "1866", ini: 37.2, fin: 39.1 }, { txt: "Siglo IV", ini: 42.9, fin: 43.95 }, { txt: "1931", ini: 46.4, fin: 49.3 },
  { txt: "1934", ini: 49.5, fin: 52.1 }, { txt: "2009 · CIS", ini: 53.2, fin: 54.8 }, { txt: "1 de cada 4", ini: 54.9, fin: 57.7 },
];
const Capa2D: React.FC = () => {
  const f = useCurrentFrame(), T = f / FPS;
  const r = ROTULOS.find((x) => T >= x.ini && T < x.fin);
  // lupa: el anillo crece hasta llenar el cuadro (pregunta -> historia) y al revés al volver al comedor
  const ida = seg(T, 29.35, 29.9), vuelta = 1 - seg(T, 52.15, 52.6);
  const lente = T < 40 ? (T < 29.9 ? ida : 0) : (T >= 52.15 ? vuelta : 0);
  const blanco = Math.max(
    T >= 29.9 ? 1 - seg(T, 29.9, 30.25) : 0, T >= 52.15 && T < 52.6 ? vuelta * 0.9 : 0,
    T >= 20.0 && T < 20.25 ? 1 - seg(T, 20.1, 20.25) : 0, T >= 39.2 && T < 39.45 ? 1 - seg(T, 39.2, 39.45) : 0);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {lente > 0 && <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
        <div style={{ width: 200 + 2400 * lente * lente, height: 200 + 2400 * lente * lente, borderRadius: "50%", border: `${28 + 40 * lente}px solid ${DORADO}`, outline: "10px solid #111014", background: `rgba(255,252,240,${lente})` }} />
      </AbsoluteFill>}
      {blanco > 0 && <AbsoluteFill style={{ background: `rgba(255,252,240,${blanco})` }} />}
      {r && <AbsoluteFill style={{ alignItems: "center", top: 250 }}>
        <div style={{ fontFamily: "Georgia, 'Times New Roman', serif", fontWeight: 900, fontSize: 118, color: "#fbf8f1", letterSpacing: 2,
          WebkitTextStroke: "6px #111014", paintOrder: "stroke fill", textShadow: "0 8px 0 rgba(17,16,20,0.55)",
          transform: `scale(${interpolate(T - r.ini, [0, 0.12, 0.22], [0.6, 1.08, 1], { extrapolateRight: "clamp" })}) rotate(-3deg)`,
          opacity: interpolate(T, [r.fin - 0.15, r.fin], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>{r.txt}</div>
      </AbsoluteFill>}
    </AbsoluteFill>
  );
};

const dprOverride = () => (getInputProps() as { dpr?: number }).dpr;

export const PapaNoelVsReyes: React.FC = () => {
  const [M, setM] = useState<Modelos | null>(null);
  const [h] = useState(() => delayRender("cargando modelos 3D", { timeoutInMilliseconds: 240000 }));
  useEffect(() => {
    Promise.all(LISTA.map(([n, m, v]) => modelo(m, v).then((r) => [n, r] as const)))
      .then((xs) => { setM(Object.fromEntries(xs)); continueRender(h); })
      .catch((e) => { console.error(e); continueRender(h); throw e; });
  }, [h]);
  const sinVoz = (getInputProps() as { sinVoz?: boolean }).sinVoz;
  return (
    <AbsoluteFill style={{ background: "#1a1020" }}>
      {M && <ThreeCanvas width={1080} height={1920} {...(dprOverride() ? { dpr: dprOverride() } : {})} shadows
        gl={{ antialias: false, stencil: false, powerPreference: "high-performance", toneMappingExposure: 1.0 }} camera={{ fov: 40, near: 0.05, far: 300 }}>
        <Inner M={M} />
      </ThreeCanvas>}
      <Capa2D />
      {!sinVoz && <Audio src={staticFile("papa-noel-vs-reyes/voz_enzo.mp3")} />}
    </AbsoluteFill>
  );
};
