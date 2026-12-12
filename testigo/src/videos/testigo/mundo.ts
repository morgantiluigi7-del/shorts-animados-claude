// Maqueta de prueba: un salón español en Nochebuena con las dos tradiciones a la vista. A la izquierda la chimenea
// con el calcetín de Papá Noel; a la derecha la ventana con la estrella y los tres zapatos de los Reyes; el árbol en
// la esquina. El Testigo en medio. Mundo 3D con texturas pintadas y sombreado de dos tonos de la plantilla.
import * as THREE from "three";
import { ctex, rep, planksHD, stoneHD, rng } from "../puente/paint";
import { twoTone, TONE, CHAR } from "../puente/shade";
import { NOINK } from "../puente/ink";
import { cardShade, CARD_K } from "../puente/cardshade";
import { TarjetaTestigo, ANCHO, Pose, DORADO, ROJO, AZUL_NOCHE } from "./personaje";

const madera0 = () => lam({ map: rep(planksHD(), 1, 1), color: "#6b4226" });
const lam = (p: THREE.MeshLambertMaterialParameters) => twoTone(new THREE.MeshLambertMaterial(p));
const caja = (w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number) => {
  const me = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
  me.position.set(x, y + h / 2, z); me.castShadow = true; me.receiveShadow = true; return me;
};

