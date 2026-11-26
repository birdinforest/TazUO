import { WorldGroundGeometry } from "./world-ground-geometry.js";

export const WORLD_VERTEX_FLOATS = 9;
export const WORLD_VERTEX_STRIDE_BYTES = WORLD_VERTEX_FLOATS * Float32Array.BYTES_PER_ELEMENT;

export function createWorldRendererResources(gl) {
  const vertexShader = compileWorldShader(
    gl,
    gl.VERTEX_SHADER,
    `#version 300 es
in vec2 a_position;
in vec4 a_color;
in vec2 a_tex_coord;
in float a_textured;
uniform vec2 u_resolution;
uniform vec2 u_ground_offset;
out vec4 v_color;
out vec2 v_tex_coord;
out float v_textured;
out vec3 v_terrain_normal;

void main() {
  vec2 zero_to_one = (a_position + u_ground_offset) / u_resolution;
  vec2 clip_space = zero_to_one * 2.0 - 1.0;
  gl_Position = vec4(clip_space * vec2(1.0, -1.0), 0.0, 1.0);
  v_color = a_color;
  v_tex_coord = a_tex_coord;
  v_textured = a_textured;
  // Material 9 uses the existing payload channels for hue, normal X/Y, alpha.
  v_terrain_normal = normalize(vec3(a_color.gb, 22.0));
}`,
  );
  const fragmentShader = compileWorldShader(
    gl,
    gl.FRAGMENT_SHADER,
    `#version 300 es
precision highp float;
precision highp int;
in vec4 v_color;
in vec2 v_tex_coord;
in float v_textured;
in vec3 v_terrain_normal;
uniform sampler2D u_terrain_atlas;
uniform sampler2D u_world_hues;
uniform bool u_death_vision;
uniform vec3 u_death_palette[32];
uniform vec3 u_light_palette[32];
out vec4 out_color;

void main() {
  // The aura uses the official hue ramp at each radial shade. Pixel centers
  // are snapped to the same 80x80 source when the world is zoomed.
  if (v_textured > 9.5) {
    float radius = floor(length(floor(v_tex_coord) - vec2(40.0)));
    float opacity = floor(255.0 * max(0.0, 1.0 - radius / 40.0)) / 255.0;
    int shade = min(31, int(opacity * 32.0));
    int hue = int(v_color.r);
    vec3 color = vec3(opacity);
    if (u_death_vision) color = u_death_palette[shade];
    else if (hue > 0) {
      int address = (hue - 1) * 32 + shade;
      color = texelFetch(u_world_hues, ivec2(address % 256, address / 256), 0).rgb;
    }
    out_color = vec4(color, opacity);
    return;
  }
  bool terrain = v_textured > 8.5 && v_textured < 9.5;
  bool spriteBand = v_textured > 4.5 && v_textured < 8.5;
  vec4 sampled;
  if (spriteBand) {
    // Local source-pixel coordinates avoid atlas-dependent rounding at a
    // mirrored nearest-sample boundary. Pick uses the same discrete order.
    vec2 localSource = v_tex_coord;
    vec2 nearest = round(localSource);
    vec2 tolerance = max(abs(localSource), vec2(1.0)) * 0.000001;
    vec2 source = mix(localSource, nearest, lessThanEqual(abs(localSource - nearest), tolerance));
    ivec2 texel = ivec2(floor(source));
    // The preceding local column owns exact point-sampling ties in the
    // reference render. Mirror its discrete index after resolving that tie.
    texel.x = int(ceil(source.x)) - 1;
    if ((v_textured > 5.5 && v_textured < 6.5) || v_textured > 7.5) texel.x = int(round(v_color.b)) - 1 - texel.x;
    ivec2 origin = ivec2(round(v_color.rg * vec2(textureSize(u_terrain_atlas, 0))));
    sampled = texelFetch(u_terrain_atlas, origin + texel, 0);
  } else {
    sampled = texture(u_terrain_atlas, v_tex_coord);
  }
  if (u_death_vision) {
    sampled.rgb = u_death_palette[int(clamp(floor(sampled.r * 31.0 + 0.5), 0.0, 31.0))];
  }
  if (spriteBand) {
    out_color = v_textured > 6.5
      ? vec4(0.0, 0.0, 0.0, sampled.a * v_color.a)
      : sampled * vec4(1.0, 1.0, 1.0, v_color.a);
  } else if (v_textured > 3.5 && !terrain) {
    int intensity = int(clamp(floor(sampled.r * 32.0), 0.0, 31.0));
    out_color = vec4(u_light_palette[intensity], sampled.a) * v_color;
  } else if (v_textured > 2.5) {
    if (!u_death_vision) {
      uint rawHue = uint(floor(v_color.r + 0.5));
      uint hue = rawHue & 32767u;
      bool partial = !terrain && (v_color.g > 0.5 || (rawHue & 32768u) != 0u);
      bool textNoBlack = !terrain && v_color.b > 0.5;
      bool dyePixel = textNoBlack ? any(greaterThan(sampled.rgb, vec3(0.04)))
        : (!partial || (sampled.r == sampled.g && sampled.r == sampled.b));
      if ((hue & 16384u) != 0u) {
        sampled = vec4(0.0, 0.0, 0.0, sampled.a * clamp(1.0 - sampled.r * 1.5, 0.0, 1.0));
      } else if (hue != 0u && dyePixel) {
        int shade = textNoBlack ? 31 : int(clamp(floor(sampled.r * 31.0 + 0.5), 0.0, 31.0));
        int address = (int(hue) - 1) * 32 + shade;
        sampled.rgb = texelFetch(u_world_hues, ivec2(address % 256, address / 256), 0).rgb;
      }
    }
    out_color = sampled * vec4(1.0, 1.0, 1.0, v_color.a);
    if (terrain) {
      float base = 0.5 + 0.5 * max(dot(normalize(v_terrain_normal), normalize(vec3(0.0, 1.0, 1.0))), 0.0);
      out_color.rgb *= 0.85355339 + (base - 0.85355339) * 1.5;
    }
  } else if (v_textured > 1.5) {
    out_color = sampled * v_color;
  } else if (v_textured > 0.5) {
    out_color = mix(v_color, sampled, sampled.a);
  } else {
    out_color = v_color;
  }
}`,
  );
  const program = gl.createProgram();
  gl.attachShader(program, vertexShader);
  gl.attachShader(program, fragmentShader);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    throw new Error(gl.getProgramInfoLog(program) || "world renderer program link failed");
  }

  return {
    program,
    vertexBuffer: gl.createBuffer(),
    vertexBufferCapacityFloats: 0,
    worldVertices: { residentGround: true },
    groundOffsetLocation: gl.getUniformLocation(program, "u_ground_offset"),
    vertexStaging: new Float32Array(0),
    positionLocation: gl.getAttribLocation(program, "a_position"),
    colorLocation: gl.getAttribLocation(program, "a_color"),
    texCoordLocation: gl.getAttribLocation(program, "a_tex_coord"),
    texturedLocation: gl.getAttribLocation(program, "a_textured"),
    resolutionLocation: gl.getUniformLocation(program, "u_resolution"),
    terrainAtlasLocation: gl.getUniformLocation(program, "u_terrain_atlas"),
    worldHueLocation: gl.getUniformLocation(program, "u_world_hues"),
    lightPaletteLocation: gl.getUniformLocation(program, "u_light_palette[0]"),
    deathVisionLocation: gl.getUniformLocation(program, "u_death_vision"),
    deathPaletteLocation: gl.getUniformLocation(program, "u_death_palette[0]"),
    fallbackTexture: createFallbackWorldTexture(gl),
    terrainAtlasTexture: null,
    staticArtAtlasTexture: null,
    playerAnimationAtlasTexture: null,
    framePublication: createWorldFramePublicationState(),
  };
}

