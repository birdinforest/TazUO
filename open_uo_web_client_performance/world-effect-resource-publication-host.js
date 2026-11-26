import { WorldAnimationResourcesPending } from "./world-mobile-animation-host.js";

import { staticArtTextureRequestsFromScene, staticGraphicArtId } from "./world-texture-cache.js";
import { TERRAIN_BLOCK_TILE_SIZE } from "./world-viewport.js";

export function createWorldEffectResourcePublicationHost(options) {
  let generation = 0;
  let activeTransaction = null;
  let queuedPublication = null;
  let started = 0;
  let completed = 0;
  let supersededCount = 0;
  let maxActive = 0;
  let maxQueued = 0;
  let candidatePrepares = 0;
  let resourceRevision = 0;
  let preparedResourceRevision = 0;
  let presented = null;
  const motionPublications = 0;
  let residentPublications = 0;
  let heldActorPublications = 0;
  const residentWaits = { animation: 0, terrain: 0, preparation: 0 };
  let lastResidentFailure = "";
  let residentWaitStreak = 0;
  let maxResidentWaitStreak = 0;
  const waitingForResident = (reason) => {
    residentWaits[reason]++;
    maxResidentWaitStreak = Math.max(maxResidentWaitStreak, ++residentWaitStreak);
    if (residentWaitStreak === 12) options.onDiagnostic?.(Object.freeze({
      code: "world-resident-publication-stalled",
      message: JSON.stringify({ reason, waits: residentWaits, lastFailure: lastResidentFailure }),
    }));
    return null;
  };
  let scheduledFrame = null;

  const superseded = () => Object.freeze({ committed: false, reason: "superseded" });
  const isCurrent = (transaction) => activeTransaction === transaction
    && !transaction.cancelled;

  const discardStaged = (transaction) => {
    if (!transaction?.staged) return;
    try {
      transaction.adapter.discard(transaction.runtime, transaction.staged);
    } catch {
      // Reset/supersede remains authoritative even if browser cleanup reports an error.
    }
    transaction.staged = null;
  };

  const supersedeActive = () => {
    if (!activeTransaction) return;
    activeTransaction.cancelled = true;
    supersededCount += 1;
    discardStaged(activeTransaction);
  };

  const replaceQueued = (input, intentGeneration) => {
    queuedPublication?.resolve(superseded());
    let resolve;
    const promise = new Promise((candidateResolve) => {
      resolve = candidateResolve;
    });
    queuedPublication = { input, generation: intentGeneration, resolve };
    maxQueued = Math.max(maxQueued, 1);
    return promise;
  };

  // Promise handlers only report readiness. A normal world turn consumes it;
  // the one-shot RAF also allows initial entry without a running world loop.
  const scheduleResume = () => {
    if (scheduledFrame !== null) return;
    scheduledFrame = options.requestFrame(timestamp => {
      scheduledFrame = null;
      if (!options.hasFrameConsumer?.()) resume(timestamp);
    });
  };

  const advanceTransaction = (transaction, result = { value: undefined, rejected: false }) => {
    const step = result.rejected
      ? transaction.iterator.throw(result.value)
      : transaction.iterator.next(result.value);
    if (step.done) {
      transaction.resolve(step.value);
      return step.value;
    }
    const ready = (value, rejected) => {
      transaction.ready = { value, rejected };
      scheduleResume();
    };
    Promise.resolve(step.value).then(value => ready(value, false), error => ready(error, true));
    return null;
  };

  const resume = (monotonicMs = options.monotonicNow?.()) => {
    if (scheduledFrame !== null) {
      options.cancelFrame(scheduledFrame);
      scheduledFrame = null;
    }
    if (activeTransaction?.ready) {
      const transaction = activeTransaction, result = transaction.ready;
      transaction.ready = null;
      transaction.monotonicMs = Math.max(transaction.monotonicMs, monotonicMs ?? transaction.monotonicMs);
      return advanceTransaction(transaction, result);
    }
    if (!activeTransaction && queuedPublication) {
      const queued = queuedPublication;
      queuedPublication = null;
      return start({ ...queued.input, monotonicMs: Math.max(queued.input.monotonicMs, monotonicMs ?? queued.input.monotonicMs) }, queued.generation, queued.resolve);
    }
    return null;
  };

  const start = (input, intentGeneration, resolve) => {
    const transaction = {
      generation: intentGeneration, runtime: input.runtime, adapter: input.adapter,
      staged: null, committed: false, cancelled: false, resourceRevision,
      ready: null, resolve, monotonicMs: input.monotonicMs,
    };
    activeTransaction = transaction;
    transaction.iterator = execute(input, transaction);
    started += 1;
    maxActive = Math.max(maxActive, 1);
    return advanceTransaction(transaction);
  };

  function* execute(input, transaction) {
    const { runtime, adapter } = transaction;
    try {
      options.validateSource?.(input);
      const currentMonotonicMs = () => {
        // CPU preparation must not move the sample forward inside one turn.
        // A resumed transaction receives the new host turn's timestamp above;
        // runtime state is still authoritative if another event advanced it.
        const requested = Number(transaction.monotonicMs);
        const runtimeNow = Number(options.runtimeMonotonicNow?.(runtime) ?? requested);
        return Math.max(
          Number.isFinite(requested) && requested >= 0 ? Math.trunc(requested) : 0,
          Number.isFinite(runtimeNow) && runtimeNow >= 0 ? Math.trunc(runtimeNow) : 0,
        );
      };
      let assetRequests = adapter.assetRequestsAt(runtime, currentMonotonicMs());
      const sampleRuntimeResources = () => {
        const monotonicMs = currentMonotonicMs();
        const ready = options.runtimeResourcesReady
          ? options.runtimeResourcesReady({ ...input, monotonicMs })
          : true;
        return { monotonicMs, ready };
      };
      const stageCandidate = (cache, requests = assetRequests, sample = sampleRuntimeResources()) => {
        options.validateSource?.(input);
        if (!sample.ready) {
          throw new WorldAnimationResourcesPending(
            "world animation resources are pending at the current frame sample",
          );
        }
        // Readiness may prepare resident animation surfaces. Extraction must
        // use that exact sample, including after an asynchronous cache wait.
        transaction.staged = adapter.stage(runtime, {
          ...input.frameOptions,
          monotonicMs: sample.monotonicMs,
          assetRequests: requests,
          resolveAsset: (request) => options.resolveAsset(request, cache),
          resolvePickSurface: (command) => options.resolvePickSurface?.(command, cache),
        });
        // A few edge tiles can be waiting on a block that is still decoding.
        // The extracted draw and pick already omit those tiles. Hold the frame
        // a walk only when no ground could be drawn. A distant landing also
        // needs its own window and all visible surfaces.
        if (!canPresentMap(transaction.staged.frame, input.baseScene, requests, cache)) {
          throw Object.assign(new Error("landing map surfaces are pending"), {
            code: "world-map-resources-pending",
            pendingTerrainBlocks: transaction.staged.frame.pendingTerrainBlocks,
            mapGeneration: input.baseScene.mapGeneration,
          });
        }
        return options.buildCandidateScene(
          input.baseScene,
          transaction.staged.frame,
          requests,
          input.viewport || null,
        );
      };

      let candidateCache = input.committedCache;
      let candidateScene = null;
      // Frame-bound resident resources (notably lighting) belong to the exact
      // staged draw/pick sample. Only actual asynchronous I/O releases it.
      function* refreshCandidateCache(cache) {
        // Source preparation can hide candidate-only derivatives from its
        // visible set. Restore resident images before attempting lighting/I/O.
        const resident = options.prepareResidentCache?.(candidateScene, cache);
        if (!options.prepareCandidateCache && !resident) return false;
        candidatePrepares += 1;
        const prepared = options.prepareCandidateCache
          ? options.prepareCandidateCache(candidateScene, resident || cache, input.dependencies)
          : resident;
        if (typeof prepared?.then === "function") {
          discardStaged(transaction);
          const value = yield prepared;
          if (!isCurrent(transaction)) return false;
          candidateCache = value;
          candidateScene = stageCandidate(candidateCache, assetRequests);
          options.validatePreparedCache(candidateScene, candidateCache);
          return true;
        }
        candidateCache = prepared;
        options.validatePreparedCache(candidateScene, candidateCache);
        return true;
      };
      const runtimeSample = sampleRuntimeResources();
      if (
        options.reuseCommittedCache === true
        && transaction.resourceRevision === preparedResourceRevision
        && runtimeSample.ready
      ) {
        const committedSourceScene = options.buildCandidateScene(
          input.baseScene,
          null,
          assetRequests,
          input.viewport || null,
        );
        let committedCacheReady = false;
        try {
          options.validatePreparedCache(committedSourceScene, candidateCache);
          committedCacheReady = true;
        } catch {
          // Changing the request set can reuse CPU-resident art without I/O.
          // The source and staged candidate are still validated independently.
          try {
            const resident = options.prepareResidentCache?.(committedSourceScene, candidateCache);
            if (resident) {
              options.validatePreparedCache(committedSourceScene, resident);
              candidateCache = resident;
              committedCacheReady = true;
            }
          } catch {
            // Text or another resource may still require the asynchronous path.
          }
        }
        if (committedCacheReady) {
          candidateScene = stageCandidate(candidateCache, assetRequests, runtimeSample);
          try {
            options.validatePreparedCache(candidateScene, candidateCache);
          } catch {
            try {
              const ready = yield* refreshCandidateCache(candidateCache);
              if (!isCurrent(transaction)) return superseded();
              if (!ready) {
                discardStaged(transaction);
                candidateScene = null;
              }
            } catch {
              discardStaged(transaction);
              candidateScene = null;
            }
          }
        }
      }
      if (!candidateScene) {
        if (options.prepareRuntime) {
          yield options.prepareRuntime(input);
          if (!isCurrent(transaction)) return superseded();
        }
        assetRequests = adapter.assetRequestsAt(runtime, currentMonotonicMs());
        const sourceScene = options.buildCandidateScene(
          input.baseScene,
          null,
          assetRequests,
          input.viewport || null,
        );
        const sourceCache = yield options.prepareCache(
          sourceScene,
          input.committedCache,
          input.dependencies,
        );
        if (!isCurrent(transaction)) return superseded();
        options.validatePreparedCache(sourceScene, sourceCache);
        candidateCache = sourceCache;
        candidateScene = stageCandidate(candidateCache, assetRequests);
        try {
          options.validatePreparedCache(candidateScene, candidateCache);
        } catch {
          const probeScene = candidateScene;
          let ready = false;
          try {
            ready = yield* refreshCandidateCache(candidateCache);
          } catch {
            // Candidate resources other than resident lighting still need the
            // full cache path. Its failures retain the prior committed frame.
          }
          if (!isCurrent(transaction)) return superseded();
          if (!ready) {
            // Candidate-only I/O must not retain a staged Rust frame while awaiting bytes.
            discardStaged(transaction);
            candidateCache = yield options.prepareCache(
              probeScene,
              sourceCache,
              input.dependencies,
            );
            if (!isCurrent(transaction)) return superseded();
            options.validatePreparedCache(candidateScene, candidateCache);
            // The prepared cache belongs to this request snapshot. Position and
            // animation still sample the latest clock, but a new priority order
            // must be prepared by the next host turn before it can be validated.
            candidateScene = stageCandidate(candidateCache, assetRequests);
            options.validatePreparedCache(candidateScene, candidateCache);
          }
        }
      }

      const publication = Object.freeze({
        committed: true,
        frame: transaction.staged.frame,
        assetRequests,
        cache: candidateCache,
        scene: candidateScene,
        viewport: input.viewport || null,
      });
      if (isLanding(publication.frame)) {
        // A server-placed decoration may arrive while the source images are
        // decoding. A frame staged with older bindings cannot draw the new art.
        const bound = new Set(assetRequests.map(r => `${r.kind}:${r.id}`));
        const latest = adapter.assetRequestsAt(runtime, currentMonotonicMs());
        if (latest.some(r => (r.kind === "static-art" || r.kind === "item-graphic")
          && !bound.has(`${r.kind}:${r.id}`))) {
          throw Object.assign(new Error("landing map requests changed during preparation"), {
            code: "world-map-resources-pending",
          });
        }
      }
      const prepared = options.committedPublication.prepare(publication);
      options.validateSource?.(input);
      const frame = commitFrame(publication, () => adapter.commit(runtime, transaction.staged));
      transaction.staged = null;
      transaction.committed = true;
      preparedResourceRevision = transaction.resourceRevision;
      const observerDiagnostics = options.committedPublication.apply(prepared);
      presented = { ...prepared, runtime, adapter };
      return Object.freeze({ ...publication, frame, observerDiagnostics });
    } catch (error) {
      if (transaction.committed) {
        const diagnostic = Object.freeze({
          code: "world-publication-post-commit-failed",
          message: String(error?.message || error),
        });
        options.onDiagnostic?.(diagnostic);
        return Object.freeze({ committed: true, observerDiagnostics: Object.freeze([diagnostic]) });
      }
      const current = isCurrent(transaction);
      if (current) {
        discardStaged(transaction);
        options.onError?.(error);
      }
      return Object.freeze({
        committed: false,
        reason: current ? "publication-failed" : "superseded",
        error,
      });
    } finally {
      completed += 1;
      if (activeTransaction === transaction) activeTransaction = null;
      if (queuedPublication) scheduleResume();
    }
  };

  const isLanding = frame => {
    const previous = presented?.frame.cameraTile;
    const target = frame.cameraTile;
    return previous && target && Math.max(
      Math.abs(target.x - previous.x), Math.abs(target.y - previous.y),
    ) > TERRAIN_BLOCK_TILE_SIZE;
  };
  const commitFrame = (publication, commit) => isLanding(publication.frame) && options.commitLandingFrame
    ? options.commitLandingFrame(publication, commit) : commit();
  const canPresentMap = (frame, baseScene, requests, cache) => {
    const jumped = isLanding(frame);
    const target = frame.cameraTile;
    const pendingTerrainBlocks = frame.pendingTerrainBlocks || [];
    if (!jumped && !pendingTerrainBlocks.length) return true;
    const drawn = frame.commands.some(command => command.kind === "terrain");
    if (drawn && pendingTerrainBlocks.length) {
      options.onPendingTerrain?.({ pendingTerrainBlocks, mapGeneration: baseScene.mapGeneration });
    }
    if (!jumped) return drawn;
    // An old window can contain the landing tile but omit entire visible blocks.
    if (!drawn || frame.missingVisibleGround || pendingTerrainBlocks.length
      || baseScene.centerBlockX !== Math.floor(target.x / TERRAIN_BLOCK_TILE_SIZE)
      || baseScene.centerBlockY !== Math.floor(target.y / TERRAIN_BLOCK_TILE_SIZE)) return false;

    // Use the same bounded selection as the texture loader, before resident
    // extraction removes missing requests. Even a fully transparent tree needs
    // its image dimensions for the first fade step and matching pick geometry.
    const surfaces = staticArtTextureRequestsFromScene({
      runtimeProjection: true, resourceRequests: requests,
    }, staticGraphicArtId);
    return surfaces.every(surface => surface.kind !== "static-art" || cache.textures.has(surface.key));
  };

  // A waiting transaction must not turn the display into a translated copy of
  // an older sample: that copy was culled for the older camera and keeps the
  // older animation poses. Extract the current sample from the resources that
  // are already presented instead. Objects whose resources are still loading
  // stay absent until the transaction commits; an actor that is already on
  // screen keeps its last presented pose (residentHeldFrames). Terrain that is not
  // decoded yet is omitted the same way: requiring every land or texmap in the
  // loaded map window freezes the picture until those bytes arrive. If the
  // sample cannot be drawn yet, report pending and leave the last publication
  // untouched. No bytes are requested here.
  const presentResident = (input) => {
    let staged = null;
    let frameCommitted = false;
    try {
      const residentHeldFrames = options.residentHeldFrames
        ? options.residentHeldFrames(input)
        : new Uint32Array(0);
      if (!residentHeldFrames) return waitingForResident("animation");
      const currentRequests = input.adapter.assetRequestsAt(input.runtime, input.monotonicMs);
      const sourceScene = options.buildCandidateScene(input.baseScene, null, currentRequests, input.viewport || null);
      // Partial: every image resident now, including ones a waiting
      // transaction has already decoded; the rest are filtered out below.
      const sourceCache = options.prepareResidentCache?.(sourceScene, presented.cache, true) || presented.cache;
      // Missing overlays, objects, and terrain surfaces are not emitted.
      // Their absence must not block commands whose bytes are already resident.
      const assetRequests = currentRequests.filter(request =>
        request.kind === "mobile-body" || options.resolveAsset(request, sourceCache, true));
      staged = input.adapter.stage(input.runtime, {
        ...input.frameOptions,
        monotonicMs: input.monotonicMs,
        assetRequests,
        residentHeldFrames,
        resolveAsset: (request) => options.resolveAsset(request, sourceCache),
        resolvePickSurface: (command) => options.resolvePickSurface?.(command, sourceCache),
      });
      if (!canPresentMap(staged.frame, input.baseScene, currentRequests, sourceCache)) {
        input.adapter.discard(input.runtime, staged);
        return waitingForResident("terrain");
      }
      if (residentHeldFrames.length > 0) heldActorPublications++;
      const scene = options.buildCandidateScene(
        input.baseScene, staged.frame, assetRequests, input.viewport || null,
      );
      const residentCache = options.prepareResidentCache?.(scene, sourceCache) || sourceCache;
      const cache = options.prepareCandidateCache
        ? options.prepareCandidateCache(scene, residentCache, input.dependencies, true)
        : residentCache;
      if (typeof cache?.then === "function") {
        void cache.catch?.(() => {});
        throw new Error("resident world resources must prepare synchronously");
      }
      options.validatePreparedCache(scene, cache);
      const publication = {
        committed: true, frame: staged.frame, scene, cache,
        assetRequests: scene.resourceRequests, viewport: input.viewport || null,
        residentFrame: true,
      };
      const prepared = options.committedPublication.prepare(publication);
      const frame = commitFrame(publication, () => input.adapter.commit(input.runtime, staged));
      staged = null;
      frameCommitted = true;
      const observerDiagnostics = options.committedPublication.apply(prepared);
      presented = { ...prepared, runtime: input.runtime, adapter: input.adapter };
      residentPublications++;
      residentWaitStreak = 0;
      lastResidentFailure = "";
      return Object.freeze({ ...publication, frame, observerDiagnostics });
    } catch (error) {
      if (frameCommitted) {
        const diagnostic = Object.freeze({
          code: "world-publication-post-commit-failed",
          message: String(error?.message || error),
        });
        options.onDiagnostic?.(diagnostic);
        return Object.freeze({ committed: true, observerDiagnostics: Object.freeze([diagnostic]) });
      }
      // Keep the previous publication usable, but do not hide preparation or
      // capacity failures behind a successful publication.
      if (staged) input.adapter.discard(input.runtime, staged);
      const message = String(error?.message || error).slice(0, 512);
      if (message !== lastResidentFailure) {
        lastResidentFailure = message;
        options.onDiagnostic?.(Object.freeze({ code: "world-resident-publication-unavailable", message }));
      }
      return waitingForResident("preparation");
    }
  };

  // This path is synchronous and never asks for new bytes. The full resource
  // transaction remains single-flight, with no staged Rust buffer across I/O.
  // Cancelling that candidate does not invalidate the already-presented pixels;
  // current source/viewport identity still gates sampling the resident scene.
  const presentMotion = (input) => {
    if (!presented || !activeTransaction || activeTransaction.staged
      || presented.runtime !== input.runtime
      || presented.scene.facet !== input.baseScene.facet
      || presented.scene.facetRevision !== input.baseScene.facetRevision
      || presented.viewport?.revision !== input.viewport?.revision) {
      return Object.freeze({ committed: false, reason: "motion-not-available" });
    }
    try {
      options.validateSource?.(input);
      return presentResident(input) || Object.freeze({
        committed: false, reason: "resident-resources-pending",
      });
    } catch (error) {
      options.onError?.(error);
      return Object.freeze({ committed: false, reason: "motion-publication-failed", error });
    }
  };

  return Object.freeze({
    presentMotion,
    resume,
    hasReady: () => Boolean(activeTransaction?.ready || (!activeTransaction && queuedPublication)),
    invalidate() {
      generation += 1;
      supersedeActive();
      queuedPublication?.resolve(superseded());
      queuedPublication = null;
    },

    invalidateResources() {
      presented = null;
      resourceRevision = (resourceRevision + 1) % Number.MAX_SAFE_INTEGER;
      generation += 1;
      supersedeActive();
      queuedPublication?.resolve(superseded());
      queuedPublication = null;
    },

    publish(input) {
      generation += 1;
      const intentGeneration = generation;
      if (activeTransaction || queuedPublication) {
        const pending = replaceQueued(input, intentGeneration);
        if (!activeTransaction) scheduleResume();
        return pending;
      }
      return new Promise(resolve => start(input, intentGeneration, resolve));
    },

    metrics() {
      return Object.freeze({
        generation,
        active: activeTransaction ? 1 : 0,
        queued: queuedPublication ? 1 : 0,
        maxActive,
        maxQueued,
        started,
        completed,
        candidatePrepares,
        motionPublications,
        residentPublications,
        heldActorPublications,
        residentWaits: Object.freeze({ ...residentWaits }),
        residentWaitStreak,
        maxResidentWaitStreak,
        lastResidentFailure,
        superseded: supersededCount,
        resourceRevision,
        preparedResourceRevision,
        resourcesDirty: resourceRevision === preparedResourceRevision ? 0 : 1,
      });
    },
  });
}
