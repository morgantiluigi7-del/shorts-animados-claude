// El Testigo: monigote 2D plano (ficha de la biblia, 6-dic-2026). Cabeza redonda blanca con contorno negro grueso,
// brazos y piernas de alambre, bombín negro y pajarita roja. Enseña la cara y exagera las reacciones.
// Se dibuja en un lienzo de diseño de 600 x 1000 unidades con los pies en y = 975 (mismo contrato que toon.ts),
// así encaja en las tarjetas de personaje de la plantilla (cardShade).
import * as THREE from "three";

export const TINTA = "#111014";
export const BLANCO = "#fbf8f1";
export const ROJO = "#CE181E"; // rojo pajarita (marca)
export const DORADO = "#D6B26E"; // dorado de marca
export const AZUL_NOCHE = "#0A163A";

/** ancho del lienzo de diseño (alto 1000, pies en y = 975) */
export const ANCHO = 800;

export type Cara = "normal" | "sorpresa" | "sonrisa" | "duda" | "picaro";
export type Pose = {
  cara: Cara;
  mira: number;      // -1 izquierda .. 1 derecha (pupilas y giro de cabeza)
  inclina: number;   // grados de inclinación de la cabeza
  brazoI: [number, number]; // ángulos (grados) hombro y codo del brazo izquierdo de la pantalla (0 = colgando)
  brazoD: [number, number];
  paso: number;      // 0..1 fase de andar (0 = quieto)
  rebote: number;    // salto vertical en unidades (positivo = arriba)
  parpadeo: boolean;
  sombrero: number;  // elevación del bombín al sorprenderse (unidades)
};
export const POSE0: Pose = { cara: "normal", mira: 0, inclina: 0, brazoI: [0, 0], brazoD: [0, 0], paso: 0, rebote: 0, parpadeo: false, sombrero: 0 };

type P2 = [number, number];
const rad = (d: number) => (d * Math.PI) / 180;

const OL = 14; // contorno grueso
const CREMA = "#f7f1e6"; // cabeza y camisa (blanco roto de la hoja)
const NEGRO = "#1b1416"; // brazos, piernas, zapatos y bombín (negro con un punto marrón)

const linea = (g: CanvasRenderingContext2D, pts: P2[], w: number, col = TINTA) => {
  g.lineCap = "round"; g.lineJoin = "round"; g.strokeStyle = col; g.lineWidth = w;
  g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
};
const elipse = (g: CanvasRenderingContext2D, cx: number, cy: number, rx: number, ry: number, fill: string | null, ol = 0, rot = 0) => {
  g.beginPath(); g.ellipse(cx, cy, rx, ry, rot, 0, Math.PI * 2);
  if (fill) { g.fillStyle = fill; g.fill(); }
  if (ol) { g.lineWidth = ol; g.strokeStyle = TINTA; g.stroke(); }
};
const rrect = (g: CanvasRenderingContext2D, x0: number, y0: number, x1: number, y1: number, r: number) => {
  g.beginPath(); g.moveTo(x0 + r, y0); g.arcTo(x1, y0, x1, y1, r); g.arcTo(x1, y1, x0, y1, r); g.arcTo(x0, y1, x0, y0, r); g.arcTo(x0, y0, x1, y0, r); g.closePath();
};

/** brazo negro grueso: hombro -> codo -> guante blanco redondo */
const brazo = (g: CanvasRenderingContext2D, hx: number, hy: number, lado: -1 | 1, [a1, a2]: [number, number]) => {
  const L1 = 105, L2 = 100;
  // 0 grados = colgando; positivo = el brazo sube hacia fuera (180 = recto hacia arriba)
  const b1 = rad(a1 + 14), b2 = rad(a1 + 14 + a2);
  const ex = hx + lado * Math.sin(b1) * L1, ey = hy + Math.cos(b1) * L1;
  const mx = ex + lado * Math.sin(b2) * L2, my = ey + Math.cos(b2) * L2;
  linea(g, [[hx, hy], [ex, ey], [mx, my]], 30, TINTA);
  linea(g, [[hx, hy], [ex, ey], [mx, my]], 20, NEGRO);
  // guante: palma redonda + pulgar + puño de la manga
  elipse(g, mx + lado * 6, my + 4, 36, 33, CREMA, 9);
  elipse(g, mx - lado * 26, my - 10, 14, 11, CREMA, 8, rad(-30 * lado));
  linea(g, [[mx + lado * -14, my - 22], [mx + lado * 22, my - 26]], 7);
};