export function createWorldFramePublicationState() {
  return {
    active: null,
    candidate: null,
    spare: null,
    committedGeneration: 0,
    lightTarget: null,
  };
}

export function beginWorldFramePublication(gl, state, width, height, identity) {
  if (!state || state.candidate) {
    throw new Error("world framebuffer candidate is already active");
  }
  if (!Number.isInteger(width) || !Number.isInteger(height) || width <= 0 || height <= 0) {
    throw new Error("world framebuffer dimensions are invalid");
  }
  let target = state.spare;
  state.spare = null;
  try {
    if (target && (target.width !== width || target.height !== height)) {
      releaseWorldRenderTarget(gl, target);
      target = null;
    }
    target ||= createWorldRenderTarget(gl, width, height);
    const candidate = Object.freeze({ ...target, identity: String(identity) });
    gl.bindFramebuffer(gl.FRAMEBUFFER, candidate.framebuffer);
    gl.viewport(0, 0, width, height);
    assertNoWorldGlError(gl, "world framebuffer candidate bind");
    state.candidate = candidate;
    return candidate;
  } catch (error) {
    if (target) {
      releaseWorldRenderTarget(gl, target);
    }
    state.candidate = null;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    throw error;
  }
}

export function commitWorldFramePublication(gl, state, candidate) {
  if (!state || state.candidate !== candidate) {
    throw new Error("world framebuffer candidate is stale");
  }
  assertNoWorldGlError(gl, "world framebuffer candidate draw");
  presentWorldRenderTarget(gl, candidate);
  const previous = state.active;
  state.active = candidate;
  state.candidate = null;
  if (state.spare && state.spare !== previous) {
    releaseWorldRenderTarget(gl, state.spare);
  }
  state.spare = previous;
  state.committedGeneration += 1;
  return Object.freeze({ identity: candidate.identity, generation: state.committedGeneration });
}

