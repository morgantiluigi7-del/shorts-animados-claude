import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "path";
const frames = process.argv.slice(2).map(Number);
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") });
const inputProps = { sinVoz: true, dpr: 0.25, msaa: 0 };
const comp = await selectComposition({ serveUrl, id: "PapaNoelVsReyes", inputProps, browserExecutable: "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", chromiumOptions: { gl: "angle" } });
for (const f of frames) {
  const t0 = Date.now();
  await renderStill({ serveUrl, composition: comp, frame: f, output: `out/hoja/f${String(f).padStart(4, "0")}.png`, inputProps, scale: 0.25, timeoutInMilliseconds: 240000,
    browserExecutable: "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", chromiumOptions: { gl: "angle" } });
  console.log(f, Date.now() - t0, "ms");
}
