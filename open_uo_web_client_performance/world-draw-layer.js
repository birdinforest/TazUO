import {
  TERRAIN_TILE_HALF_HEIGHT,
  TERRAIN_TILE_HALF_WIDTH,
  terrainSceneOrigin,
} from "./world-viewport.js";
import { WORLD_VERTEX_FLOATS } from "./world-renderer-webgl.js";
import { worldItemHue } from "./world-hue-palette.js";

const STATIC_OVERLAY_HALF_WIDTH = 7;
const STATIC_OVERLAY_HALF_HEIGHT = 5;
const PLAYER_MARKER_HALF_WIDTH = 10;
const PLAYER_MARKER_HEIGHT = 30;
const PLAYER_MARKER_COLOR = Object.freeze([1, 0.82, 0.22, 1]);
const PLAYER_MARKER_SHADOW_COLOR = Object.freeze([0.02, 0.025, 0.02, 1]);
const WORLD_MOBILE_HALF_WIDTH = 10;
const WORLD_MOBILE_HEIGHT = 28;
const WORLD_ITEM_HALF_WIDTH = 7;
const WORLD_ITEM_HALF_HEIGHT = 5;

const NO_ANIMATION_KEYS = Object.freeze([]);
const MISSING_ANIMATION_PLAN = Object.freeze(["mobile-animation-plan"]);

// Materialize the decoded render ABI in one shape instead of growing thousands
// of wide objects one property at a time. Keep this mapping aligned with
// world-extraction-adapter's render commands; never mutate the committed frame.
export function createWorldProjectionDrawEntry(command, metadata, projectionOrder, color, animationKey, playerRenderState) {
  const entry = {
    projectionId: command.projectionId,
    sourceId: command.sourceId,
    serialText: command.serialText,
    kind: command.kind,
    assetId: command.assetId,
    body: command.body,
    screenX: command.screenX,
    screenY: command.screenY,
    screenSpace: command.screenSpace,
    hitBounds: command.hitBounds,
    sortDepth: command.sortDepth,
    drawOrder: command.drawOrder,
    hue: command.hue,
    flags: command.flags,
    worldX: command.worldX,
    worldY: command.worldY,
    z: command.z,
    worldOffsetXMilli: command.worldOffsetXMilli,
    worldOffsetYMilli: command.worldOffsetYMilli,
    worldOffsetZMilli: command.worldOffsetZMilli,
    worldXMilli: command.worldXMilli,
    worldYMilli: command.worldYMilli,
    worldZMilli: command.worldZMilli,
    locomotionStepId: command.locomotionStepId,
    locomotionProgressMilli: command.locomotionProgressMilli,
    direction: command.direction,
    amount: command.amount,
    isMulti: command.isMulti,
    multiId: command.multiId,
    geometry: command.geometry,
    partialHue: command.partialHue,
    preserveColor: command.preserveColor,
    alpha: command.alpha,
    pickable: command.pickable,
    rotationMilliradians: command.rotationMilliradians,
    animation: command.animation,
    landQuad: command.landQuad,
    spriteSlice: command.spriteSlice,
    spriteBand: command.spriteBand,
    serial: command.serialText,
    assetKind: metadata.assetKind,
    graphicId: Object.hasOwn(metadata, "graphicId") ? metadata.graphicId : command.graphicId,
    tileId: Object.hasOwn(metadata, "tileId") ? metadata.tileId : command.tileId,
    textureKey: metadata.textureKey,
    textureCacheKey: metadata.textureCacheKey,
    artId: metadata.artId,
    textureReady: metadata.textureReady,
    projectionOrder,
    color,
    bodyHue: command.hue,
    equipmentLayerCount: command.animation?.role === "equipment" ? 1 : 0,
    animationTextureKeys: command.animation ? [animationKey] : NO_ANIMATION_KEYS,
    animationMode: command.animation ? "legacy-animation-frame" : "unsupported",
    missingResources: command.animation ? NO_ANIMATION_KEYS : MISSING_ANIMATION_PLAN,
    renderState: command.kind === "player" ? playerRenderState : null,
  };
  if (Object.hasOwn(command, "terrainNormals")) entry.terrainNormals = command.terrainNormals;
  if (Object.hasOwn(metadata, "itemId")) entry.itemId = metadata.itemId;
  return entry;
}

export function buildWorldVertexData(scene, width, height, atlas, options = {}) {
  return concatFloat32Arrays([
    buildTerrainVertexData(scene, width, height, atlas),
    buildWorldDrawLayerVertexData(scene, width, height, options),
  ]);
}

export function buildWorldRenderBatches(scene, width, height, atlas, staticArtAtlas, animationAtlas, options = {}) {
  const batches = new WorldVertexBatches(options.vertexWorkspace);
  if (!scene.runtimeProjection) batches.append("terrain", buildTerrainVertexData(scene, width, height, atlas));
  pushWorldDrawLayerRenderBatches(
    batches,
    scene,
    width,
    height,
    atlas,
    staticArtAtlas,
    animationAtlas,
    { includeTooltip: false, includeAnimations: options.omitPlayerAnimation !== true, residentGround: scene.runtimeProjection && options.vertexWorkspace?.residentGround },
  );
  return batches.finish();
}