export function discardWorldFramePublication(gl, state, candidate, width = null, height = null) {
  state?.groundGeometry?.invalidate();
  if (state?.candidate === candidate) {
    state.candidate = null;
    releaseWorldRenderTarget(gl, candidate);
  }
  if (
    state?.active
    && (width == null || state.active.width === width)
    && (height == null || state.active.height === height)
  ) {
    try {
      presentWorldRenderTarget(gl, state.active);
      return Object.freeze({ retained: true, identity: state.active.identity });
    } catch (error) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return Object.freeze({
        retained: false,
        identity: null,
        reason: "last-good-presentation-failed",
        diagnostic: String(error?.message || error),
      });
    }
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return Object.freeze({ retained: false, identity: null });
}

export function releaseWorldFramePublication(gl, state) {
  if (!state) return;
  if (state.groundGeometry) {
    state.groundGeometry.release(gl);
    delete state.groundGeometry;
  }
  releaseWorldRenderTarget(gl, state.lightTarget);
  state.lightTarget = null;
  const targets = new Set([state.active, state.candidate, state.spare].filter(Boolean));
  for (const target of targets) {
    releaseWorldRenderTarget(gl, target);
  }
  state.active = null;
  state.candidate = null;
  state.spare = null;
  state.committedGeneration = 0;
}

