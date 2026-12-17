// Load the brand font (Sora, OFL) from public/fonts before the first frame renders.
import { continueRender, delayRender, staticFile } from 'remotion';

export const SORA = '"Sora", -apple-system, "Helvetica Neue", Arial, sans-serif';
const handle = delayRender('Loading Sora');
const face = new FontFace('Sora', `url(${staticFile('fonts/Sora.ttf')}) format('truetype')`, { weight: '100 800' });
face.load().then((f) => { document.fonts.add(f); continueRender(handle); }).catch((e) => { console.error(e); continueRender(handle); });