// Overhead text is composited after world geometry and lighting, like other
// screen UI. Its lifetime, position and alpha still come from Rust. With a
// zoomed world (`options.zoom`, world pixels per screen pixel) the batches are
// in screen pixels: like CUO, only the text's anchor follows the zoom.
export function buildWorldScreenOverlayRenderBatches(scene, width, height, staticArtAtlas, options = {}) {
  const batches = new WorldVertexBatches();
  const entries = Array.isArray(scene?.worldDrawLayer) ? scene.worldDrawLayer : [];
  const zoom = options.zoom > 0 ? options.zoom : 1;
  entries.filter((entry) => entry?.kind === "speech" || (entry?.kind === "tooltip" && options.includeTooltip !== false)).forEach((entry) => {
    const atlasEntry = staticArtAtlasEntryForOverlay(entry, staticArtAtlas);
    if (atlasEntry) {
      batches.append(
        "static-art",
        unzoomed(buildStaticArtEntryVertexData(scene, width, height, entry, atlasEntry), zoom),
      );
    }
  });
  return batches.finish();
}

function unzoomed(data, zoom) {
  if (zoom === 1 || data.length === 0) return data;
  let left = Infinity, right = -Infinity, bottom = -Infinity;
  for (let i = 0; i < data.length; i += WORLD_VERTEX_FLOATS) {
    left = Math.min(left, data[i]); right = Math.max(right, data[i]); bottom = Math.max(bottom, data[i + 1]);
  }
  const anchorX = (left + right) / 2;
  const dx = Math.round(anchorX / zoom - anchorX), dy = Math.round(bottom / zoom - bottom);
  for (let i = 0; i < data.length; i += WORLD_VERTEX_FLOATS) {
    data[i] += dx; data[i + 1] += dy;
  }
  return data;
}

export function buildTerrainVertexData(scene, width, height, atlas) {
  if (scene.runtimeProjection) {
    return new Float32Array(0);
  }
  const origin = terrainSceneOrigin(scene, width, height);
  const verticesPerTile = 6;
  const data = new Float32Array(scene.tiles.length * verticesPerTile * WORLD_VERTEX_FLOATS);
  let offset = 0;

  scene.tiles.forEach((tile) => {
    const centerX = origin.x + tile.screenX;
    const centerY = origin.y + tile.screenY;
    const atlasEntry = terrainAtlasEntryForTile(tile, atlas);

    if (atlasEntry) {
      offset = pushTerrainLandArtQuad(data, offset, centerX, centerY, atlasEntry);
    } else {
      offset = pushTerrainFallbackDiamond(data, offset, centerX, centerY, tile.color);
    }
  });

  return data;
}