// Accumulate illumination separately: adding light to scene RGB paints white
// shapes over dark objects. Multiplication preserves the underlying material.
export function drawWorldEnvironment(gl, resources, width, height, plan) {
  const state = resources.framePublication;
  const scene = state.candidate;
  if (!scene || !plan.ready) throw new Error("world light composition has no candidate");
  // Weather belongs to the world target and is lit before UI composition.
  drawWorldRenderBatches(gl, resources, width, height, plan.batches.slice(plan.lightBatchCount));
  let mask = state.lightTarget;
  if (mask && (mask.width !== scene.width || mask.height !== scene.height)) {
    releaseWorldRenderTarget(gl, mask);
    state.lightTarget = mask = null;
  }
  try {
    mask ||= createWorldRenderTarget(gl, scene.width, scene.height);
    state.lightTarget = mask;
    gl.bindFramebuffer(gl.FRAMEBUFFER, mask.framebuffer);
    gl.viewport(0, 0, scene.width, scene.height);
    gl.clearColor(1, 1, 1, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    drawWorldRenderBatches(gl, resources, width, height, plan.batches.slice(0, plan.lightBatchCount));
  } finally {
    gl.bindFramebuffer(gl.FRAMEBUFFER, scene.framebuffer);
    gl.viewport(0, 0, scene.width, scene.height);
  }
  // FBO textures have their vertical origin at the bottom.
  const vertices = new Float32Array([
    0, 0, 1, 1, 1, 1, 0, 1, 2,
    width, 0, 1, 1, 1, 1, 1, 1, 2,
    width, height, 1, 1, 1, 1, 1, 0, 2,
    0, 0, 1, 1, 1, 1, 0, 1, 2,
    width, height, 1, 1, 1, 1, 1, 0, 2,
    0, height, 1, 1, 1, 1, 0, 0, 2,
  ]);
  gl.colorMask(true, true, true, false);
  try {
    drawWorldRenderBatches(gl, resources, width, height, [
      { texture: { renderTarget: mask }, blendMode: 1, vertices },
    ]);
  } finally {
    gl.colorMask(true, true, true, true);
  }

}

export function drawWorldVertexBatches(gl, resources, width, height, terrainVertices, staticArtVertices, playerVertices) {
  drawWorldRenderBatches(gl, resources, width, height, [
    { texture: "terrain", vertices: terrainVertices },
    { texture: "static-art", vertices: staticArtVertices },
    { texture: "player-animation", vertices: playerVertices },
  ]);
}

export function drawWorldRenderBatches(gl, resources, width, height, batches, deathPalette = null) {
  gl.useProgram(resources.program);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
  gl.bindBuffer(gl.ARRAY_BUFFER, resources.vertexBuffer);
  gl.uniform2f(resources.resolutionLocation, width, height);
  if (resources.worldHueLocation != null) {
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, resources.worldHueTexture || resources.fallbackTexture);
    gl.uniform1i(resources.worldHueLocation, 1);
  }
  gl.activeTexture(gl.TEXTURE0);
  gl.uniform1i(resources.terrainAtlasLocation, 0);
  gl.uniform1i(resources.deathVisionLocation, deathPalette ? 1 : 0);
  if (deathPalette) gl.uniform3fv(resources.deathPaletteLocation, deathPalette);
  configureWorldVertexAttributes(gl, resources);
  if (resources.groundOffsetLocation != null) gl.uniform2f(resources.groundOffsetLocation, 0, 0);

  const prepared = [];
  let totalFloats = 0;
  (Array.isArray(batches) ? batches : []).forEach((batch) => {
    if (!batch?.vertices || batch.vertices.length === 0) {
      return;
    }

    const texture = worldRenderBatchTexture(gl, resources, batch.texture);
    if (!texture) {
      return;
    }

    prepared.push({
      texture,
      blendMode: batch.blendMode,
      preserveColor: batch.preserveColor,
      lightPalette: batch.lightPalette,
      vertices: batch.vertices,
      firstVertex: totalFloats / WORLD_VERTEX_FLOATS,
      groundTiles: batch.groundTiles,
    });
    totalFloats += batch.vertices.length;
  });

  if (totalFloats === 0) {
    applyWorldBlendMode(gl, 0);
    return;
  }

  try {
    submitWorldRenderBatches(gl, resources, prepared, totalFloats, deathPalette);
  } catch (error) {
    resources.framePublication?.groundGeometry?.invalidate();
    throw error;
  }
}

