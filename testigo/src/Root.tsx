import React from "react";
import { Composition } from "remotion";
import { PruebaTestigo, PRUEBA_FRAMES } from "./videos/testigo/Prueba";
import { Reparto } from "./videos/testigo/Reparto";
import { PapaNoelVsReyes, SHORT_FRAMES } from "./videos/papa-noel-vs-reyes/Short";
import { BridgeShort, BRIDGE_FRAMES } from "./videos/puente/Bridge";
// Registra cada short nuevo aquí, con su propio id.
export const Root: React.FC = () => (
  <>
    <Composition id="PruebaTestigo" component={PruebaTestigo} durationInFrames={PRUEBA_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="PapaNoelVsReyes" component={PapaNoelVsReyes} durationInFrames={SHORT_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="Reparto" component={Reparto} durationInFrames={1} fps={30} width={2400} height={600} />
    <Composition id="Puente" component={BridgeShort} durationInFrames={BRIDGE_FRAMES} fps={30} width={1080} height={1920} />
  </>
);