function pushTerrainLandArtQuad(data, offset, centerX, centerY, atlasEntry) {
  const width = Number.isFinite(atlasEntry.width) ? atlasEntry.width : TERRAIN_TILE_HALF_WIDTH * 2;
  const height = Number.isFinite(atlasEntry.height) ? atlasEntry.height : TERRAIN_TILE_HALF_WIDTH * 2;
  const left = Math.round(centerX - width / 2);
  const top = Math.round(centerY - height / 2);
  const right = left + width;
  const bottom = top + height;
  const color = [1, 1, 1, 1];

  offset = pushWorldVertex(data, offset, [left, top], color, [atlasEntry.u0, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [right, top], color, [atlasEntry.u1, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [right, bottom], color, [atlasEntry.u1, atlasEntry.v1], 2);
  offset = pushWorldVertex(data, offset, [left, top], color, [atlasEntry.u0, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [right, bottom], color, [atlasEntry.u1, atlasEntry.v1], 2);
  return pushWorldVertex(data, offset, [left, bottom], color, [atlasEntry.u0, atlasEntry.v1], 2);
}

function pushTerrainFallbackDiamond(data, offset, centerX, centerY, color) {
  const halfWidth = Math.max(4, TERRAIN_TILE_HALF_WIDTH - 1);
  const halfHeight = Math.max(3, TERRAIN_TILE_HALF_HEIGHT - 1);
  const top = [centerX, centerY - halfHeight];
  const right = [centerX + halfWidth, centerY];
  const bottom = [centerX, centerY + halfHeight];
  const left = [centerX - halfWidth, centerY];

  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, right, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  return pushWorldVertex(data, offset, left, color);
}

function pushWorldDrawLayerRenderBatches(
  batches,
  scene,
  width,
  height,
  terrainAtlas,
  staticArtAtlas,
  animationAtlas,
  options = {},
) {
  const entries = Array.isArray(scene.worldDrawLayer) ? scene.worldDrawLayer : [];

  entries.forEach((entry) => {
    if (entry.kind === "speech" || (entry.kind === "tooltip" && options.includeTooltip !== true)) {
      return;
    }
    if (entry.kind === "terrain") {
      const atlasEntry = terrainAtlasEntryForTile(entry, terrainAtlas);
      const start = batches.length;
      const data = batches.reserve(6 * WORLD_VERTEX_FLOATS);
      const end = atlasEntry
        ? writeTerrainRuntimeEntry(data, start, entry, atlasEntry)
        : writeTerrainRuntimeFallback(data, start, entry);
      const resident = options.residentGround && Number.isInteger(entry.worldX) && Number.isInteger(entry.worldY)
        && Number.isInteger(entry.screenX) && Number.isInteger(entry.screenY);
      batches.commit("terrain", end, 0, false, resident ? entry : null);
      return;
    }
    if (entry.assetKind === "foot-aura") {
      const bounds = extractedProjectionBounds(entry);
      if (!bounds) return;
      const color = [entry.hue, 0, 0, 1];
      const data = batches.reserve(6 * WORLD_VERTEX_FLOATS);
      let offset = batches.length;
      for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) {
        offset = pushWorldVertex(data, offset, [bounds.left + u * bounds.width, bounds.top + v * bounds.height],
          color, [u * 80, entry.assetId + v * bounds.height], 10);
      }
      batches.commit("terrain", offset);
      return;
    }
    if (entry.animation) {
      if (options.includeAnimations === false) return;
      const animationLayers = animationAtlasLayersForEntry(entry, animationAtlas);
      if (animationLayers.length > 0) {
        batches.append(
          "player-animation",
          buildPlayerAnimationLayerVertexData(scene, width, height, entry, animationLayers),
          0,
          entry.preserveColor === true,
        );
      }
      return;
    }
    if (entry.kind === "static" || entry.kind === "item" || entry.kind === "effect" || entry.kind === "damage" || entry.kind === "speech" || entry.kind === "handle" || entry.kind === "tooltip" || entry.kind === "target-indicator") {
      const atlasEntry = staticArtAtlasEntryForOverlay(entry, staticArtAtlas);
      if (atlasEntry) {
        batches.append(
          "static-art",
          buildStaticArtEntryVertexData(scene, width, height, entry, atlasEntry),
          entry.kind === "effect" ? Number(entry.flags) : 0,
          ["damage", "speech", "handle", "tooltip", "target-indicator"].includes(entry.kind),
        );
        return;
      }
      batches.append("terrain", buildWorldDrawLayerEntryPlaceholderVertexData(scene, width, height, entry));
      return;
    }

    if (entry.kind === "player" || entry.kind === "mobile") {
      return;
    }

    batches.append("terrain", buildWorldDrawLayerEntryPlaceholderVertexData(scene, width, height, entry));
  });
}

function terrainAtlasEntryForTile(tile, atlas) {
  const entries = atlas?.entries;
  if (!(entries instanceof Map) || !tile.textureKey) {
    return null;
  }

  return entries.get(tile.textureKey) || null;
}

function writeTerrainRuntimeEntry(data, offset, entry, atlasEntry) {
  if (entry.geometry === "textured-land") {
    if (!entry.landQuad || !Array.isArray(entry.terrainNormals) || entry.terrainNormals.length !== 4) throw new Error("textured terrain lacks paired geometry/normals");
    const corners = ["top", "right", "bottom", "left"];
    for (const index of [0, 1, 3, 1, 2, 3]) {
      const point = entry.landQuad[corners[index]], normal = entry.terrainNormals[index];
      const color = [Number(entry.hue) || 0, normal[0], normal[1], entryOpacity(entry)];
      offset = pushWorldVertex(data, offset, [point.x, point.y], color, atlasEntry[corners[index]], 9);
    }
    return offset;
  }
  if (entry.landQuad) {
    const color = [1, 1, 1, entryOpacity(entry)];
    offset = pushWorldVertex(data, offset, [entry.landQuad.top.x, entry.landQuad.top.y], color, atlasEntry.top, 2);
    offset = pushWorldVertex(data, offset, [entry.landQuad.right.x, entry.landQuad.right.y], color, atlasEntry.right, 2);
    offset = pushWorldVertex(data, offset, [entry.landQuad.bottom.x, entry.landQuad.bottom.y], color, atlasEntry.bottom, 2);
    offset = pushWorldVertex(data, offset, [entry.landQuad.top.x, entry.landQuad.top.y], color, atlasEntry.top, 2);
    offset = pushWorldVertex(data, offset, [entry.landQuad.bottom.x, entry.landQuad.bottom.y], color, atlasEntry.bottom, 2);
    return pushWorldVertex(data, offset, [entry.landQuad.left.x, entry.landQuad.left.y], color, atlasEntry.left, 2);
  }
  const bounds = extractedProjectionBounds(entry);
  if (!bounds) {
    return offset;
  }
  const color = [1, 1, 1, entryOpacity(entry)];
  offset = pushWorldVertex(data, offset, [bounds.left, bounds.top], color, [atlasEntry.u0, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [bounds.right, bounds.top], color, [atlasEntry.u1, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [bounds.right, bounds.bottom], color, [atlasEntry.u1, atlasEntry.v1], 2);
  offset = pushWorldVertex(data, offset, [bounds.left, bounds.top], color, [atlasEntry.u0, atlasEntry.v0], 2);
  offset = pushWorldVertex(data, offset, [bounds.right, bounds.bottom], color, [atlasEntry.u1, atlasEntry.v1], 2);
  return pushWorldVertex(data, offset, [bounds.left, bounds.bottom], color, [atlasEntry.u0, atlasEntry.v1], 2);
}

function writeTerrainRuntimeFallback(data, offset, entry) {
  const bounds = extractedProjectionBounds(entry);
  if (!bounds) {
    return offset;
  }
  const color = colorWithEntryOpacity(entry.color || [0.2, 0.35, 0.2, 1], entry);
  const top = [bounds.centerX, bounds.top];
  const right = [bounds.right, bounds.centerY];
  const bottom = [bounds.centerX, bounds.bottom];
  const left = [bounds.left, bounds.centerY];
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, right, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  return pushWorldVertex(data, offset, left, color);
}

function animationAtlasLayersForEntry(entry, atlas) {
  const entries = atlas?.entries;
  const keys = Array.isArray(entry.animationTextureKeys) ? entry.animationTextureKeys : [];
  if (keys.length === 0) throw new Error("world animation frame has no texture key");
  return keys.map((key) => {
    const surface = entries?.get(key);
    if (!surface) throw new Error(`world animation atlas surface unavailable: ${key}`);
    return surface;
  });
}

// The GPU consumes the returned views synchronously. Each renderer owns its
// workspace; callers that retain a frame can omit it for independent storage.
class WorldVertexBatches {
  constructor(workspace = {}) {
    this.workspace = workspace;
    this.runs = [];
    this.length = 0;
  }

  reserve(count) {
    const required = this.length + count;
    let data = this.workspace.data;
    if (!data || data.length < required) {
      const next = new Float32Array(Math.max(256, required, (data?.length || 0) * 2));
      if (this.length) next.set(data.subarray(0, this.length));
      this.workspace.data = data = next;
    }
    return data;
  }

  commit(texture, end, blendMode = 0, preserveColor = false, groundTile = null) {
    if (end === this.length) return;
    const last = this.runs.at(-1);
    if (last?.texture === texture && last.blendMode === blendMode && last.preserveColor === preserveColor
      && Boolean(last.groundTiles) === Boolean(groundTile)) {
      last.end = end;
      if (groundTile) last.groundTiles.push(groundTile);
    } else {
      this.runs.push({ texture, start: this.length, end, blendMode, preserveColor, groundTiles: groundTile ? [groundTile] : null });
    }
    this.length = end;
  }

  append(texture, vertices, blendMode = 0, preserveColor = false) {
    if (!vertices.length) return;
    this.reserve(vertices.length).set(vertices, this.length);
    this.commit(texture, this.length + vertices.length, blendMode, preserveColor);
  }

  finish() {
    return this.runs.map(({ texture, start, end, blendMode, preserveColor, groundTiles }) => ({
      texture, blendMode, ...(preserveColor ? { preserveColor } : {}),
      ...(groundTiles ? { groundTiles } : {}),
      vertices: this.workspace.data.subarray(start, end),
    }));
  }
}

function buildWorldDrawLayerEntryPlaceholderVertexData(scene, width, height, entry) {
  const vertexCount = worldDrawLayerVertexCount(entry);
  if (vertexCount === 0) {
    return new Float32Array(0);
  }

  const data = new Float32Array(vertexCount * WORLD_VERTEX_FLOATS);
  let offset = 0;
  if (entry.kind === "static") {
    offset = pushStaticOverlayPlaceholder(data, offset, scene, width, height, entry);
  } else if (entry.kind === "mobile") {
    offset = pushWorldMobilePlaceholder(data, offset, scene, width, height, entry);
  } else if (entry.kind === "player") {
    offset = pushPlayerMarkerPlaceholder(data, offset, scene, width, height, entry);
  } else {
    offset = pushWorldItemPlaceholder(data, offset, scene, width, height, entry);
  }

  return data.subarray(0, offset);
}

export function buildWorldDrawLayerVertexData(scene, width, height, options = {}) {
  const entries = Array.isArray(scene.worldDrawLayer) ? scene.worldDrawLayer : [];
  if (entries.length === 0) {
    return new Float32Array(0);
  }

  const vertexCount = entries.reduce((sum, entry) => sum + worldDrawLayerVertexCount(entry, options), 0);
  const data = new Float32Array(vertexCount * WORLD_VERTEX_FLOATS);
  let offset = 0;

  entries.forEach((entry) => {
    if (entry.animation) {
      return;
    }
    if (entry.kind === "terrain") {
      offset = writeTerrainRuntimeFallback(data, offset, entry);
      return;
    }
    if (entry.kind === "static" || entry.kind === "effect" || entry.kind === "damage" || entry.kind === "speech" || entry.kind === "handle" || entry.kind === "tooltip" || entry.kind === "target-indicator") {
      if (staticArtAtlasEntryForOverlay(entry, options.staticArtAtlas)) {
        return;
      }
      offset = pushStaticOverlayPlaceholder(data, offset, scene, width, height, entry);
      return;
    }
    if (entry.kind === "mobile") {
      return;
    }
    if (entry.kind === "player") {
      return;
    }
    offset = pushWorldItemPlaceholder(data, offset, scene, width, height, entry);
  });

  return data;
}

function worldDrawLayerVertexCount(entry, options = {}) {
  if (entry.animation) {
    return 0;
  }
  if (entry.kind === "terrain") {
    return 6;
  }
  if ((entry.kind === "static" || entry.kind === "effect" || entry.kind === "damage" || entry.kind === "speech" || entry.kind === "handle" || entry.kind === "tooltip" || entry.kind === "target-indicator") && staticArtAtlasEntryForOverlay(entry, options.staticArtAtlas)) {
    return 0;
  }
  if (entry.kind === "mobile") {
    return 0;
  }
  if (entry.kind === "player") {
    return 0;
  }
  return 6;
}

export function buildStaticArtVertexData(scene, width, height, atlas) {
  const entries = Array.isArray(scene.worldDrawLayer) ? scene.worldDrawLayer : [];
  if (!atlas?.ready || !(atlas.entries instanceof Map) || entries.length === 0) {
    return new Float32Array(0);
  }

  const staticEntries = entries
    .filter((entry) => entry.kind === "static" || entry.kind === "effect" || entry.kind === "damage" || entry.kind === "speech" || entry.kind === "handle" || entry.kind === "tooltip" || entry.kind === "target-indicator")
    .map((entry) => ({ entry, atlasEntry: staticArtAtlasEntryForOverlay(entry, atlas) }))
    .filter((item) => item.atlasEntry);
  if (staticEntries.length === 0) {
    return new Float32Array(0);
  }

  const verticesPerStatic = 6;
  const data = new Float32Array(staticEntries.length * verticesPerStatic * WORLD_VERTEX_FLOATS);
  let offset = 0;
  staticEntries.forEach(({ entry, atlasEntry }) => {
    offset = pushStaticArtLayer(data, offset, scene, width, height, entry, atlasEntry);
  });

  return data;
}

function buildStaticArtEntryVertexData(scene, width, height, entry, atlasEntry) {
  const verticesPerStatic = 6;
  const data = new Float32Array(verticesPerStatic * WORLD_VERTEX_FLOATS);
  const offset = pushStaticArtLayer(data, 0, scene, width, height, entry, atlasEntry);
  return data.subarray(0, offset);
}

function staticArtAtlasEntryForOverlay(overlay, atlas) {
  const entries = atlas?.entries;
  if (!(entries instanceof Map)) {
    return null;
  }
  const key = overlay.textureCacheKey || overlay.textureKey || `static:${overlay.itemId}`;
  return entries.get(key) || null;
}

function pushStaticArtLayer(data, offset, scene, width, height, overlay, layer) {
  const origin = worldEntryOrigin(scene, width, height, overlay);
  const anchorX = origin.x + overlay.screenX;
  const anchorY = origin.y + overlay.screenY;
  // High-density text surfaces carry their logical size separately.
  const layerWidth = layer.logicalWidth ?? layer.width;
  const layerHeight = layer.logicalHeight ?? layer.height;
  const centerX = Number.isFinite(layer.centerX) ? layer.centerX : layerWidth;
  const centerY = Number.isFinite(layer.centerY) ? layer.centerY : 0;
  const projectionBounds = extractedProjectionBounds(overlay);
  const left = projectionBounds?.left ?? Math.round(anchorX - centerX);
  const top = projectionBounds?.top ?? Math.round(anchorY - layerHeight - centerY);
  const right = projectionBounds?.right ?? left + layerWidth;
  const bottom = projectionBounds?.bottom ?? top + layerHeight;
  if (overlay.spriteBand) {
    const shadow = overlay.geometry === "shadow-band";
    return pushSpriteBand(data, offset, left, top, overlay.spriteBand, layer, shadow ? 0.4 : entryOpacity(overlay), false, shadow);
  }
  const hue = worldItemHue(overlay);
  // Material 3 carries the instance hue, not a multiplicative RGB tint. The
  // shared atlas remains unchanged. Client text preserves its black outline.
  const textNoBlack = overlay.kind === "speech" || overlay.kind === "handle";
  const color = hue ? [hue, overlay.partialHue ? 1 : 0, textNoBlack ? 1 : 0, entryOpacity(overlay)]
    : [1, 1, 1, entryOpacity(overlay)];
  const material = hue ? 3 : 2;
  const rotation = Number(overlay.rotationMilliradians) / 1000;
  const rotate = Number.isFinite(rotation) && rotation !== 0
    ? (point) => rotatePoint(point, [left, top], rotation)
    : (point) => point;
  const topLeft = rotate([left, top]);
  const topRight = rotate([right, top]);
  const bottomRight = rotate([right, bottom]);
  const bottomLeft = rotate([left, bottom]);

  offset = pushWorldVertex(data, offset, topLeft, color, [layer.u0, layer.v0], material);
  offset = pushWorldVertex(data, offset, topRight, color, [layer.u1, layer.v0], material);
  offset = pushWorldVertex(data, offset, bottomRight, color, [layer.u1, layer.v1], material);
  offset = pushWorldVertex(data, offset, topLeft, color, [layer.u0, layer.v0], material);
  offset = pushWorldVertex(data, offset, bottomRight, color, [layer.u1, layer.v1], material);
  return pushWorldVertex(data, offset, bottomLeft, color, [layer.u0, layer.v1], material);
}

// Both seated animation parts and precolored world-gump overlays use local
// source texels. Narrow bands crop the texture instead of stretching it.
function pushSpriteBand(data, offset, left, top, band, layer, opacity, mirrored = false, shadow = false) {
  const x0 = left + band.topX, x1 = left + band.bottomX;
  const y0 = top + band.topY, y1 = top + band.bottomY;
  const source = [layer.u0, layer.v0, band.width, opacity];
  const material = (shadow ? 7 : 5) + (mirrored ? 1 : 0);
  const ul = 0.5, ur = band.width - 0.5;
  const vt = band.sourceY, vb = band.sourceEnd;
  offset = pushWorldVertex(data, offset, [x0, y0], source, [ul, vt], material);
  offset = pushWorldVertex(data, offset, [x0 + band.width, y0], source, [ur, vt], material);
  offset = pushWorldVertex(data, offset, [x1 + band.width, y1], source, [ur, vb], material);
  offset = pushWorldVertex(data, offset, [x0, y0], source, [ul, vt], material);
  offset = pushWorldVertex(data, offset, [x1 + band.width, y1], source, [ur, vb], material);
  return pushWorldVertex(data, offset, [x1, y1], source, [ul, vb], material);
}

function rotatePoint([x, y], [anchorX, anchorY], angle) {
  const cosine = Math.cos(angle);
  const sine = Math.sin(angle);
  const deltaX = x - anchorX;
  const deltaY = y - anchorY;
  return [
    anchorX + deltaX * cosine - deltaY * sine,
    anchorY + deltaX * sine + deltaY * cosine,
  ];
}

export function buildPlayerAnimationVertexData(scene, width, height, layers) {
  if (!scene.playerMarker || !Array.isArray(layers) || layers.length === 0) {
    return new Float32Array(0);
  }

  return buildPlayerAnimationLayerVertexData(scene, width, height, scene.playerMarker, layers);
}

function buildPlayerAnimationLayerVertexData(scene, width, height, marker, layers) {
  if (!marker || !Array.isArray(layers) || layers.length === 0) {
    return new Float32Array(0);
  }

  const verticesPerLayer = 6;
  const data = new Float32Array(layers.length * verticesPerLayer * WORLD_VERTEX_FLOATS);
  let offset = 0;
  layers.forEach((layer) => {
    offset = pushPlayerAnimationLayer(data, offset, scene, width, height, marker, layer);
  });

  return data;
}

export function pushPlayerAnimationLayer(data, offset, scene, width, height, marker, layer) {
  const projectionBounds = extractedProjectionBounds(marker);
  if (!projectionBounds) {
    return offset;
  }
  const left = projectionBounds.left;
  const top = projectionBounds.top;
  const right = projectionBounds.right;
  const bottom = projectionBounds.bottom;
  const color = marker.geometry === "shadow-band"
    ? [0, 0, 0, Math.min(0.4, entryOpacity(marker))]
    : [1, 1, 1, entryOpacity(marker)];
  const mirrored = marker.animation?.mirrored === true;
  const uLeft = mirrored ? layer.u1 : layer.u0;
  const uRight = mirrored ? layer.u0 : layer.u1;

  if (marker.spriteBand) {
    return pushSpriteBand(data, offset, left, top, marker.spriteBand, layer, color[3], mirrored, marker.geometry === "shadow-band");
  }

  const sourceY = marker.spriteSlice?.sourceY ?? 0;
  const sourceHeight = marker.spriteSlice?.sourceHeight ?? (bottom - top);
  const vTop = layer.v0 + (layer.v1 - layer.v0) * sourceY / sourceHeight;
  const vBottom = layer.v0 + (layer.v1 - layer.v0) * (sourceY + bottom - top) / sourceHeight;

  offset = pushWorldVertex(data, offset, [left, top], color, [uLeft, vTop], 2);
  offset = pushWorldVertex(data, offset, [right, top], color, [uRight, vTop], 2);
  offset = pushWorldVertex(data, offset, [right, bottom], color, [uRight, vBottom], 2);
  offset = pushWorldVertex(data, offset, [left, top], color, [uLeft, vTop], 2);
  offset = pushWorldVertex(data, offset, [right, bottom], color, [uRight, vBottom], 2);
  return pushWorldVertex(data, offset, [left, bottom], color, [uLeft, vBottom], 2);
}

function pushStaticOverlayPlaceholder(data, offset, scene, width, height, overlay) {
  const origin = scene.origin || terrainSceneOrigin(scene, width, height);
  const centerX = origin.x + overlay.screenX;
  const centerY = origin.y + overlay.screenY;
  const top = [centerX, centerY - STATIC_OVERLAY_HALF_HEIGHT];
  const right = [centerX + STATIC_OVERLAY_HALF_WIDTH, centerY];
  const bottom = [centerX, centerY + STATIC_OVERLAY_HALF_HEIGHT];
  const left = [centerX - STATIC_OVERLAY_HALF_WIDTH, centerY];

  const color = colorWithEntryOpacity(overlay.color, overlay);
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, right, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  return pushWorldVertex(data, offset, left, color);
}

function pushWorldMobilePlaceholder(data, offset, scene, width, height, sprite) {
  const projectionBounds = extractedProjectionBounds(sprite);
  if (projectionBounds) {
    const centerX = projectionBounds.centerX;
    const bodyBottom = projectionBounds.top + projectionBounds.height * 0.7;
    const shadowCenterY = projectionBounds.top + projectionBounds.height * 0.82;
    const shadowHalfHeight = projectionBounds.height * 0.18;
    const shadowColor = [0.02, 0.025, 0.018, 0.72];
    let next = offset;
    next = pushWorldVertex(data, next, [centerX, shadowCenterY - shadowHalfHeight], shadowColor);
    next = pushWorldVertex(data, next, [projectionBounds.right, shadowCenterY], shadowColor);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.bottom], shadowColor);
    next = pushWorldVertex(data, next, [centerX, shadowCenterY - shadowHalfHeight], shadowColor);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.bottom], shadowColor);
    next = pushWorldVertex(data, next, [projectionBounds.left, shadowCenterY], shadowColor);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.top], sprite.color);
    next = pushWorldVertex(data, next, [projectionBounds.right, bodyBottom], sprite.color);
    return pushWorldVertex(data, next, [projectionBounds.left, bodyBottom], sprite.color);
  }

  const origin = worldEntryOrigin(scene, width, height, sprite);
  const baseX = origin.x + sprite.screenX;
  const baseY = origin.y + sprite.screenY - TERRAIN_TILE_HALF_HEIGHT;
  const shadowColor = [0.02, 0.025, 0.018, 0.72];
  const shadowTop = [baseX, baseY + WORLD_MOBILE_HALF_WIDTH * 0.2];
  const shadowRight = [baseX + WORLD_MOBILE_HALF_WIDTH * 1.2, baseY + WORLD_MOBILE_HALF_WIDTH * 0.72];
  const shadowBottom = [baseX, baseY + WORLD_MOBILE_HALF_WIDTH * 1.15];
  const shadowLeft = [baseX - WORLD_MOBILE_HALF_WIDTH * 1.2, baseY + WORLD_MOBILE_HALF_WIDTH * 0.72];
  const top = [baseX, baseY - WORLD_MOBILE_HEIGHT];
  const right = [baseX + WORLD_MOBILE_HALF_WIDTH, baseY - WORLD_MOBILE_HEIGHT * 0.35];
  const left = [baseX - WORLD_MOBILE_HALF_WIDTH, baseY - WORLD_MOBILE_HEIGHT * 0.35];

  offset = pushWorldVertex(data, offset, shadowTop, shadowColor);
  offset = pushWorldVertex(data, offset, shadowRight, shadowColor);
  offset = pushWorldVertex(data, offset, shadowBottom, shadowColor);
  offset = pushWorldVertex(data, offset, shadowTop, shadowColor);
  offset = pushWorldVertex(data, offset, shadowBottom, shadowColor);
  offset = pushWorldVertex(data, offset, shadowLeft, shadowColor);
  offset = pushWorldVertex(data, offset, top, sprite.color);
  offset = pushWorldVertex(data, offset, right, sprite.color);
  return pushWorldVertex(data, offset, left, sprite.color);
}

