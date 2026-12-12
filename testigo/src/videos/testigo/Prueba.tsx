// Prueba del paso 1: el Testigo en una maqueta 3D (salón en Nochebuena), 8 s, cámara que se desliza sin parar.
// Misma cadena de post que la plantilla: tinta -> desenfoque de lente -> bloom -> tono NEUTRAL -> corrección de color.
import React, { useEffect, useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, getInputProps, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { BlendFunction, BloomEffect, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { InkPass, noInkFallback } from "../puente/ink";
import { LensBlur } from "../puente/lensblur";
import { GradeEffect, GRADES } from "../puente/grade";
import { Mundo } from "./mundo";
import { POSE0, Pose } from "./personaje";

export const PRUEBA_FRAMES = 240;
const smoother = (x: number) => { const u = Math.max(0, Math.min(1, x)); return u * u * u * (u * (u * 6 - 15) + 10); };
const lerp3 = (a: number[], b: number[], t: number) => a.map((v, i) => v + (b[i] - v) * t) as [number, number, number];

/** guion de la prueba: mira al calcetín, mira a los zapatos, se sorprende, sonríe y saluda */
const poseAt = (f: number): Pose => {
  const p: Pose = { ...POSE0, brazoI: [8, 6], brazoD: [8, 6] };
  p.parpadeo = [38, 39, 96, 97, 182, 183].includes(f);
  p.rebote = 4 * Math.abs(Math.sin(f / 9));
  if (f < 70) { p.mira = -smoother(f / 14); p.cara = "picaro"; p.inclina = -6; p.brazoI = [70, 40]; }
  else if (f < 125) { const t = smoother((f - 70) / 12); p.mira = -1 + 2 * t; p.cara = "duda"; p.inclina = 8 * t; p.brazoD = [60 * t, 60 * t]; }
  else if (f < 160) { const t = smoother((f - 125) / 6); p.mira = 1 - t; p.cara = "sorpresa"; p.sombrero = 34 * Math.sin(Math.min(1, (f - 125) / 14) * Math.PI); p.rebote = 30 * Math.sin(Math.min(1, (f - 125) / 12) * Math.PI); p.brazoI = [110 * t, 20]; p.brazoD = [110 * t, 20]; }
  else { const t = (f - 160) / 30; p.cara = "sonrisa"; p.brazoI = [20, 10]; p.brazoD = [92 + 10 * Math.sin(t * 6), 55 + 30 * Math.sin(t * 6)]; p.inclina = -5; }
  return p;
};

/** cámara: arranca abierta y alta, baja y se acerca en arco; nunca se queda quieta */
const camAt = (f: number) => {
  const t = smoother(f / 150), t2 = smoother((f - 150) / 90);
  const pos = lerp3(lerp3([0.2, 2.0, 6.8], [-0.35, 1.35, 2.6], t), [0.15, 1.25, 2.1], t2);
  const look = lerp3(lerp3([0, 1.3, -3], [0, 1.15, -0.8], t), [0, 1.05, -0.8], t2);
  return { pos, look };
};

const Inner: React.FC = () => {
  const f = useCurrentFrame();
  const { camera, scene } = useThree();
  const mundo = useMemo(() => new Mundo(), []);
  const fx = useMemo(() => ({
    ink: new InkPass(scene, camera as THREE.PerspectiveCamera),
    lens: new LensBlur({ maxCoC: 24, nearScale: 1.2 }),
    bloom: new BloomEffect({ blendFunction: BlendFunction.ADD, intensity: 0.6, luminanceThreshold: 1.0, luminanceSmoothing: 0.2, mipmapBlur: true, levels: 6, radius: 0.6 }),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
    grade: new GradeEffect(GRADES.golden, 0.8),
  }), [camera, scene]);
  useEffect(() => () => fx.ink.dispose(), [fx]);
  // el compositor de efectos necesita un par de cuadros para montar sus pasadas: esperamos antes de la captura
  // la primera vez que se monta, el compositor de efectos aún no está listo: lo empujamos unos cuadros antes de capturar
  const { advance } = useThree();
  const montado = React.useRef(false);
  useEffect(() => {
    if (montado.current) return;
    montado.current = true;
    const h = delayRender("pasadas de post");
    let k = 0;
    const tick = () => { advance(performance.now()); if (++k < 3) setTimeout(tick, 30); else continueRender(h); };
    setTimeout(tick, 30);
  }, [advance]);
  scene.fog = mundo.niebla;
  scene.background = new THREE.Color("#1a1020");
  const off = ((getInputProps() as { off?: Record<string, boolean> }).off ?? {});
  const cam = camera as THREE.PerspectiveCamera;
  const { pos, look } = camAt(f);
  cam.fov = 52 - 10 * smoother(f / 150); cam.position.set(...pos); cam.lookAt(...look); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  const tpos: [number, number, number] = [0, 0, -0.8];
  mundo.pon(f, poseAt(f), tpos, cam);
  noInkFallback(mundo.root);
  const fwd = new THREE.Vector3(); cam.getWorldDirection(fwd);
  fx.lens.focus = Math.max(0.3, new THREE.Vector3(0, 1.0, -0.8).sub(cam.position).dot(fwd));
  fx.lens.cInf = 12;
  return (
    <>
      <primitive object={mundo.root} dispose={null} />
      {(getInputProps() as { sinPost?: boolean }).sinPost ? null : <EffectComposer multisampling={(getInputProps() as { msaa?: number }).msaa ?? 4}>
        {off.ink ? <></> : <primitive object={fx.ink} dispose={null} />}
        {off.lens ? <></> : <primitive object={fx.lens.pre} dispose={null} />}
        {off.lens ? <></> : <primitive object={fx.lens.main} dispose={null} />}
        {off.bloom ? <></> : <primitive object={fx.bloom} dispose={null} />}
        <primitive object={fx.tone} dispose={null} />
        {off.grade ? <></> : <primitive object={fx.grade} dispose={null} />}
      </EffectComposer>}
    </>
  );
};

/** vista previa a media resolución: --scale=0.5 con --props '{"dpr":0.5}' (R3F sube el dpr a 1 si no se fuerza) */
const dprOverride = () => (getInputProps() as { dpr?: number }).dpr;

export const PruebaTestigo: React.FC = () => (
  <AbsoluteFill style={{ background: "#1a1020" }}>
    <ThreeCanvas width={1080} height={1920} {...(dprOverride() ? { dpr: dprOverride() } : {})} shadows gl={{ antialias: false, stencil: false, powerPreference: "high-performance", toneMappingExposure: 1.0 }}
      camera={{ fov: 42, near: 0.1, far: 200 }}>
      <Inner />
    </ThreeCanvas>
  </AbsoluteFill>
);