// ---------------- texturas pintadas ----------------
const yeso = () => ctex("yesoSalon", 1024, 1024, (g, r) => {
  g.fillStyle = "#e9c98f"; g.fillRect(0, 0, 1024, 1024);
  for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${150 + r() * 60},${90 + r() * 40},${40 + r() * 30},${0.04 + r() * 0.05})`; g.beginPath(); g.arc(r() * 1024, r() * 1024, 10 + r() * 50, 0, 7); g.fill(); }
});
const papelPintado = () => ctex("papelPintado", 512, 512, (g, r) => {
  g.fillStyle = "#7a2f2a"; g.fillRect(0, 0, 512, 512);
  g.fillStyle = "rgba(214,178,110,0.55)";
  for (let y = 0; y < 512; y += 128) for (let x = 0; x < 512; x += 128) {
    const ox = (y / 128) % 2 ? 64 : 0;
    g.beginPath(); g.moveTo(x + ox + 64, y + 30); g.lineTo(x + ox + 84, y + 64); g.lineTo(x + ox + 64, y + 98); g.lineTo(x + ox + 44, y + 64); g.closePath(); g.fill();
  }
  for (let i = 0; i < 300; i++) { g.fillStyle = `rgba(0,0,0,${r() * 0.05})`; g.fillRect(r() * 512, r() * 512, 20, 20); }
});
const alfombra = () => ctex("alfombra", 1024, 1024, (g) => {
  g.fillStyle = "#8f1f24"; g.beginPath(); g.arc(512, 512, 500, 0, 7); g.fill();
  g.strokeStyle = DORADO; g.lineWidth = 26; g.beginPath(); g.arc(512, 512, 450, 0, 7); g.stroke();
  g.lineWidth = 10; g.beginPath(); g.arc(512, 512, 320, 0, 7); g.stroke();
  g.fillStyle = "#6e161b"; g.beginPath(); g.arc(512, 512, 200, 0, 7); g.fill();
});
const cieloNoche = () => ctex("cieloNoche", 512, 512, (g, r) => {
  const gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, "#050b26"); gr.addColorStop(1, "#1d2f6b");
  g.fillStyle = gr; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 90; i++) { g.fillStyle = `rgba(255,255,240,${0.4 + r() * 0.6})`; g.beginPath(); g.arc(r() * 512, r() * 380, 0.8 + r() * 1.8, 0, 7); g.fill(); }
  // la estrella de Oriente
  g.save(); g.translate(330, 150); g.fillStyle = "#fff2c4";
  for (let k = 0; k < 4; k++) { g.rotate(Math.PI / 4); g.beginPath(); g.moveTo(0, -70 + (k % 2) * 35); g.lineTo(6, 0); g.lineTo(0, 70 - (k % 2) * 35); g.lineTo(-6, 0); g.closePath(); g.fill(); }
  g.beginPath(); g.arc(0, 0, 10, 0, 7); g.fill(); g.restore();
  // tejados del pueblo
  g.fillStyle = "#0b1233";
  for (let x = 0; x < 512; x += 70) { const h = 60 + (x * 37) % 50; g.fillRect(x, 512 - h, 62, h); g.beginPath(); g.moveTo(x - 4, 512 - h); g.lineTo(x + 31, 512 - h - 30); g.lineTo(x + 66, 512 - h); g.fill(); }
  g.fillStyle = "#ffcf6a"; for (let i = 0; i < 14; i++) g.fillRect(10 + r() * 490, 470 + r() * 30, 7, 9);
});
const calcetin = () => ctex("calcetin", 256, 384, (g) => {
  g.lineJoin = "round"; g.lineWidth = 10; g.strokeStyle = "#111014";
  g.beginPath(); g.moveTo(70, 70); g.lineTo(170, 70); g.lineTo(170, 250); g.quadraticCurveTo(200, 330, 120, 340); g.lineTo(60, 340); g.quadraticCurveTo(20, 290, 70, 260); g.closePath();
  g.fillStyle = ROJO; g.fill(); g.stroke();
  g.fillStyle = "#fbf8f1"; g.fillRect(56, 30, 128, 60); g.strokeRect(56, 30, 128, 60);
});
const llama = (k: number) => ctex("llama" + k, 256, 384, (g) => {
  const grd = g.createLinearGradient(0, 384, 0, 0); grd.addColorStop(0, "#fff2a8"); grd.addColorStop(0.4, "#ffb23c"); grd.addColorStop(1, "#e2452a");
  g.fillStyle = grd; g.beginPath(); g.moveTo(128, 20 + k * 25); g.bezierCurveTo(230, 170, 220, 300, 128, 370); g.bezierCurveTo(36, 300, 26, 170 + k * 20, 128, 20 + k * 25); g.fill();
  g.fillStyle = "#fff8d8"; g.beginPath(); g.ellipse(128, 300, 40, 60, 0, 0, 7); g.fill();
});

export class Mundo {
  root = new THREE.Group();
  sol: THREE.DirectionalLight;
  testigo: THREE.Mesh; tarjeta = new TarjetaTestigo(); sombra: THREE.Mesh;
  llamas: THREE.Mesh[] = [];
  constructor() {
    const R = this.root;
    // luz principal cálida (la lámpara + el fuego), única que proyecta sombra; el sombreado de dos tonos la usa
    this.sol = new THREE.DirectionalLight("#ffd9a8", 2.4);
    this.sol.castShadow = true; this.sol.shadow.mapSize.set(2048, 2048);
    const sc = this.sol.shadow.camera; sc.left = -7; sc.right = 7; sc.top = 7; sc.bottom = -7; sc.near = 1; sc.far = 40;
    this.sol.shadow.bias = -0.0004; this.sol.shadow.normalBias = 0.02;
    this.sol.position.set(-4, 7, 6); this.sol.target.position.set(0, 0, -1.5);
    R.add(this.sol, this.sol.target, new THREE.HemisphereLight("#ffe3c0", "#5a3f6a", 0.6));

    // suelo de tablas y alfombra
    const tablas = rep(planksHD(), 3, 3);
    const suelo = new THREE.Mesh(new THREE.PlaneGeometry(10, 9), lam({ map: tablas, color: "#d9a36a" }));
    suelo.rotation.x = -Math.PI / 2; suelo.position.set(0, 0, -0.5); suelo.receiveShadow = true; R.add(suelo);
    const alf = new THREE.Mesh(new THREE.CircleGeometry(1.6, 64), lam({ map: alfombra(), transparent: false }));
    alf.rotation.x = -Math.PI / 2; alf.position.set(0, 0.012, -0.6); alf.receiveShadow = true; R.add(alf);

    // paredes: zócalo de madera + papel pintado; la del fondo con hueco de ventana
    const pared = lam({ map: rep(papelPintado(), 4, 2), color: "#ffffff" });
    const zocalo = lam({ map: rep(planksHD(), 2, 0.4), color: "#8a5a34" });
    const fondoZ = -4, H = 3.4;
    const wx0 = 1.5, wx1 = 3.3, wy0 = 1.1, wy1 = 2.7; // ventana
    const trozo = (x0: number, x1: number, y0: number, y1: number) => R.add(caja(x1 - x0, y1 - y0, 0.2, pared, (x0 + x1) / 2, y0, fondoZ));
    trozo(-5, wx0, 0.9, H); trozo(wx1, 5, 0.9, H); trozo(wx0, wx1, 0.9, wy0); trozo(wx0, wx1, wy1, H);
    R.add(caja(10, 0.9, 0.24, zocalo, 0, 0, fondoZ + 0.02));
    for (const lx of [-5, 5]) { R.add(caja(0.2, H, 9, pared, lx, 0.9, -0.5)); R.add(caja(0.24, 0.9, 9, zocalo, lx * 0.995, 0, -0.5)); }
    // techo con vigas
    const techo = new THREE.Mesh(new THREE.PlaneGeometry(10, 9), lam({ color: "#e9d2a8" })); techo.rotation.x = Math.PI / 2; techo.position.set(0, H, -0.5); R.add(techo);
    for (let k = 0; k < 5; k++) { const v = caja(10, 0.22, 0.25, madera0(), 0, H - 0.22, -3.5 + k * 1.6); v.castShadow = false; R.add(v); }
    // marco y alféizar de la ventana, cielo de noche detrás
    const madera = lam({ map: rep(planksHD(), 1, 1), color: "#6b4226" });
    R.add(caja(wx1 - wx0 + 0.3, 0.12, 0.5, madera, (wx0 + wx1) / 2, wy0 - 0.12, fondoZ + 0.15));
    R.add(caja(wx1 - wx0 + 0.2, 0.12, 0.26, madera, (wx0 + wx1) / 2, wy1, fondoZ));
    R.add(caja(0.1, wy1 - wy0, 0.26, madera, (wx0 + wx1) / 2, wy0, fondoZ));
    R.add(caja(wx1 - wx0, 0.08, 0.26, madera, (wx0 + wx1) / 2, (wy0 + wy1) / 2, fondoZ));
    for (const x of [wx0, wx1]) R.add(caja(0.12, wy1 - wy0, 0.26, madera, x, wy0, fondoZ));
    const cielo = new THREE.Mesh(new THREE.PlaneGeometry(4, 3), new THREE.MeshBasicMaterial({ map: cieloNoche(), color: new THREE.Color(1.4, 1.4, 1.5), fog: false }));
    cielo.position.set((wx0 + wx1) / 2, (wy0 + wy1) / 2, fondoZ - 1.2); cielo.layers.set(NOINK); R.add(cielo);
    // los tres zapatos de los Reyes en el alféizar
    const cuero = ["#5a3320", "#2c2a33", "#8a2c2a"];
    cuero.forEach((c, i) => {
      const z = new THREE.Group(), m = lam({ color: c });
      const p = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.16, 6, 12), m); p.rotation.z = Math.PI / 2; p.position.y = 0.06;
      const t = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.06, 0.1, 14), m); t.position.set(-0.07, 0.13, 0);
      for (const o of [p, t]) { o.castShadow = true; o.receiveShadow = true; z.add(o); }
      z.position.set(wx0 + 0.35 + i * 0.55, wy0, fondoZ + 0.25); z.rotation.y = -0.4 + i * 0.25; R.add(z);
    });

    // chimenea de piedra con repisa, fuego y calcetín
    const piedra = lam({ map: rep(stoneHD(), 1.2, 1), color: "#ffffff" });
    const fx = -2.4;
    R.add(caja(0.5, 1.5, 0.7, piedra, fx - 0.85, 0, fondoZ + 0.4)); R.add(caja(0.5, 1.5, 0.7, piedra, fx + 0.85, 0, fondoZ + 0.4));
    R.add(caja(2.2, 0.35, 0.7, piedra, fx, 1.15, fondoZ + 0.4));
    R.add(caja(2.5, 0.12, 0.85, madera, fx, 1.5, fondoZ + 0.45));
    R.add(caja(1.2, 1.15, 0.1, lam({ color: "#1a1214" }), fx, 0, fondoZ + 0.12));
    R.add(caja(2.9, H - 1.62, 0.5, piedra, fx, 1.62, fondoZ + 0.2));
    for (let k = 0; k < 3; k++) {
      const l = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.75), new THREE.MeshBasicMaterial({ map: llama(k), transparent: true, depthWrite: false, color: new THREE.Color(2.2, 1.7, 1.2) }));
      l.position.set(fx - 0.3 + k * 0.3, 0.4, fondoZ + 0.35 + k * 0.02); l.layers.set(NOINK); R.add(l); this.llamas.push(l);
    }
    const leña = lam({ color: "#5a3a22" });
    for (let k = 0; k < 2; k++) { const t = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.9, 10), leña); t.rotation.z = Math.PI / 2; t.rotation.y = k ? 0.3 : -0.3; t.position.set(fx, 0.1, fondoZ + 0.4); R.add(t); }
    const calc = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.63), twoTone(new THREE.MeshLambertMaterial({ map: calcetin(), alphaTest: 0.5, side: THREE.DoubleSide })));
    calc.position.set(fx + 0.4, 1.15, fondoZ + 0.9); calc.castShadow = true; R.add(calc);

    // árbol de Navidad en la esquina derecha
    const pino = lam({ color: "#2f7a3e" }), bola = lam({ color: DORADO }), bolaR = lam({ color: ROJO });
    const arbol = new THREE.Group(); arbol.position.set(4.0, 0, -2.9);
    const tronco = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.5, 10), leña); tronco.position.y = 0.25; arbol.add(tronco);
    const r = rng(7);
    [[0.95, 0.9, 0.45], [0.75, 0.8, 1.05], [0.52, 0.7, 1.6], [0.3, 0.55, 2.05]].forEach(([rad, h, y], i) => {
      const c = new THREE.Mesh(new THREE.ConeGeometry(rad, h, 12), pino); c.position.y = y + h / 2; c.castShadow = true; c.receiveShadow = true; arbol.add(c);
      for (let k = 0; k < 6 - i; k++) { const a = r() * Math.PI * 2; const b = new THREE.Mesh(new THREE.SphereGeometry(0.06, 12, 8), k % 2 ? bola : bolaR); b.position.set(Math.cos(a) * rad * 0.75, y + 0.15, Math.sin(a) * rad * 0.75); arbol.add(b); }
    });
    const estrella = new THREE.Mesh(new THREE.OctahedronGeometry(0.14), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 2.4, 1.2) }));
    estrella.position.y = 2.75; estrella.layers.set(NOINK); arbol.add(estrella);
    R.add(arbol);

    // sillón al fondo izquierda y mesita con el vaso de leche (Papá Noel) para llenar el plano
    const tela = lam({ color: "#2b4a7a" });
    R.add(caja(1.0, 0.45, 0.9, tela, -4.0, 0, -1.6)); R.add(caja(1.0, 0.6, 0.2, tela, -4.0, 0.45, -2.0));

    // El Testigo: tarjeta iluminada por la escena (cardShade), siempre de cara a la cámara
    const SU = 0.0016;
    const geo = new THREE.PlaneGeometry(ANCHO * SU, 1000 * SU); geo.translate(0, (975 - 500) * SU, 0); // pies en el origen
    const mat = cardShade(new THREE.MeshLambertMaterial({ map: this.tarjeta.tex, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.testigo = new THREE.Mesh(geo, mat);
    this.testigo.onBeforeRender = (rr) => { const rt = rr.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : rr.domElement.height) / 1920; };
    this.testigo.layers.set(NOINK); this.testigo.renderOrder = 1;
    this.testigo.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: this.tarjeta.tex, alphaTest: 0.5, side: THREE.DoubleSide });
    this.testigo.castShadow = true; this.testigo.receiveShadow = true;
    R.add(this.testigo);
    // sombra de contacto bajo los pies
    const blob = ctex("blobTestigo", 128, 128, (g) => { const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, "rgba(40,20,40,0.55)"); gr.addColorStop(1, "rgba(40,20,40,0)"); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); });
    this.sombra = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.35), new THREE.MeshBasicMaterial({ map: blob, transparent: true, depthWrite: false }));
    this.sombra.rotation.x = -Math.PI / 2; this.sombra.layers.set(NOINK); R.add(this.sombra);

    // niebla cálida muy suave (también tiñe la tinta lejana)
    this.niebla = new THREE.Fog("#3a2440", 12, 60);

    // uniformes del sombreado de dos tonos: interior cálido de noche, sombras violeta
    TONE.uLitCol.value.set(1.45, 1.12, 0.82); TONE.uShadeCol.value.set(0.34, 0.27, 0.5); TONE.uShadeLift.value.set(0.04, 0.03, 0.08);
    TONE.uLambert.value = 0.35; TONE.uSideK.value = 0.85; TONE.uTerm.value = 0.15; TONE.uBounce.value.set(0.05, 0.025, 0); TONE.uSat.value = 1.1;
    CHAR.uCharTint.value.set(1.0, 0.86, 0.7); CHAR.uCharShade.value = 0.88; CHAR.uGrad.value = 0.08; CHAR.uBodyGrad.value = 0.2; CHAR.uSideTint.value.set(0.86, 0.82, 0.96);
  }
  niebla: THREE.Fog;

  /** coloca al Testigo y anima el fuego en el cuadro f */
  pon(f: number, pose: Pose, pos: [number, number, number], cam: THREE.Camera) {
    this.tarjeta.pinta(pose);
    this.testigo.position.set(...pos);
    const d = new THREE.Vector3().subVectors(cam.position, this.testigo.position);
    this.testigo.rotation.set(0, Math.atan2(d.x, d.z), 0);
    this.sombra.position.set(pos[0], 0.02, pos[2]);
    this.llamas.forEach((l, k) => { const s = 1 + 0.12 * Math.sin(f * 0.7 + k * 2.1) + 0.06 * Math.sin(f * 1.9 + k); l.scale.set(1 + 0.05 * Math.sin(f * 1.3 + k), s, 1); l.position.y = 0.35 + 0.375 * (s - 1); });
  }
}

export { AZUL_NOCHE };