function pushWorldItemPlaceholder(data, offset, scene, width, height, sprite) {
  const color = colorWithEntryOpacity(sprite.color, sprite);
  const projectionBounds = extractedProjectionBounds(sprite);
  if (projectionBounds) {
    const top = [projectionBounds.centerX, projectionBounds.top];
    const right = [projectionBounds.right, projectionBounds.centerY];
    const bottom = [projectionBounds.centerX, projectionBounds.bottom];
    const left = [projectionBounds.left, projectionBounds.centerY];
    let next = offset;
    next = pushWorldVertex(data, next, top, color);
    next = pushWorldVertex(data, next, right, color);
    next = pushWorldVertex(data, next, bottom, color);
    next = pushWorldVertex(data, next, top, color);
    next = pushWorldVertex(data, next, bottom, color);
    return pushWorldVertex(data, next, left, color);
  }

  const origin = worldEntryOrigin(scene, width, height, sprite);
  const centerX = origin.x + sprite.screenX;
  const centerY = origin.y + sprite.screenY - WORLD_ITEM_HALF_HEIGHT;
  const top = [centerX, centerY - WORLD_ITEM_HALF_HEIGHT];
  const right = [centerX + WORLD_ITEM_HALF_WIDTH, centerY];
  const bottom = [centerX, centerY + WORLD_ITEM_HALF_HEIGHT];
  const left = [centerX - WORLD_ITEM_HALF_WIDTH, centerY];

  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, right, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  offset = pushWorldVertex(data, offset, top, color);
  offset = pushWorldVertex(data, offset, bottom, color);
  return pushWorldVertex(data, offset, left, color);
}

