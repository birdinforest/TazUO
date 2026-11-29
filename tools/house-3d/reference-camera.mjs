import { mapPixel, modelCamera } from './map-building.mjs';

// Rear wall junctions in the supplied images. The two edge runs from this
// junction are 16 by 9 map bays and measure 1024 by 576 pixels.
export const referenceViews = {
  upper: { width: 1742, height: 1716, corner: [615, 48], wallZ: 45 },
  ground: { width: 1884, height: 1758, corner: [777, 71], wallZ: 25 },
};

export function referenceCamera(view, origin, width, height) {
  const zoom = 64 / 22;
  const rear = mapPixel(6906.5, 224.5, view.wallZ, origin);
  const centerX = rear.x + (view.width / 2 - view.corner[0]) / zoom;
  const centerY = rear.y + (view.height / 2 - view.corner[1]) / zoom;
  const fit = Math.min(width / view.width, height / view.height);
  return modelCamera(width / zoom / fit, height / zoom / fit, centerX, centerY);
}
