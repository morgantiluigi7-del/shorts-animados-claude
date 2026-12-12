import React from "react";
import { Composition } from "remotion";
import { PruebaTestigo, PRUEBA_FRAMES } from "./videos/testigo/Prueba";
import { BridgeShort, BRIDGE_FRAMES } from "./videos/puente/Bridge";
// Registra cada short nuevo aquí, con su propio id.
export const Root: React.FC = () => (
  <>
    <Composition id="PruebaTestigo" component={PruebaTestigo} durationInFrames={PRUEBA_FRAMES} fps={30} width={1080} height={1920} />
    <Composition id="Puente" component={BridgeShort} durationInFrames={BRIDGE_FRAMES} fps={30} width={1080} height={1920} />
  </>
);