function entryOpacity(entry) {
  const alpha = Number(entry?.alpha);
  return Number.isInteger(alpha) && alpha >= 0 && alpha <= 255 ? alpha / 255 : 1;
}

function colorWithEntryOpacity(color, entry) {
  const source = Array.isArray(color) && color.length >= 4 ? color : [1, 1, 1, 1];
  return [source[0], source[1], source[2], source[3] * entryOpacity(entry)];
}

function pushPlayerMarkerPlaceholder(data, offset, scene, width, height, marker) {
  const projectionBounds = extractedProjectionBounds(marker);
  if (projectionBounds) {
    const centerX = projectionBounds.centerX;
    const bodyBottom = projectionBounds.top + projectionBounds.height * 0.72;
    const shadowTopY = projectionBounds.top + projectionBounds.height * 0.68;
    const shadowCenterY = projectionBounds.top + projectionBounds.height * 0.84;
    let next = offset;
    next = pushWorldVertex(data, next, [centerX, shadowTopY], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [projectionBounds.right, shadowCenterY], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.bottom], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [centerX, shadowTopY], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.bottom], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [projectionBounds.left, shadowCenterY], PLAYER_MARKER_SHADOW_COLOR);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.top], PLAYER_MARKER_COLOR);
    next = pushWorldVertex(data, next, [projectionBounds.right, bodyBottom], PLAYER_MARKER_COLOR);
    next = pushWorldVertex(data, next, [centerX, shadowTopY], PLAYER_MARKER_COLOR);
    next = pushWorldVertex(data, next, [centerX, projectionBounds.top], PLAYER_MARKER_COLOR);
    next = pushWorldVertex(data, next, [centerX, shadowTopY], PLAYER_MARKER_COLOR);
    return pushWorldVertex(data, next, [projectionBounds.left, bodyBottom], PLAYER_MARKER_COLOR);
  }

  const origin = worldEntryOrigin(scene, width, height, marker);
  const markerX = origin.x + marker.screenX;
  const markerY = origin.y + marker.screenY;
  const shadowTop = [markerX, markerY + PLAYER_MARKER_HALF_WIDTH * 0.55];
  const shadowRight = [markerX + PLAYER_MARKER_HALF_WIDTH * 1.35, markerY + PLAYER_MARKER_HALF_WIDTH * 1.15];
  const shadowBottom = [markerX, markerY + PLAYER_MARKER_HALF_WIDTH * 1.75];
  const shadowLeft = [markerX - PLAYER_MARKER_HALF_WIDTH * 1.35, markerY + PLAYER_MARKER_HALF_WIDTH * 1.15];
  const point = [markerX, markerY - PLAYER_MARKER_HEIGHT];
  const right = [markerX + PLAYER_MARKER_HALF_WIDTH, markerY - PLAYER_MARKER_HALF_WIDTH * 0.25];
  const left = [markerX - PLAYER_MARKER_HALF_WIDTH, markerY - PLAYER_MARKER_HALF_WIDTH * 0.25];
  const base = [markerX, markerY + PLAYER_MARKER_HALF_WIDTH * 0.65];

  offset = pushWorldVertex(data, offset, shadowTop, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, shadowRight, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, shadowBottom, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, shadowTop, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, shadowBottom, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, shadowLeft, PLAYER_MARKER_SHADOW_COLOR);
  offset = pushWorldVertex(data, offset, point, PLAYER_MARKER_COLOR);
  offset = pushWorldVertex(data, offset, right, PLAYER_MARKER_COLOR);
  offset = pushWorldVertex(data, offset, base, PLAYER_MARKER_COLOR);
  offset = pushWorldVertex(data, offset, point, PLAYER_MARKER_COLOR);
  offset = pushWorldVertex(data, offset, base, PLAYER_MARKER_COLOR);
  return pushWorldVertex(data, offset, left, PLAYER_MARKER_COLOR);
}