export function dibujaTestigo(g: CanvasRenderingContext2D, p: Pose) {
  const y0 = -p.rebote;
  const cx = 400, cabY = 255 + y0, R = 150;
  const torso0 = cabY + R + 18, torso1 = torso0 + 255, cadera = torso1 - 10;
  // ---- piernas negras gruesas y zapatones (andar: tijera) ----
  const s = Math.sin(p.paso * Math.PI * 2) * (p.paso ? 1 : 0);
  const pierna = (lado: -1 | 1) => {
    const lift = Math.max(0, s * lado) * 30;
    const fin: P2 = [cx + lado * 58 + s * lado * 40, 930 - lift];
    const top: P2 = [cx + lado * 46, cadera];
    linea(g, [top, fin], 38, TINTA); linea(g, [top, fin], 26, NEGRO);
    elipse(g, fin[0] + lado * 22, fin[1] + 18, 58, 26, NEGRO, 8);
    elipse(g, fin[0] + lado * 34, fin[1] + 8, 16, 6, "rgba(255,255,255,0.25)");
  };
  pierna(-1); pierna(1);
  // ---- brazos (detrás de la camisa en el hombro) ----
  const hombro = torso0 + 34;
  brazo(g, cx - 82, hombro, -1, p.brazoI);
  brazo(g, cx + 82, hombro, 1, p.brazoD);
  // ---- camisa blanca con chaqueta negra a los lados y tres botones ----
  rrect(g, cx - 92, torso0, cx + 92, torso1, 26); g.fillStyle = NEGRO; g.fill(); g.lineWidth = OL; g.strokeStyle = TINTA; g.stroke();
  rrect(g, cx - 72, torso0 + 4, cx + 72, torso1 - 8, 18); g.fillStyle = CREMA; g.fill(); g.lineWidth = 7; g.stroke();
  for (let k = 0; k < 3; k++) elipse(g, cx, torso0 + 85 + k * 58, 10, 10, TINTA);
  // ---- pajarita roja ----
  const py = torso0 + 18;
  g.save(); g.translate(cx, py);
  for (const lado of [-1, 1]) {
    g.beginPath(); g.moveTo(0, 0); g.lineTo(lado * 58, -28); g.quadraticCurveTo(lado * 70, 0, lado * 58, 28); g.closePath();
    g.fillStyle = ROJO; g.fill(); g.lineWidth = 8; g.strokeStyle = TINTA; g.lineJoin = "round"; g.stroke();
    linea(g, [[lado * 20, -6], [lado * 42, -12]], 5, "#8e0f14");
  }
  elipse(g, 0, 0, 15, 17, ROJO, 8);
  g.restore();
  // ---- cabeza ----
  g.save(); g.translate(cx + p.mira * 10, cabY); g.rotate(rad(p.inclina));
  elipse(g, 0, 0, R, R * 0.98, CREMA, OL);
  // ---- cara ----
  const ox = p.mira * 38, ex = 50, ey = 0;
  const ojos = (rx: number, ry: number, grande = false) => {
    for (const l of [-1, 1]) {
      if (p.parpadeo) { g.beginPath(); g.arc(ox + l * ex, ey - 4, 18, rad(20), rad(160)); g.lineWidth = 9; g.strokeStyle = TINTA; g.lineCap = "round"; g.stroke(); continue; }
      if (grande) { elipse(g, ox + l * ex, ey, rx + 14, ry + 10, "#ffffff", 7); elipse(g, ox + l * ex + p.mira * 6, ey + 2, rx * 0.55, ry * 0.55, TINTA); }
      else elipse(g, ox + l * ex, ey, rx, ry, TINTA);
      elipse(g, ox + l * ex - rx * 0.3, ey - ry * 0.45, rx * 0.3, ry * 0.22, "#ffffff");
    }
  };
  /** ceja gruesa en arco; rot positivo = baja hacia el centro (enfado) */
  const ceja = (l: number, dy: number, rot: number, curva = 10) => {
    g.save(); g.translate(ox + l * ex, ey - 46 + dy); g.rotate(rad(rot * l));
    g.beginPath(); g.moveTo(-24, 6); g.quadraticCurveTo(0, -curva, 24, 6); g.lineWidth = 11; g.strokeStyle = TINTA; g.lineCap = "round"; g.stroke(); g.restore();
  };
  const bocaAbierta = (w: number, h: number, dy: number) => {
    g.beginPath(); g.moveTo(ox - w, 50 + dy); g.quadraticCurveTo(ox, 50 + dy + h * 2, ox + w, 50 + dy); g.quadraticCurveTo(ox, 50 + dy + 6, ox - w, 50 + dy); g.closePath();
    g.fillStyle = "#2a0f12"; g.fill(); g.lineWidth = 7; g.strokeStyle = TINTA; g.stroke();
    g.save(); g.clip(); elipse(g, ox, 50 + dy + h * 1.2, w * 0.6, h * 0.55, "#d8424a"); g.restore();
  };
  switch (p.cara) {
    case "sorpresa":
      ojos(16, 22, true); ceja(-1, -16, -4, 14); ceja(1, -16, -4, 14);
      elipse(g, ox, 72, 20, 26, "#2a0f12", 7); elipse(g, ox, 84, 11, 8, "#d8424a");
      break;
    case "sonrisa":
      ojos(14, 20); ceja(-1, -6, 0, 12); ceja(1, -6, 0, 12);
      bocaAbierta(46, 30, 0);
      break;
    case "duda":
      ojos(14, 19); ceja(-1, 0, 10, 4); ceja(1, -16, -8, 14);
      linea(g, [[ox - 30, 70], [ox - 4, 62], [ox + 30, 72]], 9);
      break;
    case "picaro":
      ojos(14, 17); ceja(-1, 4, 16, 6); ceja(1, 4, 16, 6);
      g.beginPath(); g.moveTo(ox - 38, 56); g.quadraticCurveTo(ox + 4, 82, ox + 40, 50); g.lineWidth = 9; g.strokeStyle = TINTA; g.lineCap = "round"; g.stroke();
      break;
    default:
      ojos(14, 20); ceja(-1, 0, 4, 8); ceja(1, 0, 4, 8);
      g.beginPath(); g.moveTo(ox - 34, 52); g.quadraticCurveTo(ox, 80, ox + 34, 52); g.lineWidth = 9; g.strokeStyle = TINTA; g.lineCap = "round"; g.stroke();
  }
  // ---- bombín negro con brillo ----
  const hy = -R * 0.6 - p.sombrero;
  g.save(); g.translate(0, hy); g.rotate(rad(-6));
  g.beginPath(); g.ellipse(0, 6, 168, 38, 0, 0, Math.PI * 2); g.fillStyle = NEGRO; g.fill(); g.lineWidth = 8; g.strokeStyle = TINTA; g.stroke(); // ala
  g.beginPath(); g.moveTo(-112, 6); g.bezierCurveTo(-122, -178, 122, -178, 112, 6); g.closePath();
  g.fillStyle = NEGRO; g.fill(); g.lineWidth = 8; g.stroke();
  g.fillStyle = "#3d3134"; g.beginPath(); g.moveTo(-113, -20); g.lineTo(113, -20); g.lineTo(114, 2); g.lineTo(-114, 2); g.closePath(); g.fill(); // cinta
  g.beginPath(); g.ellipse(-44, -70, 16, 34, rad(-22), 0, Math.PI * 2); g.fillStyle = "rgba(255,255,255,0.2)"; g.fill(); // brillo
  g.beginPath(); g.ellipse(-110, 0, 30, 7, rad(-4), 0, Math.PI * 2); g.fillStyle = "rgba(255,255,255,0.14)"; g.fill();
  g.restore();
  g.restore();
}

/** Lienzo + textura del Testigo, redibujado solo cuando cambia la pose. */
export class TarjetaTestigo {
  cv: HTMLCanvasElement; tex: THREE.CanvasTexture; private clave = "";
  constructor(private k = 1.6) {
    this.cv = document.createElement("canvas");
    this.cv.width = ANCHO * k; this.cv.height = 1000 * k;
    this.tex = new THREE.CanvasTexture(this.cv);
    this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 8;
  }
  pinta(p: Pose) {
    const c = JSON.stringify(p);
    if (c === this.clave) return;
    this.clave = c;
    const g = this.cv.getContext("2d")!;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, this.cv.width, this.cv.height);
    g.setTransform(this.k, 0, 0, this.k, 0, 0);
    dibujaTestigo(g, p);
    this.tex.needsUpdate = true;
  }
}
