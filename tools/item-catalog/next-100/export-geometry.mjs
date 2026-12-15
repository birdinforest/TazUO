import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { GLTFExporter } from '../../house-3d/node_modules/three/examples/jsm/exporters/GLTFExporter.js';
import { buildArchitecture } from './architecture.mjs';

// Three.js writes a binary GLB through FileReader. In Node, Blob already exposes the same byte stream.
globalThis.FileReader = class {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then(buffer => {
      this.result = buffer;
      this.onloadend?.();
    }).catch(error => {
      this.error = error;
      this.onerror?.(error);
    });
  }
};

const [scheduleFile, destination] = process.argv.slice(2);
const items = JSON.parse(await readFile(scheduleFile));
const ankhSpec = JSON.parse(await readFile(new URL('../first-five/spec.json', import.meta.url)));
await mkdir(destination, { recursive: true });
for (const [i, item] of items.entries()) {
  for (const lod of ['high', 'low']) {
    const model = buildArchitecture(item, lod, 'new', ankhSpec);
    const glb = await new GLTFExporter().parseAsync(model, { binary: true });
    await writeFile(join(destination, `${item.graphic}-${lod}.glb`), Buffer.from(glb));
    model.traverse(node => {
      if (node.isMesh) {
        node.geometry.dispose();
        node.material.dispose();
      }
    });
  }
  if ((i + 1) % 20 === 0) console.log(`Three.js geometry exported: ${i + 1} / ${items.length}`);
}