function worldEntryOrigin(scene, width, height, entry) {
  return entry?.screenSpace === "viewport" ? { x: 0, y: 0 } : terrainSceneOrigin(scene, width, height);
}

function extractedProjectionBounds(entry) {
  const bounds = entry?.hitBounds;
  if (
    entry?.screenSpace !== "viewport" ||
    !Number.isFinite(bounds?.left) ||
    !Number.isFinite(bounds?.top) ||
    !Number.isFinite(bounds?.width) ||
    !Number.isFinite(bounds?.height) ||
    bounds.width <= 0 ||
    bounds.height <= 0
  ) {
    return null;
  }

  const left = Number(bounds.left);
  const top = Number(bounds.top);
  const width = Number(bounds.width);
  const height = Number(bounds.height);
  return {
    left,
    top,
    right: left + width,
    bottom: top + height,
    centerX: left + width / 2,
    centerY: top + height / 2,
    width,
    height,
  };
}

function concatFloat32Arrays(arrays) {
  const totalLength = arrays.reduce((sum, array) => sum + array.length, 0);
  const output = new Float32Array(totalLength);
  let offset = 0;

  arrays.forEach((array) => {
    output.set(array, offset);
    offset += array.length;
  });

  return output;
}

function pushWorldVertex(data, offset, position, color, texCoord = [0, 0], textured = 0) {
  data[offset] = position[0];
  data[offset + 1] = position[1];
  data[offset + 2] = color[0];
  data[offset + 3] = color[1];
  data[offset + 4] = color[2];
  data[offset + 5] = color[3];
  data[offset + 6] = texCoord[0];
  data[offset + 7] = texCoord[1];
  data[offset + 8] = textured;
  return offset + WORLD_VERTEX_FLOATS;
}
