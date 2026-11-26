// Eight-by-eight map blocks. A 16 x 16 ring bounds residency independently of
// the route length. A view with aliasing tiles uses the ordinary vertex stream.
const BLOCK = 8;
const BLOCKS = 16;
const BLOCK_TILES = BLOCK * BLOCK;
const TILE_COUNT = BLOCKS * BLOCKS * BLOCK_TILES;
const VERTICES = 6;
const FLOATS = 9;
const TILE_FLOATS = VERTICES * FLOATS;

function tileSlot(x, y) {
  const block = ((y >> 3) & 15) * BLOCKS + ((x >> 3) & 15);
  return block * BLOCK_TILES + (y & 7) * BLOCK + (x & 7);
}

export class WorldGroundGeometry {
  constructor(gl, configureAttributes) {
    this.vao = gl.createVertexArray();
    this.buffer = gl.createBuffer();
    this.indexBuffer = gl.createBuffer();
    try {
      if (!this.vao || !this.buffer || !this.indexBuffer) throw new Error("world ground buffer unavailable");
      gl.bindVertexArray(this.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
      gl.bufferData(gl.ARRAY_BUFFER, TILE_COUNT * TILE_FLOATS * 4, gl.DYNAMIC_DRAW);
      configureAttributes();
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, this.indexBuffer);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, TILE_COUNT * VERTICES * 4, gl.DYNAMIC_DRAW);
      const error = gl.getError();
      if (error !== gl.NO_ERROR) throw new Error(`world ground buffer creation: WebGL error ${error}`);
    } catch (error) {
      this.release(gl);
      throw error;
    } finally {
      gl.bindVertexArray(null);
    }
    this.vertices = new Float32Array(TILE_COUNT * TILE_FLOATS);
    this.indices = new Uint32Array(TILE_COUNT * VERTICES);
    this.valid = new Uint8Array(TILE_COUNT);
    this.visited = new Uint8Array(TILE_COUNT);
    this.worldX = new Int32Array(TILE_COUNT);
    this.worldY = new Int32Array(TILE_COUNT);
    this.anchorX = new Int32Array(TILE_COUNT);
    this.anchorY = new Int32Array(TILE_COUNT);
    this.dirtyStart = new Uint8Array(BLOCKS * BLOCKS);
    this.dirtyEnd = new Uint8Array(BLOCKS * BLOCKS);
    this.indexCount = 0;
  }

  invalidate() {
    this.valid.fill(0);
    this.indexCount = 0;
  }

  release(gl) {
    gl.deleteVertexArray(this.vao);
    gl.deleteBuffer(this.indexBuffer);
    gl.deleteBuffer(this.buffer);
  }

  prepare(gl, batches) {
    this.visited.fill(0);
    this.dirtyStart.fill(BLOCK_TILES);
    this.dirtyEnd.fill(0);
    let anchored = false;
    this.offsetX = 0;
    this.offsetY = 0;
    // Recover the translation from one overlapping tile in the Rust projection.
    // Even if the view changes non-uniformly, exact vertex comparison below
    // replaces each affected tile. There is no second map/camera projection.
    for (const {groundTiles} of batches) {
      if (!groundTiles) continue;
      for (const tile of groundTiles) {
        const slot = tileSlot(tile.worldX, tile.worldY);
        if (this.visited[slot]) return false;
        this.visited[slot] = 1;
        if (!anchored && this.valid[slot] && this.worldX[slot] === tile.worldX && this.worldY[slot] === tile.worldY) {
          this.offsetX = tile.screenX - this.anchorX[slot];
          this.offsetY = tile.screenY - this.anchorY[slot];
          anchored = true;
        }
      }
    }
    let count = 0;
    let indicesChanged = false;
    for (const batch of batches) {
      if (!batch.groundTiles) continue;
      batch.groundIndex = count;
      let source = 0;
      for (const tile of batch.groundTiles) {
        const slot = tileSlot(tile.worldX, tile.worldY);
        this.updateTile(slot, tile, batch.vertices, source);
        source += TILE_FLOATS;
        const first = slot * VERTICES;
        if (count >= this.indexCount || this.indices[count] !== first) {
          for (let i = 0; i < VERTICES; i++) this.indices[count + i] = first + i;
          indicesChanged = true;
        }
        count += VERTICES;
      }
    }
    gl.bindVertexArray(this.vao);
    try {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
      for (let block = 0; block < this.dirtyEnd.length; block++) {
        const start = this.dirtyStart[block], end = this.dirtyEnd[block];
        if (start >= end) continue;
        const offset = (block * BLOCK_TILES + start) * TILE_FLOATS;
        gl.bufferSubData(gl.ARRAY_BUFFER, offset * 4, this.vertices, offset, (end - start) * TILE_FLOATS);
      }
      if (indicesChanged) gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER, 0, this.indices, 0, count);
      this.indexCount = count;
    } catch (error) {
      this.invalidate();
      throw error;
    } finally {
      gl.bindVertexArray(null);
    }
    return true;
  }

  updateTile(slot, tile, source, offset) {
    const target = slot * TILE_FLOATS;
    let changed = !this.valid[slot];
    // Geometry is keyed by its actual render data, including slope, UVs, hue,
    // normals, material and opacity. Atlas repacks require no special revision.
    for (let i = 0; !changed && i < TILE_FLOATS; i += FLOATS) {
      const a = offset + i, b = target + i;
      changed = this.vertices[b] !== source[a] - this.offsetX || this.vertices[b+1] !== source[a+1] - this.offsetY;
      for (let k = 2; !changed && k < FLOATS; k++) changed = this.vertices[b+k] !== source[a+k];
    }
    if (changed) {
      for (let i = 0; i < TILE_FLOATS; i += FLOATS) {
        const a = offset + i, b = target + i;
        this.vertices[b] = source[a] - this.offsetX;
        this.vertices[b+1] = source[a+1] - this.offsetY;
        for (let k = 2; k < FLOATS; k++) this.vertices[b+k] = source[a+k];
      }
      const block = Math.floor(slot / BLOCK_TILES), local = slot % BLOCK_TILES;
      this.dirtyStart[block] = Math.min(this.dirtyStart[block], local);
      this.dirtyEnd[block] = Math.max(this.dirtyEnd[block], local + 1);
      this.valid[slot] = 1;
    }
    this.worldX[slot] = tile.worldX;
    this.worldY[slot] = tile.worldY;
    this.anchorX[slot] = tile.screenX - this.offsetX;
    this.anchorY[slot] = tile.screenY - this.offsetY;
  }
}
