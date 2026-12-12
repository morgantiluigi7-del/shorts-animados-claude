// Tarjeta 2D genérica dentro del mundo 3D: personajes (Testigo, familia) y atrezo dibujado (cartas, cartel, periódico...).
// Lienzo de diseño w x h; el punto (w/2, base) es el que se apoya en el suelo. Iluminada por la escena (cardShade)
// o plana (sin luz) para carteles que deben leerse tal cual. Se redibuja solo cuando cambia su estado.
import * as THREE from "three";
import { cardShade, CARD_K } from "../puente/cardshade";
import { NOINK } from "../puente/ink";
import { ctex } from "../puente/paint";

export const SU = 0.0016; // metros por unidad de diseño (personaje de 1000 u = 1,6 m)

const blob = () => ctex("blobTarjeta", 128, 128, (g) => {
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, "rgba(30,15,35,0.55)"); gr.addColorStop(1, "rgba(30,15,35,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
});

export class Tarjeta<E> {
  cv: HTMLCanvasElement; tex: THREE.CanvasTexture; mesh: THREE.Mesh; sombra: THREE.Mesh | null = null;
  grupo = new THREE.Group();
  private clave = "";
  constructor(public w: number, public h: number, private dibuja: (g: CanvasRenderingContext2D, e: E) => void,
    o: { k?: number; base?: number; sombra?: number; plana?: boolean } = {}) {
    const k = o.k ?? 1.2;
    this.cv = document.createElement("canvas"); this.cv.width = Math.round(w * k); this.cv.height = Math.round(h * k);
    this.tex = new THREE.CanvasTexture(this.cv); this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 8;
    const base = o.base ?? h;
    const geo = new THREE.PlaneGeometry(w * SU, h * SU); geo.translate(0, (base - h / 2) * SU, 0);
    const mat = o.plana
      ? new THREE.MeshBasicMaterial({ map: this.tex, alphaTest: 0.5, side: THREE.DoubleSide })
      : cardShade(new THREE.MeshLambertMaterial({ map: this.tex, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.onBeforeRender = (rr) => { const rt = rr.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : rr.domElement.height) / 1920; };
    this.mesh.layers.set(NOINK); this.mesh.renderOrder = 1;
    this.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: this.tex, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh.castShadow = true; this.mesh.receiveShadow = !o.plana;
    this.grupo.add(this.mesh);
    if (o.sombra) {
      this.sombra = new THREE.Mesh(new THREE.PlaneGeometry(o.sombra, o.sombra * 0.4), new THREE.MeshBasicMaterial({ map: blob(), transparent: true, depthWrite: false }));
      this.sombra.rotation.x = -Math.PI / 2; this.sombra.layers.set(NOINK); this.grupo.add(this.sombra);
    }
    this.grupo.visible = false;
  }
  pinta(e: E) {
    const c = JSON.stringify(e);
    if (c === this.clave) return;
    this.clave = c;
    const g = this.cv.getContext("2d")!; const k = this.cv.width / this.w;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, this.cv.width, this.cv.height);
    g.setTransform(k, 0, 0, k, 0, 0);
    this.dibuja(g, e);
    this.tex.needsUpdate = true;
  }
  /** coloca la tarjeta: pos = punto de apoyo; mira a la cámara (solo giro en Y) salvo que se fije yaw */
  pon(e: E, pos: [number, number, number], cam: THREE.Camera, o: { escala?: number; rotZ?: number; yaw?: number; inclinaX?: number } = {}) {
    this.pinta(e);
    this.grupo.visible = true;
    const s = o.escala ?? 1;
    this.mesh.position.set(...pos); this.mesh.scale.setScalar(s);
    const yaw = o.yaw ?? Math.atan2(cam.position.x - pos[0], cam.position.z - pos[2]);
    this.mesh.rotation.set(o.inclinaX ?? 0, yaw, o.rotZ ?? 0, "YXZ");
    if (this.sombra) { this.sombra.position.set(pos[0], pos[1] + 0.006, pos[2]); this.sombra.scale.setScalar(s); }
  }
}