function submitWorldRenderBatches(gl, resources, prepared, totalFloats, deathPalette) {
  let ground = null;
  let stream = prepared;
  if (resources.framePublication && prepared.some(batch => batch.groundTiles)) {
    const cache = resources.framePublication.groundGeometry ||= new WorldGroundGeometry(gl,
      () => configureWorldVertexAttributes(gl, resources));
    if (cache.prepare(gl, prepared)) {
      ground = cache;
      stream = prepared.filter(batch => !batch.groundTiles);
      totalFloats = 0;
      for (const batch of stream) {
        batch.firstVertex = totalFloats / WORLD_VERTEX_FLOATS;
        totalFloats += batch.vertices.length;
      }
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, resources.vertexBuffer);
  }
  if (totalFloats) uploadWorldStream(gl, resources, stream, totalFloats);
  let drawingGround = false;
  try {
    for (const batch of prepared) {
      const resident = ground !== null && batch.groundTiles != null;
      if (resident !== drawingGround) {
        drawingGround = resident;
        gl.bindVertexArray(resident ? ground.vao : null);
        gl.uniform2f(resources.groundOffsetLocation, resident ? ground.offsetX : 0, resident ? ground.offsetY : 0);
      }
      gl.uniform1i(resources.deathVisionLocation, deathPalette && !batch.preserveColor ? 1 : 0);
      if (batch.lightPalette) gl.uniform3fv(resources.lightPaletteLocation, batch.lightPalette);
      applyWorldBlendMode(gl, batch.blendMode);
      gl.bindTexture(gl.TEXTURE_2D, batch.texture);
      const count = batch.vertices.length / WORLD_VERTEX_FLOATS;
      if (resident) gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, batch.groundIndex * 4);
      else gl.drawArrays(gl.TRIANGLES, batch.firstVertex, count);
    }
  } finally {
    if (drawingGround) {
      gl.bindVertexArray(null);
      gl.uniform2f(resources.groundOffsetLocation, 0, 0);
    }
  }
  applyWorldBlendMode(gl, 0);
  // Upload/draw errors remain set until queried. The candidate transaction checks
  // them before presentation; checking each world/light/text pass stalls the GPU
  // command stream repeatedly. Standalone submissions still check before return.
  // Resource creation checks above remain immediate and throw on any prior error.
  if (!resources.framePublication?.candidate) {
    assertNoWorldGlError(gl, "world render batch draw");
  }
}

function configureWorldVertexAttributes(gl, resources) {
  gl.enableVertexAttribArray(resources.positionLocation);
  gl.enableVertexAttribArray(resources.colorLocation);
  gl.enableVertexAttribArray(resources.texCoordLocation);
  gl.enableVertexAttribArray(resources.texturedLocation);
  gl.vertexAttribPointer(resources.positionLocation, 2, gl.FLOAT, false, WORLD_VERTEX_STRIDE_BYTES, 0);
  gl.vertexAttribPointer(
    resources.colorLocation,
    4,
    gl.FLOAT,
    false,
    WORLD_VERTEX_STRIDE_BYTES,
    2 * Float32Array.BYTES_PER_ELEMENT,
  );
  gl.vertexAttribPointer(
    resources.texCoordLocation,
    2,
    gl.FLOAT,
    false,
    WORLD_VERTEX_STRIDE_BYTES,
    6 * Float32Array.BYTES_PER_ELEMENT,
  );
  gl.vertexAttribPointer(
    resources.texturedLocation,
    1,
    gl.FLOAT,
    false,
    WORLD_VERTEX_STRIDE_BYTES,
    8 * Float32Array.BYTES_PER_ELEMENT,
  );
}

function uploadWorldStream(gl, resources, prepared, totalFloats) {
  ensureWorldVertexCapacity(gl, resources, totalFloats);
  const first = prepared[0].vertices;
  const contiguous = prepared.every(({ vertices, firstVertex }) => vertices instanceof Float32Array
    && vertices.buffer === first.buffer
    && vertices.byteOffset === first.byteOffset + firstVertex * WORLD_VERTEX_STRIDE_BYTES);
  let upload;
  if (contiguous) {
    upload = new Float32Array(first.buffer, first.byteOffset, totalFloats);
  } else {
    if (!resources.vertexStaging || resources.vertexStaging.length < totalFloats) {
      resources.vertexStaging = new Float32Array(resources.vertexBufferCapacityFloats);
    }
    upload = resources.vertexStaging;
    for (const batch of prepared) upload.set(batch.vertices, batch.firstVertex * WORLD_VERTEX_FLOATS);
  }
  gl.bufferSubData(gl.ARRAY_BUFFER, 0, upload, 0, totalFloats);
}

function ensureWorldVertexCapacity(gl, resources, requiredFloats) {
  const currentCapacity = Number(resources.vertexBufferCapacityFloats || 0);
  if (currentCapacity >= requiredFloats) {
    return;
  }
  let capacity = Math.max(64, currentCapacity || 0);
  while (capacity < requiredFloats) capacity *= 2;
  resources.vertexBufferCapacityFloats = capacity;
  gl.bufferData(
    gl.ARRAY_BUFFER,
    capacity * Float32Array.BYTES_PER_ELEMENT,
    gl.DYNAMIC_DRAW,
  );
  assertNoWorldGlError(gl, "world render vertex capacity");
}

