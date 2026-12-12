// Modelos 3D de Navidad hechos por Luis en Antigravity (herramientas/modelos/build_models.py -> public/modelos/).
// Se cargan con su contorno de casco invertido (Mat_Outline_Black, negro plano) y el resto de materiales pasa al
// sombreado de dos tonos del mundo, para que casen con la luz de la escena. Basado en su función aplicarEstiloToon.
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { staticFile } from "remotion";
import { twoTone } from "../puente/shade";

export type NombreModelo = "trineo_papanoel" | "camello" | "carroza_cabalgata" | "tejado_chimenea" | "balcon_espanol"
  | "calle_espanola_noche" | "salon_navidad" | "belen" | "mesa_roscon" | "puerta_del_sol_reloj" | "kit_regalos" | "copos_nieve"
  | "polo_norte_taller" | "aurora_boreal" | "desierto_oriente" | "palacio_oriental" | "estrella_belen" | "fuego_chimenea"
  | "humo" | "fuegos_artificiales" | "confeti_caramelos" | "cartera";

/** colores de manta de los camellos de cada Rey (de Luis) */
export const CAMELLOS: Record<"melchor" | "gaspar" | "baltasar", Record<string, string>> = {
  melchor: { Mat_Camello_Manta_Principal: "#1B2A4A", Mat_Camello_Manta_Secundaria: "#C0392B" },
  gaspar: { Mat_Camello_Manta_Principal: "#C0392B", Mat_Camello_Manta_Secundaria: "#D4A24C" },
  baltasar: { Mat_Camello_Manta_Principal: "#2E7D5B", Mat_Camello_Manta_Secundaria: "#1B2A4A" },
};

export function aplicarEstilo(escena: THREE.Object3D, variantes: Record<string, string> | null = null) {
  escena.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || !m.material) return;
    const mat = m.material as THREE.MeshStandardMaterial;
    if (mat.name === "Mat_Outline_Black") {
      m.material = new THREE.MeshBasicMaterial({ color: 0x0b0b10, side: THREE.FrontSide });
      m.castShadow = false; m.receiveShadow = false;
      return;
    }
    const color = mat.color.clone();
    if (variantes && variantes[mat.name]) color.set(variantes[mat.name]);
    const nuevo = twoTone(new THREE.MeshLambertMaterial({ name: mat.name, color }));
    if (mat.emissive && mat.emissive.getHex() !== 0) { nuevo.emissive = mat.emissive.clone(); nuevo.emissiveIntensity = mat.emissiveIntensity || 2.5; }
    m.material = nuevo; m.castShadow = true; m.receiveShadow = true;
  });
}

const cache = new Map<NombreModelo, Promise<{ scene: THREE.Group; animations: THREE.AnimationClip[] }>>();
const carga = (n: NombreModelo) => {
  let p = cache.get(n);
  if (!p) { p = new GLTFLoader().loadAsync(staticFile(`modelos/${n}.glb`)); cache.set(n, p); }
  return p;
};

/** copia lista para la escena; si el modelo trae animación, devuelve un mezclador que se posa por cuadro */
export async function modelo(n: NombreModelo, variantes: Record<string, string> | null = null) {
  const g = await carga(n);
  const copia = g.scene.clone(true);
  aplicarEstilo(copia, variantes);
  let mezclador: THREE.AnimationMixer | null = null;
  let acciones: THREE.AnimationAction[] = [];
  if (g.animations.length) { const mz = new THREE.AnimationMixer(copia); mezclador = mz; acciones = g.animations.map((c) => { const a = mz.clipAction(c); a.play(); return a; }); }
  /** pose determinista en el segundo t (Remotion renderiza cuadros sueltos y en paralelo).
   *  porClip: tiempo propio de cada clip por nombre (p. ej. la cartera: { abrir: 0.5, polilla_vuela: 1.2 }) */
  const pon = (t: number, porClip?: Record<string, number>) => {
    if (!mezclador) return;
    if (!porClip) { mezclador.setTime(t); return; }
    acciones.forEach((a) => { a.time = porClip[a.getClip().name] ?? 0; });
    mezclador.update(0);
  };
  return { objeto: copia, pon };
}