function applyWorldBlendMode(gl, mode) {
  gl.blendEquation(gl.FUNC_ADD);
  switch (Number(mode)) {
    case 1:
      gl.blendFunc(gl.ZERO, gl.SRC_COLOR);
      break;
    case 2:
    case 3:
      gl.blendFunc(gl.ONE, gl.ONE);
      break;
    case 4:
      gl.blendFunc(gl.DST_COLOR, gl.ONE_MINUS_SRC_ALPHA);
      break;
    case 5:
      gl.blendFunc(gl.DST_COLOR, gl.SRC_COLOR);
      break;
    case 6:
      gl.blendEquation(gl.FUNC_REVERSE_SUBTRACT);
      gl.blendFunc(gl.SRC_COLOR, gl.ONE_MINUS_SRC_COLOR);
      break;
    default:
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      break;
  }
}

function worldRenderBatchTexture(gl, resources, texture) {
  if (texture?.renderTarget) return texture.renderTarget.texture;
  if (texture && typeof texture === "object" && texture.pixels && texture.width > 0 && texture.height > 0) {
    if (!texture.webglTexture) {
      const uploaded = gl.createTexture();
      if (!uploaded) {
        throw new Error("world renderer texture creation failed");
      }
      try {
        gl.bindTexture(gl.TEXTURE_2D, uploaded);
        const filter = texture.sampling === "nearest" ? gl.NEAREST : gl.LINEAR;
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, texture.width, texture.height, 0, gl.RGBA, gl.UNSIGNED_BYTE, texture.pixels);
        assertNoWorldGlError(gl, "world renderer texture upload");
      } catch (error) {
        gl.deleteTexture(uploaded);
        throw error;
      }
      Object.defineProperty(texture, "webglTexture", {
        value: uploaded,
        writable: true,
        configurable: true,
      });
    }
    return texture.webglTexture;
  }
  if (texture === "untextured") {
    return resources.fallbackTexture;
  }
  if (texture === "static-art") {
    return resources.staticArtAtlasTexture;
  }
  if (texture === "player-animation") {
    return resources.playerAnimationAtlasTexture;
  }
  return resources.terrainAtlasTexture || resources.fallbackTexture;
}

function createWorldRenderTarget(gl, width, height) {
  const texture = gl.createTexture();
  const framebuffer = gl.createFramebuffer();
  if (!texture || !framebuffer) {
    if (texture) gl.deleteTexture(texture);
    if (framebuffer) gl.deleteFramebuffer(framebuffer);
    throw new Error("world framebuffer allocation failed");
  }
  try {
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, width, height, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, framebuffer);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture, 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
      throw new Error("world framebuffer is incomplete");
    }
    assertNoWorldGlError(gl, "world framebuffer allocation");
    return { texture, framebuffer, width, height };
  } catch (error) {
    gl.deleteFramebuffer(framebuffer);
    gl.deleteTexture(texture);
    throw error;
  }
}

function presentWorldRenderTarget(gl, target) {
  try {
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, target.framebuffer);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null);
    gl.blitFramebuffer(
      0,
      0,
      target.width,
      target.height,
      0,
      0,
      target.width,
      target.height,
      gl.COLOR_BUFFER_BIT,
      gl.NEAREST,
    );
    assertNoWorldGlError(gl, "world framebuffer presentation");
  } finally {
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
}

function releaseWorldRenderTarget(gl, target) {
  if (!target) return;
  gl.deleteFramebuffer(target.framebuffer);
  gl.deleteTexture(target.texture);
}

function assertNoWorldGlError(gl, operation) {
  if (typeof gl.getError !== "function") return;
  const error = gl.getError();
  if (error !== gl.NO_ERROR) {
    throw new Error(`${operation} failed with WebGL error ${error}`);
  }
}

function compileWorldShader(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    throw new Error(gl.getShaderInfoLog(shader) || "world renderer shader compile failed");
  }

  return shader;
}

function createFallbackWorldTexture(gl) {
  const texture = gl.createTexture();
  if (!texture) {
    throw new Error("world renderer fallback texture creation failed");
  }

  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0]));
  return texture;
}
