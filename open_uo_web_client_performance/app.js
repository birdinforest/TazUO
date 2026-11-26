import { classifyAssetFile, createAssetFileReader, parseClientExecutableVersionBytes } from "./host/asset-store.js";
import { consumeDownloadResponse, openDownloadProgress, planCdnDownload } from "./host/cdn-download-progress.js";
import { startClientBuild } from "./host/client-build.js";
import { createGatewaySocket } from "./host/encrypted-gateway-socket.js";
import { OPEN_UO_HOST_MODULES } from "./host/index.js";
import { launcherEndpoints } from "./host/launcher-endpoints.js";
import { continueAutoEntry, loadLoginPreferences, restoreRememberedPassword, saveLoginPreferences } from './host/login-preferences.js';
import { closeGatewaySocket, onCurrentSocketEvent } from "./host/network-transport.js";
import { createPreferenceHosts } from "./host/preference-hosts.js";
import { createOfficialRuntimeAssetResolver } from "./host/runtime-assets.js?v=20260718-world-entry-recovery-19";
import { createShardConnectionMonitor } from "./host/shard-connectivity.js";
import { createProductShardStates, createSiteLauncherHost } from "./host/site-launcher-host.js";
import { repairMissingWorldEntryAssets } from "./host/world-entry-asset-recovery.js";
import { renderAssetGate, renderShardLauncherCard, shardLauncherPresentation } from "./runtime/asset-gate-presentation.js";
import { createClientDiagnosticMeasurements } from "./runtime/client-diagnostic-measurements.js";
import { createClientDiagnosticPresentation } from "./runtime/client-diagnostic-presentation.js";
import {
    classifyNetworkDispatchError,
    createClientRuntimeHost,
} from "./runtime/client-runtime-host.js?v=20260717-playable-browser-9";
import { drawClientUiText } from "./runtime/client-ui-text.js";
import { createLatestPointerMoveHost } from "./runtime/latest-pointer-move-host.js?v=20260717-playable-browser-9";
import { createLiveEntryObservability } from "./runtime/live-entry-observability.js?v=20260905-character-creation-1";
import { CHARACTER_CREATION_PROFESSION_GRAPHIC_KEYS, LOGIN_GUMP_SKIN_KEYS, creationCityCriticalKeys } from "./runtime/preworld-asset-keys.js";
import { createCityTextHost } from "./runtime/preworld-city-text.js";
import { createPreworldHtmlControlHost } from "./runtime/preworld-html-control.js";
import { drawCharacterCreationColorSwatch } from "./runtime/preworld-hue-swatch.js";
import { createPreworldKeepaliveHost } from "./runtime/preworld-keepalive-host.js";
import { createProfessionTooltipHost } from "./runtime/preworld-profession-tooltip.js";
import { createPreworldTextEntryHost } from "./runtime/preworld-text-entry.js?v=20260719-login-input-latency-22";
import {
    createProductLoadingFeedbackHost,
    drawLoadingFeedbackDiagnostic,
    loadingFeedbackLayoutPlan,
    loadingRecoveryDrawPlan,
    preworldCursorPresentation,
} from "./runtime/product-loading-feedback-host.js?v=20260718-account-login-fidelity-1";
import {
    clearWorldSceneReadinessPublication,
    createProductSceneReadinessCoordinator,
    createProductSceneReadinessHost,
    evaluateCommittedWorldReadiness,
    evaluateCriticalPreworldAssets, exposeWorldSceneReadinessPublication, productScenePublicationFailureDetail,
} from "./runtime/product-scene-readiness-host.js?v=20260828-world-entry-1";
import { drawServerSelectionGump as drawServerSelectionPanel } from "./runtime/server-selection-host.js";
import {
    createWorldAudioHost,
    initialWorldAudioFocus,
} from "./runtime/world-audio-host.js?v=20260713-world-audio-2";
import { createWorldAudioLifecycle } from "./runtime/world-audio-lifecycle.js?v=20260713-world-audio-2";
import { createWorldChatInputHost } from "./runtime/world-chat-input-host.js?v=20261022-chat-bar-1";
import { createWorldCombatInputHost } from "./runtime/world-combat-input-host.js";
import { decodeWorldCursorVariants } from "./runtime/world-cursor-resource-host.js";
import {
    buildDamageOverheadTextureCacheState,
    createEmptyDamageOverheadTextureCache,
    damageOverheadRequestsFromScene,
    damageOverheadSurfaceKey,
} from "./runtime/world-damage-overhead-host.js?v=20260713-world-damage-15";
import { createWorldDesktopHost } from "./runtime/world-desktop-host.js";
import {
    buildWorldRenderBatches,
    buildWorldScreenOverlayRenderBatches,
    createWorldProjectionDrawEntry,
} from "./runtime/world-draw-layer.js?v=20260716-world-mounted-mobile-2";
import {
    advanceWorldFrameAfterViewport,
    createWorldEffectFrameDriver,
} from "./runtime/world-effect-frame-driver.js?v=20260718-world-entry-recovery-19";
import { createWorldEffectResourcePublicationHost } from "./runtime/world-effect-resource-publication-host.js?v=20261115-resident-actors";
import {
    buildWorldVisualEffectsState,
} from "./runtime/world-effects-surfaces.js";
import { createWorldExtractionAdapter } from "./runtime/world-extraction-adapter.js?v=20261115-resident-actors";
import { commitLandingMapTextures, createCommittedWorldPublicationApplier } from "./runtime/world-frame-committed-publication.js?v=20260716-world-light-compositor-3";
import { createWorldFrameDiagnosticDatasetHost, worldFrameSoakSnapshot } from "./runtime/world-frame-diagnostic-dataset.js?v=20260718-world-entry-recovery-19";
import {
    buildWorldDiagnosticBatches,
    resolveWorldProjectionFailure,
} from "./runtime/world-frame-publication.js?v=20260712-world-environment-2";
import { createWorldGlContextRecovery } from "./runtime/world-gl-context-host.js";
import { createWorldGumpHost } from "./runtime/world-gump-host.js?v=20261116-paperdoll-slots";
import {
    shouldScheduleWorldGumpRender,
} from "./runtime/world-gump-render-scheduler.js?v=20260717-playable-browser-9";
import { createWorldGumpSurfacePainter } from "./runtime/world-gump-surfaces.js";
import { renderWorldGumpTextRgba } from "./runtime/world-gump-text-surfaces.js";
import { prepareWorldHuePalette } from "./runtime/world-hue-palette.js";
import { createWorldItemDragHost } from "./runtime/world-item-drag-host.js?v=20260717-playable-browser-9";
import { createWorldKeyboardShortcutHost } from "./runtime/world-keyboard-shortcut-host.js";
import {
    buildWorldEnvironmentPlan,
    createWorldLightWeatherHost,
} from "./runtime/world-light-weather-host.js?v=20260716-world-light-compositor-3";
import {
    clearWorldLocomotionInputDiagnostics,
    createWorldLocomotionInputHost,
    isWorldLocomotionReleaseEvent,
    movementHostStateFromLocomotion,
    publishWorldLocomotionInputDiagnostics,
    sampleHeldWorldPointer,
} from "./runtime/world-locomotion-input-host.js?v=20260717-playable-browser-9";
import { validateWorldMapPublication, worldMapContainsPlayer } from "./runtime/world-map-publication.js";
import { attachStaticTilesToMapBlock, createWorldMapResourceLoader, createWorldMapUopLoader, resideGroundFiles, resideMapStatics, residentGroundRange } from "./runtime/world-map-resources-host.js";
import { createWorldMapStreamHost } from "./runtime/world-map-stream-host.js";
import { extendTerrainMapWindow, planWorldMapWindow, worldMapStepLead } from "./runtime/world-map-window.js?v=20261115-map-lead";
import {
    createWorldMobileAnimationHost,
    firstBlockingWorldAnimationDiagnostic,
    surfaceKey as worldMobileAnimationSurfaceKey,
} from "./runtime/world-mobile-animation-host.js?v=20261115-resident-actors";
import {
    buildWorldMultiComponentCacheState,
    createEmptyWorldMultiComponentCache
} from "./runtime/world-multi-components.js";
import { createWorldObjectHandleHost } from "./runtime/world-object-handle-host.js?v=20260713-world-handles-15";
import { createWorldObjectHoverHost } from "./runtime/world-object-hover-host.js";
import { createWorldObjectInteractionHost } from "./runtime/world-object-interaction-host.js?v=20260714-world-popup-22";
import {
    clearWorldTooltipPresentationEvidence,
    createWorldObjectPropertyTooltipHost,
    createWorldTooltipOverlay,
    objectPropertyTooltipAssetMetadata,
    publishCommittedWorldTooltipEvidence
} from "./runtime/world-object-property-tooltip-host.js?v=20260716-world-mounted-mobile-2";
import {
    buildOverheadSpeechTextureCacheState,
    createEmptyOverheadSpeechTextureCache,
    overheadSpeechRequestsFromScene,
    overheadSpeechSurfaceKey,
} from "./runtime/world-overhead-speech-host.js?v=20260716-world-mounted-mobile-2";
import { createWorldPingHost } from "./runtime/world-ping-host.js";
import {
    PLAYER_ANIMATION_TEXTURE_CACHE_LIMIT,
    capturePlayerAnimationTextureCache,
    createDirtyPlayerAnimationAtlasState,
    createEmptyPlayerAnimationAtlas,
    createEmptyPlayerAnimationTextureCache,
    ensurePlayerAnimationAtlas as ensurePlayerAnimationAtlasUpload,
} from "./runtime/world-player-textures.js?v=20260717-playable-browser-9";
import { bindWorldCanvasPointerInput, committedWorldInputViewport, committedWorldPointerSnapshot, createWorldPointerOverlayHost } from "./runtime/world-pointer-overlay-host.js?v=20260718-account-login-fidelity-4";
import { createWorldPresentedInputHost, resolvePresentedWorldProjectionId } from "./runtime/world-presented-input-host.js";
import {
    createEmptyWorldProjectionStatus as createEmptyWorldPlayerRenderState,
    worldProjectionStatusFromFrame,
} from "./runtime/world-projection-status.js?v=20260712-equipment-frame-1";
import { publishWorldReadinessFrameWhenSettled } from "./runtime/world-readiness-frame-publication.js?v=20260718-world-entry-recovery-19";
import {
    beginWorldFramePublication,
    commitWorldFramePublication,
    createWorldRendererResources,
    discardWorldFramePublication,
    drawWorldEnvironment,
    drawWorldRenderBatches,
    releaseWorldFramePublication
} from "./runtime/world-renderer-webgl.js?v=20260716-world-light-compositor-3";
import {
    buildWorldResourcePreloadState,
    createEmptyWorldResourcePreloadState,
} from "./runtime/world-resource-preload.js?v=20260716-world-mounted-mobile-2";
import { createWorldScreenMessagesHost } from "./runtime/world-screen-messages-host.js";
import { createWorldServerPopupHost } from "./runtime/world-server-popup-host.js?v=20260714-world-popup-22";
import { createWorldSkillsHost } from "./runtime/world-skills-host.js?v=20260714-world-skills-3";
import {
    applyStaticArtTextureCacheObserver,
    textureAtlasMatchesCache,
} from "./runtime/world-static-art-cache-observer.js?v=20260717-playable-browser-9";
import {
    createDirtyStaticArtAtlasState,
    createEmptyStaticArtAtlas,
    ensureStaticArtAtlas as ensureStaticArtAtlasUpload,
} from "./runtime/world-static-art-textures.js";
import {
    applyWorldMapWindow,
    createWorldMapDecodeCoordinator,
    createWorldTerrainGenerationGate,
    createWorldTerrainTiledataHost,
} from "./runtime/world-terrain-runtime-host.js?v=20260716-world-mounted-mobile-2";
import { TERRAIN_ATLAS_CAPACITY, createEmptyTerrainAtlas, ensureTerrainAtlas as ensureTerrainAtlasUpload } from "./runtime/world-terrain-textures.js";
import {
    buildStaticArtTextureCacheState,
    buildTerrainTextureCacheState,
    createEmptyStaticArtTextureCache,
    createEmptyTerrainTextureCache,
    createStaticArtTextureCacheHost,
    restoreResidentWorldArt,
    staticArtTextureRequestsFromScene,
    staticGraphicArtId,
    terrainTextureRequestsFromScene,
    validateEffectSourceReadiness,
    worldEffectSurfaceKey
} from "./runtime/world-texture-cache.js?v=20261115-resident-actors";
import { createWorldTopBarHost } from "./runtime/world-topbar-host.js?v=20260716-world-topbar-2";
import {
    PLAYABLE_EQUIPMENT_ITEMS,
    alignWorldSmokeMonotonic,
    installWorldViewportSmokeRuntime,
    playableEquipmentContainerUpdatePacket,
    playableEquipmentEquipUpdatePacket,
    playableEquipmentSetupPacket,
    playableEquipmentStaticArtAssets,
    requireCommittedProjectionViewport,
    runWorldViewportBrowserSmoke,
    worldViewportSmokeCursorVariants,
    worldViewportSmokePreworldAssets,
} from "./runtime/world-viewport-browser-smoke.js?v=20260718-world-entry-recovery-19";
import {
    applyWorldViewportBacking,
    createWorldViewportHost,
} from "./runtime/world-viewport-host.js?v=20260718-world-entry-recovery-19";
import {
    TERRAIN_BLOCK_WINDOW_RADIUS,
    TERRAIN_TILE_HALF_HEIGHT,
    WORLD_CAMERA_ANCHOR_X,
    WORLD_CAMERA_ANCHOR_Y,
    compareWorldDrawLayerEntries,
    movementVectorDirection,
    terrainCameraFromPlayer as terrainCameraFromPlayerState,
    terrainSceneOrigin,
    unprojectTerrainScreenPosition
} from "./runtime/world-viewport.js?v=20260716-world-mounted-mobile-2";
import { fixedSites } from "./site-config.js";

const BOOTSTRAP_READY = 2;
const DEFAULT_ENDPOINTS = launcherEndpoints(window.location);
const DEFAULT_GATEWAY = DEFAULT_ENDPOINTS.gateway;
const DEFAULT_ASSET_CDN = DEFAULT_ENDPOINTS.assetCdn;
const DEFAULT_UO_CLIENT_VERSION = "7.0.113.0";
const UNKNOWN_UO_CLIENT_VERSION_LABEL = "Unknown";
const MODERN_LOGIN_BACKGROUND_MIN_VERSION = Object.freeze([7, 0, 64, 0]);
const POST_HIGH_SEAS_MULTI_MIN_VERSION = Object.freeze([7, 0, 9, 0]);
const PROBE_BYTES = new Uint8Array([0xde, 0xad, 0xbe, 0xef]);
const DEV_MODE_VALUES = new Set(["1", "true", "yes", "on"]);
const STORAGE_KEYS = Object.freeze({
  gatewayUrl: "open-uo.gateway-url",
  assetCdnUrl: "open-uo.asset-cdn-url",
});
window.openUoHostModules = OPEN_UO_HOST_MODULES;
const LOCAL_ASSET_HANDLE_DB = "open-uo.local-assets";
const LOCAL_ASSET_HANDLE_DB_VERSION = 1;
const LOCAL_ASSET_HANDLE_STORE = "handles";
const LOCAL_ASSET_HANDLE_KEY = "uo-folder";
const BROWSER_ASSET_STORE_DIR = "open-uo-assets";
const BROWSER_ASSET_STORE_LABEL = "Browser Asset Store";
const ASSET_MANIFEST_SCHEMA = "open-uo.asset-manifest.v1";
const ASSET_MANIFEST_FILE = "open-uo-manifest.json";
const APPLIED_ASSET_MANIFEST_FILE = "open-uo-applied-manifest.json";
const PRODUCT_SHARD_CONFIGS = fixedSites(DEFAULT_ENDPOINTS, {
  gateway: configuredGateway(), assetCdn: configuredAssetCdn() || DEFAULT_ASSET_CDN,
});
const ASSET_CDN_DOWNLOAD_CHUNK_SIZE = 4 * 1024 * 1024;
const ASSET_CDN_CHUNK_RETRY_LIMIT = 3;
const ASSET_CDN_RETRY_BASE_DELAY_MS = 350;
const LOCAL_ASSET_PICKER_LABELS = Object.freeze({
  select: "Select UO Folder",
  change: "Change UO Folder",
  checking: "Checking UO Folder",
  unsupported: "UO Folder Unsupported",
});
const LOGIN_SCREENS = Object.freeze({
  LAUNCHER: "launcher",
  ACCOUNT: "account",
  LOADING: "loading",
  POPUP: "popup",
  CREDITS: "credits",
  SERVER_SELECT: "server-select",
  GAME_LOGIN: "game-login",
  CHARACTER_SELECT: "character-select",
  CHARACTER_CREATE: "character-create",
  PREWORLD: "preworld",
  WORLD: "world",
});
const LOGIN_FLOW_STEPS = Object.freeze({
  SHARD_LAUNCHER: "shard-launcher",
  ASSET_BOOTSTRAP: "asset-bootstrap",
  ACCOUNT: "account",
  CONNECTING: "connecting",
  VERIFYING_ACCOUNT: "verifying-account",
  SERVER_SELECT: "server-select",
  PLAY_SERVER: "play-server",
  GAME_LOGIN: "game-login",
  CHARACTER_SELECT: "character-select",
  CHARACTER_CREATE: "character-create",
  ENTERING_WORLD: "entering-world",
  CREATING_CHARACTER: "creating-character",
  PREWORLD: "preworld",
  WORLD: "world",
});
const DEFAULT_LOGIN_RECOVERY_POLICY = Object.freeze({
  autoLogin: false,
  reconnect: false,
  reconnectDelayMs: 5000,
  maxReconnectAttempts: 0,
});
const CHARACTER_CREATE_STEPS = Object.freeze(["appearance", "profession", "trade", "city"]);
const CHARACTER_CREATE_STEP_LABELS = Object.freeze({
  appearance: "Appearance",
  profession: "Profession",
  trade: "Trade",
  city: "Starting City",
});
const MAX_WORLD_PACKET_SUMMARIES = 12;
const MAX_LOCAL_UOP_BYTES = 512 * 1024 * 1024;
const MAX_LOCALIZED_TEXT_BYTES = 32 * 1024 * 1024;
const MAX_CLIENT_EXECUTABLE_BYTES = 128 * 1024 * 1024;
const WORLD_MOBILE_COLOR = Object.freeze([0.78, 0.66, 0.46, 1]);
const WORLD_HOSTILE_MOBILE_COLOR = Object.freeze([0.88, 0.22, 0.18, 1]);
const WORLD_FRIENDLY_MOBILE_COLOR = Object.freeze([0.26, 0.72, 0.94, 1]);
const WORLD_ITEM_COLOR = Object.freeze([0.74, 0.58, 0.24, 1]);
const MOVEMENT_RUN_FLAG = 0x80;
const MOVEMENT_BASE_DIRECTION_MASK = 0x07;
const MAX_AUTO_WALK_STEPS = 48;
const MOUSE_MOVEMENT_BUTTON = 2;
const MOVEMENT_DIRECTION_LABELS = Object.freeze({
  0: "North",
  1: "Northeast",
  2: "East",
  3: "Southeast",
  4: "South",
  5: "Southwest",
  6: "West",
  7: "Northwest",
});
const REQUIRED_LOCAL_ASSET_FILES = Object.freeze([
  "art.mul",
  "artidx.mul",
  "fonts.mul",
  "hues.mul",
  "tiledata.mul",
  "client.exe",
]);
const LOGIN_FONT_FILE = "fonts.mul";
const LOGIN_HUE_FILE = "hues.mul";
const LOCALIZED_CLILOC_FILE = "Cliloc.enu";
const LOCALIZED_CITY_TEXT_FILE = "citytext.enu";
const PREWORLD_TEXT_ROLES = Object.freeze({
  professionTitle: "character-creation-profession-title",
  professionEntryLabel: "character-creation-profession-entry-label",
  cityDescriptionBody: "character-creation-city-description-body",
});
const CLIENT_EXECUTABLE_FILE = "client.exe";
const LEGACY_GUMP_UOP_FILE = "gumpartLegacyMUL.uop";
const MANIFEST_STRICT_HASH_RESOURCE_NAMES = new Set([
  LEGACY_GUMP_UOP_FILE, LOGIN_FONT_FILE, LOGIN_HUE_FILE,
  "anim.idx", "anim2.idx", "anim3.idx", "anim4.idx", "anim5.idx", "anim6.idx",
]);
const LOCAL_ASSET_KIND_LABELS = Object.freeze({
  art: "Art",
  gump: "Gump",
  hue: "Hue",
  tiledata: "TileData",
  "client-executable": "Client",
  map: "Map",
  statics: "Statics",
  staidx: "Staidx",
  uop: "UOP",
  idx: "IDX",
  mul: "MUL",
});
const HUE_COLORS_PER_ENTRY = 32;
const HUE_ENTRIES_PER_GROUP = 8;
const HUE_ENTRY_LEN = HUE_COLORS_PER_ENTRY * 2 + 2 + 2 + 20;
const HUE_GROUP_LEN = 4 + HUE_ENTRIES_PER_GROUP * HUE_ENTRY_LEN;
const LOGIN_ARROW_BUTTON_KEYS = Object.freeze([
  "classic-prev-normal",
  "classic-prev-pressed",
  "classic-prev-hover",
  "classic-next-normal",
  "classic-next-pressed",
  "classic-next-hover",
]);
const ACCOUNT_LOGIN_RESIZEPIC_KEYS = Object.freeze([
  "classic-text-input",
  "classic-text-input-part-1",
  "classic-text-input-part-2",
  "classic-text-input-part-3",
  "classic-text-input-part-4",
  "classic-text-input-part-5",
  "classic-text-input-part-6",
  "classic-text-input-part-7",
  "classic-text-input-part-8",
]);
const ACCOUNT_LOGIN_BUTTON_KEYS = Object.freeze([
  "modern-login-button-normal",
  "modern-login-button-pressed",
  "modern-login-button-hover",
  "modern-quit-button-normal",
  "modern-quit-button-pressed",
  "modern-quit-button-hover",
  "modern-credits-button-normal",
  "modern-credits-button-pressed",
  "modern-credits-button-hover",
]);
const CREDITS_GUMP_KEYS = Object.freeze(["credits-background"]);
const ACCOUNT_LOGIN_SLIDER_KEYS = Object.freeze([
  "modern-slider-left",
  "modern-slider-middle",
  "modern-slider-right",
  "modern-slider-knob",
]);
const SERVER_SELECTION_RESIZEPIC_KEYS = Object.freeze([
  "server-scroll-panel",
  "server-scroll-panel-part-1",
  "server-scroll-panel-part-2",
  "server-scroll-panel-part-3",
  "server-scroll-panel-part-4",
  "server-scroll-panel-part-5",
  "server-scroll-panel-part-6",
  "server-scroll-panel-part-7",
  "server-scroll-panel-part-8",
]);
const SERVER_SELECTION_BUTTON_KEYS = Object.freeze([
  ...LOGIN_ARROW_BUTTON_KEYS,
  "server-earth-normal",
  "server-earth-pressed",
  "server-earth-hover",
  "server-sort-timezone-normal",
  "server-sort-timezone-pressed",
  "server-sort-timezone-hover",
  "server-sort-full-normal",
  "server-sort-full-pressed",
  "server-sort-full-hover",
  "server-sort-connection-normal",
  "server-sort-connection-pressed",
  "server-sort-connection-hover",
]);
const CHARACTER_SELECTION_RESIZEPIC_KEYS = Object.freeze([
  "character-selection-panel",
  "character-selection-panel-part-1",
  "character-selection-panel-part-2",
  "character-selection-panel-part-3",
  "character-selection-panel-part-4",
  "character-selection-panel-part-5",
  "character-selection-panel-part-6",
  "character-selection-panel-part-7",
  "character-selection-panel-part-8",
]);
const CHARACTER_SELECTION_BUTTON_KEYS = Object.freeze([
  ...LOGIN_ARROW_BUTTON_KEYS,
  "character-new-normal",
  "character-new-pressed",
  "character-new-hover",
  "character-delete-normal",
  "character-delete-pressed",
  "character-delete-hover",
]);
const MODERN_LOGIN_BACKGROUND_KEYS = Object.freeze(["modern-background-tile", "modern-flag"]);
const CLASSIC_LOGIN_BACKGROUND_KEYS = Object.freeze(["classic-background-tile", "classic-border", "classic-flag"]);
const LOADING_GUMP_IMAGE_ALIASES = Object.freeze({
  "loading-background": "character-selection-panel",
  "loading-background-part-1": "character-selection-panel-part-1",
  "loading-background-part-2": "character-selection-panel-part-2",
  "loading-background-part-3": "character-selection-panel-part-3",
  "loading-background-part-4": "character-selection-panel-part-4",
  "loading-background-part-5": "character-selection-panel-part-5",
  "loading-background-part-6": "character-selection-panel-part-6",
  "loading-background-part-7": "character-selection-panel-part-7",
  "loading-background-part-8": "character-selection-panel-part-8",
});
const CHARACTER_CREATION_SIDE_PANEL_KEYS = Object.freeze([
  "character-creation-side-panel",
  "character-creation-side-panel-part-1",
  "character-creation-side-panel-part-2",
  "character-creation-side-panel-part-3",
  "character-creation-side-panel-part-4",
  "character-creation-side-panel-part-5",
  "character-creation-side-panel-part-6",
  "character-creation-side-panel-part-7",
  "character-creation-side-panel-part-8",
]);
const CHARACTER_CREATION_APPEARANCE_KEYS = Object.freeze([
  ...CHARACTER_CREATION_SIDE_PANEL_KEYS,
  "character-creation-appearance-top-center",
  "character-creation-appearance-top-left",
  "character-creation-appearance-top-tile",
  "character-creation-appearance-top-right",
  "character-creation-appearance-title",
  "character-creation-radio-off",
  "character-creation-radio-on",
  "character-creation-human-normal",
  "character-creation-human-pressed",
  "character-creation-human-hover",
  "character-creation-elf-normal",
  "character-creation-elf-pressed",
  "character-creation-elf-hover",
  "character-creation-gargoyle-normal",
  "character-creation-gargoyle-pressed",
  "character-creation-gargoyle-hover",
  "character-creation-male-normal",
  "character-creation-male-pressed",
  "character-creation-male-hover",
  "character-creation-female-normal",
  "character-creation-female-pressed",
  "character-creation-female-hover",
]);
const CHARACTER_CREATION_PROFESSION_KEYS = Object.freeze([
  ...ACCOUNT_LOGIN_RESIZEPIC_KEYS,
  "character-creation-top-ornament",
  "character-creation-title-ornament",
  ...CHARACTER_CREATION_PROFESSION_GRAPHIC_KEYS,
]);
const LOGIN_GUMP_STAGE_WIDTH = 640;
const LOGIN_GUMP_STAGE_HEIGHT = 480;
const APP_ASSET_CACHE_VERSION = "20261115-macro-row";
const LOGIN_GUMP_CANVAS_SCREENS = new Set([
  LOGIN_SCREENS.ACCOUNT,
  LOGIN_SCREENS.LOADING,
  LOGIN_SCREENS.POPUP,
  LOGIN_SCREENS.CREDITS,
  LOGIN_SCREENS.SERVER_SELECT,
  LOGIN_SCREENS.CHARACTER_SELECT,
  LOGIN_SCREENS.CHARACTER_CREATE,
  LOGIN_SCREENS.PREWORLD,
]);
const LOGIN_GUMP_TEXT = Object.freeze({
  normalHue: "#d8cba7",
  selectedHue: "#8a1731",
  serverRowNormal: "#1d1611",
  serverRowSelected: "#8a1731",
  characterRowNormal: "#8a1731",
  characterRowSelected: "#b52a55",
  white: "#f4efe0",
  shadow: "rgba(0, 0, 0, 0.72)",
});
const LOGIN_GUMP_UO_HUES = Object.freeze({
  accountTextNormal: 0x0000,
  accountTextFocused: 0x0021,
  entryNormal: 0x034f,
  entrySelected: 0x0021,
  entryHover: 0x0481,
  serverEntryNormal: 0x034f,
  serverEntrySelected: 0x0021,
  characterEntryNormal: 0x034f,
  characterEntrySelected: 0x0021,
  characterTitle: 0x0386,
  white: 0xffff,
  stoneText: 0x0481,
});
const LOGIN_GUMP_LAYOUT_SPECS = Object.freeze({
  accountLogin: Object.freeze({
    source: "ClassicUO LoginGump modern branch",
    stage: [LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT],
    backgroundTile: 0x0150,
    flag: 0x0151,
    loginBackground: 0x014e,
    accountField: Object.freeze({ x: 218, y: 283, width: 210, height: 30 }),
    accountText: Object.freeze({ x: 225, y: 283, width: 190, height: 25 }),
    passwordField: Object.freeze({ x: 218, y: 333, width: 210, height: 30 }),
    passwordText: Object.freeze({ x: 225, y: 335, width: 190, height: 25 }),
    loginButton: Object.freeze({ x: 280, y: 365 }),
    quitButton: Object.freeze({ x: 25, y: 240, width: 92, height: 70 }),
    creditsButton: Object.freeze({ x: 530, y: 125, width: 88, height: 44 }),
    autoLogin: Object.freeze({ x: 150, y: 417 }),
    saveAccount: Object.freeze({ x: 250, y: 417 }),
    music: Object.freeze({ x: 374, y: 417 }),
    musicSlider: Object.freeze({ x: 450, y: 421, width: 80, height: 16 }),
  }),
  serverSelection: Object.freeze({
    source: "ClassicUO ServerSelectionGump",
    stage: [LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT],
    scrollPanel: Object.freeze({ x: 150, y: 90, width: 379, height: 271 }),
    scrollArea: Object.freeze({ x: 150, y: 90, width: 393, height: 271 }),
    serverEntry: Object.freeze({ x: 150, y: 106, width: 370, height: 25, gap: 25 }),
    prev: Object.freeze({ x: 586, y: 445 }),
    next: Object.freeze({ x: 610, y: 445 }),
    worldPic: Object.freeze({ x: 150, y: 390 }),
    earth: Object.freeze({ x: 160, y: 400 }),
  }),
  characterSelection: Object.freeze({
    source: "ClassicUO CharacterSelectionGump",
    stage: [LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT],
    panel: Object.freeze({ x: 160, y: 70, width: 408, height: 388 }),
    title: Object.freeze({ x: 267, y: 96 }),
    entry: Object.freeze({ x: 224, y: 125, width: 280, height: 30, gap: 40 }),
    newButton: Object.freeze({ x: 224, y: 395 }),
    deleteButton: Object.freeze({ x: 442, y: 395 }),
    prev: Object.freeze({ x: 586, y: 445 }),
    next: Object.freeze({ x: 610, y: 445 }),
  }),
  credits: Object.freeze({
    source: "ClassicUO CreditsGump",
    stage: [LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT],
    background: 0x0500,
    textScrollMsPerPixel: 25,
    textLineHeight: 16,
  }),
  characterCreation: Object.freeze({
    source: "ClassicUO CharCreationGump and CreateChar* gumps",
    stage: [LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT],
    appearance: Object.freeze({
      leftPanel: Object.freeze({ x: 82, y: 125, width: 151, height: 310 }),
      rightPanel: Object.freeze({ x: 475, y: 125, width: 151, height: 310 }),
      nameText: Object.freeze({ x: 257, y: 65, width: 200, height: 20 }),
      paperdoll: Object.freeze({ x: 262, y: 135, width: 132, height: 235 }),
      human: Object.freeze({ x: 180, y: 435 }),
      elf: Object.freeze({ x: 180, y: 455 }),
      gargoyle: Object.freeze({ x: 60, y: 435 }),
      raceDisabledReason: Object.freeze({ x: 82, y: 413, width: 170 }),
      male: Object.freeze({ x: 425, y: 435 }),
      female: Object.freeze({ x: 425, y: 455 }),
      hair: Object.freeze({ x: 97, y: 155, width: 120 }),
      facial: Object.freeze({ x: 97, y: 199, width: 120 }),
      hues: Object.freeze({
        skin: Object.freeze({ x: 489, y: 141 }),
        shirt: Object.freeze({ x: 489, y: 183 }),
        pants: Object.freeze({ x: 489, y: 225 }),
        hair: Object.freeze({ x: 489, y: 267 }),
        facial: Object.freeze({ x: 489, y: 309 }),
      }),
    }),
    panel: Object.freeze({ x: 100, y: 80, width: 470, height: 372 }),
    title: Object.freeze({ x: 158, y: 132 }),
    professionEntry: Object.freeze({
      x: 145,
      y: 168,
      width: 175,
      height: 34,
      columnGap: 195,
      rowGap: 70,
      graphicOffsetX: 121,
      graphicOffsetY: -12,
    }),
    stat: Object.freeze({ x: 158, y: 170, sliderX: 164, sliderWidth: 93, rowGap: 80 }),
    skill: Object.freeze({ x: 344, y: 172, width: 182, rowGap: 70 }),
    cityMap: Object.freeze({ x: 62, y: 54, width: 383, height: 384 }),
    cityDescription: Object.freeze({ x: 452, y: 60, width: 175, height: 367 }),
    prev: Object.freeze({ x: 586, y: 445 }),
    next: Object.freeze({ x: 610, y: 445 }),
  }),
});
const CREDITS_GUMP_TEXT = `
OpenUO

An open source Ultima Online web client.

Official client assets are not distributed with OpenUO.
Use your own legally obtained Classic Client files.

ClassicUO is the primary behavior and visual fidelity reference.
ModernUO, ServUO, POL and Sphere documentation guide protocol work.

OpenUO reimplements the client runtime in Rust, WebAssembly
and WebGL without copying reference project source.




                [OpenUO Project]
                Built for the browser
`;

const elements = {
  devPanel: document.querySelector("#dev-panel"),
  modeState: document.querySelector("#mode-state"),
  versionState: document.querySelector("#version-state"),
  productAssetState: document.querySelector("#product-asset-state"),
  productNetworkState: document.querySelector("#product-network-state"),
  productLoginState: document.querySelector("#product-login-state"),
  productErrorState: document.querySelector("#product-error-state"),
  productLauncherScreen: document.querySelector("#product-launcher-screen"),
  productShardState: document.querySelector("#product-shard-state"),
  productShardList: document.querySelector("#product-shard-list"),
  assetDirectoryState: document.querySelector("#asset-directory-state"),
  assetInventoryState: document.querySelector("#asset-inventory-state"),
  assetInventory: document.querySelector("#asset-inventory"),
  assetCdnForm: document.querySelector("#asset-cdn-form"),
  assetCdnUrl: document.querySelector("#asset-cdn-url"),
  assetCdnState: document.querySelector("#asset-cdn-state"),
  loadingScreen: document.querySelector("#loading-screen"),
  loadingState: document.querySelector("#loading-state"),
  loadingDetail: document.querySelector("#loading-detail"),
  loadingProgress: document.querySelector("#loading-progress"),
  loadingProgressBar: document.querySelector("#loading-progress-bar"),
  loadingProgressLabel: document.querySelector("#loading-progress-label"),
  gatewayForm: document.querySelector("#gateway-form"),
  gatewayUrl: document.querySelector("#gateway-url"),
  connectGateway: document.querySelector("#connect-gateway"),
  disconnectGateway: document.querySelector("#disconnect-gateway"),
  sendProbe: document.querySelector("#send-probe"),
  wasmState: document.querySelector("#wasm-state"),
  assetState: document.querySelector("#asset-state"),
  cursorState: document.querySelector("#cursor-state"),
  networkState: document.querySelector("#network-state"),
  echoState: document.querySelector("#echo-state"),
  loginState: document.querySelector("#login-state"),
  characterState: document.querySelector("#character-state"),
  errorState: document.querySelector("#error-state"),
  phaseState: document.querySelector("#phase-state"),
  worldState: document.querySelector("#world-state"),
  worldBufferState: document.querySelector("#world-buffer-state"),
  worldEntityState: document.querySelector("#world-entity-state"),
  worldMapResourceState: document.querySelector("#world-map-resource-state"),
  rendererState: document.querySelector("#renderer-state"),
  worldPacketLog: document.querySelector("#world-packet-log"),
  canvas: document.querySelector("#game-canvas"),
  worldCanvas: document.querySelector("#world-canvas"),
  worldGumpCanvas: document.querySelector("#world-gump-canvas"),
  worldPointerCanvas: document.querySelector("#world-pointer-canvas"),
  loginBackgroundArt: document.querySelector("#login-background-art"),
};
elements.assetPickers = Array.from(document.querySelectorAll(".asset-picker"));
elements.selectUoFolderButtons = Array.from(document.querySelectorAll("[data-select-uo-folder]"));
elements.restoreUoFolderButtons = Array.from(document.querySelectorAll("[data-restore-uo-folder]"));

let wasmApi = null;
let gatewaySocket = null;
let worldViewportSmokeSocket = null;
let worldViewportSmokeMonotonicNow = null;
let worldViewportSmokeHarnessActive = false;
let worldViewportSmokePopupRequestCount = 0;
let worldViewportSmokePopupRequestError = "";
let worldViewportSmokeReadinessFailures = 0;
let worldViewportSmokeReadinessPrepare = null;
let worldViewportSmokeReadinessDeferred = false;
let lastProbeHex = "";
let worldReceivedByteCount = 0;
let worldRuntimeBufferedBytes = 0;
let worldFramedPacketCount = 0;
let worldUnsupportedPacketCount = 0;
let worldSessionInfo = null;
let lastWorldOpcode = null;
let lastWorldFramingError = "";
let worldPacketSummaries = [];
let worldStateMirror = createEmptyWorldStateMirror();
let worldMapBootstrap = createEmptyWorldMapBootstrap();
let worldMapBlock = createEmptyWorldMapBlock();
let worldMapDecodeGeneration = 0;
let worldMapDecodePhase = "idle";
const worldMapDecodeCoordinator = createWorldMapDecodeCoordinator();
const worldMapStreamHost = createWorldMapStreamHost();
let worldTerrainScene = createEmptyWorldTerrainScene();
let worldProjectionBaseScene = createEmptyWorldTerrainScene();
const worldExtractionAdapter = createWorldExtractionAdapter();
const worldTerrainGenerationGate = createWorldTerrainGenerationGate();
const staticArtTextureHost = createStaticArtTextureCacheHost();
let worldProjectionFrame = worldExtractionAdapter.current();
let presentedWorldFrameIdentity = null;
let worldProjectionDiagnostic = null;
let worldProjectionSequence = 0;
let worldProjectionAssetRequests = [];
let worldViewportDevicePixelRatioOverride = null;
let terrainTextureCache = createEmptyTerrainTextureCache();
let terrainAtlas = createEmptyTerrainAtlas();
let worldStaticArtResourceCache = createEmptyStaticArtTextureCache();
let worldProjectionResourceCache = createWorldProjectionResourceCacheState({
  terrain: terrainTextureCache,
  staticArt: worldStaticArtResourceCache,
});
let staticArtTextureCache = worldProjectionResourceCache.surfaceCache;
let staticArtAtlas = createEmptyStaticArtAtlas();
let playerAnimationTextureCache = createEmptyPlayerAnimationTextureCache();
let playerAnimationAtlas = createEmptyPlayerAnimationAtlas();
let worldResourcePreload = createEmptyWorldResourcePreloadState();
let worldMultiComponentCache = createEmptyWorldMultiComponentCache();
let movementState = createEmptyMovementState();
let movementHostState = createEmptyMovementHostState();
let movementTargetPreview = createEmptyMovementTargetPreview();
const worldPingHost = createWorldPingHost({
  now: () => performance.now(), canSend: canSendWorldPing,
  encode: sequence => wasmApi.open_uo_encode_ping_request(sequence),
  getSocket: () => gatewaySocket, onState: setWorldPingState,
  setTimeout: (callback, delay) => window.setTimeout(callback, delay),
  clearTimeout: timer => window.clearTimeout(timer),
});
let worldPingState = worldPingHost.state();
const clientDiagnosticMeasurements = createClientDiagnosticMeasurements({ now: () => performance.now() });
let worldPlayerRenderState = createEmptyWorldPlayerRenderState();
let worldPlayerRenderGeneration = 0;
let worldTileDataBytes = null;
let worldAnimDataBytes = null;
let worldAnimDataBytesPromise = null;
let useObjectState = createEmptyUseObjectState();
const worldObjectHoverHost = createWorldObjectHoverHost({
  read: () => useObjectState, write: setUseObjectState, pick: useObjectHitTestFromPointerEvent,
  active: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(),
  point: worldPointerSnapshotFromEvent, windowHit: event => worldGumpHost.hitFromEvent(event),
  windowHover: event => worldGumpHost.refreshPointerHover(event), placementActive: () => clientRuntimeView?.worldObjectInteraction?.multiPlacement || clientRuntimeView?.worldObjectInteraction?.houseEdit,
  placementHover: target => worldObjectInteractionHost.placementHover(target),
  repaint: () => requestWorldObjectHandlePublication(),
  context: () => clientRuntimeView?.worldObjectInteraction?.generation,
  publicationKey: () => `${presentedWorldProjectionId()}:${clientRuntimeView?.worldGumpGeneration}:${clientRuntimeView?.worldObjectInteraction?.generation}`,
  worldHover: (hit, event, point) => worldObjectPropertyTooltipHost.pointerMove(
    hit.target, event, worldGumpHost.pointFromEvent(event) || point),
});
const updateUseObjectHoverFromPointerEvent = worldObjectHoverHost.update;
const clearUseObjectHover = worldObjectHoverHost.clear, applyUseObjectHitTestResult = worldObjectHoverHost.apply;

let containerState = createEmptyContainerState();
let worldRenderer = createWorldRendererState();
let worldRendererContext = null;
let worldGlContextRecovery = null;
let worldRendererTerrainResources = null;
let worldRendererAnimationFrame = 0;
const worldFrameDiagnosticDatasetHost = createWorldFrameDiagnosticDatasetHost(document.body.dataset);
const worldFrameDiagnosticDataset = worldFrameDiagnosticDatasetHost.writer;
let worldRendererStatusUpdatedAt = 0;
const worldRenderTiming = {
  frames: 0,
  totalMs: 0,
  maxMs: 0,
  advanceMs: 0,
  visualMs: 0,
  drawMs: 0,
  statusMs: 0,
};
const worldProjectionTiming = {
  publications: 0,
  publicationMs: 0,
  publicationMaxMs: 0,
  animationPrepares: 0,
  animationPrepareMs: 0,
  animationPrepareMaxMs: 0,
  cachePrepares: 0,
  cachePrepareMs: 0,
  cachePrepareMaxMs: 0,
  candidateCachePrepares: 0,
  candidateCachePrepareMs: 0,
  candidateCachePrepareMaxMs: 0,
};
let serverCompression = null;
let serverListOptions = [];
let gameLoginInFlight = false;
let characterListInfo = null;
let selectedCharacter = null;
let characterDeleteConfirmation = null;
let characterActionInFlight = false;
let devMode = false;
let pendingProductLogin = false;
let clientBuildMonitor;
let loginScreen = LOGIN_SCREENS.LAUNCHER;
let loginFlowStep = LOGIN_FLOW_STEPS.SHARD_LAUNCHER;
let loginMusicAccountScreenShown = false;
let autoLoginArmed = false;
let autoLoginAttemptInFlight = false;
let characterCreationStep = 0;
let characterCreationSkillPickerIndex = null;
let characterCreationSkillPickerScroll = 0;
let characterCreationOpenCombobox = "";
let characterCreationOpenColorPicker = "";
let loginAssetManifest = null;
let loginOfficialGumps = [];
let loginGumpRuntime = createEmptyLoginGumpRuntime();
let loginFontState = createEmptyLoginFontState();
let worldViewportSmokeAssetFiles = null;
let worldViewportSmokeAnimationRecord = null;
let worldViewportSmokeAnimationSurface = null;
let worldViewportSmokeGumpAssets = null;
let worldViewportSmokeStaticArtAssets = null;
let worldViewportSmokeTileDataBytes = null;
let loginFontBytes = null;
let loginHueBytes = null;
let loginFontRenderCache = new Map();
let preworldTextBlockPlanCache = new Map();
let loginOfficialCursors = new Map();
let loginAppliedCursorSignature = "";
let loginPointerOverlayUnavailable = false;
let worldOfficialCursors = new Map();
let characterCreationView = createDefaultCharacterCreationView();
let loginCommandState = createDefaultLoginCommandState();
let preworldRuntime = null;
let preworldRuntimeView = null;
let clientRuntimeView = null;
const liveEntryObservabilityEnabled = new URLSearchParams(window.location.search).get("liveEntry") === "1";
const liveEntryObservability = liveEntryObservabilityEnabled ? createLiveEntryObservability({ monotonicNow: () => performance.now() }) : null;
worldFrameDiagnosticDatasetHost.setEnabled(liveEntryObservabilityEnabled);
let liveEntryPlaySubmissionInFlight = false;
if (liveEntryObservability) {
  window.openUoLiveEntryTrace = liveEntryObservability.view();
}
let productSceneCriticalPlans = new Map();
let productLoadingFeedbackSpec = null;
let accountSceneReadinessPreparing = false;
let accountSceneReadinessRetryScheduled = false;
let productSceneReadinessPreparing = false;
let pendingRememberedAccountUsername = "";
let loginAudioRuntime = createEmptyLoginAudioRuntime();
let loginGumpImageCache = new Map();
let loginResizePicSurfaceCache = new Map();
const LOGIN_RESIZE_PIC_SURFACE_CACHE_CAPACITY = 64;
let characterCreationPaperdollGumpCache = new Map();
let characterCreationPaperdollPlanAssetSignature = "";
let loginGumpStageCanvas = null;
let loginGumpStageContext = null;
let localAssetDirectoryHandle = null;
let restoredLocalAssetDirectoryHandle = null;
let localAssetInventory = createEmptyLocalAssetInventory();
let browserAssetStore = createBrowserAssetStore(localAssetInventory);
let browserAssetBootstrap = createBrowserAssetBootstrapState();
let officialRuntimeAssets = createOfficialRuntimeAssetResolver({
  assetStore: () => browserAssetStore,
  get wasmApi() {
    return wasmApi;
  },
  maxAssetBytes: MAX_LOCAL_UOP_BYTES,
});
const worldMobileAnimationHost = createWorldMobileAnimationHost({
  recordCapacity: 1024,
  requiredRecordConcurrency: 4,
  optionalRecordQueueCapacity: 16,
  surfaceRequestCapacity: 512,
  surfaceCapacity: PLAYER_ANIMATION_TEXTURE_CACHE_LIMIT,
  monotonicNow: () => performance.now(),
  decodeResidentFrame: request => loginHueBytes
    ? decodeWorldMobileAnimationSurface(request, loginHueBytes) : null,
  yieldOptionalRecord: () => new Promise((resolve) => {
    requestAnimationFrame(() => {
      if (typeof window.requestIdleCallback === "function") {
        window.requestIdleCallback(() => resolve(), { timeout: 250 });
      } else {
        setTimeout(resolve, 16);
      }
    });
  }),
  canRunOptionalRecord: () => (
    document.body.dataset.loginScreen === LOGIN_SCREENS.WORLD
    && (document.body.dataset.worldLocomotionInputSource || "none") === "none"
    && worldRenderer?.locomotionRuntimeActive !== true
  ),
  onOptionalRecordsPrepared: () => {
    if (worldServerRuntimeReady() && document.body.dataset.loginScreen === LOGIN_SCREENS.WORLD) {
      requestWorldObjectHandlePublication();
    }
  },
});
worldMobileAnimationHost.reset(1);
const worldTerrainTiledataHost = createWorldTerrainTiledataHost({
  readBytes: () => worldViewportSmokeTileDataBytes || officialRuntimeAssets.readTileDataBytes(),
  readTextureBytes: () => worldViewportSmokeTileDataBytes ? [new Uint8Array(), new Uint8Array()] : officialRuntimeAssets.readTerrainTextureBytes(),
});
const worldLightWeatherHost = createWorldLightWeatherHost({
  decodeLightAssets: (assets) => officialRuntimeAssets.decodeLightAssets(assets),
  decodeResidentLight: (id) => officialRuntimeAssets.decodeResidentLight(id),
  resolveLightPalette: (id) => wasmApi.open_uo_world_light_palette_rgba(id),
  onError: (error) => console.warn("OpenUO world light asset decode failed", error),
  releaseSurface: (surface) => {
    if (surface?.webglTexture && worldRendererContext?.deleteTexture) {
      worldRendererContext.deleteTexture(surface.webglTexture);
      surface.webglTexture = null;
    }
  },
});
let productShards = createProductShardStates(PRODUCT_SHARD_CONFIGS);
let selectedProductShard = productShards[0] || null;
const shardConnectionMonitor = createShardConnectionMonitor({ document, getShards: () => productShards });
const preferenceHosts = createPreferenceHosts({
  storage: window.localStorage, shardKey: () => selectedProductShard?.id || "openuo.online",
  onDiagnostic: message => setError(message),
  onChanged: () => { updateLoginMusicVolume(); exposeLoginCommandState(); worldViewportHost.schedule("ui-scale"); },
});
let clientVersionState = createClientVersionState("", {
  source: "unknown",
  status: "Client version not read",
});
const worldMapUopLoader = createWorldMapUopLoader(() => wasmApi);
let loginRecoveryPolicy = { ...DEFAULT_LOGIN_RECOVERY_POLICY };
let loadingCancelable = false;
let popupReturnScreen = LOGIN_SCREENS.ACCOUNT;
let popupMessageText = "Please continue.";
let manualDisconnectRequested = false;
const preworldTextEntryHost = createPreworldTextEntryHost({
  getRuntime: () => ensurePreworldRuntime(),
  getRuntimeView: () => preworldRuntimeView,
  getCharacterCreationView: () => characterCreationView,
  getLoginFontState: () => loginFontState,
  getLoginFontBytes: () => loginFontBytes,
  loginFontFile: LOGIN_FONT_FILE,
  setStatusText: (text) => setText(elements.loginState, text),
  setError,
  errorMessage,
  readRuntimeView: () => readPreworldRuntimeView({ expose: true }),
  getFocusedTextEntry: () => loginGumpRuntime.focusedTextEntry,
  setFocusedTextEntry: (value) => { loginGumpRuntime.focusedTextEntry = value; },
  focusCanvas: () => elements.canvas?.focus(),
  renderTextEntryUpdate: renderLoginTextEntryUpdate,
  requestFrame: (callback) => window.requestAnimationFrame(callback),
  renderLogin: renderLoginGumpRuntime,
  isWorld: () => loginScreen === LOGIN_SCREENS.WORLD,
  renderWorld: scheduleWorldGumpRender,
  setCharacterControls: () => setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN),
  drawDiagnostic: drawPreworldTextBlockDiagnostic,
  drawOfficialText: drawUoFontTextOfficialOnly,
  addControl: addLoginGumpControl,
  now: () => performance.now(),
});
const cityTextHost = createCityTextHost({
  getAssetStore: () => browserAssetStore,
  getRuntime: () => ensurePreworldRuntime(),
  unpackImage: unpackAssetRgba,
  imageCanvas: assetImageCanvas,
  drawDiagnosticText: drawUoFontTextOfficialOnly,
  onState: (state) => { window.openUoCityFonts = state; },
});
const professionTooltipHost = createProfessionTooltipHost({
  getRuntime: () => ensurePreworldRuntime(),
  render: renderLoginGumpRuntime,
  drawText: cityTextHost.draw,
  drawDiagnostic: drawPreworldTextBlockDiagnostic,
  onState: (state) => { window.openUoProfessionTooltip = state; },
});
const preworldHtmlControlHost = createPreworldHtmlControlHost({
  getRuntime: () => ensurePreworldRuntime(),
  getRuntimeView: () => preworldRuntimeView,
  getCityFontState: () => cityTextHost.getState(),
  drawFontDiagnostic: cityTextHost.drawDiagnostic,
  setStatusText: (text) => setText(elements.loginState, text),
  setError,
  errorMessage,
  readRuntimeView: () => readPreworldRuntimeView({ expose: true }),
  setCharacterControls: () => setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN),
  drawDiagnostic: drawPreworldTextBlockDiagnostic,
  drawOfficialText: cityTextHost.draw,
  drawOfficialResizePic,
  drawGumpImage,
  addControl: addLoginGumpControl,
  getPressedControlId: () => loginGumpRuntime.pressedControlId,
  openLink: (url) => window.open(url, "_blank", "noopener"),
});
const worldAudioHost = createWorldAudioHost({
  prepareSoundPlayback: (id, generation, samples) => ensurePreworldRuntime()
    .prepare_sound_playback(String(id), generation, samples, worldFrameMonotonicNow()),
  createAudioContext: () => {
    const AudioContextConstructor = window.AudioContext || window.webkitAudioContext;
    return AudioContextConstructor ? new AudioContextConstructor() : null;
  },
  resolveSound: (sourceRole, soundId) => (
    officialRuntimeAssets.decodeSoundAsset(sourceRole, soundId)
  ),
  resolveMusic: (filePath) => officialRuntimeAssets.readMusicBytes(filePath),
  onDiagnostic: (diagnostic) => {
    window.openUoWorldAudioDiagnostic = diagnostic;
  },
});
const clientRuntimeHost = createClientRuntimeHost({
  getRuntime: () => ensurePreworldRuntime(),
  getSocket: () => worldViewportSmokeSocket || gatewaySocket,
  monotonicNow: worldFrameMonotonicNow,
  scheduleContinuation: (callback) => window.setTimeout(callback, 0),
  applyResult: applyClientRuntimeResult,
  reconnectGateway: reconnectGatewayForRuntimeEffect,
  disconnectGateway: (effect) => disconnectGateway({ manual: false, retire: effect.reason === "normal-logout" }),
  observeEffect: effect => { if (effect.kind !== "persist-desktop" || worldDesktopHost.observeEffect(effect)) preferenceHosts.observeEffect(effect); },
  executeAudioEffect: (effect, settle) => worldAudioHost.execute(effect, settle),
  onTransportError: (_effect, error) => setError(errorMessage(error)),
  onRuntimeError: (error) => setError(errorMessage(error)),
});
const preworldKeepaliveHost = createPreworldKeepaliveHost({
  runtimeHost: clientRuntimeHost,
  getRuntimeView: () => clientRuntimeView,
  monotonicNow: worldFrameMonotonicNow,
  onError: (error) => setError(errorMessage(error)),
});
window.addEventListener("pagehide", () => preworldKeepaliveHost.stop());
window.addEventListener("pageshow", () => preworldKeepaliveHost.resume());
const productLoadingFeedbackHost = createProductLoadingFeedbackHost({
  runtimeHost: clientRuntimeHost,
  getRuntimeView: () => clientRuntimeView,
  monotonicNow: productSceneMonotonicNow,
  isVisible: () => document.visibilityState === "visible",
  setTimer: (callback, delayMs) => window.setTimeout(callback, delayMs),
  clearTimer: (handle) => window.clearTimeout(handle),
});
const productSceneReadinessHost = createProductSceneReadinessHost({
  runtime: () => ensurePreworldRuntime(),
  monotonicNow: productSceneMonotonicNow,
  applyRuntimeResult: applyClientRuntimeResult,
});
const productSceneReadinessCoordinator = createProductSceneReadinessCoordinator({
  isEligible: (scene) => scene === "account-login"
    ? Boolean(wasmApi && browserAssetStore.ready && accountLoginCriticalAssetState().ready)
    : worldServerRuntimeReady() && !worldRuntimeReady(),
  publish: async (scene, reason, _attempt, generation) => {
    const committed = scene === "account-login"
      ? await publishAccountLoginReadiness(reason, generation)
      : await enterWorldShellWhenPrepared(reason, generation);
    const readiness = scene === "account-login"
      ? clientRuntimeView?.productSceneReadiness?.accountLogin
      : clientRuntimeView?.productSceneReadiness?.world;
    return Object.freeze({
      committed,
      reason: committed ? "ready" : readiness?.failure || "candidate-failed",
      readiness,
    });
  },
  recover: (scene, generation, action) => (
    productSceneReadinessHost.recover(scene, generation, action)
  ),
  currentReadiness: (scene) => productSceneReadinessHost.current(scene),
  onTransition: (transition) => {
    window.openUoProductSceneReadinessTransition = transition;
  },
  onError: (error, scene) => {
    console.warn(`OpenUO ${scene} readiness retry failed`, error);
  },
});
const worldAudioLifecycle = createWorldAudioLifecycle({
  getRuntime: () => ensurePreworldRuntime(),
  runtimeHost: clientRuntimeHost,
  audioHost: worldAudioHost,
  readFocus: () => initialWorldAudioFocus(document),
  configure: (generation) => configureWorldAudioAssets(generation),
  onError: (error) => {
    window.openUoWorldAudioDiagnostic = Object.freeze({
      kind: "audio-lifecycle-failed",
      message: errorMessage(error),
    });
  },
});

function dispatchWorldAudioFocus(focused) {
  try {
    worldAudioLifecycle.syncFocus(Boolean(focused));
  } catch (error) {
    console.warn("OpenUO world audio focus update failed", error);
  }
}

window.addEventListener("focus", () => dispatchWorldAudioFocus(true));
window.addEventListener("blur", () => dispatchWorldAudioFocus(false));
document.addEventListener("visibilitychange", () => {
  dispatchWorldAudioFocus(document.visibilityState === "visible" && document.hasFocus());
  if (document.visibilityState === "visible") {
    productLoadingFeedbackHost.resume();
  } else {
    productLoadingFeedbackHost.stop();
  }
});
window.addEventListener("pointerdown", () => {
  void worldAudioLifecycle.activate();
}, { passive: true });
window.addEventListener("keydown", () => {
  void worldAudioLifecycle.activate();
}, { passive: true });
const committedWorldPublication = createCommittedWorldPublicationApplier({
  prepareResources: ({ frame, retainedResources, residentFrame }) => {
    if (retainedResources) return retainedResources;
    if (!residentFrame) worldMobileAnimationHost.assertCurrentRecordsSettled(frame.animationRecordRequests, worldMobileAnimationHost.ticket());
    const cache = capturePlayerAnimationTextureCache(
      frame.commands, playerAnimationTextureCache, animationTextureCaptureOptions(),
    );
    const atlas = cache === playerAnimationTextureCache ? playerAnimationAtlas
      : createDirtyPlayerAnimationAtlasState({ cache, atlas: playerAnimationAtlas,
        status: cache.loaded > 0 ? "Player animation atlas pending rebuild" : "No player animation textures" });
    return Object.freeze({ cache, atlas });
  },
  swap(publication) {
    if (publication.cache.lighting) {
      worldLightWeatherHost.commit(publication.cache.lighting, publication.frame);
    }
    worldProjectionFrame = publication.frame;
    worldProjectionAssetRequests = publication.assetRequests;
    worldProjectionResourceCache = publication.cache;
    worldStaticArtResourceCache = publication.cache.staticArt;
    staticArtTextureCache = publication.cache.surfaceCache || publication.cache;
    terrainTextureCache = publication.cache.terrain;
    worldTerrainScene = publication.scene;
    playerAnimationTextureCache = publication.resources.cache;
    playerAnimationAtlas = publication.resources.atlas;
    worldProjectionDiagnostic = null;
  },
  observers: [
    () => observePlayerAnimationTextureCache(),
    () => observePlayerAnimationAtlasState(),
    () => observeTerrainTextureCache({ refreshProjection: false }),
    () => observeStaticArtTextureCache({ refreshProjection: false }),
    () => observeWorldTerrainScene({ primeResources: false }),
    (publication) => {
      window.openUoWorldProjectionDiagnostic = null;
      worldFrameDiagnosticDataset.worldProjectionFrameViewport =
        `${publication.frame.viewportWidth}x${publication.frame.viewportHeight}`;
      worldFrameDiagnosticDataset.worldProjectionFrameCounts = `${publication.frame.commandCount}:${publication.frame.pickEntryCount}:${publication.frame.commandCapacity}:${publication.frame.pickCapacity}`;
      worldFrameDiagnosticDataset.worldProjectionCamera = publication.scene.camera
        ? `${publication.scene.camera.x},${publication.scene.camera.y},${publication.scene.camera.z}`
        : "none";
      const terrainCommands = publication.frame.commands.filter((command) => command.kind === "terrain");
      if (terrainCommands.length > 0) {
        const left = Math.min(...terrainCommands.map((command) => command.hitBounds.left));
        const top = Math.min(...terrainCommands.map((command) => command.hitBounds.top));
        const right = Math.max(...terrainCommands.map(
          (command) => command.hitBounds.left + command.hitBounds.width,
        ));
        const bottom = Math.max(...terrainCommands.map(
          (command) => command.hitBounds.top + command.hitBounds.height,
        ));
        worldFrameDiagnosticDataset.worldProjectionTerrainBounds = `${left},${top},${right},${bottom}`;
        const worldXs = terrainCommands.map((command) => command.worldX);
        const worldYs = terrainCommands.map((command) => command.worldY);
        worldFrameDiagnosticDataset.worldProjectionTerrainWorldBounds = [
          Math.min(...worldXs),
          Math.min(...worldYs),
          Math.max(...worldXs),
          Math.max(...worldYs),
        ].join(",");
      }
      const diagnosticSummary = new Map();
      for (const diagnostic of publication.frame.diagnostics) {
        const key = `${diagnostic.code}:${diagnostic.assetKind || "none"}`;
        diagnosticSummary.set(key, (diagnosticSummary.get(key) || 0) + 1);
      }
      worldFrameDiagnosticDataset.worldProjectionDiagnosticSummary = diagnosticSummary.size > 0
        ? [...diagnosticSummary.entries()].map(([key, count]) => `${key}=${count}`).join(",")
        : "none";
      worldFrameDiagnosticDataset.worldProjectionMissingLandMetadataCount = String(
        publication.frame.diagnostics.filter(
          (diagnostic) => diagnostic.code === 3 && diagnostic.assetKind === "land-art",
        ).length,
      );
      setWorldPlayerRenderState(worldProjectionStatusFromFrame(
        publication.frame,
        worldSessionInfo?.player?.serial,
        "rust-frame-plan",
      ));
      scheduleWorldRenderFrame();
      worldPointerOverlayRefreshPending = true;
    },
  ],
  onDiagnostic(diagnostic) {
    worldProjectionDiagnostic = diagnostic;
    window.openUoWorldProjectionDiagnostic = diagnostic;
    console.warn("OpenUO committed world publication observer failed", diagnostic);
  },
});
const worldEffectResourcePublicationHost = createWorldEffectResourcePublicationHost({
  commitLandingFrame(publication, commit) {
    const next = commitLandingMapTextures(worldRendererContext, worldRendererTerrainResources, publication, commit);
    window.openUoTerrainAtlas = terrainAtlas = next.terrain;
    window.openUoStaticArtAtlas = staticArtAtlas = next.statics;
    return next.frame;
  },
  requestFrame: callback => window.requestAnimationFrame(callback),
  cancelFrame: handle => window.cancelAnimationFrame(handle),
  hasFrameConsumer: () => worldRenderer.running && !worldViewportSmokeHarnessActive && !worldGlContextRecovery?.isLost(),
  validateSource({ baseScene }) {
    if (!worldViewportSmokeHarnessActive && worldSessionInfo?.active) {
      validateWorldMapPublication(baseScene.mapGeneration, worldMapBlock, worldSessionInfo?.player, worldSessionInfo?.map?.facet, worldSessionInfo?.map?.revision);
    }
  },
  monotonicNow: worldFrameMonotonicNow,
  runtimeMonotonicNow: (runtime) => Number(runtime.client_runtime_monotonic_ms()),
  reuseCommittedCache: true,
  runtimeResourcesReady: ({ runtime, frameOptions: { viewportWidth, viewportHeight, camera }, monotonicMs }) =>
    worldMobileAnimationHost.currentResourcesReady(runtime, { monotonicMs, viewportWidth, viewportHeight, camera }, worldMobileAnimationHost.ticket(), true),
  residentHeldFrames: ({ runtime, frameOptions: { viewportWidth, viewportHeight, camera }, monotonicMs }) =>
    worldMobileAnimationHost.residentHeldFrames(runtime, { monotonicMs, viewportWidth, viewportHeight, camera }),
  async prepareRuntime({ runtime, frameOptions, monotonicMs }) {
    const startedAt = performance.now();
    const result = await primeWorldMobileAnimationRuntimeResources(
      runtime,
      frameOptions,
      monotonicMs,
    );
    const view = worldMobileAnimationHost.view();
    worldFrameDiagnosticDataset.worldProjectionAnimationRecordPrepareMs = String(
      Math.round(performance.now() - startedAt),
    );
    const elapsed = performance.now() - startedAt;
    worldProjectionTiming.animationPrepares += 1;
    worldProjectionTiming.animationPrepareMs += elapsed;
    worldProjectionTiming.animationPrepareMaxMs = Math.max(
      worldProjectionTiming.animationPrepareMaxMs,
      elapsed,
    );
    worldFrameDiagnosticDataset.worldProjectionAnimationRecordPayloads = String(
      view.recordPayloadCount,
    );
    return result;
  },
  async prepareCache(scene, cache, dependencies) {
    const startedAt = performance.now();
    worldFrameDiagnosticDataset.worldProjectionResourceStage = "preparing";
    const terrain = await buildTerrainTextureCacheState(
      scene,
      cache.terrain || terrainTextureCache,
      dependencies,
    );
    const staticArt = await buildStaticArtTextureCacheState(
      scene,
      cache.staticArt || cache,
      dependencies,
    );
    const damage = buildDamageOverheadTextureCacheState(
      scene,
      cache.damage || createEmptyDamageOverheadTextureCache(),
      dependencies,
    );
    const speech = await buildOverheadSpeechTextureCacheState(
      scene,
      cache.speech || createEmptyOverheadSpeechTextureCache(),
      dependencies,
    );
    // Source-only refresh retains light; staged validation still checks it.
    const lighting = scene.environmentFrame
      ? await worldLightWeatherHost.prepare(scene.environmentFrame)
      : cache.lighting || null;
    const textures = new Map(staticArt.textures);
    damage.textures.forEach((texture, key) => textures.set(key, texture));
    speech.textures.forEach((texture, key) => textures.set(key, texture));
    const cachedKeys = [...staticArt.cachedKeys, ...damage.cachedKeys, ...speech.cachedKeys];
    const surfaceCache = Object.freeze({
      ...staticArt,
      generation: Math.max(
        staticArt.generation,
        damage.generation,
        speech.generation,
      ),
      requestSignature: `${staticArt.requestSignature};damage:${damage.requestSignature};speech:${speech.requestSignature}`,
      requested: staticArt.requested + damage.requested + speech.requested,
      loaded: staticArt.loaded + damage.loaded + speech.loaded,
      textures,
      cachedKeys,
      staticArt,
      damage,
      speech,
    });
    const combined = Object.freeze({
      ...surfaceCache,
      generation: Math.max(surfaceCache.generation, lighting?.generation || 0),
      requestSignature: `${surfaceCache.requestSignature};light:${lighting?.identity || "none"}`,
      surfaceCache,
      lighting,
    });
    worldFrameDiagnosticDataset.worldProjectionResourceStage = [
      "prepared",
      terrain.requested,
      terrain.loaded,
      combined.requested,
      combined.loaded,
    ].join(":");
    worldFrameDiagnosticDataset.worldProjectionCachePrepareMs = String(
      Math.round(performance.now() - startedAt),
    );
    const elapsed = performance.now() - startedAt;
    worldProjectionTiming.cachePrepares += 1;
    worldProjectionTiming.cachePrepareMs += elapsed;
    worldProjectionTiming.cachePrepareMaxMs = Math.max(
      worldProjectionTiming.cachePrepareMaxMs,
      elapsed,
    );
    return Object.freeze({ ...combined, terrain });
  },
  prepareResidentCache(scene, cache, partial = false) {
    const art = restoreResidentWorldArt(scene, cache.terrain, cache.staticArt, partial);
    return art ? createWorldProjectionResourceCacheState({ ...cache, ...art }) : null;
  },
  prepareCandidateCache(scene, cache, _dependencies, residentOnly = false) {
    // Resident frames hold or omit actors whose animation is still loading.
    const missingAnimation = !residentOnly && firstBlockingWorldAnimationDiagnostic(
      scene.environmentFrame, worldSessionInfo?.player?.serial ?? null);
    if (missingAnimation) {
      throw new Error(
        `world mobile animation resources unavailable for 0x${Number(missingAnimation.serial).toString(16)}`,
      );
    }
    if (!scene.environmentFrame) {
      return cache;
    }
    const startedAt = performance.now();
    const withLighting = (lighting) => {
      const elapsed = performance.now() - startedAt;
      worldProjectionTiming.candidateCachePrepares += 1;
      worldProjectionTiming.candidateCachePrepareMs += elapsed;
      worldProjectionTiming.candidateCachePrepareMaxMs = Math.max(
        worldProjectionTiming.candidateCachePrepareMaxMs,
        elapsed,
      );
      const surfaceSignature = cache.surfaceCache?.requestSignature || cache.requestSignature || "";
      return Object.freeze({
        ...cache,
        generation: Math.max(cache.generation || 0, lighting.generation || 0),
        requestSignature: `${surfaceSignature};light:${lighting.identity}`,
        lighting,
      });
    };
    const resident = worldLightWeatherHost.prepareResident(scene.environmentFrame);
    if (!resident && residentOnly) throw new Error("retained light resources are unavailable");
    return resident ? withLighting(resident)
      : worldLightWeatherHost.prepare(scene.environmentFrame).then(withLighting);
  },
  buildCandidateScene(baseScene, frame, assetRequests, viewport) {
    if (!frame) {
      return {
        ...baseScene,
        ready: true,
        resourceRequests: assetRequests,
        environmentFrame: null,
        ...(viewport ? { viewport, viewportRevision: viewport.revision } : {}),
      };
    }
    const scene = worldProjectionSceneFromFrame(baseScene, frame, assetRequests);
    return viewport
      ? Object.freeze({ ...scene, viewport, viewportRevision: viewport.revision })
      : scene;
  },
  resolveAsset: (request, cache, residentOnly = false) => resolveWorldProjectionAsset(request, cache, cache.terrain, residentOnly),
  resolvePickSurface: (command, cache) => command.animation
    ? worldMobileAnimationHost.surfaceFor(command)
    : command.kind === "terrain"
      ? cache.terrain?.textures?.get(objectSpriteAssetMetadata(command).textureCacheKey)
      : cache.textures?.get(objectSpriteAssetMetadata(command).textureCacheKey)
      || cache.speech?.textures?.get(objectSpriteAssetMetadata(command).textureCacheKey),
  validatePreparedCache(scene, cache) {
    validateEffectSourceReadiness(scene, cache);
    const missingAnimation = firstBlockingWorldAnimationDiagnostic(
      scene.environmentFrame,
      worldSessionInfo?.player?.serial ?? null,
    );
    if (missingAnimation) {
      throw new Error(
        `world mobile animation resources unavailable for 0x${Number(missingAnimation.serial).toString(16)}`,
      );
    }
    const terrain = cache.terrain;
    if (!terrain || terrain.error || terrain.missingRequired?.length > 0) {
      throw new Error(terrain?.error || terrain?.status || "world terrain resources unavailable");
    }
    const missingTerrain = terrainTextureRequestsFromScene(scene)
      .filter((request) => !terrain.textures.has(request.key));
    if (missingTerrain.length > 0) {
      throw new Error(`world terrain surface unavailable: ${missingTerrain[0].key}`);
    }
    const missing = staticArtTextureRequestsFromScene(scene, staticGraphicArtId)
      .filter((request) => !cache.textures.has(request.key));
    if (missing.length > 0) {
      throw new Error(`world effect surface unavailable: ${missing[0].key}`);
    }
    const missingDamage = damageOverheadRequestsFromScene(scene)
      .filter((request) => !cache.damage?.textures?.has(request.key));
    if (missingDamage.length > 0) {
      throw new Error(`world damage surface unavailable: ${missingDamage[0].key}`);
    }
    const missingSpeech = overheadSpeechRequestsFromScene(scene)
      .filter((request) => !cache.speech?.textures?.has(request.key));
    if (missingSpeech.length > 0) {
      throw new Error(`world speech surface unavailable: ${missingSpeech[0].key}`);
    }
    if (
      scene.environmentFrame
      && (
        !cache.lighting?.ready
        || !cache.lighting.matchesFrame?.(scene.environmentFrame)
      )
    ) {
      throw new Error(
        cache.lighting?.diagnostic?.message || "world light compositor resources unavailable",
      );
    }
  },
  committedPublication: committedWorldPublication,
  onPendingTerrain: (pending) => {
    void decodeCurrentWorldMapBlock(pending).catch(failure => console.warn("OpenUO terrain neighborhood load failed", failure));
  },
  onDiagnostic: (diagnostic) => console.warn("OpenUO world publication:", diagnostic.code, diagnostic.message),
  onError: (error) => recordWorldProjectionFailure(error),
});
const worldEffectFrameDriver = createWorldEffectFrameDriver({
  getRuntime: () => ensurePreworldRuntime(),
  hasReadyPublication: () => worldEffectResourcePublicationHost.hasReady(),
  resumePublication: monotonicMs => worldEffectResourcePublicationHost.resume(monotonicMs),
  pollObjectPropertyTooltip: (monotonicMs) => {
    const receipt = clientRuntimeHost.dispatchWorldObjectPropertyTooltipPoll(monotonicMs);
    recordWorldTooltipMutation(receipt);
  },
  tickLocomotionInput: (monotonicMs) => worldLocomotionInputHost.tick(monotonicMs),
  publishFrame: (monotonicMs) => publishWorldEffectProjectionFrame(monotonicMs),
  presentMotion: (monotonicMs) => worldEffectResourcePublicationHost.metrics().active
    && publishWorldEffectProjectionFrame(monotonicMs, true),
  monotonicNow: () => Number(ensurePreworldRuntime().client_runtime_monotonic_ms()),
  cancelPublication: () => worldEffectResourcePublicationHost.invalidate(),
  onError: (error) => recordWorldProjectionFailure(error),
});
const worldDesktopHost = createWorldDesktopHost({
  storage: window.localStorage, shardKey: () => selectedProductShard?.id || "openuo.online", onDiagnostic: message => setError(message),
  inputTarget: elements.worldCanvas.parentElement,
  worldCanvas: elements.worldCanvas,
  window,
  getRuntime: () => ensurePreworldRuntime(),
  // Legacy synthetic viewport fixtures supply their own complete canvas.
  // Real logins (including live runners) always use the window owner.
  enabled: worldViewportSmokeEnabled() ? () => false : () => loginScreen === LOGIN_SCREENS.WORLD,
  active: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(),
  devicePixelRatio: () => worldViewportDevicePixelRatio(),
  desktopSize: () => ({ width: window.innerWidth, height: window.innerHeight }), uiScale: () => (ensurePreworldRuntime()?.ui_scale_percent?.() ?? 100) / 100, worldZoom: () => (ensurePreworldRuntime()?.world_zoom_percent?.() ?? 100) / 100,
  foregroundHit: event => Boolean(worldGumpHost.hitFromEvent(event)?.result?.hit),
  onCapture: () => { stopAutoWalk("World window adjustment"); worldLocomotionInputHost.focus(false); },
  onRelease: () => worldLocomotionInputHost.focus(true),
  onChange: () => { worldViewportHost.schedule("world-window"); scheduleWorldGumpRender(); },
  onRepaint: () => scheduleWorldGumpRender(),
  onGeometry: geometry => { window.openUoWorldWindow = geometry; },
});
const worldViewportHost = createWorldViewportHost({
  measure: () => worldDesktopHost.measureWorld(),
  canvas: () => elements.worldCanvas,
  visualViewport: () => window.visualViewport,
  window: () => window,
  document: () => document,
  documentElement: () => document.documentElement,
  devicePixelRatio: () => worldViewportDevicePixelRatio(),
  requestFrame: (callback) => window.requestAnimationFrame(callback),
  suspendScheduledPublication: () => Boolean(worldViewportSmokeMonotonicNow),
  cancelFrame: (handle) => window.cancelAnimationFrame(handle),
  monotonicNow: worldFrameMonotonicNow,
  createResizeObserver: (callback) => (
    typeof ResizeObserver === "function" ? new ResizeObserver(callback) : null
  ),
  applyBacking: (viewport) => applyWorldViewportBacking(elements.worldCanvas, viewport),
  publish: ({ viewport, monotonicMs }) => publishWorldViewportProjectionFrame(viewport, monotonicMs),
  cancelPublication: () => worldEffectResourcePublicationHost.invalidate(),
  redrawLastGood: (committed) => {
    if (committed?.available) {
      applyWorldViewportBacking(elements.worldCanvas, committed);
    }
    scheduleWorldRenderFrame();
  },
  onCommit: (viewport) => {
    worldLocomotionInputHost.viewportCommitted(viewport);
    scheduleWorldGumpRender();
    window.openUoWorldViewport = viewport;
    if (elements.worldCanvas) {
      elements.worldCanvas.dataset.viewportRevision = String(viewport.revision);
      elements.worldCanvas.dataset.viewportLayoutRevision = String(
        viewport.layoutRevision ?? viewport.revision,
      );
      elements.worldCanvas.dataset.viewportSource = viewport.source;
      elements.worldCanvas.dataset.viewportDpr = String(viewport.devicePixelRatio);
      elements.worldCanvas.dataset.viewportLogical = `${viewport.logicalWidth}x${viewport.logicalHeight}`;
      elements.worldCanvas.dataset.viewportBacking = `${viewport.backingWidth}x${viewport.backingHeight}`;
    }
    prepareWorldRendererUploads();
    if (!worldViewportSmokeHarnessActive) {
      refreshWorldMapWindowForViewport();
    }
    scheduleWorldRenderFrame();
    signalWorldReadinessResourceChange("viewport-committed");
  },
  onDiagnostic: (diagnostic) => recordWorldViewportDiagnostic(diagnostic),
  onError: (error) => recordWorldProjectionFailure(error),
});
const worldPointerOverlayHost = createWorldPointerOverlayHost({
  inputSurface: event => worldPointerSnapshotFromEvent(event)
    ? { canvas: elements.worldCanvas, viewport: committedWorldViewportForInput(elements.worldCanvas) }
    : { canvas: elements.worldGumpCanvas, viewport: worldDesktopHost.current() },
  inputCanvas: () => elements.worldCanvas,
  overlayCanvas: () => elements.worldPointerCanvas,
  committedViewport: () => committedWorldViewportForInput(elements.worldCanvas),
  committedProjectionId: presentedWorldProjectionId,
  visualViewport: () => window.visualViewport,
  window: () => window,
  overWorld: (event) => Boolean(worldPointerSnapshotFromEvent(event)) && !worldDesktopHost.captured() && !worldDesktopHost.hit(event) && !worldGumpHost.hitFromEvent(event)?.result?.hit,
  runtimeHost: clientRuntimeHost,
  cursorForArt: (artId, hue) => worldOfficialCursors.get(`${artId}:${hue}`) || null,
  appearanceRevision: () => preworldRuntime?.world_cursor_appearance_revision?.(),
  createSurface: cursor => assetImageCanvas(cursor),
  applyCursor: cursor => {
    const css = cursor ? cursorCssValue(cursor) : "none";
    elements.worldCanvas.style.cursor = elements.worldCanvas.parentElement.style.cursor = css;
  },
  onCommit: ({ snapshot, plan, visiblePixels }) => {
    worldFrameDiagnosticDataset.worldPointerOverlay = "ready";
    worldFrameDiagnosticDataset.worldPointerProjection = snapshot.projectionId;
    worldFrameDiagnosticDataset.worldPointerViewportRevision = String(snapshot.viewportRevision);
    worldFrameDiagnosticDataset.worldPointerBacking = `${snapshot.x},${snapshot.y}`;
    worldFrameDiagnosticDataset.worldPointerCss = `${snapshot.cssX},${snapshot.cssY}`;
    worldFrameDiagnosticDataset.worldPointerRole = String(plan.role);
    worldFrameDiagnosticDataset.worldPointerArtId = `0x${Number(plan.artId).toString(16)}`;
    worldFrameDiagnosticDataset.worldPointerHotspotError = "0";
    worldFrameDiagnosticDataset.worldPointerOverlayPixelCount = String(visiblePixels);
    delete document.body.dataset.worldPointerDiagnostic;
  },
  onReset: () => {
    elements.worldCanvas.style.cursor = elements.worldCanvas.parentElement.style.cursor = "";
    delete document.body.dataset.worldPointerOverlay;
    delete document.body.dataset.worldPointerOverlayPixelCount;
  },
});
const worldChatInputHost = createWorldChatInputHost({
  document,
  keyboardTarget: window,
  monotonicNow: worldFrameMonotonicNow,
  runtimeHost: clientRuntimeHost,
  anchorElement: () => elements.worldCanvas,
  getWorldWindow: () => {
    const geometry = worldDesktopHost.geometry?.();
    if (!geometry || geometry.length < 4 || !(geometry[2] > 0) || !(geometry[3] > 0)) {
      return null;
    }
    return { x: geometry[0], y: geometry[1], width: geometry[2], height: geometry[3] };
  },
  onCaret: () => scheduleWorldGumpRender(),
  getWasm: () => wasmApi,
  getHueBytes: () => loginHueBytes,
  loadUnicodeFont: (fileName) => browserAssetStore.readFile(fileName, MAX_LOCAL_UOP_BYTES),
  onFontReady: () => scheduleWorldGumpRender(),
  enabled: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(),
  keyboardBlocked: () => clientRuntimeView?.worldGumpModal === true
    || Boolean(clientRuntimeView?.worldItemDrag?.amountPrompt),
  pointerBlocked: event => worldGumpHost.ownsInputEvent(event) || worldDesktopHost.captured(),
  onCommit: (view) => {
    if (!view) {
      delete document.body.dataset.worldChatActive;
      delete document.body.dataset.worldChatDraft;
      return;
    }
    document.body.dataset.worldChatActive = view.active ? "1" : "0";
    document.body.dataset.worldChatMode = String(view.mode || "default");
    document.body.dataset.worldChatDraft = String(view.draft || "");
    scheduleWorldGumpRender();
  },
});
const worldKeyboardShortcutHost = createWorldKeyboardShortcutHost({
  keyboardTarget: window, runtimeHost: clientRuntimeHost, monotonicNow: worldFrameMonotonicNow, pointerSnapshot: worldPointerSnapshotFromEvent, isGamePointer: event => [elements.worldCanvas, elements.worldGumpCanvas].includes(event.target), pointerHit: event => worldGumpHost.hitFromEvent(event)?.result?.hit,
  enabled: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(),
  foreignInput: event => worldChatInputHost.isForeignInput(event),
  onCommit: () => { worldChatInputHost.refresh(); scheduleWorldGumpRender(); scheduleWorldRenderFrame(); },
  onError: error => { document.body.dataset.worldKeyboardShortcutDiagnostic = errorMessage(error); },
});
const worldCombatInputHost = createWorldCombatInputHost({
  keyboardTarget: window, document, runtimeHost: clientRuntimeHost,
  monotonicNow: worldFrameMonotonicNow,
  enabled: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(),
  foreignInput: event => worldChatInputHost.isForeignInput(event),
  onCommit: () => { scheduleWorldGumpRender(); scheduleWorldRenderFrame(); },
  onError: error => { document.body.dataset.worldCombatInputDiagnostic = errorMessage(error); },
});
const worldLocomotionInputHost = createWorldLocomotionInputHost({
  pointerSnapshot: worldPointerSnapshotFromEvent,
  sampleHeldPointer: event => sampleHeldWorldPointer({ canvas: elements.worldCanvas,
    viewport: worldViewportHost.current(), projectionId: worldProjectionFrame?.projectionId, event }),
  committedProjectionId: () => worldProjectionFrame?.projectionId,
  overWorld: (event) => Boolean(worldPointerSnapshotFromEvent(event)) && !worldDesktopHost.captured() && !worldDesktopHost.hit(event) && !worldGumpHost.hitFromEvent(event)?.result?.hit,
  hostTextFocused: (event) => worldChatInputHost.isTextFocused(event),
  monotonicNow: worldFrameMonotonicNow,
  runtimeHost: clientRuntimeHost,
  onCommit: (view, _receipt, eventKind) => {
    setMovementHostState(movementHostStateFromLocomotion(
      view, movementHostState, movementDirectionLabel, createEmptyMovementPrediction));
    publishWorldLocomotionInputDiagnostics(document.body.dataset, view, eventKind);
    if (view.active) scheduleWorldRenderFrame();
  },
  onReset: () => clearWorldLocomotionInputDiagnostics(document.body.dataset),
});
let replayingWorldPresentedInput = false;
const worldPresentedInputHost = createWorldPresentedInputHost({
  presented: () => Boolean(presentedWorldProjectionId()), independentlyPresented: event => worldGumpHost.ownsInputEvent(event),
  identity: () => {
    const viewport = elements.worldCanvas ? committedWorldViewportForInput(elements.worldCanvas) : null;
    return loginScreen === LOGIN_SCREENS.WORLD && viewport && worldRuntimeReady()
      ? `${worldMobileAnimationHost.ticket()}:${worldSessionInfo?.player?.serial}:${viewport.layoutRevision ?? viewport.revision}:${viewport.backingWidth}x${viewport.backingHeight}`
      : null;
  },
  monotonicNow: () => performance.now(),
  dispatch(snapshot) {
    const EventType = snapshot.type === "pointerdown" ? PointerEvent : MouseEvent;
    replayingWorldPresentedInput = true;
    try {
      elements.worldCanvas.dispatchEvent(new EventType(snapshot.type, {
        ...snapshot, bubbles: true, cancelable: true, view: window,
      }));
    } finally {
      replayingWorldPresentedInput = false;
    }
  },
  onOutcome(outcome, counts) {
    window.openUoWorldPresentedInput = Object.freeze({ ...outcome, counts });
    worldFrameDiagnosticDataset.worldPresentedInputOutcome = `${outcome.kind}:${outcome.reason}`;
    worldFrameDiagnosticDataset.worldPresentedInputPending = String(outcome.pending);
  },
});
for (const type of ["pointerdown", "click", "dblclick", "contextmenu"]) {
  window.addEventListener(type, event => {
    if (replayingWorldPresentedInput || event.target !== elements.worldCanvas) return;
    const outcome = worldPresentedInputHost.offer(event);
    if (outcome.kind === "ready") return;
    event.preventDefault();
    event.stopImmediatePropagation();
  }, true);
}
window.addEventListener("pointerup", event => worldPresentedInputHost.release(event), true);
window.addEventListener("pointermove", event => {
  worldObjectHoverHost.remember(event);
  worldPresentedInputHost.pointerMove(event);
}, true);
window.addEventListener("pointercancel", () => worldPresentedInputHost.cancel("pointer-cancelled"), true);
window.addEventListener("blur", () => worldPresentedInputHost.cancel("blur"));
const loginPointerOverlayHost = createWorldPointerOverlayHost({
  inputCanvas: () => elements.canvas,
  overlayCanvas: () => elements.worldPointerCanvas,
  drawOverlay: false,
  committedViewport: () => {
    const generation = Number(
      clientRuntimeView?.productSceneReadiness?.accountLogin?.generation || 0,
    );
    if (!loginGumpRuntimeActive() || !elements.canvas || !Number.isSafeInteger(generation) || generation <= 0) {
      return null;
    }
    return {
      available: true,
      backingWidth: elements.canvas.width,
      backingHeight: elements.canvas.height,
      revision: generation,
    };
  },
  committedProjectionId: () => String(
    clientRuntimeView?.productSceneReadiness?.accountLogin?.generation || 0,
  ),
  visualViewport: () => window.visualViewport,
  window: () => window,
  runtimeHost: {
    dispatchWorldPointer(kind, surfaceId, revision, width, height, pointerId, x, y) {
      if (kind === "leave") {
        return { plan: null };
      }
      const runtime = ensurePreworldRuntime();
      if (!runtime?.preworld_pointer_plan_json) {
        throw new Error("Rust preworld cursor plan is unavailable");
      }
      const hoveredControl = loginGumpRuntime.controls.find(
        (control) => control.id === loginGumpRuntime.hoveredControlId,
      );
      const hoveredIdentity = hoveredControl?.type === "textEntry"
        ? hoveredControl.textEntry
        : hoveredControl?.id || "";
      return {
        plan: JSON.parse(runtime.preworld_pointer_plan_json(
          hoveredIdentity,
          surfaceId,
          String(revision),
          width,
          height,
          pointerId,
          x,
          y,
        )),
      };
    },
  },
  cursorForArt: (artId) => [...loginOfficialCursors.values()]
    .find((cursor) => Number(cursor.graphicId) === Number(artId)) || null,
  createSurface: (cursor) => assetImageCanvas({
    width: cursor.width,
    height: cursor.height,
    pixels: cursor.pixels,
  }),
  onCommit: ({ snapshot, plan, visiblePixels }) => {
    const presented = updateLoginRuntimeCursor() || plan;
    elements.canvas.style.cursor = "";
    worldFrameDiagnosticDataset.loginPointerPresentation = "native-css";
    worldFrameDiagnosticDataset.loginPointerRole = String(presented.role);
    worldFrameDiagnosticDataset.loginPointerArtId = `0x${Number(presented.artId).toString(16)}`;
    worldFrameDiagnosticDataset.loginPointerHotspot = `${snapshot.x},${snapshot.y}`;
    worldFrameDiagnosticDataset.loginPointerPixelCount = String(visiblePixels);
    delete document.body.dataset.loginPointerDiagnostic;
  },
  onReset: () => {
    elements.canvas.style.cursor = "";
    const normalCursor = loginOfficialCursors.get("normal");
    if (normalCursor) applyOfficialCursor(normalCursor, "normal");
    delete document.body.dataset.loginPointerPresentation;
    delete document.body.dataset.loginPointerRole;
    delete document.body.dataset.loginPointerArtId;
    delete document.body.dataset.loginPointerHotspot;
    delete document.body.dataset.loginPointerPixelCount;
  },
});
const loginPointerMoveFrameHost = createLatestPointerMoveHost({
  dispatch: (event) => processLoginGumpPointerMove(event),
});
const worldCursorMoveFrameHost = createLatestPointerMoveHost({
  dispatch: (event) => updateWorldCursorFromPointerEvent(event),
});
const worldPointerMoveFrameHost = createLatestPointerMoveHost({
  dispatch: (event) => processWorldCanvasPointerMove(event),
});
window.openUoPointerPerformance = Object.freeze({
  snapshot: () => Object.freeze({
    loginQueue: loginPointerMoveFrameHost.metrics(),
    loginOverlay: loginPointerOverlayHost.metrics(),
    loginTextEntry: preworldTextEntryHost.cacheMetrics(),
    loginResizePic: Object.freeze({
      capacity: LOGIN_RESIZE_PIC_SURFACE_CACHE_CAPACITY,
      size: loginResizePicSurfaceCache.size,
    }),
    worldQueue: worldPointerMoveFrameHost.metrics(),
    worldOverlay: worldPointerOverlayHost.metrics(),
  }),
});
window.openUoPlayableSoakSnapshot = () => {
  const gumps = worldGumpHost?.cacheStats?.() || {};
  const publication = worldRendererTerrainResources?.framePublication || {};
  const targets = new Set([publication.active, publication.candidate, publication.spare].filter(Boolean));
  const wasmMemoryBytes = Number(wasmApi?.open_uo_wasm_memory?.()?.buffer?.byteLength || 0);
  const runtime = preworldRuntime;
  return Object.freeze({
    wasmMemoryBytes,
    wasmMemoryPages: Math.ceil(wasmMemoryBytes / 65_536),
    diagnostics: clientDiagnosticMeasurements.snapshot(),
    renderTiming: Object.freeze({ ...worldRenderTiming }),
    projectionTiming: Object.freeze({ ...worldProjectionTiming }),
    frameDriver: worldEffectFrameDriver.metrics(),
    resourcePublication: worldEffectResourcePublicationHost.metrics(),
    mobileAnimation: worldMobileAnimationHost.view(),
    frameDiagnostics: worldFrameDiagnosticDatasetHost.metrics(),
    pointer: Object.freeze({
      queue: worldPointerMoveFrameHost.metrics(),
      overlay: worldPointerOverlayHost.metrics(),
    }),
    active: Object.freeze({
      effects: Boolean(runtime?.world_effects_active?.()),
      damage: Boolean(runtime?.world_damage_overheads_active?.()),
      speech: Boolean(runtime?.world_overhead_speech_active?.()),
      tooltip: Boolean(runtime?.world_object_property_tooltip_active?.()),
      locomotion: Boolean(runtime?.world_locomotion_active?.()),
      locomotionInput: Boolean(runtime?.world_locomotion_input_active?.()),
    }),
    worldFrame: worldFrameSoakSnapshot(worldProjectionFrame, worldSessionInfo?.player),
    gumps: Object.freeze({
      surfaces: Number(gumps.surfaceEntries || 0),
      surfaceBytes: Number(gumps.surfaceBytes || 0),
      negativeSurfaces: Number(gumps.negativeEntries || 0), minimap: gumps.minimap,
      generation: Number(gumps.committedGeneration || 0),
    }),
    resources: Object.freeze({
      terrainTextures: terrainTextureCache?.textures?.size || 0,
      staticTextures: worldProjectionResourceCache.staticArt?.textures?.size || 0,
      damageTextures: worldProjectionResourceCache.damage?.textures?.size || 0,
      speechTextures: worldProjectionResourceCache.speech?.textures?.size || 0,
      combinedSurfaceTextures: staticArtTextureCache?.textures?.size || 0,
      effectSources: staticArtTextureCache?.effectSources?.size || 0,
      animationTextures: playerAnimationTextureCache?.textures?.size || 0,
      animationAtlasEntries: playerAnimationAtlas?.entries?.size || 0,
      animationCurrentSurfaceRequests: worldMobileAnimationHost.currentSurfaceRequests().length,
      animationCacheRequestedKeyCount: playerAnimationTextureCache?.requestedKeys?.length || 0,
      animationCacheResidentKeyCount: playerAnimationTextureCache?.residentKeys?.length || 0,
      animationAtlasResidentKeyCount: playerAnimationAtlas?.residentKeys?.length || 0,
      animationCacheRequestSignature: playerAnimationTextureCache?.requestSignature || "",
      animationCacheResidentSignature: playerAnimationTextureCache?.residentSignature || "",
      animationAtlasResidentSignature: playerAnimationAtlas?.residentSignature || "",
      frameTargets: targets.size,
      framePublicationGeneration: Number(publication.committedGeneration || 0),
    }),
  });
};
const worldObjectInteractionHost = createWorldObjectInteractionHost({
  runtimeHost: clientRuntimeHost,
  pointFromEvent: (event) => worldGumpHost.pointFromEvent(event),
});
const worldServerPopupHost = createWorldServerPopupHost({
  runtimeHost: clientRuntimeHost,
  pointFromEvent: (event) => worldGumpHost.pointFromEvent(event),
});
const worldSkillsHost = createWorldSkillsHost({
  getRuntime: () => ensurePreworldRuntime(),
  runtimeHost: clientRuntimeHost,
  readFile: (fileName, maxBytes) => {
    const fixture = worldViewportSmokeAssetFiles?.get(fileName);
    return fixture
      ? Promise.resolve(fixture)
      : browserAssetStore.readFile(fileName, maxBytes);
  },
  onMutation: () => scheduleWorldGumpRender(),
  onDiagnostic: (diagnostic) => {
    document.body.dataset.worldSkillsDiagnostic = String(
      diagnostic?.code || "world-skills-diagnostic",
    );
  },
});
const worldObjectHandleHost = createWorldObjectHandleHost({
  runtimeHost: clientRuntimeHost,
  keyboardTarget: window,
  isWorldActive: () => loginScreen === LOGIN_SCREENS.WORLD,
  pointFromEvent: worldLogicalPointFromPointerEvent,
  onMutation: () => requestWorldObjectHandlePublication(),
  onError: (error) => setError(errorMessage(error)),
});
const worldTopBarHost = createWorldTopBarHost({
  runtimeHost: clientRuntimeHost,
  onMutation: () => scheduleWorldGumpRender(),
});
const worldTooltipOverlay = createWorldTooltipOverlay(elements.worldCanvas.parentElement);
const worldObjectPropertyTooltipHost = createWorldObjectPropertyTooltipHost({
  runtimeHost: clientRuntimeHost,
  pointFromEvent: worldLogicalPointFromPointerEvent,
  onMutation: (receipt) => {
    recordWorldTooltipMutation(receipt);
    requestWorldObjectHandlePublication();
  },
  onError: (error) => {
    document.body.dataset.worldTooltipRuntimeError = errorMessage(error);
    setError(errorMessage(error));
  },
});
const worldScreenMessagesHost = createWorldScreenMessagesHost({
  enabled: () => loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady(), now: worldFrameMonotonicNow,
  getRuntime: () => ensurePreworldRuntime(), getHues: () => loginHueBytes,
  repaint: scheduleWorldGumpRender, diagnostic: message => { document.body.dataset.worldScreenMessageError = message; },
});
let worldItemDragHost = null;
const worldGumpHost = createWorldGumpHost({
  minimap: { worldMap: worldMapUopLoader, getApi: () => wasmApi, getStore: () => browserAssetStore, decodeGumpAssets: requests => officialRuntimeAssets.decodeGumpAssets(requests) },
  onCommittedHover: () => worldObjectHoverHost.refresh(),
  onPropertyPointer: (hit, generation, point) => worldRuntimeReady()
    ? worldObjectPropertyTooltipHost.windowPointerMove(hit, generation, point) : undefined,
  getRuntime: () => ensurePreworldRuntime(),
  runtimeHost: clientRuntimeHost,
  canvas: elements.worldGumpCanvas,
  inputTarget: elements.worldCanvas.parentElement,
  inputSurface: () => worldDesktopHost.current() ? elements.worldGumpCanvas : elements.worldCanvas,
  getCommittedInputSurface: () => worldDesktopHost.current() || committedWorldViewportForInput(elements.worldCanvas),
  keyboardTarget: window, getRuntimeView: () => clientRuntimeView,
  assets: {
    decodeGumpAssets: (requests) => worldViewportSmokeGumpAssets
      ? Promise.resolve(worldViewportSmokeGumpAssets(requests))
      : officialRuntimeAssets.decodeGumpAssets(requests),
    decodeStaticArtAssets: (requests) => worldViewportSmokeStaticArtAssets
      ? Promise.resolve(worldViewportSmokeStaticArtAssets(requests))
      : officialRuntimeAssets.decodeStaticArtAssets(requests),
    readFile: (fileName) => {
      const fixture = worldViewportSmokeAssetFiles?.get(fileName);
      return fixture
        ? Promise.resolve(fixture)
        : browserAssetStore.readFile(fileName, MAX_LOCAL_UOP_BYTES);
    },
  },
  ensureWorldTileData: () => ensureWorldTileDataBytes(), ensureSkillsAssets: () => worldSkillsHost.ensure(),
  getFontBytes: () => loginFontBytes,
  getHueBytes: () => loginHueBytes,
  renderUnicodeText: renderWorldGumpUnicodeText,
  renderItemLabel: renderWorldGumpUnicodeText,
  createAssetSurface: assetImageCanvas,
  drawOfficialGumpSurface: createWorldGumpSurfacePainter({
    getHueBytes: () => loginHueBytes, applyHue: applyAnimationHue, createSurface: assetImageCanvas,
  }),
  drawOfficialText: drawUoFontTextOfficialOnly,
  extraAssetRequests: () => {
    const held = worldItemDragHost?.assetRequests?.() || { gumps: [], arts: [] };
    return { ...held, gumps: [...held.gumps, ...worldDesktopHost.assetRequests().gumps] };
  },
  drawUnderlay: (context, surfaceFor) => {
    const desktop = worldDesktopHost.draw(context, surfaceFor);
    const messages = worldScreenMessagesHost.paint(context);
    const chat = worldChatInputHost.paint?.(context) === true;
    return desktop || messages || chat;
  },
  drawOverlay: (context, surfaceFor) => {
    return worldItemDragHost?.draw?.(context, surfaceFor) === true;
  },
  onDiagnostic: (diagnostic) => {
    document.body.dataset.worldGumpDiagnostic = String(diagnostic?.code || "world-gump-diagnostic");
    setError(diagnostic?.message || "World gump asset diagnostic");
  },
  onError: (error) => {
    document.body.dataset.worldGumpError = errorMessage(error);
    setError(errorMessage(error));
  },
});
const clientDiagnosticPresentation = createClientDiagnosticPresentation({
  getRuntime: () => preworldRuntime, isWorld: () => loginScreen === LOGIN_SCREENS.WORLD && document.visibilityState === "visible",
  measurements: clientDiagnosticMeasurements, ping: worldPingHost,
  readiness: () => clientRuntimeView?.productSceneReadiness?.world,
  render: () => worldGumpHost.render(), onError: error => setError(errorMessage(error)),
  setTimeout: (fn, ms) => window.setTimeout(fn, ms), clearTimeout: id => window.clearTimeout(id),
});
window.addEventListener("pagehide", () => clientDiagnosticPresentation.stop());
window.addEventListener("pageshow", () => clientDiagnosticPresentation.sync());
document.addEventListener("visibilitychange", () => clientDiagnosticPresentation.sync());
let worldGumpRenderScheduled = false;
function scheduleWorldGumpRender() {
  if (worldGumpRenderScheduled) {
    return;
  }
  worldGumpRenderScheduled = true;
  window.requestAnimationFrame(() => {
    worldGumpRenderScheduled = false;
    if (loginScreen === LOGIN_SCREENS.WORLD && worldRuntimeReady()) {
      void worldGumpHost.render();
    }
  });
}

worldItemDragHost = createWorldItemDragHost({
  inputTarget: elements.worldCanvas.parentElement,
  keyboardTarget: window,
  runtimeHost: clientRuntimeHost,
  getRuntimeView: () => clientRuntimeView,
  onMutation: scheduleWorldGumpRender,
  gumpHost: worldGumpHost,
  handleHost: worldObjectHandleHost,
  pickWorld: useObjectHitTestFromPointerEvent,
  pointFromEvent: worldLogicalPointFromPointerEvent,
  onPointerEvent: (kind, event) => {
    if (kind === "cancel") {
      clearWorldCursorState(event);
    } else {
      updateWorldCursorFromPointerEvent(event);
    }
  },
  drawHeldSurface: drawHeldItemOfficialSurface,
  drawOfficialText: drawUoFontTextOfficialOnly,
  onDiagnostic: (diagnostic) => setError(diagnostic?.message || "Held item diagnostic"),
  onError: (error) => {
    document.body.dataset.worldItemDragError = errorMessage(error);
    setError(errorMessage(error));
  },
});
worldKeyboardShortcutHost.bind();
worldItemDragHost.bind();
worldObjectHandleHost.bind();
worldGumpHost.bind();
worldDesktopHost.bind();

function drawHeldItemOfficialSurface(context, surface, plan) {
  const hue = Number(plan?.hue) || 0;
  if (hue <= 0) {
    context.drawImage(surface, plan.x, plan.y);
    return true;
  }
  if (!loginHueBytes || typeof surface.getContext !== "function") {
    return false;
  }
  const source = surface.getContext("2d", { willReadFrequently: true });
  if (!source) {
    return false;
  }
  const image = source.getImageData(0, 0, surface.width, surface.height);
  const hued = applyAnimationHue(image.data, hue, loginHueBytes, {
    partialHue: Boolean(plan.partialHue),
  });
  const rendered = assetImageCanvas({ width: surface.width, height: surface.height, pixels: hued });
  context.drawImage(rendered, plan.x, plan.y);
  return true;
}

window.openUoLoginRecoveryPolicy = loginRecoveryPolicy;
window.openUoLoginGumps = loginOfficialGumps;
window.openUoLoginGumpRuntime = loginGumpRuntime;
window.openUoLoginFonts = loginFontState;
window.openUoLoginCursors = loginOfficialCursors;
window.openUoWorldCursors = worldOfficialCursors;
window.openUoCharacterCreationView = characterCreationView;
window.openUoPreworldRuntime = preworldRuntime;
window.openUoPreworldRuntimeView = preworldRuntimeView;
window.openUoClientRuntimeView = clientRuntimeView;
window.openUoLoginCommandState = loginCommandState;
window.openUoLoginAudio = loginAudioRuntime;
window.openUoLocalAssets = localAssetInventory;
window.openUoBrowserAssetStore = browserAssetStore;
window.openUoBrowserAssetBootstrap = browserAssetBootstrap;
window.openUoClientVersion = clientVersionState;
window.openUoShards = productShards;
window.openUoServerListOptions = serverListOptions;
window.openUoWorldSessionView = worldSessionInfo;
window.openUoWorldState = worldStateMirror;
window.openUoWorldMap = worldMapBootstrap;
window.openUoWorldMapBlock = worldMapBlock;
window.openUoTerrainScene = worldTerrainScene;
window.openUoTerrainTextureCache = terrainTextureCache;
window.openUoTerrainAtlas = terrainAtlas;
window.openUoStaticArtTextureCache = staticArtTextureCache;
window.openUoStaticArtAtlas = staticArtAtlas;
window.openUoPlayerAnimationTextureCache = playerAnimationTextureCache;
window.openUoPlayerAnimationAtlas = playerAnimationAtlas;
window.openUoWorldResourcePreload = worldResourcePreload;
window.openUoWorldMultiComponentCache = worldMultiComponentCache;
window.openUoWorldEffectState = Object.freeze({ authority: "rust-world-frame" });
window.openUoMovementState = movementState;
window.openUoMovementInputState = movementHostState;
window.openUoAutoWalkState = movementHostState.autoWalk;
window.openUoMovementTargetPreview = movementTargetPreview;
window.openUoWorldPingState = worldPingState;
window.openUoWorldCursor = null;
window.openUoWorldPlayerRender = worldPlayerRenderState;
window.openUoUseObjectState = useObjectState;
window.openUoContainerState = containerState;
window.openUoWorldSkillsHost = worldSkillsHost;
window.openUoRenderer = worldRenderer;

function setText(element, value) {
  const text = String(value ?? "");
  if (element && element.textContent !== text) {
    element.textContent = text;
  }

  mirrorProductStatus(element, text);
}

function mirrorProductStatus(element, value) {
  if (element === elements.assetState && elements.productAssetState) {
    if (elements.productAssetState.textContent !== value) elements.productAssetState.textContent = value;
  } else if (element === elements.networkState && elements.productNetworkState) {
    if (elements.productNetworkState.textContent !== value) elements.productNetworkState.textContent = value;
  } else if (element === elements.loginState && elements.productLoginState) {
    if (elements.productLoginState.textContent !== value) elements.productLoginState.textContent = value;
  } else if (element === elements.errorState && elements.productErrorState) {
    if (elements.productErrorState.textContent !== (value || "None")) elements.productErrorState.textContent = value || "None";
  }
}

function devModeEnabled() {
  const params = new URLSearchParams(window.location.search);
  return DEV_MODE_VALUES.has((params.get("dev") || "").toLowerCase());
}

function worldViewportSmokeEnabled() {
  const params = new URLSearchParams(window.location.search);
  return params.get("smoke") === "world";
}

function publishLiveEntryTrace(snapshot) {
  if (liveEntryObservabilityEnabled) {
    window.openUoLiveEntryTrace = snapshot;
  }
}

function liveEntryRuntimeView() {
  return Object.freeze({
    phase: clientRuntimeView?.phase || "",
    gameScene: clientRuntimeView?.gameScene || "",
    worldServerReady: clientRuntimeView?.worldServerReady === true,
    worldReady: clientRuntimeView?.worldReady === true,
    worldReadiness: clientRuntimeView?.productSceneReadiness?.world || null,
  });
}

function currentLiveEntrySlotOrdinal() {
  return characterSelectionView()?.selectedCharacter?.slot ?? null;
}

function applyShellMode() {
  devMode = devModeEnabled();
  document.body.classList.toggle("dev-mode", devMode);
  document.body.classList.toggle("product-mode", !devMode);
  elements.devPanel.hidden = !devMode;
  setText(elements.modeState, devMode ? "Visible via ?dev=1" : "Hidden");
  updateLoginScreenVisibility();
}

function setHidden(element, hidden) {
  if (element) {
    element.hidden = hidden;
  }
}

function setLoginScreen(screen, options = {}) {
  if (screen !== LOGIN_SCREENS.WORLD) {
    stopWorldPingLoop("left world screen");
  }
  if (screen !== loginScreen) {
    worldPresentedInputHost.cancel("scene-changed");
    worldPointerOverlayHost.reset();
    loginPointerOverlayHost.reset();
  }
  shardConnectionMonitor.setActive(screen === LOGIN_SCREENS.LAUNCHER);
  loginScreen = screen;
  document.body.dataset.loginScreen = screen;
  clientBuildMonitor?.sync();
  if (screen === LOGIN_SCREENS.CREDITS && loginGumpRuntime?.credits) {
    loginGumpRuntime.credits.startedAt = performance.now();
  }

  if (options.flowStep) {
    setLoginFlowStep(options.flowStep);
  }

  if (Object.prototype.hasOwnProperty.call(options, "cancelable")) {
    loadingCancelable = Boolean(options.cancelable);
  } else if (screen !== LOGIN_SCREENS.LOADING) {
    loadingCancelable = false;
  }

  if (options.loading) {
    setText(elements.loadingState, options.loading);
  }

  if (options.detail) {
    setText(elements.loadingDetail, options.detail);
  }

  renderAssetBootstrapProgress();
  updateLoginScreenVisibility();
  if (screen === LOGIN_SCREENS.LAUNCHER) {
    setLoginMusicAccountScreenShown(false);
  } else if (screen === LOGIN_SCREENS.ACCOUNT) {
    setLoginMusicAccountScreenShown(true);
  }
  updateLoginMusicVolume();
}

function setLoginFlowStep(step) {
  loginFlowStep = step;
  document.body.dataset.loginFlowStep = step;
}

function readPreworldRuntimeView(options = {}) {
  const runtime = ensurePreworldRuntime();
  if (!runtime?.preworld_view_json) {
    return preworldRuntimeView;
  }

  try {
    return cachePreworldRuntimeView(JSON.parse(runtime.preworld_view_json()), options);
  } catch (error) {
    setText(elements.loginState, `Preworld runtime view failed: ${errorMessage(error)}`);
    return preworldRuntimeView;
  }
}

function cachePreworldRuntimeView(view, options = {}) {
  if (!view || typeof view !== "object") {
    return preworldRuntimeView;
  }
  preworldRuntimeView = view;
  window.openUoPreworldRuntimeView = preworldRuntimeView;
  applyPreworldRuntimeViewCache(preworldRuntimeView);
  if (options.expose !== false) {
    exposeLoginCommandState();
  }
  return preworldRuntimeView;
}

function readClientRuntimeView() {
  const runtime = ensurePreworldRuntime();
  if (!runtime?.client_runtime_view_json) {
    return clientRuntimeView;
  }
  try {
    clientRuntimeView = JSON.parse(runtime.client_runtime_view_json());
    window.openUoClientRuntimeView = clientRuntimeView;
    exposeObjectPropertyCapability(clientRuntimeView);
    exposeProductLoadingFeedback(clientRuntimeView.productLoading);
    productLoadingFeedbackHost.sync();
    preworldKeepaliveHost.sync();
  } catch (error) {
    setText(elements.loginState, `Client runtime view failed: ${errorMessage(error)}`);
  }
  return clientRuntimeView;
}

function exposeObjectPropertyCapability(view) {
  document.body.dataset.worldTooltipOplEnabled =
    view?.objectPropertyListsEnabled === true ? "1" : "0";
  const tooltip = view?.objectPropertyTooltip || null;
  document.body.dataset.worldTooltipRuntimeState = [
    tooltip?.active ? "active" : "inactive",
    tooltip?.localizedTextReady ? "cliloc-ready" : "cliloc-missing",
    tooltip?.ownerSerial ?? "none",
    tooltip?.requestAttempts ?? 0,
    tooltip?.requestInFlight ? "in-flight" : "settled",
    tooltip?.revision ?? "none",
    tooltip?.listRevision ?? "none",
    tooltip?.listEntryCount ?? 0,
    tooltip?.firstClilocId ?? "none",
    tooltip?.surfaceId ?? "none",
    tooltip?.surfaceTextChars ?? 0,
  ].join(":");
  document.body.dataset.worldTooltipRuntimeProjection = String(
    tooltip?.projectionId ?? "none",
  );
  document.body.dataset.worldTooltipRuntimeDwell = String(
    tooltip?.dwellStartedAtMs ?? "none",
  );
  document.body.dataset.worldTooltipRuntimeNow = String(view?.monotonicMs ?? "none");
}

function productSceneMonotonicNow() {
  let runtimeMonotonicMs = 0;
  try {
    runtimeMonotonicMs = Number(preworldRuntime?.client_runtime_monotonic_ms?.() ?? 0);
  } catch {
    runtimeMonotonicMs = 0;
  }
  return Math.max(
    Math.trunc(performance.now()),
    Number.isFinite(runtimeMonotonicMs) ? Math.trunc(runtimeMonotonicMs) : 0,
    Number(clientRuntimeView?.monotonicMs || 0),
  );
}

function worldFrameMonotonicNow() {
  return Math.trunc(worldViewportSmokeMonotonicNow?.() ?? productSceneMonotonicNow());
}

function worldServerRuntimeReady() {
  return clientRuntimeView?.worldServerReady === true;
}

function worldRuntimeReady() {
  return clientRuntimeView?.worldReady === true;
}

function requestProductSceneReadiness(scene, reason) {
  return productSceneReadinessCoordinator.request(scene, reason);
}

function signalWorldReadinessResourceChange(reason) {
  // Late resource/viewport completions cannot restart an exhausted attempt.
  // A terminal failure waits for the explicit, generation-checked Retry action.
  if (!worldViewportSmokeReadinessDeferred && worldServerRuntimeReady() && !worldRuntimeReady()
    && clientRuntimeView?.productSceneReadiness?.world?.status !== "failed") {
    void requestProductSceneReadiness("world", reason);
  }
}

function invalidateProductSceneReadiness(scene) {
  productSceneReadinessHost.invalidate(scene);
  productSceneReadinessCoordinator.invalidate(scene);
}

async function recoverProductSceneReadiness(scene, action) {
  const readiness = clientRuntimeView?.productSceneReadiness?.[
    scene === "world" ? "world" : "accountLogin"
  ];
  if (readiness?.status !== "failed" || !readiness.generation) {
    return false;
  }
  try {
    const recovery = productSceneReadinessHost.recover(
      scene,
      readiness.generation,
      action,
    );
    if (action === "retry") {
      void productSceneReadinessCoordinator.resume(
        scene,
        "user-retry",
        recovery.generation,
      );
    } else if (action === "change-server") {
      productSceneReadinessCoordinator.invalidate("account-login");
      showProductShardLauncher({ refresh: false });
    }
    renderLoginGumpRuntime();
    return true;
  } catch (error) {
    console.warn("OpenUO scene readiness recovery failed", error);
    renderLoginGumpRuntime();
    return false;
  }
}

function reconnectClientRuntimeForSceneReadiness(reason) {
  invalidateProductSceneReadiness("account-login");
  invalidateProductSceneReadiness("world");
  clientRuntimeHost.reconnect();
  return requestProductSceneReadiness("account-login", reason);
}

function disconnectClientRuntimeForSceneReadiness() {
  invalidateProductSceneReadiness("account-login");
  invalidateProductSceneReadiness("world");
  return clientRuntimeHost.disconnect();
}

function applyClientRuntimeResult(result, reason = "runtime") {
  if (!result || typeof result !== "object") {
    return;
  }

  clientDiagnosticPresentation.sync();
  updateLoginMusicVolume();
  const wasWorldReady = worldRuntimeReady();
  const wasWorldServerReady = worldServerRuntimeReady();
  const wasWorldScreen = loginScreen === LOGIN_SCREENS.WORLD;
  const previousWorldGumpGeneration = clientRuntimeView?.worldGumpGeneration ?? null;
  // Incoming World packets mutate Rust facts, not the browser asset source. The
  // next publication validates those facts against the committed cache and
  // prepares only missing resources. Cancelling resource preparation for every
  // movement ACK can otherwise starve a continuously active World frame.
  if (result.runtimeView && typeof result.runtimeView === "object") {
    clientRuntimeView = result.runtimeView;
    worldObjectHoverHost.observeRuntime(clientRuntimeView);
    productLoadingFeedbackHost.sync();
    preworldKeepaliveHost.sync();
    exposeProductLoadingFeedback(clientRuntimeView.productLoading);
    exposeObjectPropertyCapability(clientRuntimeView);
    worldRuntimeBufferedBytes = Number(clientRuntimeView.bufferedNetworkBytes || 0);
    window.openUoClientRuntimeView = clientRuntimeView;
    setUseObjectState({
      ...useObjectState,
      runtimeView: clientRuntimeView.worldObjectInteraction || null,
      lastError: "",
    });
  }
  if (result.preworldView) {
    cachePreworldRuntimeView(result.preworldView, { expose: true });
  }
  if (result.worldView) {
    applyWorldSessionView(result.worldView, reason);
  }
  for (const packet of result.packets || []) {
    handleClientRuntimePacketReport(packet);
  }
  if (liveEntryObservability && !liveEntryPlaySubmissionInFlight) {
    publishLiveEntryTrace(liveEntryObservability.observeRuntime(liveEntryRuntimeView()));
  }

  if (worldRuntimeReady()) {
    if (liveEntryObservability?.view().active) {
      publishLiveEntryTrace(liveEntryObservability.finish("world-ready"));
    }
    characterActionInFlight = false;
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    if (!wasWorldReady || loginScreen !== LOGIN_SCREENS.WORLD) {
      void enterWorldShellWhenPrepared("Login complete");
    }
    if (shouldScheduleWorldGumpRender({
      reason,
      wasWorldReady,
      wasWorldScreen,
      previousGeneration: previousWorldGumpGeneration,
      currentGeneration: clientRuntimeView?.worldGumpGeneration ?? null,
    })) {
      scheduleWorldGumpRender();
    }
  } else if (worldServerRuntimeReady()) {
    const loading = currentProductLoadingPresentation();
    setLoginScreen(LOGIN_SCREENS.LOADING, {
      flowStep: LOGIN_FLOW_STEPS.ENTERING_WORLD,
      loading: loading?.publicLabel || "Entering Britannia...",
      detail: loading?.publicDetail || "Preparing the world...",
      cancelable: false,
    });
    if (!wasWorldServerReady) {
      void requestProductSceneReadiness("world", "server-ready");
    }
  } else if (preworldRuntimeView) {
    worldGumpHost.clearFrame();
    renderPreworldRuntimeView({ view: preworldRuntimeView, expose: false });
  } else {
    worldGumpHost.clearFrame();
  }
  updateWorldBufferStatus();
}

function applyPreworldRuntimeViewCache(view) {
  if (!view || typeof view !== "object") {
    return;
  }

  if (view.characterCreation) {
    applyCharacterCreationRuntimeView(view.characterCreation);
  }

  const accountEntries = view.account?.textEntries;
  if (accountEntries?.username?.focused) {
    loginGumpRuntime.focusedTextEntry = "account";
  } else if (accountEntries?.password?.focused) {
    loginGumpRuntime.focusedTextEntry = "password";
  }

  loginCommandState.selectedServerIndex = view.selectedServerIndex ?? null;
  if (view.selectedCharacter) {
    selectedCharacter = {
      slot: Number(view.selectedCharacter.slot),
      name: view.selectedCharacter.name || "",
    };
    loginCommandState.selectedCharacterSlot = selectedCharacter.slot;
    loginCommandState.selectedCharacterName = selectedCharacter.name;
  } else {
    selectedCharacter = null;
    loginCommandState.selectedCharacterSlot = null;
    loginCommandState.selectedCharacterName = "";
  }

  if (view.deleteCharacter) {
    characterDeleteConfirmation = {
      slot: Number(view.deleteCharacter.slot),
      name: view.deleteCharacter.name || selectedCharacter?.name || "",
    };
  } else {
    characterDeleteConfirmation = null;
  }
}

function preworldRuntimeScreenSpec(view) {
  const scene = view?.scene || "account-login";
  const loadingPresentation = currentProductLoadingPresentation();
  if (scene === "account-login" && clientRuntimeView?.gameScene === "loading") {
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: LOGIN_FLOW_STEPS.ACCOUNT,
      loading: loadingPresentation?.publicLabel || "Preparing Login",
      detail: loadingPresentation?.publicDetail || "Preparing the game interface...",
      cancelable: false,
    };
  }
  if (scene === "connecting") {
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: LOGIN_FLOW_STEPS.CONNECTING,
      loading: loadingPresentation?.publicLabel || "Connecting...",
      detail: loadingPresentation?.publicDetail || "Opening the connection...",
      cancelable: view.loadingCancelable === true,
    };
  }
  if (scene === "verifying-account") {
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: LOGIN_FLOW_STEPS.VERIFYING_ACCOUNT,
      loading: loadingPresentation?.publicLabel || "Verifying Account...",
      detail: loadingPresentation?.publicDetail || "Waiting for the server list...",
      cancelable: view.loadingCancelable === true,
    };
  }
  if (scene === "server-selection") {
    return { screen: LOGIN_SCREENS.SERVER_SELECT, flowStep: LOGIN_FLOW_STEPS.SERVER_SELECT };
  }
  if (scene === "logging-into-shard" || scene === "game-login") {
    const waitingForCharacters = view.relayAuthId !== null && view.relayAuthId !== undefined;
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: waitingForCharacters ? LOGIN_FLOW_STEPS.GAME_LOGIN : LOGIN_FLOW_STEPS.PLAY_SERVER,
      loading: loadingPresentation?.publicLabel || "Logging into Shard",
      detail: loadingPresentation?.publicDetail || (waitingForCharacters ? "Waiting for character list" : "Waiting for relay server"),
      cancelable: view.loadingCancelable === true,
    };
  }
  if (scene === "character-selection") {
    return { screen: LOGIN_SCREENS.CHARACTER_SELECT, flowStep: LOGIN_FLOW_STEPS.CHARACTER_SELECT };
  }
  if (scene === "character-creation") {
    return { screen: LOGIN_SCREENS.CHARACTER_CREATE, flowStep: LOGIN_FLOW_STEPS.CHARACTER_CREATE };
  }
  if (scene === "character-creation-done") {
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: LOGIN_FLOW_STEPS.CREATING_CHARACTER,
      loading: loadingPresentation?.publicLabel || "Creating Character",
      detail: loadingPresentation?.publicDetail || "Waiting for login confirmation",
      cancelable: view.loadingCancelable === true,
    };
  }
  if (scene === "entering-britannia") {
    return {
      screen: LOGIN_SCREENS.LOADING,
      flowStep: LOGIN_FLOW_STEPS.ENTERING_WORLD,
      loading: loadingPresentation?.publicLabel || "Entering Britannia...",
      detail: loadingPresentation?.publicDetail || "Preparing the world...",
      cancelable: view.loadingCancelable === true,
    };
  }
  if (scene === "popup-message") {
    return { screen: LOGIN_SCREENS.POPUP, flowStep: LOGIN_FLOW_STEPS.ACCOUNT };
  }
  return { screen: LOGIN_SCREENS.ACCOUNT, flowStep: LOGIN_FLOW_STEPS.ACCOUNT };
}

function renderPreworldRuntimeView(options = {}) {
  let view = options.view
    ? cachePreworldRuntimeView(options.view, { expose: options.expose })
    : readPreworldRuntimeView({ expose: options.expose });
  // The launcher publishes Account only after its asset bootstrap settles.
  if (loginFlowStep === LOGIN_FLOW_STEPS.SHARD_LAUNCHER
    || loginFlowStep === LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP) return view;
  const spec = preworldRuntimeScreenSpec(view);
  if (spec.screen === LOGIN_SCREENS.ACCOUNT && loginScreen !== LOGIN_SCREENS.ACCOUNT
    && restoreRememberedPassword(window.localStorage, selectedProductShard, preworldRuntime, view)) view = readPreworldRuntimeView({ expose: options.expose });
  setLoginScreen(spec.screen, {
    flowStep: spec.flowStep,
    loading: spec.loading,
    detail: spec.detail,
    cancelable: spec.cancelable,
  });
  return view;
}

async function bootstrapAssetsBeforeLogin(options = {}) {
  const allowLocalFallback = options.allowLocalFallback ?? devMode;
  const allowBrowserStoreFallback = options.allowBrowserStoreFallback ?? true;
  const showAccountWhenDone = options.showAccount ?? true;
  setLoginScreen(LOGIN_SCREENS.LOADING, {
    flowStep: LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP,
    loading: "Preparing Assets",
    detail: "Please wait",
    cancelable: false,
  });
  setBrowserAssetBootstrapState({
    ready: false,
    status: "Preparing runtime",
    downloadBytesTotal: 0,
    downloadBytesCompleted: 0,
    downloadPercent: 0,
    currentResource: "",
    currentResourceBytesDownloaded: 0,
    currentResourceBytesTotal: 0,
    retryAttempt: 0,
    downloadMode: "runtime",
  });

  let ready = false;
  try {
    if (options.localDirectory) {
      ready = await restoreBrowserAssetStore(options.localDirectory);
    } else if (options.assetCdnUrl) {
      ready = await syncBrowserAssetStoreFromCdn(options.assetCdnUrl, {
        manifestPath: options.manifestPath,
      });
    } else {
      ready = await syncBrowserAssetStoreFromConfiguredCdn();
    }
    ready = ready && browserAssetStore.ready;
    if (!ready && allowBrowserStoreFallback) {
      setBrowserAssetBootstrapState({
        status: "Restoring browser asset store",
        downloadMode: "restore",
      });
      ready = Boolean(await restoreBrowserAssetStore()) && browserAssetStore.ready;
    }
    if (!ready && allowLocalFallback) {
      setBrowserAssetBootstrapState({
        status: "Checking saved UO folder",
        downloadMode: "local-profile",
      });
      await restorePersistedLocalAssetDirectory();
      ready = browserAssetStore.ready;
    }
  } catch (error) {
    ready = allowBrowserStoreFallback && browserAssetStore.ready;
    setError(errorMessage(error));
    console.warn("OpenUO asset bootstrap failed", error);
  }

  let accountReady = ready && accountLoginVisualAssetsReady();
  if (ready && !accountReady && wasmApi) {
    const settled = await Promise.race([
      requestProductSceneReadiness("account-login", "launch-check"),
      new Promise((resolve) => setTimeout(() => resolve({ committed: false, reason: "timeout" }), 8000)),
    ]);
    accountReady = settled?.committed === true && accountLoginVisualAssetsReady();
  }
  if (showAccountWhenDone && accountReady) {
    setLoginScreen(LOGIN_SCREENS.ACCOUNT, {
      flowStep: LOGIN_FLOW_STEPS.ACCOUNT,
    });
    tryAutoLoginFromRuntime();
  } else if (showAccountWhenDone) {
    setLoginScreen(LOGIN_SCREENS.LOADING, {
      flowStep: LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP,
      loading: "Preparing Assets",
      detail: "Please wait",
      cancelable: false,
    });
  }
  setText(elements.loginState, accountReady ? "Assets ready" : accountLoginVisualAssetsStatus() || "Prepare UO assets");
  updateAccountLoginControls();
  return accountReady;
}

function updateLoginScreenVisibility() {
  const officialCanvas = loginGumpRuntimeActive();
  const shellLoading =
    devMode ||
    loginFlowStep === LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP ||
    loginFlowStep === LOGIN_FLOW_STEPS.SHARD_LAUNCHER;
  const showLoading =
    (loginScreen === LOGIN_SCREENS.LOADING || loginScreen === LOGIN_SCREENS.PREWORLD) && !officialCanvas && shellLoading;

  setHidden(elements.productLauncherScreen, loginScreen !== LOGIN_SCREENS.LAUNCHER);
  setHidden(elements.loadingScreen, !showLoading);
  setHidden(elements.worldCanvas, loginScreen !== LOGIN_SCREENS.WORLD);
  if (loginScreen !== LOGIN_SCREENS.WORLD) {
    worldGumpHost.clearFrame();
  }
  updateLoginGumpRuntime();
}

function configuredGateway() {
  const params = new URLSearchParams(window.location.search);
  const fromQuery = params.get("gateway");
  const legacy = window.localStorage.getItem(STORAGE_KEYS.gatewayUrl);
  const fromStorage = window.localStorage.getItem(`${STORAGE_KEYS.gatewayUrl}.openuo`)
    || (legacy === "ws://127.0.0.1:8081" ? "" : legacy);

  return fromQuery || (fromStorage === "ws://127.0.0.1:8080" ? DEFAULT_GATEWAY : fromStorage) || DEFAULT_GATEWAY;
}

function configuredAssetCdn() {
  const params = new URLSearchParams(window.location.search);
  const fromQuery = params.get("assetCdn");
  if (fromQuery !== null) {
    const normalized = normalizeAssetCdnUrl(fromQuery);
    if (normalized) {
      window.localStorage.setItem(STORAGE_KEYS.assetCdnUrl, normalized);
    }
    return normalized;
  }

  return normalizeAssetCdnUrl(window.localStorage.getItem(STORAGE_KEYS.assetCdnUrl) || "");
}

function normalizeAssetCdnUrl(value) {
  const trimmed = String(value || "").trim();
  if (!trimmed) {
    return "";
  }

  const url = new URL(trimmed, window.location.href);
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    throw new Error("asset CDN must use http or https");
  }

  if (!url.pathname.endsWith("/")) {
    url.pathname = `${url.pathname}/`;
  }
  url.search = "";
  url.hash = "";
  return url.toString();
}

function normalizeAssetManifestPath(value) {
  const path = String(value || ASSET_MANIFEST_FILE).trim() || ASSET_MANIFEST_FILE;
  if (path.includes("..") || path.includes("\\") || path.startsWith("/")) {
    throw new Error("asset manifest path must be relative");
  }
  return path;
}

function assetManifestUrl(assetCdnUrl, manifestPath = ASSET_MANIFEST_FILE) {
  return new URL(normalizeAssetManifestPath(manifestPath), assetCdnUrl).toString();
}

function currentGateway() {
  return elements.gatewayUrl.value.trim();
}

function isGatewayUrl(value) {
  return value.startsWith("ws://") || value.startsWith("wss://");
}

function setConnectionControls(connected) {
  elements.connectGateway.disabled = connected;
  elements.disconnectGateway.disabled = !connected;
  elements.sendProbe.disabled = !connected;
  updateAccountLoginControls();
  setShardControls(connected);
  setGameLoginControls(connected);
  setCharacterControls(connected);
}

function canSubmitAccountLogin() {
  return accountLoginVisualAssetsReady();
}

function productSceneCriticalAssetPlan(scene) {
  const runtime = ensurePreworldRuntime();
  if (!runtime?.product_scene_critical_asset_plan_json) {
    return null;
  }
  const cacheKey = `${scene}:${currentUoClientVersion()}`;
  if (!productSceneCriticalPlans.has(cacheKey)) {
    productSceneCriticalPlans.set(
      cacheKey,
      JSON.parse(runtime.product_scene_critical_asset_plan_json(scene)),
    );
  }
  return productSceneCriticalPlans.get(cacheKey);
}

function productLoadingAssetSpec() {
  const runtime = ensurePreworldRuntime();
  if (!runtime?.product_loading_feedback_spec_json) {
    return null;
  }
  if (!productLoadingFeedbackSpec) {
    productLoadingFeedbackSpec = JSON.parse(runtime.product_loading_feedback_spec_json());
  }
  return productLoadingFeedbackSpec;
}

function currentProductLoadingPresentation() {
  const presentation = clientRuntimeView?.productLoading;
  return presentation?.active === true ? presentation : null;
}

function exposeProductLoadingFeedback(presentation) {
  document.body.dataset.productLoadingActive = presentation?.active === true ? "1" : "0";
  document.body.dataset.productLoadingGeneration = String(presentation?.generation || "0");
  document.body.dataset.productLoadingPhase = String(presentation?.phase || "ready");
  document.body.dataset.productLoadingProgressMode = String(presentation?.progressMode || "indeterminate");
  document.body.dataset.productLoadingPercent = presentation?.percent === null || presentation?.percent === undefined
    ? "indeterminate"
    : String(presentation.percent);
  document.body.dataset.productLoadingAnimationFrame = String(presentation?.animationFrame || 0);
  document.body.dataset.productLoadingInputGated = presentation?.inputGated === true ? "1" : "0";
}

function accountLoginCriticalAssetState() {
  return evaluateCriticalPreworldAssets(
    productSceneCriticalAssetPlan("account-login"),
    {
      records: loginGumpImageCache,
      fontReady: loginFontState.ready,
      fontBytes: loginFontBytes,
      hueBytes: loginHueBytes,
    },
  );
}

function loadingCriticalAssetState() {
  return evaluateCriticalPreworldAssets(
    productSceneCriticalAssetPlan("loading"),
    {
      records: loginGumpImageCache,
      fontReady: loginFontState.ready,
      fontBytes: loginFontBytes,
      hueBytes: loginHueBytes,
    },
  );
}

async function publishAccountLoginReadiness(reason = "account-assets", generation = null) {
  if (accountSceneReadinessPreparing) {
    accountSceneReadinessRetryScheduled = true;
    return false;
  }
  if (!wasmApi) {
    return false;
  }
  if (accountLoginManagedReadinessReady() && accountLoginCriticalAssetState().ready) {
    document.body.dataset.accountSceneReadiness = "ready";
    return true;
  }
  accountSceneReadinessPreparing = true;
  try {
    const publication = await productSceneReadinessHost.publish(
      "account-login",
      async ({ generation }) => {
        const candidate = accountLoginCriticalAssetState();
        return candidate.ready
          ? { ready: true, publicationId: Number(generation) }
          : candidate;
      },
      generation,
    );
    document.body.dataset.accountSceneReadiness = publication.readiness?.status
      || (publication.committed ? "ready" : "pending");
    return publication.committed;
  } finally {
    accountSceneReadinessPreparing = false;
    updateAccountLoginControls();
    if (accountSceneReadinessRetryScheduled) {
      accountSceneReadinessRetryScheduled = false;
      void requestProductSceneReadiness("account-login", "coalesced-asset-update");
    }
  }
}

function accountLoginVisualAssetsReady() {
  return Boolean(
    wasmApi
      && browserAssetStore.ready
      && accountLoginCriticalAssetState().ready
      && accountLoginManagedReadinessReady(),
  );
}

function accountLoginManagedReadinessReady() {
  const readiness = clientRuntimeView?.productSceneReadiness?.accountLogin;
  return readiness?.managed === true
    && Number(readiness.generation) > 0
    && readiness.status === "ready";
}

function accountLoginVisualAssetsStatus() {
  if (!wasmApi) {
    return "WASM not ready";
  }

  if (!browserAssetStore.ready) {
    return "Prepare UO assets first";
  }

  const critical = accountLoginCriticalAssetState();
  if (!critical.ready) {
    return critical.diagnostic || "Prepare complete official login interface";
  }

  return "";
}

function updateAccountLoginControls() {
  exposeLoginCommandState();
  renderLoginGumpRuntime();
}

function accountLoginBlockReason() {
  if (!wasmApi) {
    return "WASM not ready";
  }

  if (!browserAssetStore.ready) {
    return "Prepare UO assets first";
  }

  const visualAssetsStatus = accountLoginVisualAssetsStatus();
  if (visualAssetsStatus) {
    return visualAssetsStatus;
  }

  if (!clientVersionState?.known) {
    return clientVersionState?.status || "Client version unknown";
  }

  const runtime = ensurePreworldRuntime();
  if (!runtime?.submit_account_login_json) {
    return "Client runtime login bridge not ready";
  }
  if (runtime?.account_login_ready && !runtime.account_login_ready()) {
    return "Account name and password required";
  }

  return "";
}

function setError(message) {
  setText(elements.errorState, message || "None");
}

function setLoginRecoveryPolicy(policy = {}) {
  loginRecoveryPolicy = {
    ...DEFAULT_LOGIN_RECOVERY_POLICY,
    ...policy,
    autoLogin: Boolean(policy.autoLogin),
    reconnect: Boolean(policy.reconnect),
  };
  window.openUoLoginRecoveryPolicy = loginRecoveryPolicy;
  return loginRecoveryPolicy;
}
window.openUoSetLoginRecoveryPolicy = setLoginRecoveryPolicy;

function loadRememberedAccount({ allowAutoLogin = false } = {}) {
  clearAutoLoginState();
  const saved = loadLoginPreferences(window.localStorage, selectedProductShard);
  loginCommandState.rememberAccount = saved.rememberAccount;
  loginCommandState.autoLogin = saved.autoLogin;
  pendingRememberedAccountUsername = saved.username;
  preworldRuntime?.set_account_credentials?.(saved.username, saved.password);
  initializeRememberedAccountTextFocus();
  autoLoginArmed = allowAutoLogin && saved.autoLogin && saved.rememberAccount && Boolean(saved.username && saved.password);
  preworldRuntime?.set_auto_login_enabled?.(autoLoginArmed);
  exposeLoginCommandState();
}

function initializeRememberedAccountTextFocus() {
  const hasRememberedAccount = loginCommandState.rememberAccount && pendingRememberedAccountUsername.trim().length > 0;
  loginGumpRuntime.focusedTextEntry = hasRememberedAccount ? "password" : "account";
}

function hasRememberedAccountUsername() {
  return pendingRememberedAccountUsername.trim().length > 0;
}

function clearAutoLoginState() {
  preworldRuntime?.set_auto_login_enabled?.(false);
  autoLoginArmed = false;
  autoLoginAttemptInFlight = false;
}

function canAutoLoginFromRuntime() {
  if (!autoLoginArmed || autoLoginAttemptInFlight) {
    return false;
  }

  if (loginScreen !== LOGIN_SCREENS.ACCOUNT) {
    return false;
  }

  const runtime = ensurePreworldRuntime();
  if (!runtime?.account_login_ready?.()) {
    return false;
  }

  if (accountLoginBlockReason()) {
    return false;
  }

  return true;
}

function tryAutoLoginFromRuntime() {
  if (!canAutoLoginFromRuntime()) {
    return false;
  }

  autoLoginArmed = false;
  autoLoginAttemptInFlight = true;
  sendLogin({
    preventDefault() {},
  });
  return true;
}

function persistRememberedAccount(options = {}) {
  try {
    const credentials = options.credentials && loginCommandState.rememberAccount
      ? JSON.parse(ensurePreworldRuntime().account_credentials_for_storage()) : undefined;
    saveLoginPreferences(window.localStorage, selectedProductShard, loginCommandState, credentials);
  } catch { setError("Cannot save login preferences in this browser"); }
}

function showPopup(message, options = {}) {
  const title = options.title || "Login Message";
  popupReturnScreen = options.returnScreen || LOGIN_SCREENS.ACCOUNT;
  loadingCancelable = false;
  popupMessageText = message || "Please continue.";
  setLoginScreen(LOGIN_SCREENS.POPUP, {
    flowStep: LOGIN_FLOW_STEPS.ACCOUNT,
  });
  setError(message || title);
}

function closePopup() {
  if (ensurePreworldRuntime()?.dismiss_creation_feedback?.()) {
    renderPreworldRuntimeView();
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    return;
  }
  const returnScreen = popupReturnScreen;
  popupReturnScreen = LOGIN_SCREENS.ACCOUNT;

  if (returnScreen === LOGIN_SCREENS.SERVER_SELECT && serverListOptions.length > 0) {
    renderPreworldRuntimeView();
    return;
  }

  if (returnScreen === LOGIN_SCREENS.CHARACTER_SELECT && characterListInfo) {
    showCharacterSelect();
    return;
  }

  returnToAccount("Ready");
}

function showCreditsGump() {
  popupReturnScreen = LOGIN_SCREENS.ACCOUNT;
  setLoginScreen(LOGIN_SCREENS.CREDITS, {
    flowStep: LOGIN_FLOW_STEPS.ACCOUNT,
  });
  setError("");
}

function closeCreditsGump() {
  returnToAccount("Ready");
}

function showErrorPopup(title, message, options = {}) {
  showPopup(`${message}`, {
    title,
    returnScreen: options.returnScreen || LOGIN_SCREENS.ACCOUNT,
  });
}

function bytesToHex(bytes) {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join(" ");
}

function bytesToDisplayHex(bytes, maxBytes = 64) {
  const visibleBytes = bytes.length > maxBytes ? bytes.slice(0, maxBytes) : bytes;
  const suffix = bytes.length > maxBytes ? ` ... (+${bytes.length - maxBytes} bytes)` : "";
  return `${bytesToHex(visibleBytes)}${suffix}`;
}

function supportsLocalAssetDirectoryPicker() {
  return typeof window.showDirectoryPicker === "function";
}

function supportsLocalAssetDirectoryPersistence() {
  return supportsLocalAssetDirectoryPicker() && typeof window.indexedDB !== "undefined";
}

function supportsBrowserAssetStorage() {
  return Boolean(navigator.storage && typeof navigator.storage.getDirectory === "function");
}

function createEmptyLocalAssetInventory() {
  return createEmptyAssetInventory({
    supported: supportsLocalAssetDirectoryPicker(),
    source: "local",
  });
}

function createEmptyBrowserAssetInventory() {
  return createEmptyAssetInventory({
    supported: supportsBrowserAssetStorage(),
    source: "opfs",
    directoryName: BROWSER_ASSET_STORE_LABEL,
  });
}

function createEmptyAssetInventory(options = {}) {
  return {
    supported: Boolean(options.supported),
    authorized: false,
    ready: false,
    source: options.source || "none",
    directoryHandle: null,
    directoryName: options.directoryName || "",
    files: new Map(),
    records: [],
    foundRequired: [],
    missingRequired: [...REQUIRED_LOCAL_ASSET_FILES],
  };
}

function createBrowserAssetStore(inventory, options = {}) {
  const reader = createAssetFileReader();
  const kind = options.kind || (inventory.authorized ? "directory-handle" : "empty");
  const ready = Boolean(options.ready ?? inventory.ready ?? (inventory.authorized && inventory.records.length > 0));
  return {
    kind,
    ready,
    source: options.source || inventory.source || kind,
    cdn: options.cdn || null,
    inventory,
    has(name) {
      return Boolean(this.fileHandle(name));
    },
    fileHandle(name) {
      return this.inventory.files.get(normalizeAssetPath(name)) || null;
    },
    async inspect(name) {
      const handle = this.fileHandle(name);
      if (!handle) {
        return {
          name,
          present: false,
          size: 0,
        };
      }

      const file = await handle.getFile();
      return {
        name,
        present: true,
        size: file.size,
      };
    },
    async readRange(name, offset, length) {
      const handle = this.fileHandle(name);
      if (!handle) {
        throw new Error(`asset ${name} is missing`);
      }

      return reader.readRange(handle, offset, length);
    },
    async readFile(name, maxBytes) {
      const handle = this.fileHandle(name);
      if (!handle) {
        throw new Error(`asset ${name} is missing`);
      }

      return reader.readFile(handle, maxBytes);
    },
  };
}

function normalizeAssetName(name) {
  return normalizeAssetPath(name);
}

function normalizeAssetPath(path) {
  return assetPathSegments(path).join("/");
}

function assetPathSegments(path) {
  const raw = String(path || "").replaceAll("\\", "/").trim();
  const segments = raw
    .split("/")
    .map((segment) => segment.trim())
    .filter(Boolean);
  if (segments.length === 0) {
    throw new Error("asset path must not be empty");
  }
  if (segments.some((segment) => segment === "." || segment === "..")) {
    throw new Error(`asset path ${path} must be relative`);
  }
  return segments.map((segment) => segment.toLowerCase());
}

function createBrowserAssetBootstrapState() {
  return {
    supported: supportsBrowserAssetStorage(),
    ready: false,
    status: supportsBrowserAssetStorage() ? "Pending" : "OPFS unsupported",
    storeKind: "empty",
    source: "none",
    fileCount: 0,
    imported: 0,
    failed: 0,
    downloadTotal: 0,
    downloadResourceTotal: 0,
    downloadBytesTotal: 0,
    downloadBytesCompleted: 0,
    downloadPercent: 0,
    currentResource: "",
    currentResourceBytesDownloaded: 0,
    currentResourceBytesTotal: 0,
    retryAttempt: 0,
    downloadMode: "none",
    missingRequired: [...REQUIRED_LOCAL_ASSET_FILES],
    clientVersion: UNKNOWN_UO_CLIENT_VERSION_LABEL,
    clientVersionKnown: false,
    clientVersionSource: "unknown",
  };
}

function setBrowserAssetBootstrapState(next = {}) {
  browserAssetBootstrap = {
    ...browserAssetBootstrap,
    ...next,
  };
  window.openUoBrowserAssetBootstrap = browserAssetBootstrap;
  renderAssetBootstrapProgress(browserAssetBootstrap);
  return browserAssetBootstrap;
}

function createClientVersionState(version, options = {}) {
  const parsed = parseNumericUoClientVersionParts(version);
  const known = parsed.valid;
  return {
    known,
    version: known ? parsed.normalized : "",
    label: known ? parsed.normalized : UNKNOWN_UO_CLIENT_VERSION_LABEL,
    parts: known ? [...parsed.parts] : [],
    source: options.source || (known ? "client-executable" : "unknown"),
    status: options.status || (known ? "Client version ready" : "Client version unknown"),
    error: options.error || "",
    executablePresent: Boolean(options.executablePresent),
    updatedAtUnix: Math.floor(Date.now() / 1000),
  };
}

function currentUoClientVersion() {
  return selectedProductShard?.protocolVersion || clientVersionState?.label || UNKNOWN_UO_CLIENT_VERSION_LABEL;
}

function currentUoClientVersionParts() {
  if (selectedProductShard?.protocolVersion) {
    return parseNumericUoClientVersionParts(selectedProductShard.protocolVersion)?.parts || null;
  }
  if (clientVersionState?.known) {
    return clientVersionState.parts;
  }

  return null;
}

function syncPreworldRuntimeClientVersion(runtime = ensurePreworldRuntime()) {
  if (!runtime) {
    return false;
  }

  const parts = currentUoClientVersionParts();
  if (!parts) {
    runtime.clear_client_version?.();
    return false;
  }

  runtime.set_client_version?.(parts[0], parts[1], parts[2], parts[3]);
  return true;
}

function setCurrentUoClientVersion(version, options = {}) {
  const state = createClientVersionState(version, options);
  if (selectedProductShard) {
    selectedProductShard.clientVersion = state.version;
  }

  clientVersionState = state;
  window.openUoClientVersion = clientVersionState;
  window.openUoShards = productShards;
  setBrowserAssetBootstrapState({
    clientVersion: state.label,
    clientVersionKnown: state.known,
    clientVersionSource: state.source,
  });
  syncPreworldRuntimeClientVersion(preworldRuntime);
  productSceneCriticalPlans.clear();
  void requestProductSceneReadiness("account-login", "client-version-updated");
  if (options.render !== false) {
    renderProductShardLauncher();
    renderLoginGumpRuntime();
  }

  return clientVersionState;
}

async function refreshClientVersionFromAssets(store = browserAssetStore) {
  if (!store?.ready) {
    return null;
  }

  try {
    const executableVersion = await readClientExecutableVersionFromAssetStore(store);
    if (!executableVersion) {
      setCurrentUoClientVersion("", {
        source: "unknown",
        status: `${CLIENT_EXECUTABLE_FILE} not found; client version unknown`,
        executablePresent: false,
      });
      return null;
    }

    setCurrentUoClientVersion(executableVersion.version, {
      source: "client-executable",
      status: `Read ${CLIENT_EXECUTABLE_FILE} version`,
      executablePresent: true,
    });
    return executableVersion;
  } catch (error) {
    setCurrentUoClientVersion("", {
      source: "unknown",
      status: `${CLIENT_EXECUTABLE_FILE} version read failed; client version unknown`,
      error: errorMessage(error),
      executablePresent: true,
    });
    console.warn("OpenUO client.exe version read failed", error);
    return null;
  }
}

async function readClientExecutableVersionFromAssetStore(store) {
  const info = await store.inspect(CLIENT_EXECUTABLE_FILE);
  if (!info.present) {
    return null;
  }

  const bytes = await store.readFile(CLIENT_EXECUTABLE_FILE, MAX_CLIENT_EXECUTABLE_BYTES);
  return {
    version: parseClientExecutableVersionBytes(bytes),
    size: info.size,
  };
}

function renderAssetBootstrapProgress(state = browserAssetBootstrap) {
  renderAssetGate(document, {
    active: loginScreen === LOGIN_SCREENS.LOADING && loginFlowStep === LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP,
    state,
    shard: selectedProductShard,
  });
}

function setActiveBrowserAssetStore(store) {
  invalidateProductSceneReadiness("account-login");
  invalidateProductSceneReadiness("world");
  productSceneCriticalPlans.clear();
  browserAssetStore = store;
  worldMapStreamHost.clear();
  worldMapResourceLoader.invalidate();
  worldMapDecodeCoordinator.invalidate();
  worldMapDecodeGeneration += 1;
  window.openUoBrowserAssetStore = browserAssetStore;
  officialRuntimeAssets.clearCache();
  worldMobileAnimationHost.reset(worldMobileAnimationHost.ticket() + 1);
  worldLightWeatherHost.clear();
  const audioRuntime = ensurePreworldRuntime(), audioGeneration = Number(JSON.parse(audioRuntime.client_runtime_view_json()).audio.generation);
  if (!audioRuntime.login_audio_active() || audioGeneration !== worldAudioLifecycle.generation()) {
    worldAudioLifecycle.reset(Math.max(audioGeneration, worldAudioLifecycle.generation() + 1));
  }
  worldTileDataBytes = null;
  worldTerrainTiledataHost.invalidate(preworldRuntime);
  worldGumpHost.resetAssetSource();
  worldSkillsHost.reset();
  setTerrainTextureCache(
    createEmptyTerrainTextureCache({
      status: store.ready ? "Ready for terrain textures" : "Browser assets missing",
      missingRequired: store.ready ? [] : ["artidx.mul", "art.mul"],
    }),
  );
  setWorldStaticArtResourceCache(
    createEmptyStaticArtTextureCache({
      status: store.ready ? "Ready for static art textures" : "Browser assets missing",
      missingRequired: store.ready ? [] : ["artidx.mul", "art.mul"],
    }),
    { resetPresentation: true },
  );
  resetWorldProjectionResourceCache();
  worldEffectResourcePublicationHost.invalidateResources();
  setBrowserAssetBootstrapState({
    ready: store.ready,
    status: store.ready ? "Ready" : "Missing",
    storeKind: store.kind,
    source: store.source,
    fileCount: store.inventory.records.length,
    missingRequired: [...store.inventory.missingRequired],
  });
  updateAccountLoginControls();
  void requestProductSceneReadiness("account-login", "asset-source-reset");
  void loadPreworldLocalizedTextAssets();
  resumeLoginMusicFromUserGesture();
  if (store.ready && worldTerrainScene.ready) {
    void primeTerrainTextureCache(worldTerrainScene);
    void primeStaticArtTextureCache(worldTerrainScene);
  }
}

function productShardById(id) {
  return productShards.find((shard) => shard.id === id) || null;
}

function setProductShardState(id, next = {}) {
  const shard = productShardById(id);
  if (!shard) {
    return null;
  }

  Object.assign(shard, next);
  window.openUoShards = productShards;
  renderProductShardLauncher();
  return shard;
}

function applyProductShardConfig(shard) {
  if (!shard) {
    return;
  }

  selectedProductShard = shard;
  loadRememberedAccount({ allowAutoLogin: true });
  if (clientVersionState.source !== "client-executable") {
    setCurrentUoClientVersion("", {
      source: "unknown",
      status: "Client version not read",
      render: false,
    });
  }
  if (elements.gatewayUrl) {
    elements.gatewayUrl.value = shard.gatewayUrl;
  }
  setText(elements.networkState, `Gateway ${shard.name}`);
}

function showProductShardLauncher(options = {}) {
  setLoginScreen(LOGIN_SCREENS.LAUNCHER, {
    flowStep: LOGIN_FLOW_STEPS.SHARD_LAUNCHER,
  });
  setText(elements.loginState, "Select shard");
  renderProductShardLauncher();

  if (options.refresh) for (const shard of productShards) {
    if (!shard.checking && !shard.pendingIntegration) void refreshProductShardAssetState(shard.id);
  }
}

const siteLauncher = createSiteLauncherHost({ document, storage: window.localStorage, navigator, sites: () => productShards, createArtArchive: size => new wasmApi.OpenUoArtArchive(size),
  onLanguage: () => { if (preworldRuntime) { preworldRuntime.set_ui_language(siteLauncher.language()); void loadPreworldLocalizedTextAssets(); } },
  onRender: renderProductShardLauncher,
  onImported: (shard) => setProductShardState(shard.id, { status: "ready", checking: false }),
});
function renderProductShardLauncher() {
  if (!elements.productShardList) {
    return;
  }

  elements.productShardList.replaceChildren(...productShards.map(shard =>
    renderShardLauncherCard(document, shard, selectedProductShard?.id === shard.id, siteLauncher.language())));
  shardConnectionMonitor.paint();
  const activeShard = selectedProductShard || productShards[0];
  if (activeShard) {
    setText(elements.productShardState, productShardSummary(activeShard));
  }
}

function productShardSummary(shard) {
  return `${shard.name}: ${shardLauncherPresentation(shard, siteLauncher.language()).status}`;
}

async function refreshProductShardAssetState(shardId) {
  const shard = productShardById(shardId);
  if (!shard || shard.pendingIntegration) {
    return false;
  }

  setProductShardState(shard.id, {
    checking: true,
    status: "checking",
    assetStatus: "Checking",
    detail: "Checking manifest and browser assets",
  });

  if (!supportsBrowserAssetStorage()) {
    setProductShardState(shard.id, {
      checking: false,
      status: "error",
      assetStatus: "OPFS unavailable",
      detail: "Browser asset storage is unavailable",
    });
    return false;
  }

  try {
    const localDirectory = await siteLauncher.localDirectory(shard.id);
    if (localDirectory) {
      setProductShardState(shard.id, {
        checking: false,
        status: "ready",
        assetStatus: "Current",
        detail: "Imported 7.x client",
      });
      return true;
    }
    if (shard.localResourcesRequired) {
      setProductShardState(shard.id, { checking: false, status: "unknown" });
      return false;
    }
    const assetCdnUrl = normalizeAssetCdnUrl(shard.assetCdnUrl);
    const manifestPath = normalizeAssetManifestPath(shard.manifestPath);
    const manifest = await fetchAssetManifest(assetCdnUrl, manifestPath);
    const directoryHandle = await openBrowserAssetStorageDirectory();
    const inventory = await scanBrowserAssetStorageDirectory(directoryHandle);
    const appliedManifest = await readAppliedAssetManifest(directoryHandle);
    const progress = await openDownloadProgress(await navigator.storage.getDirectory());
    const plan = await planCdnDownload(manifest, progress, appliedManifest, resource =>
      manifestResourceNeedsDownload(directoryHandle, resource, progress.pending ? null : appliedManifest));
    const current = inventory.ready && plan.missing.length === 0;
    setProductShardState(shard.id, {
      checking: false, status: current ? "ready" : plan.resumed ? "resume" : "outdated",
      assetStatus: current ? "Current" : "Outdated",
      manifestVersion: manifest.version, manifestResourceCount: manifest.resources.length,
      resourcesCurrent: plan.current, resourcesNeedUpdate: plan.missing.length,
      savedBytes: plan.savedBytes, totalBytes: plan.totalBytes, hasApplied: Boolean(appliedManifest),
    });
    return current;
  } catch (error) {
    const confirmation = error?.code === "confirmation-required";
    setProductShardState(shard.id, {
      checking: false,
      status: confirmation ? "confirm" : "error",
      assetStatus: confirmation ? "Unverified" : "Error",
      detail: errorMessage(error),
    });
    if (!confirmation) setError(errorMessage(error));
    console.warn("OpenUO shard asset check failed", error);
    return false;
  }
}

async function launchProductShard(shardId) {
  const shard = productShardById(shardId);
  if (!shard || shard.pendingIntegration || shard.checking || siteLauncher.isBusy()) return;
  let localDirectory;
  try { localDirectory = await siteLauncher.localDirectory(shard.id); }
  catch (error) { siteLauncher.showError(shard, error); return; }
  if (!localDirectory && shard.localResourcesRequired) { siteLauncher.openImport(shard); return; }
  applyProductShardConfig(shard);
  setProductShardState(shard.id, {
    checking: true,
    status: "checking",
    assetStatus: "Checking",
    detail: "Preparing browser assets",
  });

  const ready = await bootstrapAssetsBeforeLogin({
    assetCdnUrl: shard.assetCdnUrl,
    manifestPath: shard.manifestPath, localDirectory,
    allowLocalFallback: false,
    allowBrowserStoreFallback: false,
    showAccount: false,
    detail: `Checking ${shard.name} assets`,
  });

  if (ready) {
    setProductShardState(shard.id, {
      checking: false,
      status: "ready",
      assetStatus: "Current",
      detail: browserAssetBootstrap.manifestResourceCount
        ? `${browserAssetBootstrap.manifestResourceCount} asset(s) ready`
        : "Browser assets ready",
      manifestVersion: browserAssetBootstrap.manifestVersion || shard.manifestVersion,
      manifestResourceCount: browserAssetBootstrap.manifestResourceCount || shard.manifestResourceCount,
      resourcesCurrent: browserAssetBootstrap.manifestResourceCount || shard.resourcesCurrent,
      resourcesNeedUpdate: 0,
    });
    setLoginScreen(LOGIN_SCREENS.ACCOUNT, {
      flowStep: LOGIN_FLOW_STEPS.ACCOUNT,
    });
    setText(elements.loginState, "Assets ready");
    tryAutoLoginFromRuntime();
    updateAccountLoginControls();
    return;
  }

  const detail = accountLoginVisualAssetsStatus() || browserAssetBootstrap.status || "Asset update incomplete";
  setProductShardState(shard.id, {
    checking: false,
    status: browserAssetStore.ready ? "unprepared" : "error",
    assetStatus: browserAssetStore.ready ? "Unprepared" : "Asset update incomplete",
    detail,
  });
  showProductShardLauncher();
}

function createEmptyWorldStateMirror() {
  return {
    player: null,
    mobiles: new Map(),
    items: new Map(),
    appliedPackets: 0,
    unmappedPackets: 0,
    removedEntities: 0,
    lastUpdate: "Idle",
  };
}

async function configureWorldAudioAssets(generation) {
  try {
    const [musicBytes, soundDefinitionBytes] = await Promise.all([
      officialRuntimeAssets.readMusicConfigBytes(),
      officialRuntimeAssets.readSoundDefinitionBytes(),
    ]);
    if (worldAudioHost.view().generation !== generation) {
      return;
    }
    const runtime = ensurePreworldRuntime();
    if (!runtime?.configure_world_audio_assets) {
      runtime?.clear_world_audio?.(generation);
      return;
    }
    const soundSources = officialRuntimeAssets.soundSourceAvailability();
    runtime.configure_world_audio_assets(
      musicBytes || new Uint8Array(),
      soundDefinitionBytes,
      soundSources.hasUop,
      soundSources.hasMul,
      generation,
    );
    window.openUoWorldAudioDiagnostic = null;
  } catch (error) {
    if (worldAudioHost.view().generation !== generation) {
      return;
    }
    const runtime = ensurePreworldRuntime();
    runtime?.clear_world_audio?.(generation);
    window.openUoWorldAudioDiagnostic = Object.freeze({
      kind: "audio-config-failed",
      message: errorMessage(error),
    });
  }
}

function applyWorldSessionView(view, reason = "world-session") {
  const previousFacet = worldSessionInfo?.map?.facet;
  const previousFacetRevision = worldSessionInfo?.map?.revision;
  const previousPlayerKey = worldSessionPlayerKey(worldSessionInfo?.player);
  const resolvedView =
    view?.active && view.detail === "compact" && worldSessionInfo?.active
      ? {
          ...worldSessionInfo,
          ...view,
          snapshot: worldSessionInfo.snapshot,
          diagnostics: worldSessionInfo.diagnostics,
        }
      : view;
  worldSessionInfo = resolvedView?.active ? resolvedView : null;
  window.openUoWorldSessionView = resolvedView || null;
  worldStateMirror = worldStateMirrorFromWorldSessionView(resolvedView);
  window.openUoWorldState = worldStateMirror;
  applyMovementRuntimeView(resolvedView?.movement);

  if (resolvedView?.active) {
    document.body.dataset.worldSession = resolvedView.ready ? "ready" : "preworld";
  } else {
    delete document.body.dataset.worldSession;
  }

  const currentPlayerKey = worldSessionPlayerKey(worldSessionInfo?.player);
  if (!worldViewportSmokeHarnessActive && worldSessionInfo?.map && (worldSessionInfo.map.facet !== previousFacet
    || worldSessionInfo.map.revision !== previousFacetRevision)) {
    void bootstrapWorldMapResources();
  }
  if (currentPlayerKey !== previousPlayerKey) {
    void refreshWorldPlayerRenderState(reason);
    refreshWorldMapPlayerBlock();
  }

  const frameTick = reason === "world-frame-tick";
  if (frameTick && worldMapBlock.ready) {
    worldProjectionBaseScene = projectTerrainScene(worldMapBlock);
  }
  updateWorldStateDisplays({
    refreshProjection: !frameTick && !reason.startsWith("world-object-property-tooltip"),
  });
}

function worldSessionPlayerKey(player) {
  if (!player) {
    return "";
  }
  return [
    player.serial,
    player.body,
    player.x,
    player.y,
    player.z,
    player.direction,
  ].join(":");
}

function worldStateMirrorFromWorldSessionView(view) {
  const mirror = createEmptyWorldStateMirror();
  if (!view?.active) {
    mirror.lastUpdate = view?.lastAction || "Idle";
    return mirror;
  }

  const counts = view.counts || {};
  mirror.player = view.player ? { ...view.player } : null;
  mirror.appliedPackets = Number(counts.appliedUpdates ?? 0);
  mirror.unmappedPackets = Number(counts.unsupportedPackets ?? 0) + Number(view.pendingPackets ?? 0);
  mirror.removedEntities = Number(counts.removedEntities ?? 0);
  mirror.lastUpdate = view.lastAction || "world-session";

  const entities = Array.isArray(view.snapshot?.entities) ? view.snapshot.entities : [];
  for (const entity of entities) {
    const key = entity.serialHex || serialHexLabel(entity.serial);
    if (!key) {
      continue;
    }

    if (entity.kind === "mobile") {
      mirror.mobiles.set(key, worldMobileStateFromSessionEntity(entity));
    } else if (entity.kind === "item" && worldSessionEntityIsGroundItem(entity)) {
      mirror.items.set(key, worldItemStateFromSessionEntity(entity));
    }
  }

  return mirror;
}

function worldSessionEntityIsGroundItem(entity) {
  const placementKind = entity?.placement?.kind;
  return !placementKind || placementKind === "ground";
}

function worldMobileStateFromSessionEntity(entity) {
  return {
    serial: normalizeNullableNumber(entity.serial),
    serialHex: entity.serialHex || serialHexLabel(entity.serial),
    body: normalizeNullableNumber(entity.body),
    hue: normalizeNullableNumber(entity.hue) ?? 0,
    flags: normalizeNullableNumber(entity.flags) ?? 0,
    notoriety: normalizeNullableNumber(entity.notoriety),
    position: entity.position ? { ...entity.position } : null,
  };
}

function worldItemStateFromSessionEntity(entity) {
  const placementPosition = entity?.placement?.position;
  return {
    serial: normalizeNullableNumber(entity.serial),
    serialHex: entity.serialHex || serialHexLabel(entity.serial),
    graphicId: normalizeNullableNumber(entity.graphicId),
    amount: normalizeNullableNumber(entity.amount) ?? 0,
    hue: normalizeNullableNumber(entity.hue) ?? 0,
    flags: normalizeNullableNumber(entity.flags) ?? 0,
    isMulti: Boolean(entity.isMulti),
    multiId: normalizeNullableNumber(entity.multiId),
    position: placementPosition ? { ...placementPosition } : entity.position ? { ...entity.position } : null,
  };
}

function createEmptyWorldMapBootstrap() {
  return {
    mapId: null,
    facet: null,
    ready: false,
    authorized: false,
    mapLegacyUopPresent: false,
    mapSource: "none",
    status: "Pending",
    mapWidth: null,
    mapHeight: null,
    blockX: null,
    blockY: null,
    files: [],
    missing: [],
  };
}

function createEmptyWorldMapBlock() {
  return {
    ready: false,
    status: "Pending",
    blockId: null,
    blockX: null,
    blockY: null,
    centerBlockId: null,
    centerBlockX: null,
    centerBlockY: null,
    windowRadius: TERRAIN_BLOCK_WINDOW_RADIUS,
    blockCount: 0,
    tileCount: 0,
    staticCount: 0,
    blocks: [],
    failedBlocks: [],
    map: null,
    statics: null,
    error: "",
  };
}

function createEmptyWorldTerrainScene() {
  return {
    ready: false,
    status: "Pending",
    renderMode: "pending",
    blockId: null,
    centerBlockX: null,
    centerBlockY: null,
    blockCount: 0,
    windowRadius: TERRAIN_BLOCK_WINDOW_RADIUS,
    tileCount: 0,
    staticOverlayCount: 0,
    staticOverlayTotal: 0,
    staticOverlayLimitReached: false,
    objectSpriteCount: 0,
    objectSpriteTotal: 0,
    objectSpriteLimitReached: false,
    multiComponentOverlayCount: 0,
    multiComponentOverlayTotal: 0,
    lightSourceCount: 0,
    animatedSurfaceCount: 0,
    effectDrawEntryCount: 0,
    worldDrawLayerCount: 0,
    tiles: [],
    staticOverlays: [],
    multiComponentOverlays: [],
    objectSprites: [],
    lightSources: [],
    animatedSurfaces: [],
    effectDrawEntries: [],
    worldDrawLayer: [],
    camera: null,
    playerMarker: null,
    bounds: null,
    error: "",
    diagnostic: null,
  };
}


function createEmptyMovementState() {
  return {
    ready: false,
    phase: "inactive",
    nextSequence: 0,
    capacity: 5,
    pendingCount: 0,
    pending: [],
    lastAck: null,
    lastRejection: null,
    resyncRequired: false,
    counters: {
      reserved: 0,
      sent: 0,
      acknowledged: 0,
      rejected: 0,
      resyncRequired: 0,
      sendFailures: 0,
    },
    lastOutcome: "reset",
  };
}

function createEmptyMovementHostState() {
  return {
    activeDirection: null,
    lastInputDirection: null,
    inputSource: "none",
    running: false,
    heldKeys: [],
    mouseActive: false,
    mouseDirection: null,
    mouseRange: 0,
    mouseRunning: false,
    autoWalk: createEmptyAutoWalkState(),
    prediction: createEmptyMovementPrediction(),
    repeatActive: false,
    lastIntent: null,
    lastError: "",
  };
}

function createEmptyAutoWalkState(options = {}) {
  const remaining = Array.isArray(options.remaining) ? options.remaining : [];
  return {
    active: Boolean(options.active),
    targetWorldX: options.targetWorldX ?? null,
    targetWorldY: options.targetWorldY ?? null,
    targetZ: options.targetZ ?? null,
    originWorldX: options.originWorldX ?? null,
    originWorldY: options.originWorldY ?? null,
    originZ: options.originZ ?? null,
    totalSteps: Number.isFinite(Number(options.totalSteps)) ? Number(options.totalSteps) : remaining.length,
    remaining,
    nextIndex: Number.isFinite(Number(options.nextIndex)) ? Number(options.nextIndex) : 0,
    lastDirection: options.lastDirection ?? null,
    lastTrigger: options.lastTrigger || "",
    startedAt: options.startedAt ?? null,
    stoppedAt: options.stoppedAt ?? null,
    completedAt: options.completedAt ?? null,
    truncated: Boolean(options.truncated),
    lastStopReason: options.lastStopReason || "",
    lastError: options.lastError || "",
  };
}

function createEmptyMovementPrediction() {
  return {
    active: false,
    source: "none",
    direction: null,
    label: "",
    running: false,
    mouseRange: 0,
  };
}

function createEmptyMovementTargetPreview(options = {}) {
  return {
    active: Boolean(options.active),
    worldX: options.worldX ?? null,
    worldY: options.worldY ?? null,
    z: options.z ?? null,
    screenX: options.screenX ?? 0,
    screenY: options.screenY ?? 0,
    direction: options.direction ?? null,
    label: options.label || "",
    running: Boolean(options.running),
    sentAt: options.sentAt ?? null,
    error: options.error || "",
  };
}

function createEmptyUseObjectState() {
  return {
    runtimeView: null,
    hoverTarget: null,
    candidateCount: 0,
    lastHitMode: "none",
    lastHitBounds: null,
    lastMissReason: "",
    lastError: "",
  };
}

function createEmptyContainerState() {
  return {
    opened: new Map(),
    contents: new Map(),
    lastOpened: null,
    lastContent: null,
    lastUpdate: "",
    updateCount: 0,
  };
}

function createWorldRendererState() {
  return {
    backend: "not-started",
    renderMode: "pending",
    running: false,
    frameId: 0,
    width: 0,
    height: 0,
    terrainTiles: 0,
    terrainTextures: 0,
    terrainTextureRequests: 0,
    terrainAtlasTextures: 0,
    terrainAtlasCapacity: TERRAIN_ATLAS_CAPACITY,
    staticArtTextures: 0,
    staticArtTextureRequests: 0,
    staticArtAtlasTextures: 0,
    multiComponentSets: 0,
    multiComponentRequests: 0,
    multiComponents: 0,
    playerAnimationTextures: 0,
    playerAnimationTextureRequests: 0,
    playerAnimationAtlasTextures: 0,
    preloadReady: false,
    preloadRawReady: false,
    preloadRawRequested: 0,
    preloadRawLoaded: 0,
    preloadRawFailed: 0,
    preloadRawStatus: "",
    preloadRawMissing: [],
    preloadDecodedReady: false,
    preloadAtlasReady: false,
    preloadMapBlocks: 0,
    preloadStaticBlocks: 0,
    preloadLandArtRequests: 0,
    preloadStaticArtRequests: 0,
    preloadAnimationBodies: 0,
    preloadEquipmentGraphics: 0,
    preloadEffectArtRequests: 0,
    preloadMissingResources: 0,
    preloadRenderTimeOnlyDiscovery: false,
    staticOverlays: 0,
    staticOverlayTotal: 0,
    objectSprites: 0,
    objectSpriteTotal: 0,
    multiComponentOverlays: 0,
    lightSources: 0,
    animatedSurfaces: 0,
    effectDrawEntries: 0,
    activeEffects: 0,
    unsupportedEffects: 0,
    worldDrawLayer: 0,
    cameraAnchorX: WORLD_CAMERA_ANCHOR_X,
    cameraAnchorY: WORLD_CAMERA_ANCHOR_Y,
    playerScreenX: null,
    playerScreenY: null,
    playerWorldXMilli: null,
    playerWorldYMilli: null,
    playerLocomotionStepId: null,
    playerLocomotionProgressMilli: null,
    playerAnimationFrameIndex: null,
    remoteMobileSerial: null,
    remoteMobileWorldXMilli: null,
    remoteMobileWorldYMilli: null,
    remoteMobileLocomotionStepId: null,
    remoteMobileLocomotionProgressMilli: null,
    remoteMobileAnimationFrameIndex: null,
    worldCursorDirection: null,
    worldCursorArtId: null,
    worldCursorOppositePlayerFacing: true,
    playerRenderReady: false,
    playerBody: null,
    playerBodyHue: 0,
    playerEquipmentLayers: 0,
    playerEquipmentAnimationIds: [],
    mobileSprites: 0,
    equippedMobileSprites: 0,
    mobileEquipmentLayers: 0,
    mobileAnimationMode: "pending",
    playerMissingResources: 0,
    terrainBlockId: null,
    terrainBlocks: 0,
    playerMarker: false,
    movementTarget: false,
    error: "",
  };
}

function initializeLocalAssetDirectoryPicker() {
  const supported = supportsLocalAssetDirectoryPicker();
  elements.selectUoFolderButtons.forEach((button) => {
    button.disabled = !supported;
    button.addEventListener("click", selectLocalAssetDirectory);
  });
  elements.restoreUoFolderButtons.forEach((button) => {
    button.hidden = true;
    button.disabled = !supported;
    button.addEventListener("click", restoreLocalAssetDirectoryPermission);
  });

  if (!supported) {
    setLocalAssetSelectButtonLabel("unsupported");
    setLocalAssetDirectoryMessage("Directory picker unsupported in this browser");
    updateAccountLoginControls();
    return;
  }

  setLocalAssetSelectButtonLabel("select");
  setLocalAssetDirectoryMessage("No local UO folder selected");
  updateAccountLoginControls();
}

function setLocalAssetDirectoryMessage(message, options = {}) {
  const productMessage = options.productMessage || message;
  setText(elements.assetDirectoryState, productMessage);
  setText(elements.assetInventoryState, message);
}

async function restorePersistedLocalAssetDirectory() {
  if (!supportsLocalAssetDirectoryPersistence()) {
    return;
  }

  try {
    setLocalAssetSelectButtonLabel("checking");
    setLocalAssetDirectoryMessage("Checking saved UO folder");
    const directoryHandle = await readPersistedLocalAssetDirectoryHandle();
    if (!directoryHandle) {
      setLocalAssetSelectButtonLabel("select");
      setLocalAssetDirectoryMessage("No local UO folder selected");
      updateAccountLoginControls();
      return;
    }

    restoredLocalAssetDirectoryHandle = directoryHandle;
    const permission = await queryLocalAssetDirectoryPermission(directoryHandle);
    if (permission === "granted") {
      setLocalAssetDirectoryMessage(`Restoring ${localAssetDirectoryName(directoryHandle)}`, {
        productMessage: "Restoring UO Folder",
      });
      await activateLocalAssetDirectory(directoryHandle, { persist: false, source: "restored" });
      return;
    }

    setLocalAssetSelectButtonLabel("change");
    setLocalAssetRestoreButtonsVisible(true);
    setLocalAssetDirectoryMessage(`${localAssetDirectoryName(directoryHandle)} saved, click Continue UO Folder`, {
      productMessage: "UO Folder saved, click Continue UO Folder",
    });
    setText(elements.assetState, "Saved folder needs permission");
    updateAccountLoginControls();
  } catch (error) {
    restoredLocalAssetDirectoryHandle = null;
    setLocalAssetSelectButtonLabel("select");
    setLocalAssetRestoreButtonsVisible(false);
    setLocalAssetDirectoryMessage("Saved UO folder unavailable");
    updateAccountLoginControls();
    console.warn("OpenUO saved local asset folder restore failed", error);
  }
}

async function restoreLocalAssetDirectoryPermission() {
  if (!restoredLocalAssetDirectoryHandle) {
    setLocalAssetDirectoryMessage("No saved UO folder");
    setLocalAssetRestoreButtonsVisible(false);
    return;
  }

  try {
    setLocalAssetPickerBusy(true);
    setLocalAssetSelectButtonLabel("checking");
    setLocalAssetDirectoryMessage("Requesting saved UO folder permission");
    const permission = await requestLocalAssetDirectoryPermission(restoredLocalAssetDirectoryHandle);
    if (permission !== "granted") {
      setLocalAssetSelectButtonLabel("change");
      setLocalAssetDirectoryMessage("Saved UO folder permission required");
      setText(elements.assetState, "Permission required");
      setLocalAssetRestoreButtonsVisible(true);
      updateAccountLoginControls();
      return;
    }

    await activateLocalAssetDirectory(restoredLocalAssetDirectoryHandle, { persist: false, source: "restored" });
  } catch (error) {
    if (error?.name === "AbortError") {
      setLocalAssetDirectoryMessage("Saved UO folder permission cancelled");
    } else {
      setLocalAssetDirectoryMessage("Saved UO folder restore failed");
      setError(errorMessage(error));
    }
    setLocalAssetSelectButtonLabel("change");
    setLocalAssetRestoreButtonsVisible(true);
  } finally {
    setLocalAssetPickerBusy(false);
    updateAccountLoginControls();
  }
}

async function selectLocalAssetDirectory() {
  if (!supportsLocalAssetDirectoryPicker()) {
    setLocalAssetDirectoryMessage("Directory picker unsupported in this browser");
    return;
  }

  try {
    setLocalAssetPickerBusy(true);
    setLocalAssetSelectButtonLabel("checking");
    setLocalAssetDirectoryMessage("Waiting for browser permission");
    const directoryHandle = await window.showDirectoryPicker({ mode: "read" });
    await activateLocalAssetDirectory(directoryHandle, { persist: true, source: "selected" });
  } catch (error) {
    setLocalAssetSelectButtonLabel(
      localAssetInventory.authorized || restoredLocalAssetDirectoryHandle ? "change" : "select",
    );
    if (error?.name === "AbortError") {
      setLocalAssetDirectoryMessage("Folder selection cancelled");
    } else {
      setLocalAssetDirectoryMessage("Folder scan failed");
      setError(errorMessage(error));
    }
  } finally {
    setLocalAssetPickerBusy(false);
    updateAccountLoginControls();
  }
}

async function activateLocalAssetDirectory(directoryHandle, options = {}) {
  const { persist = false, source = "selected" } = options;
  localAssetDirectoryHandle = directoryHandle;
  restoredLocalAssetDirectoryHandle = directoryHandle;
  worldMapUopLoader.clear();
  setLocalAssetSelectButtonLabel("change");
  setLocalAssetRestoreButtonsVisible(false);

  const inventory = await scanLocalAssetDirectory(directoryHandle);
  localAssetInventory = inventory;
  window.openUoLocalAssets = inventory;
  setActiveBrowserAssetStore(
    createBrowserAssetStore(inventory, {
      kind: "directory-handle",
      source: "local-directory",
    }),
  );
  await refreshClientVersionFromAssets(browserAssetStore);
  renderLocalAssetInventory(inventory);

  let persistenceLabel = "";
  if (source === "restored") {
    persistenceLabel = "restored";
  } else if (persist) {
    const saved = await persistLocalAssetDirectoryHandle(directoryHandle);
    persistenceLabel = saved ? "saved" : "session only";
  }

  const status = localAssetInventoryStatus(inventory);
  const productStatus = localAssetInventoryProductStatus(inventory, persistenceLabel);
  setLocalAssetDirectoryMessage(persistenceLabel ? `${status}, ${persistenceLabel}` : status, {
    productMessage: productStatus,
  });
  setText(elements.assetState, localAssetInventorySummary(inventory));
  updateAccountLoginControls();

  if (supportsBrowserAssetStorage()) {
    try {
      setLocalAssetDirectoryMessage("Importing UO assets into browser storage", {
        productMessage: "Preparing Browser Assets",
      });
      const importResult = await importLocalAssetInventoryToBrowserStore(inventory);
      if (importResult?.inventory?.ready) {
        setActiveBrowserAssetStore(
          createBrowserAssetStore(importResult.inventory, {
            kind: "opfs",
            source: "local-import",
          }),
        );
        await refreshClientVersionFromAssets(browserAssetStore);
        renderLocalAssetInventory(importResult.inventory);
        const importStatus =
          importResult.failed > 0
            ? `${browserAssetInventoryStatus(importResult.inventory)}, ${importResult.failed} failed import(s)`
            : `${browserAssetInventoryStatus(importResult.inventory)}, imported`;
        setLocalAssetDirectoryMessage(importStatus, {
          productMessage: "Browser Assets Ready",
        });
        setText(elements.assetState, browserAssetInventorySummary(importResult.inventory));
      }
    } catch (error) {
      setBrowserAssetBootstrapState({
        ready: browserAssetStore.ready,
        status: "OPFS import failed, using folder",
      });
      setLocalAssetDirectoryMessage("Browser import failed, using selected folder", {
        productMessage: productStatus,
      });
      setError(errorMessage(error));
      console.warn("OpenUO browser asset import failed", error);
    }
  } else {
    setBrowserAssetBootstrapState({
      supported: false,
      ready: browserAssetStore.ready,
      status: "OPFS unsupported, using folder",
      storeKind: browserAssetStore.kind,
      source: browserAssetStore.source,
      fileCount: inventory.records.length,
      missingRequired: [...inventory.missingRequired],
    });
  }

  await loadOfficialLoginFontsFromAssets();
  if (typeof loadOfficialCursorFromAssets === "function") {
    await loadOfficialCursorFromAssets();
  }

  await loadOfficialLoginGumpsFromAssets();
  await bootstrapWorldMapResources();
}

function setLocalAssetPickerBusy(busy) {
  const supported = supportsLocalAssetDirectoryPicker();
  elements.selectUoFolderButtons.forEach((button) => {
    button.disabled = busy || !supported;
  });
  elements.restoreUoFolderButtons.forEach((button) => {
    button.disabled = busy || !supported || !restoredLocalAssetDirectoryHandle;
  });
}

function setLocalAssetSelectButtonLabel(state) {
  const label = LOCAL_ASSET_PICKER_LABELS[state] || LOCAL_ASSET_PICKER_LABELS.select;
  elements.selectUoFolderButtons.forEach((button) => {
    button.textContent = label;
  });
}

function setLocalAssetRestoreButtonsVisible(visible) {
  const supported = supportsLocalAssetDirectoryPicker();
  elements.assetPickers.forEach((picker) => {
    picker.classList.toggle("needs-restore", visible);
  });
  elements.restoreUoFolderButtons.forEach((button) => {
    button.hidden = !visible;
    button.disabled = !visible || !supported || !restoredLocalAssetDirectoryHandle;
  });
}

function localAssetDirectoryName(directoryHandle) {
  return directoryHandle?.name || "Last UO folder";
}

async function queryLocalAssetDirectoryPermission(directoryHandle) {
  if (typeof directoryHandle.queryPermission !== "function") {
    return "granted";
  }

  return directoryHandle.queryPermission({ mode: "read" });
}

async function requestLocalAssetDirectoryPermission(directoryHandle) {
  if (typeof directoryHandle.requestPermission !== "function") {
    return queryLocalAssetDirectoryPermission(directoryHandle);
  }

  return directoryHandle.requestPermission({ mode: "read" });
}

async function persistLocalAssetDirectoryHandle(directoryHandle) {
  if (!supportsLocalAssetDirectoryPersistence()) {
    return false;
  }

  try {
    await writeLocalAssetHandleRecord({
      directoryHandle,
      savedAt: new Date().toISOString(),
    });
    return true;
  } catch (error) {
    console.warn("OpenUO local asset folder persistence failed", error);
    return false;
  }
}

async function readPersistedLocalAssetDirectoryHandle() {
  const record = await readLocalAssetHandleRecord();
  if (!record) {
    return null;
  }

  return record.directoryHandle || record;
}

function openLocalAssetHandleDatabase() {
  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open(LOCAL_ASSET_HANDLE_DB, LOCAL_ASSET_HANDLE_DB_VERSION);

    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(LOCAL_ASSET_HANDLE_STORE)) {
        database.createObjectStore(LOCAL_ASSET_HANDLE_STORE);
      }
    };

    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error("failed to open local asset handle database"));
  });
}

async function readLocalAssetHandleRecord() {
  const database = await openLocalAssetHandleDatabase();
  try {
    return await new Promise((resolve, reject) => {
      const transaction = database.transaction(LOCAL_ASSET_HANDLE_STORE, "readonly");
      const store = transaction.objectStore(LOCAL_ASSET_HANDLE_STORE);
      const request = store.get(LOCAL_ASSET_HANDLE_KEY);
      let record = null;

      request.onsuccess = () => {
        record = request.result || null;
      };
      request.onerror = () =>
        reject(request.error || transaction.error || new Error("failed to read local asset handle"));
      transaction.oncomplete = () => resolve(record);
      transaction.onerror = () => reject(transaction.error || new Error("local asset handle read failed"));
      transaction.onabort = () => reject(transaction.error || new Error("local asset handle read aborted"));
    });
  } finally {
    database.close();
  }
}

async function writeLocalAssetHandleRecord(record) {
  const database = await openLocalAssetHandleDatabase();
  try {
    await new Promise((resolve, reject) => {
      const transaction = database.transaction(LOCAL_ASSET_HANDLE_STORE, "readwrite");
      const store = transaction.objectStore(LOCAL_ASSET_HANDLE_STORE);
      const request = store.put(record, LOCAL_ASSET_HANDLE_KEY);

      request.onerror = () =>
        reject(request.error || transaction.error || new Error("failed to write local asset handle"));
      transaction.oncomplete = () => resolve();
      transaction.onerror = () => reject(transaction.error || new Error("local asset handle write failed"));
      transaction.onabort = () => reject(transaction.error || new Error("local asset handle write aborted"));
    });
  } finally {
    database.close();
  }
}

async function openBrowserAssetStorageDirectory() {
  if (!supportsBrowserAssetStorage()) {
    throw new Error("browser asset storage is unsupported");
  }

  const root = await navigator.storage.getDirectory();
  return root.getDirectoryHandle(BROWSER_ASSET_STORE_DIR, { create: true });
}

async function restoreBrowserAssetStore(importedDirectory = null) {
  if (!supportsBrowserAssetStorage()) {
    setBrowserAssetBootstrapState({
      supported: false,
      ready: false,
      status: "OPFS unsupported",
    });
    return false;
  }

  try {
    setBrowserAssetBootstrapState({
      supported: true,
      status: "Checking browser asset store",
    });
    const directoryHandle = importedDirectory || await openBrowserAssetStorageDirectory();
    const inventory = await scanBrowserAssetStorageDirectory(directoryHandle);
    if (!inventory.ready) {
      const status =
        inventory.records.length === 0 ? "Browser asset store empty" : "Browser asset store missing required assets";
      setBrowserAssetBootstrapState({
        ready: false,
        status,
        storeKind: "opfs",
        source: "opfs",
        fileCount: inventory.records.length,
        missingRequired: [...inventory.missingRequired],
      });
      setText(elements.assetState, inventory.records.length === 0 ? "Browser assets empty" : "Browser assets missing");
      return false;
    }

    const appliedManifest = await readAppliedAssetManifest(directoryHandle);
    // An imported 7.x library was already accepted at bind time. CDN copies still require the pinned hashes.
    if (appliedManifest && !importedDirectory) {
      const strictManifestValid = await validateStrictManifestResources(directoryHandle, appliedManifest);
      if (!strictManifestValid) {
        setBrowserAssetBootstrapState({
          ready: false,
          status: "Browser asset store needs CDN verification",
          storeKind: "opfs",
          source: "cdn",
          fileCount: inventory.records.length,
        });
        setText(elements.assetState, "Browser assets need verification");
        return false;
      }
    }
    setActiveBrowserAssetStore(
      createBrowserAssetStore(inventory, {
        kind: "opfs",
        source: appliedManifest ? "cdn" : "opfs",
      }),
    );
    await refreshClientVersionFromAssets(browserAssetStore);
    setBrowserAssetBootstrapState({
      manifestVersion: appliedManifest?.version || "",
      manifestResourceCount: appliedManifest?.resources?.length || 0,
    });
    renderLocalAssetInventory(inventory);
    setLocalAssetDirectoryMessage(browserAssetInventoryStatus(inventory), {
      productMessage: "Browser Assets Ready",
    });
    setText(elements.assetState, browserAssetInventorySummary(inventory));
    await loadOfficialLoginFontsFromAssets();
    await loadOfficialLoginGumpsFromAssets();
    await loadOfficialCursorFromAssets();
    await bootstrapWorldMapResources();
    return true;
  } catch (error) {
    setBrowserAssetBootstrapState({
      ready: false,
      status: "Browser asset restore failed",
    });
    setText(elements.assetState, "Browser asset restore failed");
    console.warn("OpenUO browser asset store restore failed", error);
    return false;
  }
}

async function validateStrictManifestResources(directoryHandle, appliedManifest) {
  for (const resourceName of MANIFEST_STRICT_HASH_RESOURCE_NAMES) {
    const resource = appliedManifest.resourcesByName?.get(resourceName);
    if (!resource) {
      continue;
    }

    try {
      const file = await (await getFileHandleByAssetPath(directoryHandle, resource.name)).getFile();
      if (file.size !== resource.size) {
        return false;
      }

      const actualSha256 = await sha256Bytes(new Uint8Array(await file.arrayBuffer()));
      if (actualSha256 !== resource.sha256) {
        return false;
      }
    } catch (error) {
      if (error?.name === "NotFoundError") {
        return false;
      }
      throw error;
    }
  }

  return true;
}

async function syncBrowserAssetStoreFromConfiguredCdn() {
  let assetCdnUrl = "";
  try {
    assetCdnUrl = configuredAssetCdn();
  } catch (error) {
    setAssetCdnState("Invalid asset CDN URL");
    setError(errorMessage(error));
    return false;
  }

  if (!assetCdnUrl) {
    return false;
  }

  return syncBrowserAssetStoreFromCdn(assetCdnUrl);
}

async function syncBrowserAssetStoreFromCdn(assetCdnUrl, options = {}) {
  let normalizedCdnUrl = "";
  let manifestPath = ASSET_MANIFEST_FILE;
  try {
    normalizedCdnUrl = normalizeAssetCdnUrl(assetCdnUrl);
    manifestPath = normalizeAssetManifestPath(options.manifestPath || ASSET_MANIFEST_FILE);
  } catch (error) {
    setAssetCdnState("Invalid asset CDN URL");
    setError(errorMessage(error));
    return false;
  }

  if (!normalizedCdnUrl) {
    return false;
  }

  if (!supportsBrowserAssetStorage()) {
    setAssetCdnState("Asset CDN requires OPFS support");
    setBrowserAssetBootstrapState({
      supported: false,
      ready: false,
      status: "Asset CDN requires OPFS",
      cdnBaseUrl: normalizedCdnUrl,
      manifestPath,
    });
    return false;
  }

  try {
    setAssetCdnState("Fetching asset manifest");
    setBrowserAssetBootstrapState({
      supported: true,
      ready: false,
      status: "Fetching asset manifest",
      storeKind: "opfs",
      source: "cdn",
      cdnBaseUrl: normalizedCdnUrl,
      manifestPath,
    });
    const result = await navigator.locks.request("open-uo-cdn-sync", async () =>
      syncBrowserAssetStoreFromManifest(normalizedCdnUrl, await fetchAssetManifest(normalizedCdnUrl, manifestPath)));
    setAssetCdnState(
      result.failed > 0
        ? `Asset CDN synced with ${result.failed} failure(s)`
        : `Asset CDN ready, ${result.downloaded} downloaded, ${result.skipped} current`,
    );
    return result.failed === 0 && result.inventory.ready;
  } catch (error) {
    setAssetCdnState("Asset CDN sync failed");
    setBrowserAssetBootstrapState({
      ready: browserAssetStore.ready,
      status: "Asset CDN sync failed",
      cdnBaseUrl: normalizedCdnUrl,
      manifestPath,
    });
    setError(errorMessage(error));
    console.warn("OpenUO asset CDN sync failed", error);
    return false;
  }
}

async function fetchAssetManifest(assetCdnUrl, manifestPath = ASSET_MANIFEST_FILE) {
  const response = await fetch(assetManifestUrl(assetCdnUrl, manifestPath), {
    cache: "no-cache",
  });
  if (!response.ok) {
    throw new Error(`asset manifest request failed with HTTP ${response.status}`);
  }

  return normalizeAssetManifest(await response.json());
}

function normalizeAssetManifest(manifest) {
  if (!manifest || typeof manifest !== "object") {
    throw new Error("asset manifest must be an object");
  }

  if (manifest.schema !== ASSET_MANIFEST_SCHEMA) {
    throw new Error(`unsupported asset manifest schema ${manifest.schema || "missing"}`);
  }

  if (!Array.isArray(manifest.resources)) {
    throw new Error("asset manifest resources must be an array");
  }

  return {
    schema: manifest.schema,
    version: String(manifest.version || "dev"),
    generatedAtUnix: Number(manifest.generatedAtUnix || 0),
    resources: manifest.resources.map(normalizeAssetManifestResource).filter(resource => resource.name !== "artlegacymul.uop"),
  };
}

function normalizeAssetManifestResource(resource, index) {
  if (!resource || typeof resource !== "object") {
    throw new Error(`asset manifest resource ${index} must be an object`);
  }

  let name = "";
  try {
    name = normalizeAssetPath(resource.name || "");
  } catch (error) {
    throw new Error(`asset manifest resource ${index} has invalid name`);
  }
  const path = String(resource.path || resource.name || "").trim().replaceAll("\\", "/");
  const kind = String(resource.kind || classifyLocalAssetFile(name) || "asset");
  const size = Number(resource.size);
  const sha256 = String(resource.sha256 || "").toLowerCase();

  if (!path || path.split("/").some((segment) => segment === "..")) {
    throw new Error(`asset manifest resource ${name} has invalid path`);
  }

  if (!Number.isSafeInteger(size) || size < 0) {
    throw new Error(`asset manifest resource ${name} has invalid size`);
  }

  if (!isSha256Hex(sha256)) {
    throw new Error(`asset manifest resource ${name} has invalid sha256`);
  }

  return {
    name,
    path,
    kind,
    size,
    sha256,
  };
}

async function syncBrowserAssetStoreFromManifest(assetCdnUrl, manifest) {
  const directoryHandle = await openBrowserAssetStorageDirectory();
  const appliedManifest = await readAppliedAssetManifest(directoryHandle);
  let downloaded = 0;
  const progress = await openDownloadProgress(await navigator.storage.getDirectory());

  setBrowserAssetBootstrapState({
    status: "Checking asset manifest",
    manifestVersion: manifest.version,
    manifestResourceCount: manifest.resources.length, downloadTotal: manifest.resources.length,
    downloadResourceTotal: 0,
    downloadBytesTotal: 0,
    downloadBytesCompleted: 0,
    downloadPercent: 0,
    downloaded: 0,
    skipped: 0,
    failed: 0,
    currentResource: "",
    currentResourceBytesDownloaded: 0,
    currentResourceBytesTotal: 0,
    retryAttempt: 0,
    downloadMode: "none",
  });

  await progress.discardObsolete(manifest.resources);
  const plan = await planCdnDownload(manifest, progress, appliedManifest, resource =>
    manifestResourceNeedsDownload(directoryHandle, resource, progress.pending ? null : appliedManifest));
  const resourcesToDownload = plan.missing;
  const skipped = plan.current;
  let downloadBytesCompleted = 0;
  let downloadBytesTotal = plan.totalBytes - plan.savedBytes;
  setBrowserAssetBootstrapState({ skipped, downloadBytesCompleted, downloadBytesTotal,
    downloadResourceTotal: resourcesToDownload.length });
  const lastUse = new Map(resourcesToDownload.map(({ resource }) => [resource.sha256, resource]));
  for (let { resource, offset } of resourcesToDownload) {
    let currentResourceBytes = offset;
    try {
      setBrowserAssetBootstrapState({
        status: assetCdnDownloadStatus(
          resource.name,
          offset,
          resource.size,
          downloadBytesCompleted,
          downloadBytesTotal,
        ),
        currentResource: resource.name,
        currentResourceBytesDownloaded: offset,
        currentResourceBytesTotal: resource.size,
        retryAttempt: 0,
        downloadMode: "starting",
      });
      setAssetCdnState(
        assetCdnDownloadStatus(resource.name, offset, resource.size, downloadBytesCompleted, downloadBytesTotal),
      );

      const bytes = await downloadAndVerifyManifestResource(assetCdnUrl, resource, {
        progress, resumeOffset: offset,
        onRestart() {
          downloadBytesCompleted += resource.size - offset;
          downloadBytesTotal += resource.size;
          offset = 0;
          currentResourceBytes = 0;
        },
        onRepeatedBytes(count) { downloadBytesCompleted += count; downloadBytesTotal += count; },
        onProgress(progress) {
          currentResourceBytes = progress.resourceBytesDownloaded;
          const completed = downloadBytesCompleted + currentResourceBytes - offset;
          const status = assetCdnDownloadStatus(
            resource.name,
            progress.resourceBytesDownloaded,
            progress.resourceBytesTotal,
            completed,
            downloadBytesTotal,
            progress.retryAttempt,
          );
          setBrowserAssetBootstrapState({
            status,
            downloadBytesCompleted: completed,
            downloadBytesTotal,
            downloadPercent: progressPercent(completed, downloadBytesTotal),
            currentResource: resource.name,
            currentResourceBytesDownloaded: progress.resourceBytesDownloaded,
            currentResourceBytesTotal: progress.resourceBytesTotal,
            retryAttempt: progress.retryAttempt,
            downloadMode: progress.mode,
          });
          setAssetCdnState(status);
        },
      });
      await writeBytesToBrowserStore(directoryHandle, resource.name, bytes);
      if (lastUse.get(resource.sha256) === resource) await progress.releaseParts(resource.sha256);
      downloaded += 1;
      downloadBytesCompleted += resource.size - offset;
      setBrowserAssetBootstrapState({
        downloaded,
        failed: 0,
        downloadBytesCompleted,
        downloadPercent: progressPercent(downloadBytesCompleted, downloadBytesTotal),
        currentResource: "",
        currentResourceBytesDownloaded: 0,
        currentResourceBytesTotal: 0,
        retryAttempt: 0,
        downloadMode: "idle",
      });
    } catch (error) {
      const completed = downloadBytesCompleted + currentResourceBytes - offset;
      setBrowserAssetBootstrapState({
        failed: 1, downloadBytesTotal, downloadBytesCompleted: completed,
        downloadPercent: progressPercent(completed, downloadBytesTotal),
        currentResource: resource.name,
        currentResourceBytesDownloaded: currentResourceBytes,
        currentResourceBytesTotal: resource.size,
        retryAttempt: 0,
        downloadMode: "failed",
      });
      console.warn(`OpenUO failed to sync asset ${resource.name}`, error);
      throw error;
    }
  }

  await writeAppliedAssetManifest(directoryHandle, manifest);
  await progress.clear();

  const inventory = await scanBrowserAssetStorageDirectory(directoryHandle);
  setActiveBrowserAssetStore(
    createBrowserAssetStore(inventory, {
      kind: "opfs",
      source: "cdn",
      cdn: { baseUrl: assetCdnUrl, manifest },
    }),
  );
  await refreshClientVersionFromAssets(browserAssetStore);
  renderLocalAssetInventory(inventory);
  setLocalAssetDirectoryMessage(browserAssetInventoryStatus(inventory), {
    productMessage: "Browser Assets Ready",
  });
  setText(elements.assetState, browserAssetInventorySummary(inventory));
  setBrowserAssetBootstrapState({
    ready: inventory.ready,
    status: "Asset CDN synced",
    storeKind: "opfs",
    source: "cdn",
    cdnBaseUrl: assetCdnUrl,
    fileCount: inventory.records.length,
    manifestVersion: manifest.version,
    manifestResourceCount: manifest.resources.length,
    downloaded,
    skipped,
    failed: 0,
    downloadTotal: manifest.resources.length,
    downloadResourceTotal: resourcesToDownload.length,
    downloadBytesTotal,
    downloadBytesCompleted,
    downloadPercent: progressPercent(downloadBytesCompleted, downloadBytesTotal),
    currentResource: "",
    currentResourceBytesDownloaded: 0,
    currentResourceBytesTotal: 0,
    retryAttempt: 0,
    downloadMode: "complete",
    missingRequired: [...inventory.missingRequired],
  });
  setBrowserAssetBootstrapState({
    status: "Loading font profile",
    downloadMode: "profile-fonts",
  });
  await loadOfficialLoginFontsFromAssets();
  setBrowserAssetBootstrapState({
    status: "Loading gump profile",
    downloadMode: "profile-gumps",
  });
  await loadOfficialLoginGumpsFromAssets();
  setBrowserAssetBootstrapState({
    status: "Loading cursor profile",
    downloadMode: "profile-cursors",
  });
  await loadOfficialCursorFromAssets();
  setBrowserAssetBootstrapState({
    status: "Loading world profile",
    downloadMode: "profile-world",
  });
  await bootstrapWorldMapResources();
  setBrowserAssetBootstrapState({
    status: "Runtime profile ready",
    downloadMode: "profile-ready",
  });

  return {
    inventory,
    downloaded,
    skipped,
    failed: 0,
    downloadBytesTotal,
    downloadBytesCompleted,
  };
}

async function manifestResourceNeedsDownload(directoryHandle, resource, appliedManifest) {
  let file = null;
  try {
    file = await (await getFileHandleByAssetPath(directoryHandle, resource.name)).getFile();
  } catch (error) {
    if (error?.name === "NotFoundError") {
      return true;
    }
    throw error;
  }

  if (file.size !== resource.size) {
    return true;
  }

  const applied = appliedManifest?.resourcesByName?.get(resource.name);
  if (!MANIFEST_STRICT_HASH_RESOURCE_NAMES.has(resource.name)
    && applied?.size === resource.size && applied.sha256 === resource.sha256) return false;
  return await sha256Bytes(new Uint8Array(await file.arrayBuffer())) !== resource.sha256;
}

async function downloadAndVerifyManifestResource(assetCdnUrl, resource, options = {}) {
  const url = new URL(resource.path, assetCdnUrl);
  if (url.protocol !== "http:" && url.protocol !== "https:") {
    throw new Error(`asset ${resource.name} URL must use http or https`);
  }

  const bytes = await downloadManifestResourceBytes(url, resource, options);
  if (bytes.byteLength !== resource.size) {
    throw new Error(`asset ${resource.name} size mismatch ${bytes.byteLength} != ${resource.size}`);
  }

  const sha256 = await sha256Bytes(bytes);
  if (sha256 !== resource.sha256) {
    await options.progress?.releaseParts(resource.sha256);
    if (options.resumeOffset > 0) {
      options.onRestart?.();
      return downloadAndVerifyManifestResource(assetCdnUrl, resource, { ...options, resumeOffset: 0 });
    }
    throw new Error(`asset ${resource.name} sha256 mismatch`);
  }

  return bytes;
}

async function downloadManifestResourceBytes(url, resource, options = {}) {
  const saved = await options.progress?.parts(resource);
  const chunks = saved?.parts || [];
  let offset = saved?.offset || 0;
  const append = async (bytes, mode) => {
    chunks.push(options.progress ? await options.progress.append(resource, offset, bytes) : bytes);
    offset += bytes.byteLength;
    notifyAssetCdnDownloadProgress(resource, options, { mode, resourceBytesDownloaded: offset });
  };
  while (offset < resource.size) {
    const end = Math.min(offset + ASSET_CDN_DOWNLOAD_CHUNK_SIZE, resource.size) - 1;
    try {
      await fetchManifestResourceRangeWithRetry(url, resource, () => offset, end, options, append);
    } catch (error) {
      if (offset || !error.rangeUnsupported) throw error;
      const response = await fetchWholeManifestResourceWithRetry(url, resource, options, error);
      if (response.bytes.byteLength !== resource.size) throw new Error("incorrect full asset length");
      await append(response.bytes, "full-fallback");
    }
  }
  return new Uint8Array(await new Blob(chunks).arrayBuffer());
}

async function fetchManifestResourceRangeWithRetry(url, resource, position, end, options, append) {
  return retryAssetCdnOperation(resource, options, async () => {
    const start = position();
    const response = await fetch(url.toString(), { cache: "no-cache", headers: { Range: `bytes=${start}-${end}` } });
    if (response.status === 200) {
      // A full-response-only origin can still finish a previously staged prefix.
      let skip = start;
      return consumeDownloadResponse(response, resource.size, async bytes => {
        const consumed = Math.min(skip, bytes.length);
        skip -= consumed;
        if (consumed) options.onRepeatedBytes?.(consumed);
        if (consumed < bytes.length) await append(bytes.subarray(consumed), "full-fallback");
      });
    }
    if (response.status !== 206) {
      await response.body?.cancel();
      const error = assetCdnHttpError(resource, response.status);
      error.rangeUnsupported = [400, 405, 416, 501].includes(response.status);
      throw error;
    }
    if (response.headers.get("Content-Range") !== `bytes ${start}-${end}/${resource.size}`) {
      await response.body?.cancel();
      throw new Error(`invalid Content-Range for ${resource.name}`);
    }
    await consumeDownloadResponse(response, end - start + 1, bytes => append(bytes, "range"));
  }, { mode: "range", get resourceBytesDownloaded() { return position(); } });
}

async function fetchWholeManifestResourceWithRetry(url, resource, options = {}, cause = null) {
  if (cause) {
    console.warn(
      `OpenUO asset ${resource.name} range download failed, falling back to full download`,
      cause,
    );
  }

  return retryAssetCdnOperation(
    resource,
    options,
    async () => {
      const response = await fetch(url.toString(), {
        cache: "no-cache",
      });
      if (!response.ok) {
        throw assetCdnHttpError(resource, response.status);
      }

      return {
        bytes: new Uint8Array(await response.arrayBuffer()),
        fullBody: true,
      };
    },
    {
      mode: "full-fallback",
      resourceBytesDownloaded: 0,
    },
  );
}

async function retryAssetCdnOperation(resource, options, operation, progress) {
  let lastError = null;

  for (let attempt = 1; attempt <= ASSET_CDN_CHUNK_RETRY_LIMIT; attempt += 1) {
    try {
      if (attempt > 1) {
        notifyAssetCdnDownloadProgress(resource, options, {
          ...progress,
          retryAttempt: attempt,
        });
        await sleep(ASSET_CDN_RETRY_BASE_DELAY_MS * 2 ** (attempt - 2));
      }

      return await operation();
    } catch (error) {
      lastError = error;
      if (attempt >= ASSET_CDN_CHUNK_RETRY_LIMIT || !assetCdnErrorCanRetry(error)) {
        throw error;
      }
    }
  }

  throw lastError || new Error(`asset ${resource.name} CDN request failed`);
}

function notifyAssetCdnDownloadProgress(resource, options, progress) {
  options.onProgress?.({
    resource,
    mode: progress.mode,
    resourceBytesDownloaded: progress.resourceBytesDownloaded,
    resourceBytesTotal: resource.size, retryAttempt: progress.retryAttempt || 0,
  });
}

function assetCdnHttpError(resource, status) {
  const error = new Error(`asset ${resource.name} request failed with HTTP ${status}`);
  error.retryable = status === 408 || status === 429 || status >= 500;
  return error;
}

function assetCdnErrorCanRetry(error) {
  return error?.retryable !== false && !["QuotaExceededError", "NotAllowedError"].includes(error?.name);
}

function assetCdnDownloadStatus(
  resourceName,
  resourceBytesDownloaded,
  resourceBytesTotal,
  downloadBytesCompleted,
  downloadBytesTotal,
  retryAttempt = 0,
) {
  const resourceProgress = `${formatByteCount(resourceBytesDownloaded)}/${formatByteCount(resourceBytesTotal)}`;
  const totalProgress =
    downloadBytesTotal > 0
      ? `, total ${formatByteCount(downloadBytesCompleted)}/${formatByteCount(downloadBytesTotal)} (${progressPercent(
          downloadBytesCompleted,
          downloadBytesTotal,
        )}%)`
      : "";
  const retry = retryAttempt > 1 ? `, retry ${retryAttempt}/${ASSET_CDN_CHUNK_RETRY_LIMIT}` : "";

  return `Downloading ${resourceName} ${resourceProgress} (${progressPercent(
    resourceBytesDownloaded,
    resourceBytesTotal,
  )}%)${totalProgress}${retry}`;
}

function progressPercent(done, total) {
  if (total <= 0) {
    return 100;
  }

  return Math.max(0, Math.min(100, Math.floor((done / total) * 100)));
}

function formatByteCount(bytes) {
  const value = Number(bytes) || 0;
  const units = ["B", "KiB", "MiB", "GiB"];
  let unitIndex = 0;
  let scaled = value;

  while (scaled >= 1024 && unitIndex + 1 < units.length) {
    scaled /= 1024;
    unitIndex += 1;
  }

  if (unitIndex === 0) {
    return `${value} ${units[unitIndex]}`;
  }

  return `${scaled.toFixed(scaled >= 10 ? 1 : 2)} ${units[unitIndex]}`;
}

function sleep(ms) {
  return new Promise((resolve) => {
    setTimeout(resolve, Math.max(0, ms));
  });
}

async function writeBytesToBrowserStore(directoryHandle, name, bytes) {
  const targetHandle = await getOrCreateFileHandleByAssetPath(directoryHandle, name);
  let writable = null;
  try {
    writable = await targetHandle.createWritable({ keepExistingData: false });
    await writable.write(bytes);
    await writable.close();
    writable = null;
  } finally {
    if (writable && typeof writable.abort === "function") {
      await writable.abort();
    }
  }
}

async function getFileHandleByAssetPath(directoryHandle, path) {
  const segments = assetPathSegments(path);
  let currentDirectory = directoryHandle;
  for (const segment of segments.slice(0, -1)) {
    currentDirectory = await currentDirectory.getDirectoryHandle(segment);
  }
  return currentDirectory.getFileHandle(segments[segments.length - 1]);
}

async function getOrCreateFileHandleByAssetPath(directoryHandle, path) {
  const segments = assetPathSegments(path);
  let currentDirectory = directoryHandle;
  for (const segment of segments.slice(0, -1)) {
    currentDirectory = await currentDirectory.getDirectoryHandle(segment, { create: true });
  }
  return currentDirectory.getFileHandle(segments[segments.length - 1], { create: true });
}

async function readAppliedAssetManifest(directoryHandle) {
  try {
    const handle = await directoryHandle.getFileHandle(APPLIED_ASSET_MANIFEST_FILE);
    const file = await handle.getFile();
    return normalizeAppliedAssetManifest(JSON.parse(await file.text()));
  } catch (error) {
    if (error?.name === "NotFoundError") {
      return null;
    }
    console.warn("OpenUO applied asset manifest read failed", error);
    return null;
  }
}

function normalizeAppliedAssetManifest(manifest) {
  const normalized = normalizeAssetManifest(manifest);
  normalized.resourcesByName = new Map(normalized.resources.map((resource) => [resource.name, resource]));
  return normalized;
}

async function writeAppliedAssetManifest(directoryHandle, manifest) {
  const metadata = {
    schema: manifest.schema,
    version: manifest.version,
    generatedAtUnix: manifest.generatedAtUnix,
    appliedAtUnix: Math.floor(Date.now() / 1000),
    resources: manifest.resources.map((resource) => ({
      name: resource.name,
      path: resource.path,
      kind: resource.kind,
      size: resource.size,
      sha256: resource.sha256,
    })),
  };
  const handle = await directoryHandle.getFileHandle(APPLIED_ASSET_MANIFEST_FILE, { create: true });
  let writable = null;
  try {
    writable = await handle.createWritable({ keepExistingData: false });
    await writable.write(JSON.stringify(metadata, null, 2));
    await writable.close();
    writable = null;
  } finally {
    if (writable && typeof writable.abort === "function") {
      await writable.abort();
    }
  }
}

async function sha256Bytes(bytes) {
  if (!window.crypto?.subtle) {
    throw new Error("Web Crypto SHA-256 is unsupported");
  }

  const digest = await window.crypto.subtle.digest("SHA-256", bytes);
  return hexLowerBytes(new Uint8Array(digest));
}

function hexLowerBytes(bytes) {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function isSha256Hex(value) {
  return /^[0-9a-f]{64}$/.test(value);
}

async function importLocalAssetInventoryToBrowserStore(inventory) {
  if (!supportsBrowserAssetStorage()) {
    return null;
  }

  if (!inventory.authorized || inventory.records.length === 0) {
    return null;
  }

  const directoryHandle = await openBrowserAssetStorageDirectory();
  const failures = [];
  let imported = 0;
  setBrowserAssetBootstrapState({
    supported: true,
    ready: false,
    status: "Importing UO assets",
    storeKind: "opfs",
    source: "local-import",
    fileCount: inventory.records.length,
    imported: 0,
    failed: 0,
  });

  for (const record of inventory.records) {
    const sourceHandle = inventory.files.get(record.normalizedName);
    if (!sourceHandle) {
      failures.push({ name: record.name, message: "source handle missing" });
      continue;
    }

    try {
      await copyAssetFileHandleToBrowserStore(sourceHandle, directoryHandle, record.normalizedName);
      imported += 1;
      setBrowserAssetBootstrapState({
        imported,
        failed: failures.length,
        status: `Importing UO assets ${imported}/${inventory.records.length}`,
      });
    } catch (error) {
      failures.push({
        name: record.name,
        message: errorMessage(error),
      });
      setBrowserAssetBootstrapState({
        imported,
        failed: failures.length,
      });
      console.warn(`OpenUO failed to import asset ${record.name}`, error);
    }
  }

  const importedInventory = await scanBrowserAssetStorageDirectory(directoryHandle);
  setBrowserAssetBootstrapState({
    ready: importedInventory.ready,
    status: failures.length > 0 ? "Browser asset import completed with errors" : "Browser asset import completed",
    storeKind: "opfs",
    source: "local-import",
    fileCount: importedInventory.records.length,
    imported,
    failed: failures.length,
    missingRequired: [...importedInventory.missingRequired],
  });

  return {
    inventory: importedInventory,
    imported,
    failed: failures.length,
    failures,
  };
}

async function copyAssetFileHandleToBrowserStore(sourceHandle, targetDirectoryHandle, targetName) {
  const sourceFile = await sourceHandle.getFile();
  const targetHandle = await getOrCreateFileHandleByAssetPath(targetDirectoryHandle, targetName);
  let writable = null;
  try {
    writable = await targetHandle.createWritable({ keepExistingData: false });
    await writable.write(sourceFile);
    await writable.close();
    writable = null;
  } finally {
    if (writable && typeof writable.abort === "function") {
      await writable.abort();
    }
  }
}

async function scanBrowserAssetStorageDirectory(directoryHandle) {
  const inventory = createEmptyBrowserAssetInventory();
  inventory.authorized = true;
  inventory.directoryHandle = directoryHandle;
  inventory.directoryName = BROWSER_ASSET_STORE_LABEL;

  for await (const [name, handle] of iterateLocalAssetFileEntries(directoryHandle)) {
    const kind = classifyLocalAssetFile(name);
    if (!kind) {
      continue;
    }

    const normalizedName = normalizeAssetPath(name);
    inventory.files.set(normalizedName, handle);
    inventory.records.push({
      name,
      normalizedName,
      kind,
    });
  }

  return finalizeAssetInventory(inventory);
}

async function scanLocalAssetDirectory(directoryHandle) {
  const inventory = createEmptyLocalAssetInventory();
  inventory.authorized = true;
  inventory.directoryHandle = directoryHandle;
  inventory.directoryName = directoryHandle.name || "UO resource folder";

  for await (const [name, handle] of iterateLocalAssetFileEntries(directoryHandle)) {
    const kind = classifyLocalAssetFile(name);
    if (!kind) {
      continue;
    }

    const normalizedName = normalizeAssetPath(name);
    inventory.files.set(normalizedName, handle);
    inventory.records.push({
      name,
      normalizedName,
      kind,
    });
  }

  return finalizeAssetInventory(inventory);
}

function finalizeAssetInventory(inventory) {
  inventory.records.sort((left, right) => {
    const kindOrder = left.kind.localeCompare(right.kind);
    return kindOrder === 0 ? left.name.localeCompare(right.name) : kindOrder;
  });
  inventory.foundRequired = REQUIRED_LOCAL_ASSET_FILES.filter((name) => inventory.files.has(name));
  inventory.missingRequired = REQUIRED_LOCAL_ASSET_FILES.filter((name) => !inventory.files.has(name));
  inventory.ready = inventory.authorized && inventory.records.length > 0 && inventory.missingRequired.length === 0;
  return inventory;
}

async function* iterateLocalAssetEntries(directoryHandle) {
  if (typeof directoryHandle.entries === "function") {
    for await (const entry of directoryHandle.entries()) {
      yield entry;
    }
    return;
  }

  if (typeof directoryHandle.values === "function") {
    for await (const handle of directoryHandle.values()) {
      yield [handle.name, handle];
    }
    return;
  }

  throw new Error("directory handle iteration is unsupported");
}

async function* iterateLocalAssetFileEntries(directoryHandle, prefix = "") {
  for await (const [name, handle] of iterateLocalAssetEntries(directoryHandle)) {
    const relativeName = prefix ? `${prefix}/${name}` : name;
    if (handle.kind === "file") {
      yield [relativeName, handle];
      continue;
    }
    if (handle.kind === "directory") {
      yield* iterateLocalAssetFileEntries(handle, relativeName);
    }
  }
}

function classifyLocalAssetFile(name) {
  return classifyAssetFile(normalizeAssetPath(name), CLIENT_EXECUTABLE_FILE);
}

function renderLocalAssetInventory(inventory) {
  if (!elements.assetInventory) {
    return;
  }

  if (inventory.records.length === 0) {
    elements.assetInventory.replaceChildren();
    return;
  }

  elements.assetInventory.replaceChildren(
    ...inventory.records.map((record) => {
      const row = document.createElement("div");
      const kind = document.createElement("span");
      const name = document.createElement("strong");
      row.className = "asset-inventory-row";
      kind.textContent = LOCAL_ASSET_KIND_LABELS[record.kind] ?? record.kind;
      name.textContent = record.name;
      row.append(kind, name);
      return row;
    }),
  );
}

function localAssetInventoryStatus(inventory) {
  const required = `${inventory.foundRequired.length}/${REQUIRED_LOCAL_ASSET_FILES.length} key files`;
  const optional = inventory.records.length - inventory.foundRequired.length;
  return `${inventory.directoryName}: ${required}, ${Math.max(0, optional)} optional`;
}

function localAssetInventoryProductStatus(inventory, persistenceLabel = "") {
  const base = inventory.ready
    ? "UO Folder Ready"
    : inventory.records.length > 0
      ? "UO Folder Missing Assets"
      : "UO Folder selected";

  if (persistenceLabel === "restored") {
    return `${base}, restored`;
  }

  if (persistenceLabel === "saved") {
    return `${base}, saved`;
  }

  if (persistenceLabel === "session only") {
    return `${base}, session only`;
  }

  return base;
}

function localAssetInventorySummary(inventory) {
  if (!inventory.authorized) {
    return "No local folder";
  }

  return `${inventory.foundRequired.length}/${REQUIRED_LOCAL_ASSET_FILES.length} key, ${inventory.records.length} file(s)`;
}

function browserAssetInventoryStatus(inventory) {
  const required = `${inventory.foundRequired.length}/${REQUIRED_LOCAL_ASSET_FILES.length} key files`;
  return `${BROWSER_ASSET_STORE_LABEL}: ${required}, ${inventory.records.length} file(s)`;
}

function browserAssetInventorySummary(inventory) {
  if (!inventory.ready) {
    return "Browser assets missing";
  }

  return `${inventory.foundRequired.length}/${REQUIRED_LOCAL_ASSET_FILES.length} key, ${inventory.records.length} browser file(s)`;
}

const worldMapResourceLoader = createWorldMapResourceLoader({
  getStore: () => browserAssetStore,
  getApi: () => wasmApi,
  getMap: () => worldSessionInfo?.map,
  onStart(facet) {
    worldMapDecodeCoordinator.invalidate();
    worldMapDecodeGeneration += 1;
    setWorldMapBootstrap({ ...createEmptyWorldMapBootstrap(), facet, status: "Waiting for current map resources" });
  },
  onResources(resources) {
    setWorldMapBootstrap(applyWorldMapPlayerBlock({ ...resources }));
  },
  prepareMetadata: ensureWorldTileDataBytes,
  decode: decodeCurrentWorldMapBlock,
  onError(facet, error) {
    const status = `Map ${facet} unavailable: ${errorMessage(error)}`;
    setWorldMapBootstrap({ ...createEmptyWorldMapBootstrap(), facet, status });
    if (!worldMapBlock.ready) setWorldMapBlock({ ...createEmptyWorldMapBlock(), status, error: status });
    console.warn("OpenUO map resources unavailable", status);
  },
});

function bootstrapWorldMapResources() {
  return worldMapResourceLoader.load();
}

function setWorldMapBootstrap(next) {
  worldMapBootstrap = next;
  window.openUoWorldMap = worldMapBootstrap;
  updateWorldMapDisplays();
}

function setWorldMapBlock(next) {
  worldMapBlock = next;
  updateWorldMapDecodeDiagnostic();
  window.openUoWorldMapBlock = worldMapBlock;
  if (worldMapBlock.ready) {
    try {
      worldTerrainGenerationGate.invalidate();
      staticArtTextureHost.invalidate();
      worldEffectFrameDriver.invalidate();
      const runtime = ensurePreworldRuntime();
      if (!runtime) {
        throw new Error("World runtime unavailable");
      }
      applyWorldMapWindow(runtime, worldMapBlock, worldMapDecodeGeneration);
    } catch (error) {
      const failure = recordWorldProjectionFailure(error);
      worldProjectionBaseScene = worldProjectionDiagnosticScene(worldMapBlock, failure.diagnostic);
      if (!worldProjectionFrame.active) {
        setWorldTerrainScene(worldProjectionBaseScene);
      }
      updateWorldMapDisplays();
      return;
    }
  }
  // A map generation replaces resources, not browser geometry. Keep the
  // committed viewport and publish the new map through the normal frame gate.
  // Initial entry still needs the viewport's first paired publication.
  updateTerrainSceneFromMapBlock(worldMapBlock, {
    reuseViewport: Boolean(worldViewportHost.current()),
  });
  updateWorldMapDisplays();
  signalWorldReadinessResourceChange("map-window-updated");
}

function setWorldTerrainScene(next) {
  worldTerrainScene = next;
  observeWorldTerrainScene();
}

function observeWorldTerrainScene(options = {}) {
  window.openUoTerrainScene = worldTerrainScene;
  worldRenderer = {
    ...worldRenderer,
    renderMode: worldTerrainScene.renderMode || "pending",
    terrainTiles: worldTerrainScene.ready ? worldTerrainScene.tileCount : 0,
    terrainTextures: terrainTextureCache.loaded,
    terrainTextureRequests: terrainTextureCache.requested,
    terrainAtlasTextures: terrainAtlas.loaded,
    terrainAtlasCapacity: terrainAtlas.capacity,
    staticArtTextures: staticArtTextureCache.loaded,
    staticArtTextureRequests: staticArtTextureCache.requested,
    staticArtAtlasTextures: staticArtAtlas.loaded,
    multiComponentSets: worldMultiComponentCache.loaded,
    multiComponentRequests: worldMultiComponentCache.requested,
    multiComponents: worldTerrainScene.ready ? worldTerrainScene.multiComponentOverlayCount : 0,
    playerAnimationTextures: playerAnimationTextureCache.loaded,
    playerAnimationTextureRequests: playerAnimationTextureCache.requested,
    playerAnimationAtlasTextures: playerAnimationAtlas.loaded,
    staticOverlays: worldTerrainScene.ready ? worldTerrainScene.staticOverlayCount : 0,
    staticOverlayTotal: worldTerrainScene.ready ? worldTerrainScene.staticOverlayTotal : 0,
    objectSprites: worldTerrainScene.ready ? worldTerrainScene.objectSpriteCount : 0,
    objectSpriteTotal: worldTerrainScene.ready ? worldTerrainScene.objectSpriteTotal : 0,
    multiComponentOverlays: worldTerrainScene.ready ? worldTerrainScene.multiComponentOverlayCount : 0,
    lightSources: worldTerrainScene.ready ? worldTerrainScene.lightSourceCount : 0,
    animatedSurfaces: worldTerrainScene.ready ? worldTerrainScene.animatedSurfaceCount : 0,
    effectDrawEntries: worldTerrainScene.ready ? worldTerrainScene.effectDrawEntryCount : 0,
    activeEffects: worldTerrainScene.effectDrawEntryCount || 0,
    unsupportedEffects: 0,
    worldDrawLayer: worldTerrainScene.ready ? worldTerrainScene.worldDrawLayerCount : 0,
    cameraAnchorX: WORLD_CAMERA_ANCHOR_X,
    cameraAnchorY: WORLD_CAMERA_ANCHOR_Y,
    playerRenderReady: Boolean(worldPlayerRenderState.ready),
    playerBody: worldPlayerRenderState.body,
    playerBodyHue: worldPlayerRenderState.bodyHue ?? 0,
    playerEquipmentLayers: worldPlayerRenderState.equipmentLayerCount ?? 0,
    playerEquipmentAnimationIds: worldPlayerRenderState.equipmentAnimationIds || [],
    mobileAnimationMode: worldPlayerRenderState.animationMode || "pending",
    playerMissingResources: worldPlayerRenderState.missingResources?.length ?? 0,
    terrainBlockId: worldTerrainScene.blockId,
    terrainBlocks: worldTerrainScene.ready ? worldTerrainScene.blockCount : 0,
    terrainWindowRadius: worldTerrainScene.ready ? worldTerrainScene.windowRadius : 0,
    playerMarker: Boolean(worldTerrainScene.playerMarker),
    movementTarget: Boolean(movementTargetPreview.active),
  };
  window.openUoRenderer = worldRenderer;
  refreshWorldResourcePreloadState("terrain-scene", { updateStatus: false });

  updateRendererStatus();

  if (worldTerrainScene.ready) {
    if (options.primeResources !== false) {
      const scene = worldTerrainScene;
      if (!sceneTerrainTexturesReady(scene)) {
        if (!terrainPresentPending) {
          terrainPresentPending = true;
          void primeTerrainTextureCache(scene).finally(() => {
            terrainPresentPending = false;
            if (worldTerrainScene === scene && worldRenderer.running) scheduleWorldRenderFrame();
          });
        }
      } else if (worldRenderer.running) {
        scheduleWorldRenderFrame();
      }
      void primeWorldMultiComponentCache(scene);
      void primeStaticArtTextureCache(scene);
      void primePlayerAnimationTextureCache();
    } else if (worldRenderer.running) {
      scheduleWorldRenderFrame();
    }
  } else {
    if (worldRenderer.running) scheduleWorldRenderFrame();
    if (movementTargetPreview.active) setMovementTargetPreview(createEmptyMovementTargetPreview());
  }
}

let terrainPresentPending = false;
function sceneTerrainTexturesReady(scene) {
  let requests = [];
  try {
    requests = terrainTextureRequestsFromScene(scene);
  } catch {
    return true;
  }
  if (!requests.length) return true;
  const textures = terrainTextureCache.textures;
  const resident = terrainTextureCache.residentTextures;
  if (!(textures instanceof Map)) return false;
  return requests.every((request) => textures.has(request.key) || resident?.has(request.key));
}

function setTerrainTextureCache(next, options = {}) {
  terrainTextureCache = next;
  observeTerrainTextureCache(options);
}

function observeTerrainTextureCache(options = {}) {
  window.openUoTerrainTextureCache = terrainTextureCache;
  worldRenderer = {
    ...worldRenderer,
    terrainTextures: terrainTextureCache.loaded,
    terrainTextureRequests: terrainTextureCache.requested,
  };
  window.openUoRenderer = worldRenderer;
  if (textureAtlasMatchesCache(terrainTextureCache, terrainAtlas)) {
    return;
  }
  markTerrainAtlasDirty(
    terrainTextureCache.loaded > 0 ? "Terrain atlas pending rebuild" : "No terrain textures",
  );
  refreshWorldResourcePreloadState("terrain-texture-cache", { updateStatus: false });
  updateRendererStatus();
  if (worldMapBlock.ready && options.refreshProjection !== false) {
    updateTerrainSceneFromMapBlock(worldMapBlock);
  }
}

function setTerrainAtlasState(next) {
  terrainAtlas = next;
  window.openUoTerrainAtlas = terrainAtlas;
  worldRenderer = {
    ...worldRenderer,
    terrainAtlasTextures: next.loaded,
    terrainAtlasCapacity: next.capacity,
  };
  window.openUoRenderer = worldRenderer;
  refreshWorldResourcePreloadState("terrain-atlas", { updateStatus: false });
  updateRendererStatus();
}

function markTerrainAtlasDirty(status) {
  const hasLoadedTextures = terrainTextureCache.loaded > 0;
  const entries = hasLoadedTextures && terrainAtlas.entries instanceof Map ? terrainAtlas.entries : new Map();
  setTerrainAtlasState(
    createEmptyTerrainAtlas({
      ready: hasLoadedTextures && terrainAtlas.ready,
      dirty: hasLoadedTextures,
      status,
      generation: terrainAtlas.generation,
      sourceGeneration: terrainTextureCache.generation,
      requestSignature: terrainTextureCache.requestSignature,
      loaded: entries.size,
      textureKeys: [...entries.keys()],
      entries,
    }),
  );
  if (worldRenderer.running) {
    scheduleWorldRenderFrame();
  }
}

function setWorldStaticArtResourceCache(next, options = {}) {
  worldStaticArtResourceCache = next;
  if (options.resetPresentation === true) {
    staticArtTextureCache = next;
    observeStaticArtTextureCache(options);
  }
}

function observeStaticArtTextureCache(options = {}) {
  if (textureAtlasMatchesCache(staticArtTextureCache, staticArtAtlas)) {
    window.openUoStaticArtTextureCache = staticArtTextureCache;
    return;
  }
  applyStaticArtTextureCacheObserver(staticArtTextureCache, {
    getAtlas: () => staticArtAtlas,
    createDirtyAtlasState: createDirtyStaticArtAtlasState,
    observeCache: (cache) => {
      window.openUoStaticArtTextureCache = cache;
    },
    setAtlasState: setStaticArtAtlasState,
    getRenderer: () => worldRenderer,
    setRenderer: (renderer) => {
      worldRenderer = renderer;
      window.openUoRenderer = renderer;
    },
    refreshPreload: refreshWorldResourcePreloadState,
    updateStatus: updateRendererStatus,
    refreshProjection: refreshWorldObjectSpriteTextureMetadata,
    refreshProjectionEnabled: options.refreshProjection !== false,
  });
}

function setStaticArtAtlasState(next) {
  staticArtAtlas = next;
  window.openUoStaticArtAtlas = staticArtAtlas;
  worldRenderer = {
    ...worldRenderer,
    staticArtAtlasTextures: next.loaded,
  };
  window.openUoRenderer = worldRenderer;
  refreshWorldResourcePreloadState("static-art-atlas", { updateStatus: false });
  if (worldRenderer.running) {
    scheduleWorldRenderFrame();
  }
}

function setWorldMultiComponentCache(next) {
  worldMultiComponentCache = next;
  window.openUoWorldMultiComponentCache = worldMultiComponentCache;
  worldRenderer = {
    ...worldRenderer,
    multiComponentSets: next.loaded,
    multiComponentRequests: next.requested,
  };
  window.openUoRenderer = worldRenderer;
  refreshWorldMultiComponentOverlays();
}

function setPlayerAnimationTextureCache(next) {
  playerAnimationTextureCache = next;
  markPlayerAnimationAtlasDirty(next.loaded > 0 ? "Player animation atlas pending rebuild" : "No player animation textures");
  observePlayerAnimationTextureCache();
  refreshWorldResourcePreloadState("player-animation-texture-cache");
}

function observePlayerAnimationTextureCache() {
  const next = playerAnimationTextureCache;
  window.openUoPlayerAnimationTextureCache = playerAnimationTextureCache;
  const nonTransparentPixels = Array.from(next.textures?.values?.() ?? []).reduce(
    (total, surface) => total + (Number.isSafeInteger(surface.nonTransparentPixelCount) ? surface.nonTransparentPixelCount : 0),
    0,
  );
  worldRenderer = {
    ...worldRenderer,
    playerAnimationTextures: next.loaded,
    playerAnimationTextureRequests: next.requested,
    playerAnimationNonTransparentPixels: nonTransparentPixels,
    playerAnimationSurfaceIntegrity:
      next.ready === true && next.failed === 0 && next.requested === next.loaded && nonTransparentPixels > 0,
  };
  window.openUoRenderer = worldRenderer;
}

function setPlayerAnimationAtlasState(next) {
  playerAnimationAtlas = next;
  observePlayerAnimationAtlasState();
  refreshWorldResourcePreloadState("player-animation-atlas");
}

function observePlayerAnimationAtlasState() {
  const next = playerAnimationAtlas;
  window.openUoPlayerAnimationAtlas = playerAnimationAtlas;
  worldRenderer = {
    ...worldRenderer,
    playerAnimationAtlasTextures: next.loaded,
    playerAnimationAtlasNonTransparentPixels: Number.isSafeInteger(next.nonTransparentPixels)
      ? next.nonTransparentPixels
      : 0,
  };
  window.openUoRenderer = worldRenderer;
}

function refreshWorldResourcePreloadState(reason = "", options = {}) {
  const wasReady = worldResourcePreload.ready;
  worldResourcePreload = buildWorldResourcePreloadState({
    scene: worldTerrainScene,
    mapBlock: worldMapBlock,
    terrainTextureCache,
    staticArtTextureCache,
    playerAnimationTextureCache,
    terrainAtlas,
    staticArtAtlas,
    playerAnimationAtlas,
    frameId: worldRenderer.frameId,
    staticGraphicArtId,
    reason,
  });
  window.openUoWorldResourcePreload = worldResourcePreload;
  worldRenderer = {
    ...worldRenderer,
    preloadReady: worldResourcePreload.ready,
    preloadRawReady: worldResourcePreload.rawCache.ready,
    preloadRawRequested: worldResourcePreload.rawCache.requested,
    preloadRawLoaded: worldResourcePreload.rawCache.loaded,
    preloadRawFailed: worldResourcePreload.rawCache.failed,
    preloadRawStatus: worldResourcePreload.rawCache.status,
    preloadRawMissing: [...worldResourcePreload.rawCache.missing],
    preloadDecodedReady: worldResourcePreload.decodedCache.ready,
    preloadAtlasReady: worldResourcePreload.textureAtlas.ready,
    preloadMapBlocks: worldResourcePreload.mapBlocks.length,
    preloadStaticBlocks: worldResourcePreload.staticBlocks.length,
    preloadLandArtRequests: worldResourcePreload.landArtIds.length,
    preloadStaticArtRequests: worldResourcePreload.staticArtIds.length,
    preloadAnimationBodies: worldResourcePreload.animationBodyIds.length,
    preloadEquipmentGraphics: worldResourcePreload.equipmentGraphicIds.length,
    preloadEffectArtRequests: worldResourcePreload.effectArtIds.length,
    preloadMissingResources: worldResourcePreload.missingResources.length,
    preloadRenderTimeOnlyDiscovery: worldResourcePreload.renderTimeOnlyDiscovery,
  };
  window.openUoRenderer = worldRenderer;
  if (options.updateStatus !== false) {
    updateRendererStatus();
  }
  if (!wasReady && worldResourcePreload.ready) {
    signalWorldReadinessResourceChange(`preload-ready:${reason || "resource-update"}`);
  }
}

function createWorldProjectionResourceCacheState(options = {}) {
  const terrain = options.terrain || createEmptyTerrainTextureCache();
  const staticArt = options.staticArt || createEmptyStaticArtTextureCache();
  const damage = options.damage || createEmptyDamageOverheadTextureCache();
  const speech = options.speech || createEmptyOverheadSpeechTextureCache();
  const lighting = options.lighting || null;
  const textures = new Map(staticArt.textures);
  damage.textures.forEach((texture, key) => textures.set(key, texture));
  speech.textures.forEach((texture, key) => textures.set(key, texture));
  const surfaceCache = Object.freeze({
    ...staticArt,
    generation: Math.max(
      staticArt.generation,
      damage.generation,
      speech.generation,
    ),
    requestSignature: `${staticArt.requestSignature};damage:${damage.requestSignature};speech:${speech.requestSignature}`,
    requested: staticArt.requested + damage.requested + speech.requested,
    loaded: staticArt.loaded + damage.loaded + speech.loaded,
    textures,
    cachedKeys: [...staticArt.cachedKeys, ...damage.cachedKeys, ...speech.cachedKeys],
    staticArt,
    damage,
    speech,
  });
  return Object.freeze({
    ...surfaceCache,
    generation: Math.max(surfaceCache.generation, lighting?.generation || 0),
    requestSignature: `${surfaceCache.requestSignature};light:${lighting?.identity || "none"}`,
    terrain,
    surfaceCache,
    lighting,
  });
}

function resetWorldProjectionResourceCache() {
  worldProjectionResourceCache = createWorldProjectionResourceCacheState({
    terrain: terrainTextureCache,
    staticArt: worldStaticArtResourceCache,
  });
  staticArtTextureCache = worldProjectionResourceCache.surfaceCache;
}

function currentWorldProjectionResourceCache() {
  return Object.freeze({
    ...worldProjectionResourceCache,
    terrain: terrainTextureCache,
    staticArt: worldStaticArtResourceCache,
    surfaceCache: staticArtTextureCache,
  });
}

function markPlayerAnimationAtlasDirty(status) {
  setPlayerAnimationAtlasState(
    createDirtyPlayerAnimationAtlasState({
      cache: playerAnimationTextureCache,
      atlas: playerAnimationAtlas,
      status,
    }),
  );
  if (worldRenderer.running) {
    scheduleWorldRenderFrame();
  }
}

function updateTerrainSceneFromMapBlock(block, options = {}) {
  if (!block.ready || !block.map?.cells) {
    worldProjectionBaseScene = {
      ...createEmptyWorldTerrainScene(),
      status: block.status || "Map block pending",
      blockId: block.blockId,
      error: block.error || "",
    };
    if (!worldProjectionFrame.active) {
      setWorldTerrainScene(worldProjectionBaseScene);
    }
    return;
  }

  try {
    worldProjectionBaseScene = projectTerrainScene(block);
    if (options.reuseViewport) {
      worldEffectFrameDriver.request(worldFrameMonotonicNow());
    } else {
      worldViewportHost.refresh("map-window-replaced");
    }
  } catch (error) {
    const failure = recordWorldProjectionFailure(error);
    worldProjectionBaseScene = failure.scene
      || worldProjectionDiagnosticScene(block, failure.diagnostic);
    if (!worldProjectionFrame.active) {
      setWorldTerrainScene(worldProjectionBaseScene);
    }
    console.warn("OpenUO terrain projection failed", error);
  }
}

function projectTerrainScene(block) {
  const blocks = block.blocks?.length ? block.blocks : block.ready ? [block] : [];
  const camera = terrainCameraFromPlayer();
  return withWorldDrawLayer({
    ready: true,
    runtimeProjection: true,
    renderMode: "rust-terrain-static-candidate",
    status:
      blocks.length > 1
        ? `Projected terrain/static window ${block.centerBlockX},${block.centerBlockY}`
        : `Projected terrain/static block ${block.blockX},${block.blockY}`,
    blockId: block.centerBlockId ?? block.blockId,
    centerBlockX: block.centerBlockX ?? block.blockX,
    centerBlockY: block.centerBlockY ?? block.blockY,
    blockCount: blocks.length,
    windowRadius: block.windowRadius ?? 0,
    tileCount: 0,
    staticOverlayCount: 0,
    staticOverlayTotal: 0,
    staticOverlayLimitReached: false,
    tiles: [],
    staticOverlays: [],
    objectSprites: [],
    objectSpriteCount: 0,
    objectSpriteTotal: 0,
    objectSpriteLimitReached: false,
    camera,
    playerMarker: null,
    runtimeDrawLayer: [],
    projectionId: "0:0",
    resourceRequests: [],
    mapGeneration: block.mapGeneration, facet: block.facet, facetRevision: block.facetRevision,
    error: "",
  });
}

function worldProjectionSceneFromFrame(baseScene, frame, assetRequests) {
  const runtimeDrawLayer = worldProjectionRenderedCommands(frame);
  const tiles = runtimeDrawLayer.filter((entry) => entry.kind === "terrain");
  const staticOverlays = runtimeDrawLayer.filter((entry) => entry.kind === "static");
  const objectSprites = runtimeDrawLayer.filter(
    (entry) => entry.kind === "item" || entry.kind === "mobile",
  );
  const playerMarker = runtimeDrawLayer.find((entry) => entry.kind === "player") || null;
  return withWorldDrawLayer({
    ...baseScene,
    renderMode: "rust-terrain-static-plan",
    tiles,
    tileCount: tiles.length,
    staticOverlays,
    staticOverlayCount: staticOverlays.length,
    staticOverlayTotal: staticOverlays.length,
    objectSprites,
    objectSpriteCount: objectSprites.length,
    objectSpriteTotal: objectSprites.length,
    playerMarker,
    runtimeDrawLayer,
    projectionId: frame.projectionId,
    environmentFrame: frame,
    resourceRequests: assetRequests,
    error: "",
  });
}

async function publishWorldEffectProjectionFrame(monotonicMs, motionOnly = false) {
  const viewport = worldViewportHost.current();
  if (!viewport?.available) {
    return { failed: true, reason: "viewport-unavailable" };
  }
  const candidate = worldViewportHost.candidate();
  if (worldViewportHost.publishing() || (candidate?.revision ?? viewport.revision) !== viewport.revision) {
    return { failed: true, reason: "viewport-publication-pending" };
  }
  return publishWorldProjectionAt(viewport, monotonicMs, motionOnly);
}

function requestWorldObjectHandlePublication() {
  worldEffectFrameDriver.invalidate();
  const requested = worldEffectFrameDriver.request(worldFrameMonotonicNow());
  if (requested?.pending && requested.publication) {
    void requested.publication;
  }
  return requested;
}

async function publishWorldViewportSmokeFrame(monotonicMs) {
  worldEffectFrameDriver.invalidate();
  const advance = worldEffectFrameDriver.advance(monotonicMs, true, true, false);
  if (!advance?.advanced) {
    return {
      committed: false,
      failed: true,
      reason: advance?.reason || "frame-driver-rejected",
      error: advance?.error || null,
      publication: advance?.publication || null,
    };
  }
  if (!advance.pending) {
    return advance.publication;
  }
  const settled = await advance.publication;
  if (!settled?.advanced) {
    return {
      committed: false,
      failed: true,
      reason: settled?.reason || "frame-driver-rejected",
      error: settled?.error || null,
      publication: settled?.publication || null,
    };
  }
  return settled.publication;
}

function alignWorldViewportSmokePublicationTime(monotonicMs) {
  const runtime = ensurePreworldRuntime();
  return Math.trunc(alignWorldSmokeMonotonic(runtime, monotonicMs, monotonicMs));
}

async function publishWorldViewportSmokeFrameWhenIdle(monotonicMs) {
  let publication = null;
  for (let attempt = 0; attempt < 16; attempt += 1) {
    if (worldViewportHost.publishing()) {
      await new Promise((resolve) => window.requestAnimationFrame(resolve));
      continue;
    }
    const currentViewport = worldViewportHost.current();
    const candidateViewport = worldViewportHost.candidate();
    if (
      candidateViewport?.available
      && candidateViewport.revision !== currentViewport?.revision
    ) {
      monotonicMs = alignWorldViewportSmokePublicationTime(monotonicMs);
      const viewportPublication = await worldViewportHost.publish(
        monotonicMs,
        "smoke-evidence-viewport-sync",
      );
      document.body.dataset.worldSmokeViewportSync = [
        attempt,
        currentViewport?.revision ?? "none",
        currentViewport ? `${currentViewport.logicalWidth}x${currentViewport.logicalHeight}` : "none",
        currentViewport ? `${currentViewport.backingWidth}x${currentViewport.backingHeight}` : "none",
        currentViewport ? `${currentViewport.devicePixelRatio}:${currentViewport.source}` : "none",
        candidateViewport.revision,
        `${candidateViewport.logicalWidth}x${candidateViewport.logicalHeight}`,
        `${candidateViewport.backingWidth}x${candidateViewport.backingHeight}`,
        `${candidateViewport.devicePixelRatio}:${candidateViewport.source}`,
        viewportPublication?.reason || (viewportPublication?.committed ? "committed" : "unknown"),
        viewportPublication?.publication?.reason || "none",
      ].join(":");
      if (!viewportPublication?.committed && viewportPublication?.reason !== "viewport-current") {
        publication = viewportPublication;
        await new Promise((resolve) => window.requestAnimationFrame(resolve));
        continue;
      }
    }
    monotonicMs = alignWorldViewportSmokePublicationTime(monotonicMs);
    publication = await publishWorldViewportSmokeFrame(monotonicMs);
    document.body.dataset.worldSmokeViewportFrame = [
      attempt,
      worldViewportHost.current()?.revision ?? "none",
      worldViewportHost.current()
        ? `${worldViewportHost.current().logicalWidth}x${worldViewportHost.current().logicalHeight}`
        : "none",
      worldViewportHost.current()
        ? `${worldViewportHost.current().devicePixelRatio}:${worldViewportHost.current().source}`
        : "none",
      worldViewportHost.candidate()?.revision ?? "none",
      worldViewportHost.candidate()
        ? `${worldViewportHost.candidate().logicalWidth}x${worldViewportHost.candidate().logicalHeight}`
        : "none",
      worldViewportHost.candidate()
        ? `${worldViewportHost.candidate().devicePixelRatio}:${worldViewportHost.candidate().source}`
        : "none",
      publication?.reason || (publication?.committed ? "committed" : "unknown"),
      publication?.publication?.reason || "none",
    ].join(":");
    const reasons = [
      publication?.reason,
      publication?.publication?.reason,
      publication?.publication?.publication?.reason,
    ];
    if (!reasons.some((reason) => [
      "viewport-in-progress",
      "viewport-publication-pending",
      "frame-in-progress",
    ].includes(reason))) {
      return publication;
    }
    await new Promise((resolve) => window.requestAnimationFrame(resolve));
  }
  return publication;
}

async function publishWorldViewportProjectionFrame(viewport, monotonicMs) {
  return publishWorldProjectionAt(viewport, monotonicMs);
}
async function publishWorldProjectionAt(viewport, monotonicMs, motionOnly = false) {
  const startedAt = performance.now(), baseScene = worldProjectionBaseScene;
  if (!baseScene.ready || !baseScene.camera) {
    return { committed: false, failed: true, reason: "scene-unavailable" };
  }
  const runtime = ensurePreworldRuntime();
  if (!runtime) return { committed: false, failed: true, reason: "runtime-unavailable" };
  if (!motionOnly) void primeWorldMultiComponentCache(baseScene);
  const timestamp = Math.max(Math.trunc(monotonicMs), Number(runtime.client_runtime_monotonic_ms()));
  if (!motionOnly && worldAnimDataBytes && runtime.world_effect_animdata_needs_configure_at(timestamp)) {
    runtime.configure_world_effect_animdata_at(worldAnimDataBytes, timestamp);
  }
  worldProjectionSequence = (worldProjectionSequence + 1) % Number.MAX_SAFE_INTEGER;
  const publication = await worldEffectResourcePublicationHost[motionOnly ? "presentMotion" : "publish"]({
    runtime,
    adapter: worldExtractionAdapter,
    monotonicMs: timestamp,
    frameOptions: {
      projectionId: worldProjectionSequence,
      viewportWidth: viewport.logicalWidth,
      viewportHeight: viewport.logicalHeight,
      camera: baseScene.camera,
    },
    baseScene,
    committedCache: currentWorldProjectionResourceCache(),
    dependencies: worldTextureCacheDependencies(),
    viewport,
  });
  worldFrameDiagnosticDataset.worldProjectionPublicationMs = String(Math.round(performance.now() - startedAt));
  const elapsed = performance.now() - startedAt;
  worldProjectionTiming.publications += 1;
  worldProjectionTiming.publicationMs += elapsed;
  worldProjectionTiming.publicationMaxMs = Math.max(worldProjectionTiming.publicationMaxMs, elapsed);
  if (!publication.committed) {
    return { committed: false, failed: true, reason: publication.reason, publication };
  }
  worldProjectionDiagnostic = null;
  window.openUoWorldProjectionDiagnostic = null;
  return {
    committed: true,
    total: publication.scene.runtimeDrawLayer.length,
    limitReached: false,
    rendered: publication.scene.runtimeDrawLayer,
    publication,
  };
}

function attachWorldMultiComponents(scene) {
  return attachWorldVisualEffects(scene);
}

function attachWorldVisualEffects(scene) {
  const visual = buildWorldVisualEffectsState(scene, {
    tileDataBytes: worldTileDataBytes,
    animDataBytes: worldAnimDataBytes,
    nowMs: performance.now(),
  });
  const effectDrawEntries = (visual.scene.runtimeDrawLayer || []).filter(
    (entry) => entry.kind === "effect",
  );
  return withWorldDrawLayer({
    ...visual.scene,
    effectDrawEntries,
    effectDrawEntryCount: effectDrawEntries.length,
  });
}

function refreshWorldObjectSprites() {
  if (!worldProjectionBaseScene.ready && !worldMapBlock.ready) {
    return;
  }
  if (worldMapBlock.ready) {
    worldProjectionBaseScene = projectTerrainScene(worldMapBlock);
  }
  if (worldViewportSmokeMonotonicNow) {
    return;
  }
  const publication = advanceWorldFrameAfterViewport({
    viewportHost: worldViewportHost,
    frameDriver: worldEffectFrameDriver,
    monotonicMs: worldFrameMonotonicNow(),
    monotonicNow: worldFrameMonotonicNow,
    reason: "world-object-refresh",
    force: true,
  });
  if (publication?.pending && publication.publication) {
    void publication.publication;
  }
}

function refreshWorldMultiComponentOverlays() {
  if (!worldProjectionBaseScene.ready) {
    return;
  }
  worldEffectFrameDriver.request(worldFrameMonotonicNow());
}

function refreshWorldObjectSpriteTextureMetadata() {
  if (!worldProjectionBaseScene.ready) {
    return;
  }
  worldEffectFrameDriver.request(worldFrameMonotonicNow());
}

function worldProjectionRenderedCommands(frame) {
  return frame.commands.map((command, projectionOrder) => createWorldProjectionDrawEntry(
    command, objectSpriteAssetMetadata(command), projectionOrder,
    command.kind === "terrain" ? terrainDebugColor(command.assetId, command.z)
      : command.kind === "static" ? staticOverlayColor(command.assetId, command.hue, command.z)
        : command.kind === "item" ? WORLD_ITEM_COLOR : WORLD_MOBILE_COLOR,
    command.animation ? worldMobileAnimationSurfaceKey(command.animation, command.hue, command.partialHue) : null,
    worldPlayerRenderState,
  ));
}

function recordWorldProjectionFailure(error) {
  if (error?.pendingTerrainBlocks?.length) {
    void decodeCurrentWorldMapBlock(error).catch(failure => console.warn("OpenUO terrain neighborhood load failed", failure));
  }
  const failure = resolveWorldProjectionFailure(
    worldExtractionAdapter.current(),
    worldTerrainScene,
    error,
  );
  worldProjectionFrame = failure.frame;
  worldProjectionDiagnostic = failure.canvasDiagnostic;
  window.openUoWorldProjectionDiagnostic = failure.canvasDiagnostic;
  window.openUoWorldProjectionRetainedDiagnostic = failure.preserved
    ? failure.diagnostic
    : null;
  worldRenderer = {
    ...worldRenderer,
    error: failure.preserved ? "" : failure.diagnostic.message,
  };
  window.openUoRenderer = worldRenderer;
  return failure;
}

function recordWorldViewportDiagnostic(diagnostic) {
  return recordWorldProjectionFailure(
    new Error(`${diagnostic?.code || "world-viewport-unavailable"}: ${diagnostic?.message || "World viewport unavailable"}`),
  );
}

function worldProjectionDiagnosticScene(block, diagnostic) {
  return withWorldDrawLayer({
    ...createEmptyWorldTerrainScene(),
    status: "World projection unavailable",
    renderMode: "rust-world-diagnostic",
    blockId: block?.centerBlockId ?? block?.blockId ?? null,
    centerBlockX: block?.centerBlockX ?? block?.blockX ?? null,
    centerBlockY: block?.centerBlockY ?? block?.blockY ?? null,
    diagnostic,
    error: diagnostic?.message || "World projection unavailable",
  });
}

function resolveWorldProjectionAsset(
  request,
  staticCacheOverride = staticArtTextureCache,
  terrainCacheOverride = terrainTextureCache, residentOnly = false,
) {
  if (request.kind === "land-art" || request.kind === "texmap") {
    const texture = terrainCacheOverride.textures instanceof Map
      ? terrainCacheOverride.textures.get(`${request.kind === "texmap" ? "texmap" : "land"}:${request.id}`)
      : null;
    if (!texture) {
      return null;
    }
    return {
      width: Number(texture.width),
      height: Number(texture.height),
      anchorX: 22,
      anchorY: 22,
      pixelMaskKey: (request.kind === "texmap" ? 0xc00000000 : 0x100000000) + Number(request.id),
      pickable: true,
    };
  }

  if (request.kind === "damage-player-text" || request.kind === "damage-other-text") {
    const key = damageOverheadSurfaceKey(request.kind, request.id);
    const texture = staticCacheOverride.damage?.textures?.get(key)
      || staticCacheOverride.textures?.get(key);
    if (!texture) {
      return null;
    }
    return {
      width: Number(texture.width),
      height: Number(texture.height),
      anchorX: Math.floor(Number(texture.width) / 2),
      anchorY: Number(texture.height),
      pixelMaskKey: null,
      pickable: false,
    };
  }

  if (request.kind === "speech-ascii-text" || request.kind === "speech-unicode-text" || request.kind === "object-handle-text" || request.kind === "object-property-tooltip-text") {
    const key = overheadSpeechSurfaceKey(request.kind, request.id);
    const texture = staticCacheOverride.speech?.textures?.get(key)
      || staticCacheOverride.textures?.get(key);
    if (!texture) {
      return null;
    }
    return {
      width: Number(texture.logicalWidth ?? texture.width),
      height: Number(texture.logicalHeight ?? texture.height),
      anchorX: request.kind === "object-property-tooltip-text"
        ? 0
        : Math.floor(Number(texture.logicalWidth ?? texture.width) / 2),
      anchorY: request.kind === "object-property-tooltip-text" ? 0 : Number(texture.logicalHeight ?? texture.height),
      pixelMaskKey: null,
      pickable: request.kind === "object-handle-text",
    };
  }

  if (
    request.kind === "item-graphic"
    || request.kind === "static-art"
    || request.kind === "effect-art"
    || request.kind === "effect-gump"
  ) {
    const textureKey = request.kind === "effect-gump" ? `gump:${request.id}` : `static:${request.id}`;
    let texture = staticCacheOverride.textures instanceof Map
      ? staticCacheOverride.textures.get(textureKey)
      : null;
    if (!texture && (request.kind === "effect-art" || request.kind === "effect-gump")) {
      texture = [...(staticCacheOverride.effectSources?.values?.() || [])].find((candidate) =>
        Number(candidate?.graphicId) === Number(request.id)
          && (request.kind === "effect-gump" ? candidate.artId === null : candidate.artId !== null)
      ) || null;
    }
    if ((residentOnly || request.kind === "static-art" || request.kind === "effect-art" || request.kind === "effect-gump") && !texture) {
      return null;
    }
    const width = Number(texture?.width) || 14;
    const height = Number(texture?.height) || 10;
    return {
      width,
      height,
      anchorX: Math.floor(width / 2),
      anchorY: height,
      pixelMaskKey: null,
      pickable: request.kind !== "effect-art" && request.kind !== "effect-gump",
    };
  }

  return null;
}

function withWorldDrawLayer(scene) {
  const worldDrawLayer = createWorldDrawLayer(scene);
  return Object.freeze({
    ...scene,
    worldDrawLayer,
    worldDrawLayerCount: worldDrawLayer.length,
  });
}

function createWorldDrawLayer(scene) {
  if (Array.isArray(scene.runtimeDrawLayer)) {
    const extras = [
      ...(scene.multiComponentOverlays || []),
    ];
    return [...scene.runtimeDrawLayer, ...extras];
  }
  const staticOverlays = Array.isArray(scene.staticOverlays) ? scene.staticOverlays : [];
  const multiComponentOverlays = Array.isArray(scene.multiComponentOverlays) ? scene.multiComponentOverlays : [];
  const objectSprites = Array.isArray(scene.objectSprites) ? scene.objectSprites : [];
  const effectDrawEntries = Array.isArray(scene.effectDrawEntries) ? scene.effectDrawEntries : [];
  const playerLayer = scene.playerMarker ? [scene.playerMarker] : [];
  return [
    ...staticOverlays.map((overlay) => ({
      ...overlay,
      kind: "static",
      serial: `static:${overlay.blockId}:${overlay.index}`,
    })),
    ...multiComponentOverlays.map((overlay) => ({
      ...overlay,
      kind: "static",
    })),
    ...objectSprites.filter((sprite) => sprite.kind !== "multi" && !sprite.isMulti),
    ...effectDrawEntries,
    ...playerLayer,
  ].sort(compareWorldDrawLayerEntries);
}

function objectSpriteAssetMetadata(object) {
  if (object.assetKind === "foot-aura") return { assetKind: object.assetKind, textureReady: true };
  if (object.animation) {
    const textureKey = worldMobileAnimationSurfaceKey(
      object.animation,
      object.hue,
      object.partialHue,
    );
    return {
      assetKind: "mobile-animation",
      textureKey,
      textureCacheKey: textureKey,
      itemId: null,
      graphicId: null,
      artId: null,
      textureReady: playerAnimationTextureCache.textures instanceof Map
        && playerAnimationTextureCache.textures.has(textureKey),
    };
  }
  if (object.kind === "terrain") {
    const textureKey = `${object.assetKind === "texmap" ? "texmap" : "land"}:${object.assetId}`;
    return { assetKind: object.assetKind,
      textureKey,
      textureCacheKey: textureKey,
      tileId: object.assetId,
      graphicId: null,
      artId: object.assetKind === "texmap" ? null : object.assetId,
      textureReady: terrainTextureCache.textures instanceof Map
        && terrainTextureCache.textures.has(textureKey),
    };
  }

  if (object.kind === "damage") {
    const textureKey = damageOverheadSurfaceKey(object.assetKind, object.assetId);
    return {
      assetKind: object.assetKind,
      textureKey,
      textureCacheKey: textureKey,
      itemId: null,
      graphicId: null,
      artId: null,
      textureReady: staticArtTextureCache.textures instanceof Map
        && staticArtTextureCache.textures.has(textureKey),
    };
  }

  if (object.kind === "speech" || object.kind === "handle") {
    const textureKey = overheadSpeechSurfaceKey(object.assetKind, object.assetId);
    return {
      assetKind: object.assetKind,
      textureKey,
      textureCacheKey: textureKey,
      itemId: null,
      graphicId: null,
      artId: null,
      textureReady: staticArtTextureCache.textures instanceof Map
        && staticArtTextureCache.textures.has(textureKey),
    };
  }

  const tooltipMetadata = objectPropertyTooltipAssetMetadata(object, staticArtTextureCache, overheadSpeechSurfaceKey);
  if (tooltipMetadata) {
    return tooltipMetadata;
  }

  if (object.kind === "static" || (object.kind === "effect" || object.kind === "target-indicator")) {
    const textureKey = (object.kind === "effect" || object.kind === "target-indicator")
      ? worldEffectSurfaceKey(object.assetKind, object.assetId, object.hue, object.partialHue)
      : `static:${object.assetId}`;
    return {
      assetKind: (object.kind === "effect" || object.kind === "target-indicator") ? object.assetKind : "static-art",
      textureKey,
      textureCacheKey: textureKey,
      itemId: object.assetId,
      graphicId: object.assetId,
      artId: object.assetKind === "effect-gump" ? null : staticGraphicArtId(object.assetId),
      textureReady: staticArtTextureCache.textures instanceof Map
        && staticArtTextureCache.textures.has(textureKey),
    };
  }
  const graphicId = Number(object.graphicId);
  if (!Number.isFinite(graphicId) || graphicId < 0) {
    return {
      assetKind: object.kind === "mobile" || object.kind === "player" ? "mobile-body" : "unknown",
      textureKey: "",
      textureCacheKey: "",
      artId: null,
      textureReady: false,
    };
  }

  if (object.kind === "multi" || object.isMulti) {
    const multiId = graphicId & 0x3fff;
    return {
      assetKind: "multi",
      textureKey: `multi:${multiId}`,
      textureCacheKey: `multi:${multiId}`,
      artId: null,
      textureReady: worldMultiComponentCache.componentSets instanceof Map
        && worldMultiComponentCache.componentSets.has(`multi:${multiId}`),
    };
  }

  if (object.kind === "item") {
    const textureKey = `static:${graphicId}`;
    return {
      assetKind: "static-art",
      textureKey,
      textureCacheKey: textureKey,
      artId: staticGraphicArtId(graphicId),
      textureReady: staticArtTextureCache.textures instanceof Map && staticArtTextureCache.textures.has(textureKey),
    };
  }

  if (object.kind === "mobile" || object.kind === "player") {
    const textureKey = `mobile:${graphicId}`;
    return {
      assetKind: "mobile-body",
      textureKey,
      textureCacheKey: textureKey,
      artId: null,
      textureReady: false,
    };
  }

  return {
    assetKind: "unknown",
    textureKey: "",
    textureCacheKey: "",
    artId: null,
    textureReady: false,
  };
}

function mobilePlaceholderColor(mobile) {
  const notoriety = Number(mobile.notoriety);
  if (notoriety === 3 || notoriety === 4) {
    return WORLD_FRIENDLY_MOBILE_COLOR;
  }
  if (notoriety >= 5) {
    return WORLD_HOSTILE_MOBILE_COLOR;
  }
  return WORLD_MOBILE_COLOR;
}

async function primeTerrainTextureCache(scene) {
  const ticket = worldTerrainGenerationGate.ticket();
  const currentGeneration = terrainTextureCache.generation;
  const next = await buildTerrainTextureCacheState(scene, terrainTextureCache, worldTextureCacheDependencies());
  if (
    !worldTerrainGenerationGate.accepts(ticket)
    || next === terrainTextureCache
    || currentGeneration !== terrainTextureCache.generation
  ) {
    return;
  }
  setTerrainTextureCache(next);
}

async function primeStaticArtTextureCache(scene) {
  const ticket = worldTerrainGenerationGate.ticket();
  const currentGeneration = worldStaticArtResourceCache.generation;
  const next = await staticArtTextureHost.prepare(
    scene,
    worldStaticArtResourceCache,
    worldTextureCacheDependencies(),
  );
  if (
    !worldTerrainGenerationGate.accepts(ticket)
    || !next
    || next === worldStaticArtResourceCache
    || currentGeneration !== worldStaticArtResourceCache.generation
  ) {
    return;
  }
  setWorldStaticArtResourceCache(next);
}

function worldTextureCacheDependencies() {
  return {
    generationGate: worldTerrainGenerationGate,
    assetStore: {
      ...browserAssetStore,
      has: (name) => residentGroundRange(name, 0, 1) != null || browserAssetStore.has(name),
      readRange: (name, offset, length) => {
        const cached = residentGroundRange(name, offset, length);
        return cached ? Promise.resolve(cached) : browserAssetStore.readRange(name, offset, length);
      },
    },
    assetStoreLabel: BROWSER_ASSET_STORE_LABEL,
    wasmApi,
    maxLocalUopBytes: MAX_LOCAL_UOP_BYTES,
    postHighSeasMultiFormat: shouldUsePostHighSeasMultiFormat(),
    readIndexedArtRecord, readIndexedRecord: readIndexedArtRecord,
    resolveTerrainTextureSource: (id) => ensurePreworldRuntime().world_terrain_texture_source(id),
    resolveLandArtSourceId: wasmApi?.open_uo_resolve_land_art_source_id,
    unpackAssetRgba,
    decodeGumpAssets: (requests) => officialRuntimeAssets.decodeGumpAssets(requests),
    readHueBytes: readCursorHueBytes,
    applyHue: applyAnimationHue,
    staticGraphicArtId,
    errorMessage,
    getFontBytes: () => loginFontBytes,
    getHueBytes: () => loginHueBytes,
    getRuntime: () => ensurePreworldRuntime(),
    readAssetFile: (fileName, maxBytes) => {
      const fixture = worldViewportSmokeAssetFiles?.get(fileName);
      return fixture
        ? Promise.resolve(fixture)
        : browserAssetStore.readFile(fileName, maxBytes);
    },
  };
}

async function primeWorldMultiComponentCache(scene) {
  const currentGeneration = worldMultiComponentCache.generation;
  const next = await buildWorldMultiComponentCacheState(scene, worldMultiComponentCache, worldTextureCacheDependencies());
  if (next === worldMultiComponentCache || currentGeneration !== worldMultiComponentCache.generation) {
    return;
  }
  setWorldMultiComponentCache(next);
}

function animationTextureCaptureOptions() {
  return {
    generation: worldMobileAnimationHost.ticket(),
    surfaceFor: command => worldMobileAnimationHost.surfaceFor(command),
    prefetchedCommands: worldMobileAnimationHost.currentSurfaceRequests(),
  };
}

async function primePlayerAnimationTextureCache(commands = worldProjectionFrame.commands || []) {
  const generation = worldMobileAnimationHost.ticket();
  const frame = worldProjectionFrame;
  const hueBytes = await readCursorHueBytes();
  await worldMobileAnimationHost.prepareSurfaces(
    commands,
    request => decodeWorldMobileAnimationSurface(request, hueBytes),
    generation,
  );
  if (generation !== worldMobileAnimationHost.ticket() || frame !== worldProjectionFrame) return;
  const candidate = capturePlayerAnimationTextureCache(
    commands, playerAnimationTextureCache, animationTextureCaptureOptions(),
  );
  if (candidate !== playerAnimationTextureCache) setPlayerAnimationTextureCache(candidate);
}

async function primeWorldMobileAnimationRecords(runtime, frameOptions, monotonicMs) {
  const ticket = worldMobileAnimationHost.ticket();
  if (!worldMobileAnimationHost.view().tablesReady) {
    await worldMobileAnimationHost.configureTables(
      runtime,
      () => officialRuntimeAssets.readAnimationTableBytes(),
      ticket,
    );
  }
  const options = {
    monotonicMs,
    viewportWidth: frameOptions.viewportWidth,
    viewportHeight: frameOptions.viewportHeight,
    camera: frameOptions.camera,
  };
  const readRecord = (request) => worldViewportSmokeAnimationRecord
    ? Promise.resolve(typeof worldViewportSmokeAnimationRecord === "function"
      ? worldViewportSmokeAnimationRecord(request)
      : worldViewportSmokeAnimationRecord)
    : officialRuntimeAssets.readMobileAnimationRecord({ ...request, detailed: true });
  const configured = await worldMobileAnimationHost.prepareRecords(
    runtime,
    options,
    readRecord,
    ticket,
  );
  const inputActive = (document.body.dataset.worldLocomotionInputSource || "none") !== "none"
    || worldRenderer?.locomotionRuntimeActive === true;
  if (inputActive) {
    worldMobileAnimationHost.discardOptionalRecords();
  } else {
    worldMobileAnimationHost.prefetchRecords(runtime, options, readRecord, ticket);
  }
  return configured;
}

async function primeWorldMobileAnimationRuntimeResources(runtime, frameOptions, monotonicMs) {
  try {
    const records = await primeWorldMobileAnimationRecords(runtime, frameOptions, monotonicMs);
    const ticket = worldMobileAnimationHost.ticket();
    const hueBytes = await readCursorHueBytes();
    const surfaces = await worldMobileAnimationHost.prepareCurrentSurfaces(
      runtime,
      {
        monotonicMs,
        viewportWidth: frameOptions.viewportWidth,
        viewportHeight: frameOptions.viewportHeight,
        camera: frameOptions.camera,
      },
      (request) => decodeWorldMobileAnimationSurface(request, hueBytes),
      ticket,
    );
    return Object.freeze({ records, surfaces });
  } finally {
    worldFrameDiagnosticDataset.worldProjectionAnimationRecordDiagnostics =
      worldMobileAnimationHost.view().diagnostics.slice(-8).join("|").slice(-1024) || "none";
  }
}

function decodeWorldMobileAnimationSurface(request, hueBytes) {
  const recordBytes = worldMobileAnimationHost.recordBytesFor(request);
  const texture = worldViewportSmokeAnimationSurface
    ? { ...worldViewportSmokeAnimationSurface, key: request.key }
    : (recordBytes
      ? officialRuntimeAssets.decodeMobileAnimationFrameBytes(
        request,
        recordBytes,
      )
      : officialRuntimeAssets.decodeMobileAnimationFrame(request));
  const withHue = texture => texture
    ? {
        ...texture,
        key: request.key,
        pixels: ensurePreworldRuntime().apply_cached_animation_hue_rgba(
          texture.pixels, request.hue, Boolean(request.partialHue),
        ),
      }
    : null;
  return typeof texture?.then === "function" ? texture.then(withHue) : withHue(texture);
}

function applyAnimationHue(pixels, hue, hueBytes, options = {}) {
  const numericHue = Number(hue);
  if (!hueBytes || !Number.isInteger(numericHue) || numericHue <= 0) {
    return pixels;
  }

  const partialHue = Boolean(options.partialHue);
  const hued = new Uint8ClampedArray(pixels);
  for (let offset = 0; offset + 3 < hued.length; offset += 4) {
    if (hued[offset + 3] === 0) {
      continue;
    }
    if (partialHue && !isGrayPixel(hued, offset)) {
      continue;
    }
    applyClassicHueToCursorPixel(hued, offset, numericHue, hueBytes);
  }
  return hued;
}

function isGrayPixel(pixels, offset) {
  return pixels[offset] === pixels[offset + 1] && pixels[offset] === pixels[offset + 2];
}

function playerAnimationTextureKeys(renderState) {
  return [];
}

function terrainCameraFromPlayer() {
  return terrainCameraFromPlayerState(worldSessionInfo?.player);
}

function terrainDebugColor(tileId, z) {
  const palette = [
    [58, 112, 72],
    [92, 125, 82],
    [127, 111, 73],
    [68, 104, 122],
    [113, 102, 91],
    [82, 132, 94],
  ];
  const base = palette[Math.abs(tileId) % palette.length];
  const shade = clamp(0.72 + (tileId % 7) * 0.035 + z * 0.015, 0.42, 1.16);
  return [
    clamp((base[0] * shade) / 255, 0, 1),
    clamp((base[1] * shade) / 255, 0, 1),
    clamp((base[2] * shade) / 255, 0, 1),
    1,
  ];
}

function staticOverlayColor(itemId, hue, z) {
  const palette = [
    [202, 162, 87],
    [181, 126, 71],
    [126, 150, 93],
    [102, 128, 141],
    [154, 137, 107],
    [185, 180, 126],
  ];
  const base = palette[Math.abs(itemId + hue) % palette.length];
  const shade = clamp(0.82 + (itemId % 11) * 0.025 + z * 0.012, 0.55, 1.18);
  return [
    clamp((base[0] * shade) / 255, 0, 1),
    clamp((base[1] * shade) / 255, 0, 1),
    clamp((base[2] * shade) / 255, 0, 1),
    0.95,
  ];
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function applyWorldMapPlayerBlock(next = worldMapBootstrap) {
  const player = worldSessionInfo?.player;
  next.lead = worldMapStepLead(next.lead, next.playerTile, player);
  next.playerTile = player ? { x: player.x, y: player.y } : null;
  if (!player) {
    next.blockX = null;
    next.blockY = null;
    return next;
  }

  next.blockX = Math.floor(player.x / 8);
  next.blockY = Math.floor(player.y / 8);
  return next;
}

function refreshWorldMapPlayerBlock() {
  const previousBlockId = worldMapBlock.centerBlockId ?? worldMapBlock.blockId;
  applyWorldMapPlayerBlock();
  const nextBlockId = currentWorldMapBlockId();
  if (worldMapBootstrap.ready && nextBlockId !== null
    && (worldMapBlock.facet !== worldMapBootstrap.facet
      || worldMapBlock.facetRevision !== worldMapBootstrap.facetRevision || nextBlockId !== previousBlockId
      || (worldMapBlock.lead || null) !== (worldMapBootstrap.lead || null))) {
    void decodeCurrentWorldMapBlock();
    return;
  }

  if (worldMapBlock.ready) {
    // Moving inside the loaded block changes the camera, not the viewport.
    // Replacing its revision here would make this turn draw the pre-step frame
    // and postpone the new position behind an unnecessary viewport publication.
    updateTerrainSceneFromMapBlock(worldMapBlock, { reuseViewport: true });
  }
  updateWorldMapDisplays();
}

function currentWorldMapBlockRows() {
  if (!worldMapBootstrap.mapHeight) {
    return null;
  }

  return Math.floor(worldMapBootstrap.mapHeight / 8);
}

function currentWorldMapBlockColumns() {
  if (!worldMapBootstrap.mapWidth) {
    return null;
  }

  return Math.floor(worldMapBootstrap.mapWidth / 8);
}

function currentWorldMapBlockId() {
  return worldMapBlockId(worldMapBootstrap.blockX, worldMapBootstrap.blockY);
}

function worldMapBlockId(blockX, blockY) {
  if (blockX === null || blockY === null) {
    return null;
  }

  const rows = currentWorldMapBlockRows();
  const columns = currentWorldMapBlockColumns();
  if (!rows || !columns || blockX < 0 || blockY < 0 || blockX >= columns || blockY >= rows) {
    return null;
  }

  return blockX * rows + blockY;
}

function currentWorldViewportSize() {
  const viewport = worldViewportHost.current() || worldViewportHost.observe();
  return viewport.available
    ? { width: viewport.logicalWidth, height: viewport.logicalHeight }
    : { width: 0, height: 0 };
}

function worldViewportDevicePixelRatio() {
  return worldViewportDevicePixelRatioOverride ?? window.devicePixelRatio ?? 1;
}

function decodeCurrentWorldMapBlock(terrainPending = null) {
  if (terrainPending && terrainPending.mapGeneration !== worldMapBlock.mapGeneration) return Promise.resolve(null);
  const requiredTerrain = terrainPending?.pendingTerrainBlocks || [];
  const residentTerrain = requiredTerrain.length && (worldMapBlock.lead || null) === (worldMapBootstrap.lead || null)
    ? worldMapBlock.blocks : [];
  const profile = { ...worldMapBootstrap };
  const store = browserAssetStore;
  const blockX = worldMapBootstrap.blockX;
  const blockY = worldMapBootstrap.blockY;
  const blockId = currentWorldMapBlockId();
  const lead = worldMapBootstrap.lead || null;
  const viewport = currentWorldViewportSize();
  const width = viewport.width || 640;
  const height = viewport.height || 480;
  const viewportKey = `${width}:${height}`;
  const key = [
    browserAssetStore.source,
    profile.facet,
    profile.facetRevision,
    profile.mapId,
    profile.mapSource,
    blockId ?? "pending",
    blockX ?? "pending",
    blockY ?? "pending",
    viewportKey,
    lead ? `${lead.x},${lead.y}` : "0,0",
  ].join(":");
  const receipt = worldMapDecodeCoordinator.request(
    key,
    (ticket) => decodeCurrentWorldMapBlockCandidate({
      profile,
      store,
      blockX,
      blockY,
      blockId,
      width,
      height,
      columns: currentWorldMapBlockColumns(),
      rows: currentWorldMapBlockRows(),
      requiredTerrain, residentTerrain, lead,
      ticket,
    }),
    () => worldMapBlock.ready && worldMapBlock.facet === profile.facet
      && worldMapBlock.facetRevision === profile.facetRevision
      && Number(worldMapBlock.centerBlockId ?? worldMapBlock.blockId) === Number(blockId)
      && Number(worldMapBlock.centerBlockX ?? worldMapBlock.blockX) === Number(blockX)
      && Number(worldMapBlock.centerBlockY ?? worldMapBlock.blockY) === Number(blockY)
      && worldMapBlock.viewportKey === viewportKey && (worldMapBlock.lead || null) === lead
      && !worldMapBlock.failedBlocks?.length
      && requiredTerrain.every(c => worldMapBlock.blocks.some(b => b.blockX === c.blockX && b.blockY === c.blockY)),
  );
  updateWorldMapDecodeDiagnostic(receipt);
  return receipt.promise.then(result =>
    result === false && !worldMapDecodeCoordinator.accepts(receipt.generation) ? null : result);
}

async function decodeCurrentWorldMapBlockCandidate({ profile, store, blockX, blockY, blockId, width, height, columns, rows, ticket, requiredTerrain = [], residentTerrain = [], lead = null }) {
  if (!worldMapDecodeCoordinator.accepts(ticket)) {
    return false;
  }
  setWorldMapDecodePhase("preflight", ticket);

  if (!profile.ready) {
    if (!worldMapBlock.ready) {
      setWorldMapBlock({
        ...createEmptyWorldMapBlock(),
        status: profile.status,
        blockX,
        blockY,
        centerBlockX: blockX,
        centerBlockY: blockY,
      });
    }
    return false;
  }

  if (blockId === null) {
    if (!worldMapBlock.ready) {
      setWorldMapBlock({
        ...createEmptyWorldMapBlock(),
        status: "Map block pending player position",
        blockX,
        blockY,
        centerBlockX: blockX,
        centerBlockY: blockY,
      });
    }
    return false;
  }

  const needsMapUopDecoder = profile.mapSource === "uop";
  if (
    !wasmApi?.open_uo_decode_static_tiles_json ||
    !wasmApi?.open_uo_decode_map_block_json ||
    (needsMapUopDecoder && !wasmApi?.OpenUoMinimapMapIndex)
  ) {
    if (!worldMapBlock.ready) {
      setWorldMapBlock({
        ...createEmptyWorldMapBlock(),
        status: "WASM map decode unavailable",
        blockId,
        blockX,
        blockY,
        centerBlockId: blockId,
        centerBlockX: blockX,
        centerBlockY: blockY,
      });
    }
    return false;
  }

  const decodeGeneration = ++worldMapDecodeGeneration;
  if (!worldMapBlock.ready) {
    setWorldMapBlock({
      ...createEmptyWorldMapBlock(),
      status: `Reading block window ${blockX},${blockY}`,
      blockId,
      blockX,
      blockY,
      centerBlockId: blockId,
      centerBlockX: blockX,
      centerBlockY: blockY,
    });
  }

  try {
    const mapAssetName = profile.mapFile;
    if (
      !store.has(mapAssetName) ||
      !store.has(profile.indexFile) ||
      !store.has(profile.staticsFile)
    ) {
      throw new Error(`map ${profile.facet} resource set is missing`);
    }
    resideMapStatics(store, profile);
    resideGroundFiles(store);
    officialRuntimeAssets.warmLightFiles();
    const visiblePlan = planWorldMapWindow({ blockX, blockY, columns, rows, width, height, lead });
    const windowPlan = requiredTerrain.length
      ? extendTerrainMapWindow(visiblePlan, residentTerrain, requiredTerrain, {facet: profile.facet, columns, rows})
      : visiblePlan;
    const streamRequest = {
      source: store,
      scope: `${profile.facet}:${profile.mapId}:${profile.mapSource}:${rows}`,
      coordinates: windowPlan.coordinates,
      isCurrent: () => decodeGeneration === worldMapDecodeGeneration && worldMapDecodeCoordinator.accepts(ticket),
      readLand: coordinates => needsMapUopDecoder
        ? decodeWorldMapUopBlocks(store, profile, coordinates, ticket)
        : Promise.resolve(coordinates),
      complete: map => needsMapUopDecoder
        ? attachStaticTilesToMapBlock(store, profile, map, wasmApi)
        : decodeWorldMapBlockAt(store, profile, map),
    };
    const result = await worldMapStreamHost.load(streamRequest);
    if (!result) return false;
    const { blocks, failedBlocks } = result;
    if (failedBlocks.length) {
      throw new Error(`map window incomplete: ${failedBlocks[0].error}`);
    }
    const windowRadius = windowPlan.radius;

    if (decodeGeneration !== worldMapDecodeGeneration || !worldMapDecodeCoordinator.accepts(ticket)) {
      return false;
    }

    if (blocks.length === 0) {
      throw new Error(failedBlocks[0]?.error || "no map block decoded");
    }

    const centerBlock = blocks.find((decodedBlock) => decodedBlock.blockId === blockId) ?? blocks[0] ?? null;
    const tileCount = blocks.reduce((sum, decodedBlock) => sum + (decodedBlock.tileCount ?? 0), 0);
    const staticCount = blocks.reduce((sum, decodedBlock) => sum + (decodedBlock.staticCount ?? 0), 0);
    const skipped = failedBlocks.length > 0 ? `, ${failedBlocks.length} failed` : "";

    setWorldMapBlock({
      ready: true,
      facet: profile.facet,
      facetRevision: profile.facetRevision,
      resourceMap: profile.mapId,
      status: `Decoded ${blocks.length} block window radius ${windowRadius} at ${blockX},${blockY}${lead ? ` lead ${lead.x},${lead.y}` : ""}${skipped}`,
      blockId,
      blockX,
      blockY,
      centerBlockId: blockId,
      centerBlockX: blockX,
      centerBlockY: blockY,
      windowRadius,
      viewportKey: windowPlan.viewportKey, lead,
      prefetchMargin: windowPlan.margin,
      mapGeneration: decodeGeneration,
      blockCount: blocks.length,
      tileCount,
      staticCount,
      blocks,
      failedBlocks,
      map: centerBlock?.map ?? null,
      statics: centerBlock?.statics ?? null,
      error: failedBlocks.map((failedBlock) => `${failedBlock.blockX},${failedBlock.blockY}: ${failedBlock.error}`).join("; "),
    });
    setWorldMapDecodePhase("ready", ticket);
    return true;
  } catch (error) {
    if (decodeGeneration !== worldMapDecodeGeneration || !worldMapDecodeCoordinator.accepts(ticket)) {
      return false;
    }

    if (!worldMapBlock.ready) {
      setWorldMapBlock({
        ...createEmptyWorldMapBlock(),
        status: "Map block window decode failed",
        blockId,
        blockX,
        blockY,
        centerBlockId: blockId,
        centerBlockX: blockX,
        centerBlockY: blockY,
        error: errorMessage(error),
      });
    }
    setWorldMapDecodePhase("failed", ticket);
    console.warn("OpenUO map block decode failed", error);
    return false;
  }
}

async function decodeWorldMapBlockAt(store, profile, coordinate) {
  const { blockId, blockX, blockY } = coordinate;
  const mapBytes = await worldMapUopLoader.readBlock(store, profile, blockId);
  const map = JSON.parse(wasmApi.open_uo_decode_map_block_json(blockId, blockX, blockY, mapBytes));
  return attachStaticTilesToMapBlock(store, profile, map, wasmApi);
}

async function decodeWorldMapUopBlocks(store, profile, coordinates, ticket) {
  setWorldMapDecodePhase("map-uop-decode", ticket);
  return worldMapUopLoader.load(store, profile, coordinates);
}

function setWorldMapDecodePhase(phase, ticket = null) {
  if (ticket !== null && !worldMapDecodeCoordinator.accepts(ticket)) {
    return;
  }
  worldMapDecodePhase = phase;
  updateWorldMapDecodeDiagnostic();
}

function updateWorldMapDecodeDiagnostic(receipt = null) {
  const pending = receipt || worldMapDecodeCoordinator.pending();
  window.openUoWorldMapStream = worldMapStreamHost.diagnostic();
  document.body.dataset.rendererPreloadRawPhase = worldMapDecodePhase;
  document.body.dataset.rendererPreloadRawGeneration = String(worldMapDecodeGeneration);
  document.body.dataset.rendererPreloadRawCoordinator = pending
    ? `${pending.generation}:${pending.key}`
    : "idle";
  document.body.dataset.rendererPreloadRawMapStatus = worldMapBlock.status || "";
}

function updateWorldMapDisplays() {
  const summary = worldMapSummary();
  setText(elements.worldMapResourceState, summary);
}

function worldMapSummary() {
  const block =
    worldMapBootstrap.blockX === null || worldMapBootstrap.blockY === null
      ? "block pending"
      : `block ${worldMapBootstrap.blockX},${worldMapBootstrap.blockY}`;
  const dimensions =
    worldMapBootstrap.mapWidth && worldMapBootstrap.mapHeight
      ? `${worldMapBootstrap.mapWidth}x${worldMapBootstrap.mapHeight}`
      : "size unknown";

  if (!worldMapBootstrap.authorized) {
    return `Map ${worldMapBootstrap.facet ?? "pending"} unavailable, ${block}, ${dimensions}`;
  }

  if (!worldMapBootstrap.ready) {
    return `Map ${worldMapBootstrap.facet ?? "pending"} missing ${worldMapBootstrap.missing.join(", ") || "files"}, ${block}, ${dimensions}`;
  }

  const totalBytes = worldMapBootstrap.files.reduce((sum, file) => sum + file.size, 0);
  const byteSummary = formatBytes(totalBytes);
  const source = worldMapBootstrap.mapSource === "uop" ? "UOP" : "MUL";

  if (worldMapBlock.ready) {
    const window =
      worldMapBlock.blockCount > 1 ? `${worldMapBlock.blockCount} blocks` : `block #${worldMapBlock.blockId}`;
    return `Map ${worldMapBootstrap.facet ?? "pending"} decoded ${block} ${window} via ${source}, ${worldMapBlock.tileCount} tile(s), ${worldMapBlock.staticCount} static(s), ${dimensions}, ${byteSummary}`;
  }

  if (worldMapBlock.error) {
    return `Map ${worldMapBootstrap.facet ?? "pending"} decode failed, ${block}, ${worldMapBlock.error}`;
  }

  if (worldMapBlock.status && worldMapBlock.status !== "Pending") {
    return `Map ${worldMapBootstrap.facet ?? "pending"} ${worldMapBlock.status}, ${block}, ${dimensions}, ${byteSummary}`;
  }

  return `Map ${worldMapBootstrap.facet ?? "pending"} ready, ${block}, ${dimensions}, ${byteSummary}`;
}

function formatBytes(bytes) {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MiB`;
  }

  if (bytes >= 1024) {
    return `${(bytes / 1024).toFixed(1)} KiB`;
  }

  return `${bytes} B`;
}

async function loadOfficialCursorFromAssets() {
  if (!browserAssetStore.ready) {
    setText(elements.cursorState, "System cursor");
    return;
  }

  if (!browserAssetStore.has("artidx.mul") || !browserAssetStore.has("art.mul")) {
    setText(elements.cursorState, "System cursor, art files missing");
    return;
  }

  try {
    const cursorHueBytes = await readCursorHueBytes();
    const preworldCursorResources = JSON.parse(
      wasmApi?.open_uo_preworld_cursor_resources_json?.() || "[]",
    );
    const cursors = await decodeOfficialCursorVariants({
      hueBytes: cursorHueBytes,
      dpiScale: browserCursorDpiScale(),
      resources: preworldCursorResources,
    });
    const worldCursors = await decodeOfficialWorldCursorVariants({
      hueBytes: cursorHueBytes,
      dpiScale: browserCursorDpiScale(),
      resources: wasmApi?.open_uo_world_cursor_resources?.(),
    });
    applyOfficialCursorVariants(cursors);
    applyOfficialWorldCursorVariants(worldCursors);
    const cursor = cursors.get("normal") || Array.from(cursors.values())[0];
    applyOfficialCursor(cursor, "normal");
    setText(
      elements.cursorState,
      `Local art ${Array.from(cursors.values())
        .map((candidate) => `0x${candidate.graphicId.toString(16)}`)
        .join("/")} ${cursor.width}x${cursor.height} hotspot ${cursor.hotspotX},${cursor.hotspotY} hue ${cursor.hueLabel}`,
    );
  } catch (error) {
    loginOfficialCursors = new Map();
    worldOfficialCursors = new Map();
    window.openUoLoginCursors = loginOfficialCursors;
    window.openUoWorldCursors = worldOfficialCursors;
    document.documentElement.style.setProperty("--cursor-gauntlet", "auto");
    document.documentElement.style.setProperty("--cursor-gauntlet-normal", "auto");
    document.documentElement.style.setProperty("--cursor-gauntlet-loading", "auto");
    document.documentElement.style.setProperty("--cursor-gauntlet-text", "auto");
    document.body.dataset.cursorSource = "system";
    delete document.body.dataset.cursorArtId;
    delete document.body.dataset.cursorSize;
    delete document.body.dataset.cursorHotspot;
    delete document.body.dataset.cursorHue;
    delete document.body.dataset.cursorMode;
    delete document.body.dataset.cursorNormalArtId;
    delete document.body.dataset.cursorLoadingArtId;
    delete document.body.dataset.cursorTextArtId;
    delete document.body.dataset.cursorWorldVariantCount;
    delete document.body.dataset.cursorWorldDirection;
    delete document.body.dataset.cursorWorldArtId;
    delete document.body.dataset.cursorDpiScale;
    delete document.body.dataset.cursorDpiMode;
    setText(elements.cursorState, "System cursor fallback");
    console.warn("OpenUO cursor asset load failed", error);
  }
}

async function readCursorHueBytes() {
  if (loginHueBytes) {
    return loginHueBytes;
  }

  if (!browserAssetStore.has(LOGIN_HUE_FILE)) {
    return null;
  }

  try {
    loginHueBytes = await browserAssetStore.readFile(LOGIN_HUE_FILE, MAX_LOCAL_UOP_BYTES);
    return loginHueBytes;
  } catch (error) {
    console.warn("OpenUO cursor hue load failed", error);
    return null;
  }
}

function browserCursorDpiScale() {
  // CSS cursors use CSS pixels; keep the official cursor natural size for now.
  // The nearest-scale pipeline remains explicit so a future image-set cursor can
  // add DPR variants without changing marker cleanup or hotspot math.
  return 1;
}

async function decodeOfficialCursorVariants(options = {}) {
  const indexBytes = await browserAssetStore.readFile("artidx.mul", MAX_LOCAL_UOP_BYTES);
  const variants = new Map();
  const resources = Array.from(options.resources || []);
  for (const resource of resources) {
    const mode = String(resource?.role || "");
    const graphicId = Number(resource?.artId);
    const customHue = Number(resource?.hue || 0);
    if (!new Set(["normal", "loading", "text"]).has(mode)
      || !Number.isInteger(graphicId) || graphicId <= 0 || graphicId > 0xffff
      || !Number.isInteger(customHue) || customHue < 0 || customHue > 0xffff) {
      throw new Error("Rust preworld cursor resource plan is invalid");
    }
    const cursor = await decodeOfficialCursorCandidate(
      indexBytes,
      { graphicId, artId: staticGraphicArtId(graphicId) },
      { ...options, customHue },
    );
    if (cursor) {
      variants.set(mode, cursor);
    }
  }

  if (variants.size !== resources.length || !variants.has("normal") || !variants.has("text")) {
    throw new Error("Rust preworld cursor resources are incomplete");
  }

  return variants;
}

async function decodeOfficialWorldCursorVariants(options = {}) {
  return decodeWorldCursorVariants({
    resources: options.resources,
    readIndex: () => browserAssetStore.readFile("artidx.mul", MAX_LOCAL_UOP_BYTES),
    decode: (indexBytes, graphicId, customHue) => decodeOfficialCursorCandidate(indexBytes,
      { graphicId, artId: staticGraphicArtId(graphicId) }, { ...options, customHue }),
    applyHue: (pixels, hue) => ensurePreworldRuntime().apply_cached_animation_hue_rgba(
      pixels, hue, false,
    ),
    imageDataUrl: cursorImageDataUrl,
  });
}

async function decodeOfficialCursorCandidate(indexBytes, candidate, options = {}) {
  const customHue = Number.isInteger(options.customHue) ? options.customHue : 0;
  const dpiScale = Number.isFinite(options.dpiScale) ? Math.max(1, options.dpiScale) : 1;

  const record = readIndexedArtRecord(indexBytes, candidate.artId);
  if (!record) {
    return null;
  }

  const bytes = await browserAssetStore.readRange("art.mul", record.offset, record.length);
  const image = decodeStaticArtImage(bytes);
  const cursor = prepareCursorImage(image, {
    hueBytes: options.hueBytes,
    customHue,
    dpiScale,
  });
  if (cursor.opaquePixels === 0) {
    return null;
  }

  return {
    ...candidate,
    ...cursor,
    customHue,
    hueLabel: customHue > 0 ? `0x${customHue.toString(16).padStart(4, "0")}` : "0x0000",
    dpiMode: dpiScale === 1 ? "browser-css-natural" : "nearest",
    dataUrl: cursorImageDataUrl(cursor),
  };
}

function readIndexedArtRecord(indexBytes, artId) {
  const offset = artId * 12;
  if (offset + 12 > indexBytes.length) {
    return null;
  }

  const view = new DataView(indexBytes.buffer, indexBytes.byteOffset + offset, 12);
  const dataOffset = view.getInt32(0, true);
  const length = view.getInt32(4, true);
  if (dataOffset < 0 || length <= 0) {
    return null;
  }

  return {
    offset: dataOffset,
    length,
  };
}

function decodeStaticArtImage(bytes) {
  if (bytes.length < 8) {
    throw new Error("static art payload is too short");
  }

  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = view.getInt16(4, true);
  const height = view.getInt16(6, true);
  if (width <= 0 || height <= 0) {
    throw new Error("static art dimensions must be positive");
  }

  const lineTableEnd = 8 + height * 2;
  if (lineTableEnd > bytes.length) {
    throw new Error("static art line table is truncated");
  }

  const pixels = new Uint8ClampedArray(width * height * 4);
  const lineOffsets = [];
  for (let index = 0; index < height; index += 1) {
    lineOffsets.push(view.getUint16(8 + index * 2, true));
  }

  for (let y = 0; y < height; y += 1) {
    let cursor = lineTableEnd + lineOffsets[y] * 2;
    let x = 0;

    while (true) {
      if (cursor + 4 > bytes.length) {
        throw new Error("static art row command is truncated");
      }

      const xOffset = view.getUint16(cursor, true);
      const run = view.getUint16(cursor + 2, true);
      cursor += 4;

      if (xOffset === 0 && run === 0) {
        break;
      }

      x += xOffset;
      if (x + run > width) {
        throw new Error("static art row run exceeds width");
      }

      for (let index = 0; index < run; index += 1) {
        if (cursor + 2 > bytes.length) {
          throw new Error("static art pixel run is truncated");
        }

        const [red, green, blue, alpha] = uoColor16ToRgba(view.getUint16(cursor, true));
        cursor += 2;
        const pixelOffset = ((y * width + x + index) * 4);
        pixels[pixelOffset] = red;
        pixels[pixelOffset + 1] = green;
        pixels[pixelOffset + 2] = blue;
        pixels[pixelOffset + 3] = alpha;
      }

      x += run;
    }
  }

  return {
    width,
    height,
    pixels,
  };
}

function uoColor16ToRgba(value) {
  if (value === 0) {
    return [0, 0, 0, 0];
  }

  return [
    expandUoColor5To8((value >> 10) & 0x1f),
    expandUoColor5To8((value >> 5) & 0x1f),
    expandUoColor5To8(value & 0x1f),
    0xff,
  ];
}

function expandUoColor5To8(value) {
  return (value << 3) | (value >> 2);
}

function prepareCursorImage(image, options = {}) {
  const pixels = new Uint8ClampedArray(image.pixels);
  let hotspotX = 0;
  let hotspotY = 0;
  let opaquePixels = 0;
  const customHue = Number.isInteger(options.customHue) ? options.customHue : 0;
  const hueBytes = options.hueBytes || null;

  for (let y = 0; y < image.height; y += 1) {
    for (let x = 0; x < image.width; x += 1) {
      const offset = (y * image.width + x) * 4;
      const alpha = pixels[offset + 3];
      if (alpha === 0) {
        continue;
      }

      if (isCursorHotspotMarker(pixels, offset)) {
        if (x === 0) {
          hotspotY = y;
        }
        if (y === 0) {
          hotspotX = x;
        }
        clearPixel(pixels, offset);
        continue;
      }

      if (isCursorBlackMarker(pixels, offset) || x === 0 || y === 0 || x === image.width - 1 || y === image.height - 1) {
        clearPixel(pixels, offset);
        continue;
      }

      if (customHue > 0 && hueBytes) {
        applyClassicHueToCursorPixel(pixels, offset, customHue, hueBytes);
      }
      opaquePixels += 1;
    }
  }

  const dpiScale = Number.isFinite(options.dpiScale) ? Math.max(1, options.dpiScale) : 1;
  if (dpiScale !== 1) {
    const scaled = scaleCursorImageNearest(pixels, image.width, image.height, dpiScale);
    return {
      width: scaled.width,
      height: scaled.height,
      pixels: scaled.pixels,
      hotspotX: Math.trunc(hotspotX * dpiScale),
      hotspotY: Math.trunc(hotspotY * dpiScale),
      opaquePixels,
      dpiScale,
    };
  }

  return {
    width: image.width,
    height: image.height,
    pixels,
    hotspotX,
    hotspotY,
    opaquePixels,
    dpiScale,
  };
}

function applyClassicHueToCursorPixel(pixels, offset, customHue, hueBytes) {
  const sourceColor = rgbaToUoColor16(pixels[offset], pixels[offset + 1], pixels[offset + 2]);
  const huedColor = readHueColor16(hueBytes, sourceColor, customHue);
  const [red, green, blue, alpha] = uoColor16ToRgba(huedColor);
  pixels[offset] = red;
  pixels[offset + 1] = green;
  pixels[offset + 2] = blue;
  pixels[offset + 3] = alpha;
}

function rgbaToUoColor16(red, green, blue) {
  return (rgbaChannelToUo5(red) << 10) | (rgbaChannelToUo5(green) << 5) | rgbaChannelToUo5(blue);
}

function rgbaChannelToUo5(value) {
  const channel = Math.max(0, Math.min(255, Number(value) || 0));
  let converted = Math.trunc(channel * (31 / 255));
  if (converted === 0 && channel !== 0) {
    converted = 1;
  }
  return converted;
}

function readHueColor16(hueBytes, sourceColor, hue) {
  if (!hueBytes || hue <= 0 || hueBytes.length < HUE_GROUP_LEN) {
    return sourceColor;
  }

  const hueCount = Math.floor(hueBytes.length / HUE_GROUP_LEN) * HUE_ENTRIES_PER_GROUP;
  if (hue >= hueCount) {
    return sourceColor;
  }

  const hueIndex = hue - 1;
  const groupIndex = Math.floor(hueIndex / HUE_ENTRIES_PER_GROUP);
  const entryIndex = hueIndex % HUE_ENTRIES_PER_GROUP;
  const colorIndex = (sourceColor >> 10) & 0x1f;
  const offset = groupIndex * HUE_GROUP_LEN + 4 + entryIndex * HUE_ENTRY_LEN + colorIndex * 2;
  if (offset + 2 > hueBytes.length) {
    return sourceColor;
  }

  const view = new DataView(hueBytes.buffer, hueBytes.byteOffset + offset, 2);
  return view.getUint16(0, true);
}

function scaleCursorImageNearest(pixels, width, height, scale) {
  const nextWidth = Math.max(1, Math.trunc(width * scale));
  const nextHeight = Math.max(1, Math.trunc(height * scale));
  const nextPixels = new Uint8ClampedArray(nextWidth * nextHeight * 4);
  for (let y = 0; y < nextHeight; y += 1) {
    const sourceY = Math.min(height - 1, Math.trunc(y / scale));
    for (let x = 0; x < nextWidth; x += 1) {
      const sourceX = Math.min(width - 1, Math.trunc(x / scale));
      const sourceOffset = (sourceY * width + sourceX) * 4;
      const targetOffset = (y * nextWidth + x) * 4;
      nextPixels[targetOffset] = pixels[sourceOffset];
      nextPixels[targetOffset + 1] = pixels[sourceOffset + 1];
      nextPixels[targetOffset + 2] = pixels[sourceOffset + 2];
      nextPixels[targetOffset + 3] = pixels[sourceOffset + 3];
    }
  }

  return {
    width: nextWidth,
    height: nextHeight,
    pixels: nextPixels,
  };
}

function isCursorHotspotMarker(pixels, offset) {
  return pixels[offset] === 0 && pixels[offset + 1] === 255 && pixels[offset + 2] === 0;
}

function isCursorBlackMarker(pixels, offset) {
  return pixels[offset] === 0 && pixels[offset + 1] === 0 && pixels[offset + 2] === 0;
}

function clearPixel(pixels, offset) {
  pixels[offset] = 0;
  pixels[offset + 1] = 0;
  pixels[offset + 2] = 0;
  pixels[offset + 3] = 0;
}

function cursorImageDataUrl(cursor) {
  const canvas = document.createElement("canvas");
  canvas.width = cursor.width;
  canvas.height = cursor.height;
  const context = canvas.getContext("2d");
  if (!context) {
    throw new Error("2D canvas context is unavailable");
  }

  context.putImageData(new ImageData(cursor.pixels, cursor.width, cursor.height), 0, 0);
  return canvas.toDataURL("image/png");
}

function cursorCssValue(cursor) {
  return `url("${cursor.dataUrl}") ${cursor.hotspotX} ${cursor.hotspotY}, auto`;
}

function applyOfficialCursorVariants(cursors) {
  loginOfficialCursors = cursors;
  loginAppliedCursorSignature = "";
  loginPointerOverlayUnavailable = false;
  window.openUoLoginCursors = loginOfficialCursors;

  for (const [mode, cursor] of cursors.entries()) {
    document.documentElement.style.setProperty(`--cursor-gauntlet-${mode}`, cursorCssValue(cursor));
    document.body.dataset[`cursor${mode[0].toUpperCase()}${mode.slice(1)}ArtId`] =
      `0x${cursor.graphicId.toString(16)}`;
  }
}

function applyOfficialWorldCursorVariants(cursors) {
  worldOfficialCursors = cursors;
  window.openUoWorldCursors = worldOfficialCursors;
  document.body.dataset.cursorWorldVariantCount = String(cursors.size);
}

function applyOfficialCursor(cursor, mode = "normal") {
  const signature = `${mode}:${cursor.graphicId}:${cursor.hotspotX}:${cursor.hotspotY}:${cursor.dpiScale || 1}`;
  if (loginAppliedCursorSignature === signature) return false;
  const cssCursor = `url("${cursor.dataUrl}") ${cursor.hotspotX} ${cursor.hotspotY}, auto`;
  loginAppliedCursorSignature = signature;
  document.documentElement.style.setProperty("--cursor-gauntlet", cssCursor);
  document.body.dataset.cursorSource = "local-official";
  document.body.dataset.cursorArtId = `0x${cursor.graphicId.toString(16)}`;
  document.body.dataset.cursorSize = `${cursor.width}x${cursor.height}`;
  document.body.dataset.cursorHotspot = `${cursor.hotspotX},${cursor.hotspotY}`;
  document.body.dataset.cursorHue = cursor.hueLabel || "0x0000";
  document.body.dataset.cursorMode = mode;
  document.body.dataset.cursorDpiScale = String(cursor.dpiScale || 1);
  document.body.dataset.cursorDpiMode = cursor.dpiMode || "browser-css-natural";
  return true;
}

function updateLoginRuntimeCursor() {
  if (!document.body) {
    return;
  }

  const plan = preworldCursorPresentation(
    preworldRuntimeView?.cursor,
    loginPointerOverlayHost.current()?.plan,
    {
      hostErrorPopup: loginScreen === LOGIN_SCREENS.POPUP
        && preworldRuntimeView?.scene !== "popup-message",
    },
  );
  const mode = plan?.role === "editable-text" ? "text" : String(plan?.role || "normal");
  const cursor = plan
    ? [...loginOfficialCursors.values()].find(
      (candidate) => Number(candidate.graphicId) === Number(plan.artId),
    )
    : loginOfficialCursors.get("normal");
  if (cursor) {
    applyOfficialCursor(cursor, mode);
    return { role: plan?.role || "normal", artId: cursor.graphicId };
  }

  document.body.dataset.cursorMode = mode;
}

function updateLoginPointerOverlay(event) {
  if (loginPointerOverlayUnavailable) return loginPointerOverlayHost.current();
  try {
    const current = loginPointerOverlayHost.move(event);
    window.openUoLoginCursor = current;
    return current;
  } catch (error) {
    loginPointerOverlayUnavailable = true;
    document.body.dataset.loginPointerDiagnostic = errorMessage(error);
    return loginPointerOverlayHost.current();
  }
}

async function messageBytes(data) {
  if (data instanceof ArrayBuffer) {
    return new Uint8Array(data);
  }

  if (data instanceof Blob) {
    return new Uint8Array(await data.arrayBuffer());
  }

  return null;
}

function clearWorldSession() {
  worldPresentedInputHost.cancel("session-cleared");
  presentedWorldFrameIdentity = null;
  // Browser-side world data is a derived render cache. ClientRuntime owns session clearing.
  window.openUoWorldSessionView = null;
  stopWorldRenderer();
  worldReceivedByteCount = 0;
  worldRuntimeBufferedBytes = 0;
  worldFramedPacketCount = 0;
  worldUnsupportedPacketCount = 0;
  worldSessionInfo = null;
  lastWorldOpcode = null;
  lastWorldFramingError = "";
  worldPacketSummaries = [];
  worldStateMirror = createEmptyWorldStateMirror();
  worldMapBootstrap = createEmptyWorldMapBootstrap();
  worldMapBlock = createEmptyWorldMapBlock();
  worldMapResourceLoader.invalidate();
  worldMapDecodeCoordinator.invalidate();
  worldMapDecodeGeneration += 1;
  worldTerrainGenerationGate.invalidate();
  staticArtTextureHost.invalidate();
  worldEffectFrameDriver.invalidate();
  worldViewportHost.invalidate();
  worldPointerOverlayHost.reset();
  worldLocomotionInputHost.reset();
  worldChatInputHost.reset();
  worldScreenMessagesHost.reset();
  invalidateProductSceneReadiness("world");
  clearWorldSceneReadinessPublication(document.body.dataset);
  productSceneReadinessPreparing = false;
  if (elements.worldCanvas) {
    worldTooltipOverlay.clear();
    elements.worldCanvas.style.visibility = "hidden";
    elements.worldCanvas.style.pointerEvents = "none";
    elements.worldCanvas.dataset.presentationReady = "false";
  }
  worldTerrainScene = createEmptyWorldTerrainScene();
  worldProjectionBaseScene = createEmptyWorldTerrainScene();
  worldProjectionFrame = worldExtractionAdapter.clear();
  worldProjectionDiagnostic = null;
  window.openUoWorldProjectionDiagnostic = null;
  worldProjectionSequence = 0;
  worldLightWeatherHost.clear();
  const audioRuntime = ensurePreworldRuntime(), audioGeneration = Number(JSON.parse(audioRuntime.client_runtime_view_json()).audio.generation);
  if (!audioRuntime.login_audio_active() || audioGeneration !== worldAudioLifecycle.generation()) {
    worldAudioLifecycle.reset(Math.max(audioGeneration, worldAudioLifecycle.generation() + 1));
  }
  worldProjectionAssetRequests = [];
  terrainTextureCache = createEmptyTerrainTextureCache();
  terrainAtlas = createEmptyTerrainAtlas();
  worldStaticArtResourceCache = createEmptyStaticArtTextureCache();
  resetWorldProjectionResourceCache();
  staticArtAtlas = createEmptyStaticArtAtlas();
  playerAnimationTextureCache = createEmptyPlayerAnimationTextureCache();
  worldMobileAnimationHost.reset(worldMobileAnimationHost.ticket() + 1);
  playerAnimationAtlas = createEmptyPlayerAnimationAtlas();
  worldResourcePreload = createEmptyWorldResourcePreloadState();
  worldMultiComponentCache = createEmptyWorldMultiComponentCache();
  movementState = createEmptyMovementState();
  movementHostState = createEmptyMovementHostState();
  movementTargetPreview = createEmptyMovementTargetPreview();
  worldPlayerRenderGeneration += 1;
  worldPlayerRenderState = createEmptyWorldPlayerRenderState();
  worldTileDataBytes = null;
  worldViewportSmokeGumpAssets = null;
  worldViewportSmokeStaticArtAssets = null;
  worldViewportSmokeTileDataBytes = null;
  worldTerrainTiledataHost.invalidate(preworldRuntime);
  worldAnimDataBytes = null;
  worldAnimDataBytesPromise = null;
  useObjectState = createEmptyUseObjectState();
  containerState = createEmptyContainerState();
  worldSkillsHost.reset();
  window.openUoWorldState = worldStateMirror;
  window.openUoWorldMap = worldMapBootstrap;
  window.openUoWorldMapBlock = worldMapBlock;
  window.openUoTerrainScene = worldTerrainScene;
  window.openUoTerrainTextureCache = terrainTextureCache;
  window.openUoTerrainAtlas = terrainAtlas;
  window.openUoStaticArtTextureCache = staticArtTextureCache;
  window.openUoStaticArtAtlas = staticArtAtlas;
  window.openUoPlayerAnimationTextureCache = playerAnimationTextureCache;
  window.openUoPlayerAnimationAtlas = playerAnimationAtlas;
  window.openUoWorldResourcePreload = worldResourcePreload;
  window.openUoWorldMultiComponentCache = worldMultiComponentCache;
  window.openUoWorldEffectState = Object.freeze({ authority: "rust-world-frame" });
  window.openUoMovementState = movementState;
  window.openUoMovementInputState = movementHostState;
  window.openUoAutoWalkState = movementHostState.autoWalk;
  window.openUoMovementTargetPreview = movementTargetPreview;
  window.openUoWorldCursor = null;
  window.openUoWorldPlayerRender = worldPlayerRenderState;
  window.openUoUseObjectState = useObjectState;
  window.openUoContainerState = containerState;
  worldRenderer = {
    ...worldRenderer,
    terrainTiles: 0,
    terrainAtlasTextures: 0,
    terrainAtlasCapacity: TERRAIN_ATLAS_CAPACITY,
    staticArtTextures: 0,
    staticArtTextureRequests: 0,
    playerAnimationTextures: 0,
    playerAnimationTextureRequests: 0,
    playerAnimationAtlasTextures: 0,
    preloadReady: false,
    preloadRawReady: false,
    preloadDecodedReady: false,
    preloadAtlasReady: false,
    preloadMapBlocks: 0,
    preloadStaticBlocks: 0,
    preloadLandArtRequests: 0,
    preloadStaticArtRequests: 0,
    preloadAnimationBodies: 0,
    preloadEquipmentGraphics: 0,
    preloadEffectArtRequests: 0,
    preloadMissingResources: 0,
    preloadRenderTimeOnlyDiscovery: false,
    objectSprites: 0,
    objectSpriteTotal: 0,
    multiComponentOverlays: 0,
    lightSources: 0,
    animatedSurfaces: 0,
    effectDrawEntries: 0,
    activeEffects: 0,
    unsupportedEffects: 0,
    worldDrawLayer: 0,
    cameraAnchorX: WORLD_CAMERA_ANCHOR_X,
    cameraAnchorY: WORLD_CAMERA_ANCHOR_Y,
    playerScreenX: null,
    playerScreenY: null,
    worldCursorDirection: null,
    worldCursorArtId: null,
    worldCursorOppositePlayerFacing: true,
    playerRenderReady: false,
    playerBody: null,
    playerBodyHue: 0,
    playerEquipmentLayers: 0,
    playerEquipmentAnimationIds: [],
    mobileAnimationMode: "pending",
    playerMissingResources: 0,
    terrainBlockId: null,
    terrainBlocks: 0,
    playerMarker: false,
    movementTarget: false,
  };
  window.openUoRenderer = worldRenderer;
  delete document.body.dataset.worldSession;
  delete document.body.dataset.cursorWorldDirection;
  delete document.body.dataset.cursorWorldArtId;
  delete document.body.dataset.worldPointerProjection;
  delete document.body.dataset.worldPointerViewportRevision;
  delete document.body.dataset.worldPointerBacking;
  delete document.body.dataset.worldPointerCss;
  delete document.body.dataset.worldPointerRole;
  delete document.body.dataset.worldPointerArtId;
  delete document.body.dataset.worldPointerHotspotError;
  delete document.body.dataset.worldPointerDiagnostic;
  setText(elements.worldState, "Idle");
  setText(elements.worldBufferState, "0 bytes");
  setText(elements.worldEntityState, worldEntitySummary());
  updateWorldMapDisplays();
  renderWorldPacketLog();
}

function clearLoginSessionPresentation() {
  clearShardOptions();
  clearGameLoginInfo();
  clearCharacterLobby();
}

function clearShardOptions() {
  serverListOptions = [];
  window.openUoServerListOptions = serverListOptions;
  loginCommandState.selectedServerIndex = null;
  exposeLoginCommandState();
  renderServerList();
  setShardControls(false);
  updateLoginScreenVisibility();
}

function clearGameLoginInfo() {
  serverCompression = null;
  gameLoginInFlight = false;
  setGameLoginControls(false);
  updateLoginScreenVisibility();
}

function clearCharacterLobby() {
  if (liveEntryObservability?.view().active) {
    publishLiveEntryTrace(liveEntryObservability.finish("lobby-cleared"));
  }
  characterListInfo = null;
  characterDeleteConfirmation = null;
  characterActionInFlight = false;
  clearWorldSession();
  selectedCharacter = null;
  loginCommandState.selectedCharacterSlot = null;
  loginCommandState.selectedCharacterName = "";
  characterCreationStep = 0;
  characterCreationSkillPickerIndex = null;
  characterCreationSkillPickerScroll = 0;
  updateCharacterCreationStep();
  setCharacterControls(false);
  updateLoginScreenVisibility();
}

function setShardControls(connected) {
  updateServerSelectionView();
  updateLoginScreenVisibility();
}

function serverSelectionView() {
  const view = preworldRuntimeView || readPreworldRuntimeView({ expose: false });
  return view?.serverSelection || null;
}

function serverSelectionEntries() {
  const entries = serverSelectionView()?.entries;
  return Array.isArray(entries) && entries.length > 0 ? entries : serverListOptions;
}

function selectedServerOption() {
  const entries = serverSelectionEntries();
  if (!entries.length) {
    return null;
  }

  const view = serverSelectionView();
  const selectedIndex = Number.parseInt(
    String(view?.selectedServerIndex ?? preworldRuntimeView?.selectedServerIndex ?? ""),
    10,
  );
  if (Number.isNaN(selectedIndex)) {
    return entries[0] || null;
  }

  return entries.find((server) => Number(server.index) === selectedIndex) || entries[0] || null;
}

function renderServerList() {
  updateServerSelectionView();
}

function selectServerOption(serverIndex) {
  const normalized = Number.parseInt(String(serverIndex), 10);
  if (Number.isNaN(normalized)) {
    return;
  }

  ensurePreworldRuntime()?.select_server?.(normalized);
  readPreworldRuntimeView();
  updateServerSelectionView();
}

function updateServerSelectionView() {
  readPreworldRuntimeView();
  exposeLoginCommandState();
  renderLoginGumpRuntime();
}

function setGameLoginControls(connected) {
  if (!connected) {
    gameLoginInFlight = false;
  }
  updateLoginScreenVisibility();
}

function setCharacterControls(connected) {
  if (!connected) {
    characterActionInFlight = false;
  }
  exposeLoginCommandState();
  updateCharacterSelectionView();
  updateCharacterCreationView();
  updateLoginScreenVisibility();
}

function updateCharacterSelectionView() {
  renderLoginGumpRuntime();
}

function updateCharacterCreationView() {
  exposeCharacterCreationView();
  renderLoginGumpRuntime();
}

function characterSelectionView() {
  const view = preworldRuntimeView || readPreworldRuntimeView({ expose: false });
  return view?.characterSelection || null;
}

function characterSelectionEntries() {
  const entries = characterSelectionView()?.entries;
  return Array.isArray(entries) ? entries : characterListInfo?.characters || [];
}

function existingCharacterOptions() {
  return characterSelectionEntries().filter((character) => !character.empty);
}

function emptyCharacterSlots() {
  const emptySlots = characterSelectionView()?.emptySlots;
  if (Array.isArray(emptySlots)) {
    return emptySlots.map((slot) => ({ slot: Number(slot), name: "", empty: true }));
  }
  return characterListInfo ? characterListInfo.characters.filter((character) => character.empty) : [];
}

function canCreateCharacter() {
  const view = characterSelectionView();
  const cityEntries = characterCreationView?.cityView?.entries || characterListInfo?.cities || [];
  if (view) {
    return Boolean(view.canCreate && emptyCharacterSlots().length > 0 && cityEntries.length > 0);
  }
  return Boolean(characterListInfo?.canCreate && emptyCharacterSlots().length > 0 && characterListInfo.cities.length > 0);
}

function characterSelectionActionLocked() {
  return (
    gatewaySocket?.readyState !== WebSocket.OPEN ||
    !wasmApi ||
    characterActionInFlight ||
    worldRuntimeReady()
  );
}

function canPlaySelectedCharacter() {
  const view = characterSelectionView();
  const runtimeCanPlay = view ? view.canPlay : Boolean(preworldRuntimeView?.selectedCharacter);
  return Boolean(!characterSelectionActionLocked() && runtimeCanPlay && existingCharacterOptions().length > 0);
}

function showCharacterCreation(options = {}) {
  if (!characterListInfo || !canCreateCharacter()) {
    setText(elements.characterState, "No room for a new character");
    return;
  }

  characterCreationStep = options.step ?? 0;
  characterCreationSkillPickerIndex = null;
  characterCreationSkillPickerScroll = 0;
  resetCharacterCreationView({ preserveName: Boolean(options.preserveName) });
  updateCharacterCreationStep();
  renderPreworldRuntimeView();
  setText(elements.characterState, options.auto ? "No characters found, create a character" : "Creating new character");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function showCharacterSelect() {
  if (!characterListInfo) {
    return;
  }

  characterDeleteConfirmation = null;
  ensurePreworldRuntime()?.clear_delete_character?.();
  ensurePreworldRuntime()?.return_to_character_selection?.();
  renderPreworldRuntimeView();
  setText(elements.characterState, "Character Select");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function updateCharacterCreationStep() {
  characterCreationStep = Math.max(0, Math.min(characterCreationStep, CHARACTER_CREATE_STEPS.length - 1));
  const step = CHARACTER_CREATE_STEPS[characterCreationStep];
  if (step !== "trade") {
    characterCreationSkillPickerIndex = null;
    characterCreationSkillPickerScroll = 0;
  }
  document.body.dataset.characterCreateStep = step;
  exposeCharacterCreationView();
  renderLoginGumpRuntime();
}

function nextCharacterCreationStep() {
  const runtime = ensurePreworldRuntime();
  if (runtime?.next_character_creation_step) {
    try {
      const nextStep = runtime.next_character_creation_step();
      const nextIndex = CHARACTER_CREATE_STEPS.indexOf(nextStep);
      if (nextIndex >= 0) {
        characterCreationStep = nextIndex;
      }
      syncCharacterCreationViewFromRuntime({ expose: false });
    } catch (error) {
      renderPreworldRuntimeView();
      return;
    }
  } else {
    setText(elements.characterState, "WASM character runtime not ready");
    return;
  }
  updateCharacterCreationStep();
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function previousCharacterCreationStep() {
  const runtime = ensurePreworldRuntime();
  if (runtime?.previous_character_creation_step) {
    const target = runtime.previous_character_creation_step();
    if (target === "character-selection") {
      renderPreworldRuntimeView();
      return;
    }
    const targetIndex = CHARACTER_CREATE_STEPS.indexOf(target);
    characterCreationStep = targetIndex >= 0 ? targetIndex : Math.max(0, characterCreationStep - 1);
    syncCharacterCreationViewFromRuntime({ expose: false });
  } else {
    setText(elements.characterState, "WASM character runtime not ready");
    return;
  }
  updateCharacterCreationStep();
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function returnToAccount(message = "Ready", options = {}) {
  const shouldDisconnect = options.disconnect ?? true;

  clearAutoLoginState();
  pendingProductLogin = false;
  gameLoginInFlight = false;
  characterActionInFlight = false;
  serverCompression = null;
  clearLoginSessionPresentation();
  setText(elements.loginState, message);
  setText(elements.characterState, "Idle");
  if (shouldDisconnect && gatewaySocket) {
    // Retire the old socket before publishing a new Account generation. Its
    // asynchronous close must not invalidate the page the user just returned to.
    const departingSocket = gatewaySocket;
    gatewaySocket = null;
    clientDiagnosticMeasurements.stop();
    departingSocket.close(1000, "client disconnect");
    setConnectionControls(false);
  }
  try {
    reconnectClientRuntimeForSceneReadiness("return-to-account");
  } catch (error) {
    setError(errorMessage(error));
  }
}

function returnToServerSelection(message = "Returning to server selection") {
  clearAutoLoginState();
  ensurePreworldRuntime()?.set_auto_login_enabled?.(false);
  pendingProductLogin = false;
  gameLoginInFlight = false;
  characterActionInFlight = false;
  serverCompression = null;
  clearGameLoginInfo();
  clearCharacterLobby();

  if (!ensurePreworldRuntime()?.account_login_ready?.() || !wasmApi) {
    returnToAccount("Account login required", { disconnect: true });
    return;
  }

  ensurePreworldRuntime()?.begin_connecting?.();
  renderPreworldRuntimeView();
  setText(elements.loginState, message);

  connectGateway({
    resetLogin: true,
    afterOpen: () => {
      sendLoginPacket();
    },
  });
}

function stepBackFromCurrentScreen() {
  if (loginScreen === LOGIN_SCREENS.POPUP) {
    closePopup();
    return;
  }

  if (loginScreen === LOGIN_SCREENS.SERVER_SELECT) {
    returnToAccount("Back to account login", { disconnect: true });
    return;
  }

  if (loginScreen === LOGIN_SCREENS.GAME_LOGIN) {
    returnToServerSelection("Back to server selection");
    return;
  }

  if (loginScreen === LOGIN_SCREENS.CHARACTER_CREATE) {
    showCharacterSelect();
    return;
  }

  if (loginScreen === LOGIN_SCREENS.CHARACTER_SELECT) {
    returnToServerSelection("Back to server selection");
    return;
  }

  if (loginScreen === LOGIN_SCREENS.WORLD) {
    returnToAccount("Returned to account login", { disconnect: true });
    return;
  }

  if (loginScreen === LOGIN_SCREENS.LOADING) {
    if (
      loginFlowStep === LOGIN_FLOW_STEPS.CONNECTING ||
      loginFlowStep === LOGIN_FLOW_STEPS.VERIFYING_ACCOUNT
    ) {
      returnToAccount("Login cancelled", { disconnect: true });
      return;
    }

    returnToServerSelection("Login step cancelled");
    return;
  }

  returnToAccount("Ready", { disconnect: true });
}

function disconnectGateway(options = {}) {
  if (options instanceof Event) options = { manual: true };
  manualDisconnectRequested = options.manual ?? true;
  closeGatewaySocket(gatewaySocket, {
    retire: options.retire,
    onClosing: () => setText(elements.networkState, "Closing"),
    onDisconnected: () => setConnectionControls(false),
    onRetired: () => {
      gatewaySocket = null;
      clientDiagnosticMeasurements.stop();
      stopWorldPingLoop("normal logout");
      clearAutoLoginState();
      clearLoginSessionPresentation();
      productSceneReadinessCoordinator.invalidate("account-login");
      void requestProductSceneReadiness("account-login", "normal-logout");
    },
  });
}

function connectGateway(options = {}) {
  if (options instanceof Event) {
    options = {};
  }

  const resetLogin = options.resetLogin ?? true;
  const afterOpen = options.afterOpen ?? null;
  const afterError = options.afterError ?? null;
  const runtimeReconnect = options.runtimeReconnect ?? true;
  const gateway = currentGateway();
  if (!isGatewayUrl(gateway)) {
    setText(elements.networkState, "Invalid URL");
    setError("Gateway URL must use ws:// or wss://");
    afterError?.();
    return;
  }

  if (gatewaySocket) {
    disconnectGateway({ manual: false });
  }

  setError("");
  setText(elements.echoState, "Idle");
  if (resetLogin) {
    setText(elements.loginState, "Idle");
    setText(elements.characterState, "Idle");
  }
  if (resetLogin) {
    clearLoginSessionPresentation();
  }
  setText(elements.networkState, "Connecting");

  let socket;
  try {
    socket = createGatewaySocket(gateway, {
      encryption: selectedProductShard?.encryption || "none",
      clientVersion: selectedProductShard?.configuredClientVersion,
      game: options.gameTransport === true,
      Cipher: wasmApi?.OpenUoTransportCipher,
    });
  } catch (error) {
    setText(elements.networkState, "Encryption unavailable");
    showErrorPopup("Connection Failed", errorMessage(error));
    afterError?.();
    return;
  }
  socket.binaryType = "arraybuffer";
  gatewaySocket = socket;
  clientDiagnosticMeasurements.attach(socket);
  let opened = false;
  let connectionFailureReported = false;
  const reportConnectionFailure = () => {
    if (connectionFailureReported) {
      return;
    }
    connectionFailureReported = true;
    afterError?.();
  };

  onCurrentSocketEvent(socket, () => gatewaySocket, "open", () => {
    opened = true;
    setText(elements.networkState, "Connected");
    manualDisconnectRequested = false;
    setConnectionControls(true);
    window.localStorage.setItem(`${STORAGE_KEYS.gatewayUrl}.${selectedProductShard?.id || "openuo"}`, gateway);
    if (runtimeReconnect && (clientRuntimeView || readClientRuntimeView())?.phase === "disconnected") {
      try {
        reconnectClientRuntimeForSceneReadiness("gateway-reconnect");
      } catch (error) {
        setError(errorMessage(error));
        reportConnectionFailure();
        return;
      }
    }
    if (afterOpen) {
      afterOpen(socket);
    }
    if (pendingProductLogin) {
      pendingProductLogin = false;
      sendLoginPacket();
    }
  });

  onCurrentSocketEvent(socket, () => gatewaySocket, "message", async (event) => {
    const bytes = await messageBytes(event.data);
    if (gatewaySocket !== socket) return;
    if (!bytes) {
      setText(elements.echoState, "Non-binary frame");
      return;
    }

    const receivedHex = bytesToHex(bytes);
    if (receivedHex === lastProbeHex) {
      setText(elements.echoState, `Echo ${receivedHex}`);
    } else {
      let payload = bytes;
      let payloadLabel = `Binary ${bytesToDisplayHex(bytes)}`;

      if (serverCompression) {
        try {
          payload = serverCompression.decompress(bytes);
          payloadLabel = `Compressed ${bytes.length} byte(s) -> ${bytesToDisplayHex(payload)}`;
        } catch (error) {
          const message = `Server packet decompression failed: ${errorMessage(error)}`;
          setText(elements.loginState, "Server packet decompression failed");
          showErrorPopup("Packet Decode Error", message);
          return;
        }
      }

      setText(elements.echoState, payloadLabel);
      if (payload.length > 0) {
        processLoginBytes(payload);
      }
    }
  });

  socket.addEventListener("close", () => {
    if (!opened) {
      reportConnectionFailure();
    }
    if (gatewaySocket !== socket) {
      return;
    }

    gatewaySocket = null;
    clientDiagnosticMeasurements.stop();
    stopWorldPingLoop("gateway closed");
    const wasPopup = loginScreen === LOGIN_SCREENS.POPUP;
    const shouldShowDisconnectPopup =
      !manualDisconnectRequested &&
      !wasPopup &&
      loginScreen !== LOGIN_SCREENS.LAUNCHER &&
      loginScreen !== LOGIN_SCREENS.ACCOUNT;
    setConnectionControls(false);
    pendingProductLogin = false;
    try {
      disconnectClientRuntimeForSceneReadiness();
    } catch (error) {
      setError(errorMessage(error));
    }
    if (resetLogin) {
      clearLoginSessionPresentation();
    }
    setText(elements.networkState, "Disconnected");
    if (shouldShowDisconnectPopup) {
      showErrorPopup("Disconnected", "Connection lost. Return to account login.");
    }
    manualDisconnectRequested = false;
    clearAutoLoginState();
  });

  onCurrentSocketEvent(socket, () => gatewaySocket, "error", () => {
    reportConnectionFailure();
    setText(elements.networkState, "Error");
    clearAutoLoginState();
    showErrorPopup("Connection Failed", "WebSocket connection failed.");
  });
}

function reconnectGatewayForRuntimeEffect(_effect, outcome) {
  gameLoginInFlight = true;
  clearCharacterLobby();
  setGameLoginControls(false);
  setText(elements.loginState, "Reconnecting for Game Login");
  setText(elements.characterState, "Waiting for Character List");
  connectGateway({
    resetLogin: false,
    runtimeReconnect: false,
    gameTransport: true,
    afterOpen: () => {
      if (!wasmApi?.OpenUoNetworkHuffman) {
        outcome.failed();
        return;
      }
      serverCompression = new wasmApi.OpenUoNetworkHuffman();
      outcome.succeeded();
    },
    afterError: outcome.failed,
  });
}

function sendProbe() {
  if (!gatewaySocket || gatewaySocket.readyState !== WebSocket.OPEN) {
    setText(elements.echoState, "Not connected");
    return;
  }

  lastProbeHex = bytesToHex(PROBE_BYTES);
  gatewaySocket.send(PROBE_BYTES);
  setText(elements.echoState, `Sent ${lastProbeHex}`);
}

function ensurePreworldRuntime() {
  if (preworldRuntime || !wasmApi?.OpenUoPreworldRuntime) {
    return preworldRuntime;
  }

  preworldRuntime = new wasmApi.OpenUoPreworldRuntime();
  preworldRuntime.set_combat_music_seed?.(crypto.getRandomValues(new Uint32Array(1))[0]);
  preferenceHosts.load(preworldRuntime);
  syncPreworldRuntimeClientVersion(preworldRuntime);
  const saved = loadLoginPreferences(window.localStorage, selectedProductShard);
  preworldRuntime.set_account_credentials?.(saved.username, saved.password);
  preworldRuntime.set_auto_login_enabled?.(autoLoginArmed);
  preworldRuntime.focus_text_entry?.(loginGumpRuntime.focusedTextEntry || "account");
  window.openUoPreworldRuntime = preworldRuntime;
  readClientRuntimeView();
  return preworldRuntime;
}

async function loadPreworldLocalizedTextAssets() {
  const runtime = ensurePreworldRuntime();
  if (!runtime) {
    document.body.dataset.worldTooltipClilocLoad = "runtime-unavailable";
    return false;
  }

  runtime.clear_localized_text?.();
  if (!browserAssetStore.ready) {
    document.body.dataset.worldTooltipClilocLoad = "asset-store-unavailable";
    readPreworldRuntimeView({ expose: true });
    return false;
  }

  const tasks = [];
  runtime.set_ui_language(siteLauncher.language());
  const clilocPresent = browserAssetStore.has(LOCALIZED_CLILOC_FILE);
  document.body.dataset.worldTooltipClilocAsset = clilocPresent ? "present" : "missing";
  if (clilocPresent && typeof runtime.apply_cliloc_enu === "function") {
    tasks.push(applyPreworldLocalizedTextFile(runtime, LOCALIZED_CLILOC_FILE, "apply_cliloc_enu"));
  }
  if (browserAssetStore.has(LOCALIZED_CITY_TEXT_FILE) && typeof runtime.apply_citytext_enu === "function") {
    tasks.push(applyPreworldLocalizedTextFile(runtime, LOCALIZED_CITY_TEXT_FILE, "apply_citytext_enu"));
  }

  if (browserAssetStore.has("Prof.txt")) {
    tasks.push(applyPreworldLocalizedTextFile(runtime, "Prof.txt", "apply_prof_txt"));
  }

  if (tasks.length === 0) {
    document.body.dataset.worldTooltipClilocLoad = "missing";
    readPreworldRuntimeView({ expose: true });
    return false;
  }

  const results = await Promise.all(tasks);
  if (siteLauncher.language() === "zh" && browserAssetStore.has("cliloc.chs")) {
    await applyPreworldLocalizedTextFile(runtime, "cliloc.chs", "apply_cliloc_chs");
  }
  const clilocApplied = clilocPresent && results[0] === true;
  document.body.dataset.worldTooltipClilocLoad = clilocApplied ? "applied" : "failed";
  readPreworldRuntimeView({ expose: true });
  renderLoginGumpRuntime();
  return clilocApplied;
}

async function applyPreworldLocalizedTextFile(runtime, fileName, methodName) {
  try {
    const bytes = await browserAssetStore.readFile(fileName, fileName === "Prof.txt" ? 1024 * 1024 : MAX_LOCALIZED_TEXT_BYTES);
    runtime[methodName]?.(bytes);
    return true;
  } catch (error) {
    console.warn(`OpenUO localized text ${fileName} load failed`, error);
    return false;
  }
}

async function loadWasm() {
  try {
    const api = await import(`./pkg/uo_web_client.js?v=${APP_ASSET_CACHE_VERSION}`);
    await window.openUoStartup.initialize(api, `./pkg/uo_web_client_bg.wasm?v=${APP_ASSET_CACHE_VERSION}`);
    wasmApi = api;
    const runtime = ensurePreworldRuntime();
    if (!runtime) throw new Error("OpenUoPreworldRuntime export unavailable");
    runtime.set_ui_language(siteLauncher.language());
    productLoadingFeedbackSpec = runtime?.product_loading_feedback_spec_json
      ? JSON.parse(runtime.product_loading_feedback_spec_json())
      : null;
    productLoadingFeedbackHost.sync(true);
    const initialAudioLifecycle = worldAudioLifecycle.reset(1);
    await initialAudioLifecycle.configuration;
    void loadPreworldLocalizedTextAssets();

    loadLoginAssetManifest();

    setText(elements.versionState, wasmApi.open_uo_app_version());
    clientBuildMonitor = startClientBuild(api.open_uo_client_build(), () => clientRuntimeHost.notifyClientUpdate());

    const status = wasmApi.open_uo_bootstrap_status?.();
    if (status === BOOTSTRAP_READY) {
      setText(elements.wasmState, "Ready");
      setText(elements.phaseState, "Config ready");
      setConnectionControls(gatewaySocket?.readyState === WebSocket.OPEN);
      return;
    }

    setText(elements.wasmState, "Loaded");
    setText(elements.phaseState, `Status ${status ?? "unknown"}`);
    updateAccountLoginControls();
  } catch (error) {
    wasmApi = null;
    productLoadingFeedbackSpec = null;
    setText(elements.assetState, "Missing");
    setText(elements.wasmState, "Missing");
    setText(elements.phaseState, "Static shell");
    updateAccountLoginControls();
    throw error;
  }
}

function loadLoginAssetManifest() {
  if (!wasmApi?.open_uo_login_asset_manifest_json) {
    setText(elements.assetState, "Missing");
    return;
  }

  try {
    loginAssetManifest = JSON.parse(wasmApi.open_uo_login_asset_manifest_json());
    window.openUoLoginAssetManifest = loginAssetManifest;
    const officialCount = loginAssetManifest.official?.gumps?.length ?? 0;
    const fallbackCount = loginAssetManifest.fallback?.images?.length ?? 0;
    document.body.dataset.loginAssets = "ready";
    document.body.dataset.loginOfficialGumps = String(officialCount);
    document.body.dataset.loginFallbackImages = String(fallbackCount);
    applyLoginAssetSkin(loginAssetManifest);
    setText(elements.assetState, `${officialCount} gumps, ${fallbackCount} fallback`);
  } catch (error) {
    loginAssetManifest = null;
    clearLoginAssetSkin();
    document.body.dataset.loginAssets = "invalid";
    setText(elements.assetState, "Invalid");
    setError(errorMessage(error));
  }
}

function applyLoginAssetSkin(manifest) {
  const fallbackAssets = manifest?.fallback?.images ?? [];
  const background = fallbackAssets.find((asset) => asset.key === "background");

  if (background?.path && elements.loginBackgroundArt) {
    const backgroundUrl = resolveAssetUrl(background.path);
    elements.loginBackgroundArt.style.backgroundImage = `url("${backgroundUrl}")`;
  }
}

async function loadOfficialLoginGumpsFromAssets() {
  if (!browserAssetStore.ready || !loginAssetManifest) {
    void requestProductSceneReadiness("account-login", "official-gumps-unavailable");
    return false;
  }

  try {
    const gumpManifest = loginAssetManifest.official?.gumps ?? [];
    const assets = LOGIN_GUMP_SKIN_KEYS.map((key) =>
      gumpManifest.find((candidate) => candidate.key === key),
    ).filter(Boolean);
    const decoded = (await officialRuntimeAssets.decodeGumpAssets(assets)).map((image) => ({
      ...image,
      dataUrl: imageDataUrl(image),
    }));

    if (decoded.length === 0) {
      void requestProductSceneReadiness("account-login", "official-gumps-empty");
      return false;
    }

    await applyOfficialLoginGumpSkin(decoded);
    await loadCharacterCreationPaperdollGumpsFromRuntimePlan();
    setText(elements.assetState, `${decoded.length} official login gump(s) via ${decoded[0]?.source || "assets"}`);
    void requestProductSceneReadiness("account-login", "official-gumps-ready");
    return true;
  } catch (error) {
    console.warn("OpenUO official login gump load failed", error);
    void requestProductSceneReadiness("account-login", "official-gumps-failed");
    return false;
  }
}

function characterCreationPaperdollPlanAssets(plan = characterCreationView.paperdollPlan) {
  const seen = new Set();
  return (plan?.layers || [])
    .filter((layer) => layer?.key && Number.isInteger(layer.gumpId))
    .map((layer) => ({
      key: layer.key,
      id: layer.gumpId,
      role: layer.role || "",
      label: layer.label || "",
      graphic: Number.isInteger(layer.sourceGraphic) ? layer.sourceGraphic : null,
      animationId: Number.isInteger(layer.animationId) ? layer.animationId : null,
      hue: Number.isInteger(layer.hue) ? layer.hue : null,
      hueSource: layer.hueSource || "none",
      partialHue: Boolean(layer.partialHue),
    }))
    .filter((asset) => {
      if (seen.has(asset.key)) {
        return false;
      }
      seen.add(asset.key);
      return true;
    });
}

function characterCreationPaperdollAssetsSignature(plan = characterCreationView.paperdollPlan) {
  return characterCreationPaperdollPlanAssets(plan)
    .map((asset) => `${asset.key}:${asset.id}`)
    .join("|");
}

async function loadCharacterCreationPaperdollGumpsFromRuntimePlan(plan = characterCreationView.paperdollPlan) {
  return ensureCharacterCreationPaperdollPlanAssets(plan, { force: true });
}

async function ensureCharacterCreationPaperdollPlanAssets(plan = characterCreationView.paperdollPlan, options = {}) {
  if (!browserAssetStore.ready || !wasmApi) {
    return false;
  }

  const assets = characterCreationPaperdollPlanAssets(plan);
  if (assets.length === 0) {
    return false;
  }
  const signature = characterCreationPaperdollAssetsSignature(plan);
  const missingAssets = assets.filter((asset) => !characterCreationPaperdollGumpCache.get(asset.key)?.ready);
  if (!options.force && signature === characterCreationPaperdollPlanAssetSignature && missingAssets.length === 0) {
    return true;
  }
  characterCreationPaperdollPlanAssetSignature = signature;
  const decodeAssets = options.force ? assets : missingAssets;
  if (decodeAssets.length === 0) {
    return true;
  }

  try {
    const decoded = (await officialRuntimeAssets.decodeGumpAssets(decodeAssets)).map((image) => ({
      ...image,
      dataUrl: imageDataUrl(image),
    }));

    if (decoded.length === 0) {
      return false;
    }

    await prepareCharacterCreationPaperdollGumpImages(decoded);
    return true;
  } catch (error) {
    console.warn("OpenUO character creation paperdoll plan load failed", error);
    return false;
  }
}

async function loadOfficialLoginFontsFromAssets() {
  await cityTextHost.load();
  if (
    !browserAssetStore.ready ||
    (!wasmApi?.open_uo_render_ascii_font_rgba && !wasmApi?.open_uo_render_ascii_font_hued_rgba)
  ) {
    preworldTextBlockPlanCache.clear();
    setLoginFontState({
      ready: false,
      source: browserAssetStore.ready ? "missing-wasm-bridge" : "missing-assets",
      hueReady: false,
      error: "",
    });
    void requestProductSceneReadiness("account-login", "official-fonts-unavailable");
    return false;
  }

  if (!browserAssetStore.has(LOGIN_FONT_FILE)) {
    loginFontBytes = null;
    loginHueBytes = null;
    loginFontRenderCache.clear();
    preworldTextBlockPlanCache.clear();
    setLoginFontState({
      ready: false,
      source: "missing",
      hueReady: false,
      error: `${LOGIN_FONT_FILE} not found`,
    });
      void requestProductSceneReadiness("account-login", "official-fonts-missing");
    return false;
  }

  try {
    loginFontBytes = await browserAssetStore.readFile(LOGIN_FONT_FILE, MAX_LOCAL_UOP_BYTES);
    if (browserAssetStore.has(LOGIN_HUE_FILE)) {
      loginHueBytes = await browserAssetStore.readFile(LOGIN_HUE_FILE, MAX_LOCAL_UOP_BYTES);
    } else {
      loginHueBytes = null;
    }
    ensurePreworldRuntime()?.cache_official_font_assets?.(
      loginFontBytes,
      loginHueBytes || new Uint8Array(),
    );
    loginFontRenderCache.clear();
    preworldTextBlockPlanCache.clear();
    setLoginFontState({
      ready: true,
      source: browserAssetStore.source || browserAssetStore.kind || "assets",
      hueReady: Boolean(loginHueBytes),
      rendered: 0,
      pending: 0,
      failures: 0,
      cacheKeys: [],
      error: loginHueBytes ? "" : `${LOGIN_HUE_FILE} not found`,
    });
    updateLoginGumpAssetFidelity();
    renderLoginGumpRuntime();
    void requestProductSceneReadiness("account-login", "official-fonts-ready");
    return true;
  } catch (error) {
    loginFontBytes = null;
    loginHueBytes = null;
    loginFontRenderCache.clear();
    preworldTextBlockPlanCache.clear();
    setLoginFontState({
      ready: false,
      source: "error",
      hueReady: false,
      error: errorMessage(error),
    });
    console.warn("OpenUO official login font load failed", error);
    void requestProductSceneReadiness("account-login", "official-fonts-failed");
    return false;
  }
}

function setLoginMusicAccountScreenShown(shown) {
  const changed = loginMusicAccountScreenShown !== Boolean(shown);
  loginMusicAccountScreenShown = Boolean(shown);
  if (changed && ensurePreworldRuntime()) clientRuntimeHost.setLoginSceneVisibility(loginMusicAccountScreenShown);
  updateLoginMusicVolume();
}

function loginMusicPreferences() {
  const runtime = ensurePreworldRuntime();
  return { loginMusic: runtime?.login_music_enabled() ?? true, loginMusicVolume: runtime?.login_music_volume() ?? 70 };
}
function loginMusicVolume() { return (ensurePreworldRuntime()?.login_music_gain_milli() ?? 280) / 1000; }

function updateLoginMusicVolume() {
  const runtime = ensurePreworldRuntime(), view = worldAudioHost.view();
  const index = runtime?.login_music_index() ?? -1, active = runtime?.login_audio_active() ?? false;
  const loaded = active && view.currentMusicId === index, playing = loaded && view.activated && !view.musicEnded;
  const diagnostic = view.diagnostics.at(-1) || window.openUoWorldAudioDiagnostic;
  setLoginAudioRuntime({
    mode: playing ? "official-mp3" : active ? (diagnostic?.kind || "pending") : "stopped",
    index, filePath: loaded ? view.currentMusicPath : "", loop: loaded && view.musicLooping,
    loaded, playing, blocked: active && !playing && diagnostic?.kind === "activation-required",
    enabled: loginMusicPreferences().loginMusic, volume: loginMusicVolume(),
    accountScreenShown: loginMusicAccountScreenShown, error: active && !playing ? diagnostic?.message || "" : "",
  });
}

async function syncLoginMusicPlayback() {
  if (!ensurePreworldRuntime()) return;
  await worldAudioLifecycle.activate();
  updateLoginMusicVolume();
}

function resumeLoginMusicFromUserGesture() { void syncLoginMusicPlayback(); }

function setLoginFontState(next) {
  loginFontState = {
    ...loginFontState,
    ...next,
    cacheKeys: next.cacheKeys || Array.from(loginFontRenderCache.keys()),
  };
  window.openUoLoginFonts = loginFontState;
  updateLoginGumpAssetFidelity();
}

function unpackAssetRgba(bytes, label) {
  if (bytes.length < 8) {
    throw new Error(`decoded ${label} output is too short`);
  }

  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const width = view.getUint32(0, true);
  const height = view.getUint32(4, true);
  const rgba = bytes.slice(8);
  if (rgba.length !== width * height * 4) {
    throw new Error(`decoded ${label} rgba length mismatch`);
  }

  return {
    width,
    height,
    pixels: new Uint8ClampedArray(rgba),
  };
}

async function applyOfficialLoginGumpSkin(gumps) {
  loginOfficialGumps = gumps;
  window.openUoLoginGumps = loginOfficialGumps;
  await prepareLoginGumpRuntimeImages(gumps);
  document.body.dataset.loginOfficialGumpsLoaded = String(gumps.length);
  renderLoginGumpRuntime();
}

function createEmptyLoginFontState() {
  return {
    ready: false,
    source: "missing",
    file: LOGIN_FONT_FILE,
    hueFile: LOGIN_HUE_FILE,
    hueReady: false,
    rendered: 0,
    pending: 0,
    failures: 0,
    cacheKeys: [],
    error: "",
  };
}

function createEmptyLoginGumpRuntime() {
  return {
    enabled: true,
    active: false,
    source: "canvas",
    screen: "",
    logicalWidth: LOGIN_GUMP_STAGE_WIDTH,
    logicalHeight: LOGIN_GUMP_STAGE_HEIGHT,
    stageRect: { x: 0, y: 0, width: 0, height: 0, scale: 1 },
    controls: [],
    hoveredControlId: "",
    pressedControlId: "",
    focusedTextEntry: "account",
    textEntryDrag: { active: false, textEntry: "", anchor: 0 },
    htmlControlDrag: { active: false, controlId: "" },
    characterCreate: createDefaultCharacterCreationView(),
    credits: {
      startedAt: 0,
    },
    imagesReady: 0,
    imageKeys: [],
    pendingImageKeys: [],
    assetFidelity: {
      buttonMode: "fallback",
      textInputMode: "fallback",
      fontMode: "browser-fallback",
      caretMode: "underscore-glyph-fallback",
      samplerMode: "pending",
      sliderMode: "fallback",
      cursorMode: "pending-official-hotspot",
      musicMode: "settings-only",
      missingAccountLoginKeys: [],
      missingLoadingGumpKeys: [],
      missingCreditsGumpKeys: [],
      missingServerSelectionKeys: [],
      missingCharacterSelectionKeys: [],
      missingCharacterCreationKeys: [],
      accountLoginImageSizes: {},
    },
    lastRenderAt: 0,
  };
}

function createEmptyCharacterCreationAppearanceOptions() {
  return {
    bodies: [],
    raceOptions: [],
    hairStyles: [],
    facialHairStyles: [],
    skinHues: [],
    hairHues: [],
    facialHairHues: [],
    shirtHues: [],
    pantsHues: [],
    clothingGrid: { rows: 10, columns: 20 },
  };
}

function createEmptyCharacterCreationPaperdollPlan() {
  return {
    body: null,
    layers: [],
    missingResources: [],
  };
}

function createEmptyCharacterCreationTradeView() {
  return {
    statSliders: [],
    skillSlots: [],
  };
}

function createEmptyCharacterCreationProfessionView() {
  return {
    title: "Choose a Trade for Your Character",
    titleClilocId: 3000326,
    currentCategoryId: null,
    parentCategoryId: null,
    canGoBack: false,
    breadcrumbs: [],
    entries: [],
  };
}

function createEmptyCharacterCreationCityView() {
  return {
    format: "classic",
    selectedCityIndex: null,
    selectedListSlot: null,
    map: {
      mode: "old",
      key: "",
      x: 57,
      y: 49,
      width: 383,
      height: 384,
      frameKey: null,
      frameX: null,
      frameY: null,
      facetMapId: null,
      facetLabel: null,
    },
    buttonNormalKey: "character-creation-city-button-normal",
    buttonPressedKey: "character-creation-city-button-pressed",
    buttonHoverKey: "character-creation-city-button-hover",
    entries: [],
    selectedCity: null,
  };
}

function characterCreationAppearanceOptions() {
  return characterCreationView.appearanceOptions || createEmptyCharacterCreationAppearanceOptions();
}

function characterCreationRaceOptions() {
  return characterCreationAppearanceOptions().raceOptions || [];
}

function bodyOptionFromGenderRace(genderRace) {
  const bodies = characterCreationAppearanceOptions().bodies || [];
  return (
    bodies.find((option) => option.genderRace === Number(genderRace)) ||
    bodies[0] || {
      id: "unknown",
      label: "Unknown",
      genderRace: Number(genderRace) || 0,
      race: "",
      gender: "",
      bodyGraphic: 0,
    }
  );
}

function characterCreationHairOptions(_body = selectedBodyOption()) {
  return characterCreationAppearanceOptions().hairStyles || [];
}

function characterCreationFacialOptions(_body = selectedBodyOption()) {
  return characterCreationAppearanceOptions().facialHairStyles || [];
}

function characterCreationClothingHuePalette(kind = "shirt") {
  const options = characterCreationAppearanceOptions();
  return kind === "pants" ? options.pantsHues || [] : options.shirtHues || [];
}

function characterCreationHuePalette(kind, _body = selectedBodyOption(), _selectedHue = null) {
  const options = characterCreationAppearanceOptions();
  if (kind === "skin") {
    return options.skinHues || [];
  }
  if (kind === "hair") {
    return options.hairHues || [];
  }
  if (kind === "facial") {
    return options.facialHairHues || [];
  }
  return characterCreationClothingHuePalette(kind);
}

function defaultCharacterAppearance(genderRace = 0) {
  const body = bodyOptionFromGenderRace(genderRace);
  const hairOptions = characterCreationHairOptions(body);
  const facialOptions = characterCreationFacialOptions(body);
  const skinPalette = characterCreationHuePalette("skin", body);
  const hairPalette = characterCreationHuePalette("hair", body);
  const hairStyleIndex = Math.min(1, hairOptions.length - 1);
  const facialHairStyleIndex = 0;
  return {
    hairStyleIndex,
    facialHairStyleIndex,
    skinHue: skinPalette[Math.min(1, skinPalette.length - 1)] ?? 0x03ea,
    hairStyle: hairOptions[hairStyleIndex]?.graphic ?? 0,
    hairHue: hairPalette[Math.min(1, hairPalette.length - 1)] ?? 0x044e,
    facialHairStyle: facialOptions[facialHairStyleIndex]?.graphic ?? 0,
    facialHairHue: hairPalette[Math.min(1, hairPalette.length - 1)] ?? 0x044e,
    shirtHue: characterCreationHuePalette("shirt", body)[0] ?? 0,
    pantsHue: characterCreationHuePalette("pants", body)[0] ?? 0,
  };
}

function characterCreationStyleIndexesFromGraphics(view = characterCreationView) {
  const body = bodyOptionFromGenderRace(view.genderRace);
  const hairOptions = characterCreationHairOptions(body);
  const facialOptions = characterCreationFacialOptions(body);
  const hairStyleIndex = Math.max(
    0,
    hairOptions.findIndex((option) => option.graphic === Number(view.hairStyle)),
  );
  const facialHairStyleIndex = Math.max(
    0,
    facialOptions.findIndex((option) => option.graphic === Number(view.facialHairStyle)),
  );
  return { hairStyleIndex, facialHairStyleIndex };
}

function characterCreationAppearanceForRuntime(overrides = {}) {
  const base = {
    ...characterCreationView,
    ...characterCreationStyleIndexesFromGraphics(characterCreationView),
    ...overrides,
  };
  const body = bodyOptionFromGenderRace(base.genderRace);
  const hairOptions = characterCreationHairOptions(body);
  const facialOptions = characterCreationFacialOptions(body);
  const hairIndex = clampInteger(
    Number.parseInt(String(base.hairStyleIndex), 10),
    0,
    Math.max(0, hairOptions.length - 1),
    Math.min(1, Math.max(0, hairOptions.length - 1)),
  );
  const facialIndex = clampInteger(
    Number.parseInt(String(base.facialHairStyleIndex), 10),
    0,
    Math.max(0, facialOptions.length - 1),
    0,
  );
  const next = {
    ...base,
    hairStyleIndex: hairIndex,
    facialHairStyleIndex: facialIndex,
    hairStyle: hairOptions[hairIndex]?.graphic ?? 0,
    facialHairStyle: facialOptions[facialIndex]?.graphic ?? 0,
  };

  for (const [field, kind] of [
    ["skinHue", "skin"],
    ["hairHue", "hair"],
    ["facialHairHue", "facial"],
    ["shirtHue", "shirt"],
    ["pantsHue", "pants"],
  ]) {
    const current = clampInteger(Number.parseInt(String(next[field]), 10), 0, 0xffff, 0);
    const palette = characterCreationHuePalette(kind, body, current);
    next[field] = palette.includes(current) ? current : (palette[0] ?? current);
  }

  return next;
}

function createDefaultCharacterCreationView() {
  const genderRace = 0;
  return {
    step: CHARACTER_CREATE_STEPS[0],
    name: "",
    genderRace,
    professionId: "",
    profession: 0,
    stats: [45, 10, 35],
    skillIds: ["", "", "", ""],
    skillValues: [30, 30, 30, 30],
    cityIndex: "",
    characterSlot: "",
    hairStyleIndex: 0,
    facialHairStyleIndex: 0,
    skinHue: 0,
    hairStyle: 0,
    hairHue: 0,
    facialHairStyle: 0,
    facialHairHue: 0,
    shirtHue: 0,
    pantsHue: 0,
    appearanceOptions: createEmptyCharacterCreationAppearanceOptions(),
    professionOptions: [],
    professionView: createEmptyCharacterCreationProfessionView(),
    tradeSkillOptions: [],
    tradeView: createEmptyCharacterCreationTradeView(),
    cityView: createEmptyCharacterCreationCityView(),
    paperdollPlan: createEmptyCharacterCreationPaperdollPlan(),
  };
}

function createDefaultLoginCommandState() {
  return {
    rememberAccount: false,
    autoLogin: false,
    selectedServerIndex: null,
    selectedCharacterSlot: null,
    selectedCharacterName: "",
    characterCreate: createDefaultCharacterCreationView(),
  };
}

function createEmptyLoginAudioRuntime() {
  return {
    mode: "pending",
    index: -1,
    filePath: "",
    fileName: "",
    source: "",
    loop: false,
    loaded: false,
    playing: false,
    blocked: false,
    accountScreenShown: false,
    enabled: true,
    volume: 0,
    error: "",
  };
}

function setLoginAudioRuntime(next = {}) {
  Object.assign(loginAudioRuntime, next);
  window.openUoLoginAudio = loginAudioRuntime;
  if (loginGumpRuntime?.assetFidelity) {
    loginGumpRuntime.assetFidelity.musicMode = loginAudioRuntime.mode;
  }
  if (document.body) {
    document.body.dataset.loginMusicMode = loginAudioRuntime.mode || "pending";
    document.body.dataset.loginMusicIndex = String(loginAudioRuntime.index ?? -1);
    document.body.dataset.loginMusicFile = loginAudioRuntime.filePath || "";
    document.body.dataset.loginMusicPlaying = loginAudioRuntime.playing ? "true" : "false";
    document.body.dataset.loginMusicAccountScreenShown = loginAudioRuntime.accountScreenShown ? "true" : "false";
    document.body.dataset.loginMusicVolume = String(loginAudioRuntime.volume ?? 0);
    document.body.dataset.loginMusicError = loginAudioRuntime.error || "";
  }
  return loginAudioRuntime;
}

function exposeLoginCommandState() {
  loginCommandState.characterCreate = {
    ...characterCreationView,
    stats: [...characterCreationView.stats],
    skillIds: [...characterCreationView.skillIds],
    skillValues: [...characterCreationView.skillValues],
    professionOptions: [...(characterCreationView.professionOptions || [])],
    professionView: characterCreationView.professionView || createEmptyCharacterCreationProfessionView(),
    tradeSkillOptions: [...(characterCreationView.tradeSkillOptions || [])],
    tradeView: characterCreationView.tradeView || createEmptyCharacterCreationTradeView(),
    cityView: characterCreationView.cityView || createEmptyCharacterCreationCityView(),
  };
  window.openUoLoginCommandState = { ...loginCommandState, ...loginMusicPreferences() };
  return window.openUoLoginCommandState;
}

function exposeCharacterCreationView() {
  const viewStep = characterCreationView.step || CHARACTER_CREATE_STEPS[characterCreationStep] || CHARACTER_CREATE_STEPS[0];
  if (loginGumpRuntime) {
    loginGumpRuntime.characterCreate = {
      ...characterCreationView,
      step: viewStep,
      stats: [...characterCreationView.stats],
      skillIds: [...characterCreationView.skillIds],
      skillValues: [...characterCreationView.skillValues],
      professionOptions: [...(characterCreationView.professionOptions || [])],
      professionView: characterCreationView.professionView || createEmptyCharacterCreationProfessionView(),
      tradeSkillOptions: [...(characterCreationView.tradeSkillOptions || [])],
      tradeView: characterCreationView.tradeView || createEmptyCharacterCreationTradeView(),
      cityView: characterCreationView.cityView || createEmptyCharacterCreationCityView(),
      skillPickerIndex: characterCreationSkillPickerIndex,
      skillPickerScroll: characterCreationSkillPickerScroll,
      openCombobox: characterCreationOpenCombobox,
      openColorPicker: characterCreationOpenColorPicker,
    };
  }
  window.openUoCharacterCreationView = characterCreationView;
  exposeLoginCommandState();
}

function runtimeIntegerOrMissing(value) {
  const parsed = Number.parseInt(String(value ?? ""), 10);
  return Number.isFinite(parsed) ? parsed : -1;
}

function applyCharacterCreationRuntimeView(view) {
  if (!view || typeof view !== "object") {
    return;
  }

  const stepIndex = CHARACTER_CREATE_STEPS.indexOf(view.step);
  if (stepIndex >= 0) {
    characterCreationStep = stepIndex;
  }

  characterCreationView = {
    ...characterCreationView,
    ...view,
    professionId: view.professionId || "",
    cityIndex: view.cityIndex === null || view.cityIndex === undefined ? "" : String(view.cityIndex),
    characterSlot: view.characterSlot === null || view.characterSlot === undefined ? "" : String(view.characterSlot),
    stats: Array.isArray(view.stats) ? [...view.stats] : [...characterCreationView.stats],
    skillIds: Array.isArray(view.skillIds) ? [...view.skillIds] : [...characterCreationView.skillIds],
    skillValues: Array.isArray(view.skillValues) ? [...view.skillValues] : [...characterCreationView.skillValues],
    appearanceOptions: view.appearanceOptions || characterCreationView.appearanceOptions,
    professionOptions: Array.isArray(view.professionOptions) ? [...view.professionOptions] : [...(characterCreationView.professionOptions || [])],
    professionView: view.professionView || characterCreationView.professionView || createEmptyCharacterCreationProfessionView(),
    tradeSkillOptions: Array.isArray(view.tradeSkillOptions) ? [...view.tradeSkillOptions] : [...(characterCreationView.tradeSkillOptions || [])],
    tradeView: view.tradeView || characterCreationView.tradeView || createEmptyCharacterCreationTradeView(),
    cityView: view.cityView || characterCreationView.cityView || createEmptyCharacterCreationCityView(),
    paperdollPlan: view.paperdollPlan || characterCreationView.paperdollPlan,
  };
  const openSkillSlot = characterCreationView.tradeView?.skillSlots?.find((slot) => slot?.pickerOpen === true);
  characterCreationSkillPickerIndex = Number.isInteger(openSkillSlot?.index) ? openSkillSlot.index : null;
  characterCreationView = {
    ...characterCreationView,
    ...characterCreationStyleIndexesFromGraphics(characterCreationView),
  };
  loginGumpRuntime.characterCreate = characterCreationView;
  void ensureCharacterCreationPaperdollPlanAssets(characterCreationView.paperdollPlan);

  if (view.textEntry && loginGumpRuntime) {
    loginGumpRuntime.focusedTextEntry = view.textEntry.focused
      ? "create-name"
      : loginGumpRuntime.focusedTextEntry === "create-name" ? "" : loginGumpRuntime.focusedTextEntry;
  }
}

function syncCharacterCreationViewFromRuntime(options = {}) {
  const view = readPreworldRuntimeView({ expose: false });
  if (!view?.characterCreation) {
    if (options.expose !== false) {
      exposeCharacterCreationView();
    }
    return false;
  }

  if (options.expose !== false) {
    exposeCharacterCreationView();
  }
  return true;
}

function firstEmptyCharacterSlotValue() {
  const slot = emptyCharacterSlots().sort((left, right) => left.slot - right.slot)[0];
  return slot ? String(slot.slot) : "";
}

function resetCharacterCreationView(options = {}) {
  characterCreationOpenCombobox = "";
  characterCreationOpenColorPicker = "";
  const characterSlot = firstEmptyCharacterSlotValue();
  const preservedName = options.preserveName ? characterCreationView.name || "" : "";
  const runtime = ensurePreworldRuntime();
  if (runtime?.reset_character_creation) {
    try {
      runtime.reset_character_creation(runtimeIntegerOrMissing(characterSlot), -1);
      if (preservedName) {
        runtime.set_character_creation_name?.(preservedName);
        runtime.collapse_character_creation_name_selection?.(preservedName.length);
      }
    } catch (error) {
      setText(elements.characterState, `Character runtime reset failed: ${errorMessage(error)}`);
    }
  }
  syncCharacterCreationViewFromRuntime();
}

function syncCharacterCreationRuntimeView() {
  return syncCharacterCreationViewFromRuntime();
}

function sanitizeCharacterCreationNameInput(value) {
  return String(value || "")
    .replace(/[^A-Za-z .'-]/g, "")
    .replace(/ {2,}/g, " ")
    .slice(0, 16);
}

function clampInteger(value, min, max, fallback) {
  if (Number.isNaN(value)) {
    return fallback;
  }
  return Math.min(Math.max(value, min), max);
}

function selectedBodyOption() {
  return bodyOptionFromGenderRace(characterCreationView.genderRace);
}

function normalizeCharacterCreationAppearance(options = {}) {
  if (options.reset) {
    return defaultCharacterAppearance(characterCreationView.genderRace);
  }
  return characterCreationAppearanceForRuntime();
}

function selectCharacterCreationStyle(kind, index) {
  const field = kind === "facial" ? "facialHairStyleIndex" : "hairStyleIndex";
  const options = kind === "facial" ? characterCreationFacialOptions() : characterCreationHairOptions();
  if (options.length === 0) {
    return;
  }
  const appearance = characterCreationAppearanceForRuntime({
    [field]: clampInteger(Number.parseInt(String(index), 10), 0, options.length - 1, 0),
  });
  characterCreationOpenCombobox = "";
  characterCreationOpenColorPicker = "";
  setCharacterCreationAppearanceInRuntime(appearance);
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function toggleCharacterCreationCombobox(kind) {
  characterCreationOpenCombobox = characterCreationOpenCombobox === kind ? "" : kind;
  characterCreationOpenColorPicker = "";
  syncCharacterCreationRuntimeView();
}

function characterCreationHueField(kind) {
  if (kind === "skin") {
    return "skinHue";
  }
  if (kind === "hair") {
    return "hairHue";
  }
  if (kind === "facial") {
    return "facialHairHue";
  }
  if (kind === "shirt") {
    return "shirtHue";
  }
  return "pantsHue";
}

function setCharacterCreationHue(kind, hue) {
  const field = characterCreationHueField(kind);
  const nextHue = clampInteger(Number.parseInt(String(hue), 10), 0, 0xffff, 0);
  const palette = characterCreationHuePalette(kind, selectedBodyOption(), nextHue);
  if (!palette.includes(nextHue)) {
    return;
  }
  characterCreationOpenColorPicker = "";
  setCharacterCreationAppearanceInRuntime(characterCreationAppearanceForRuntime({ [field]: nextHue }));
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function toggleCharacterCreationColorPicker(kind) {
  characterCreationOpenColorPicker = characterCreationOpenColorPicker === kind ? "" : kind;
  characterCreationOpenCombobox = "";
  syncCharacterCreationRuntimeView();
}

function cycleCharacterCreationHue(kind, direction = 1) {
  const field =
    kind === "skin"
      ? "skinHue"
      : kind === "hair"
        ? "hairHue"
        : kind === "facial"
          ? "facialHairHue"
          : kind === "shirt"
            ? "shirtHue"
            : "pantsHue";
  const current = clampInteger(Number.parseInt(String(characterCreationView[field]), 10), 0, 0xffff, 0);
  const palette = characterCreationHuePalette(kind, selectedBodyOption(), current);
  if (palette.length <= 1) {
    return;
  }
  const currentIndex = Math.max(0, palette.indexOf(current));
  characterCreationOpenColorPicker = "";
  setCharacterCreationAppearanceInRuntime(
    characterCreationAppearanceForRuntime({
      [field]: palette[(currentIndex + direction + palette.length) % palette.length],
    }),
  );
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function characterCreationHuePreviewColor(hue) {
  try {
    const color = ensurePreworldRuntime()?.cached_official_hue_swatch_rgba?.(Number(hue));
    return Number.isInteger(color) ? `#${(color >>> 8).toString(16).padStart(6, "0")}` : null;
  } catch {
    return null;
  }
}

function setCharacterCreationAppearanceInRuntime(appearance) {
  const runtime = ensurePreworldRuntime();
  if (!runtime?.set_character_creation_appearance) {
    setText(elements.characterState, "WASM character runtime not ready");
    return false;
  }
  try {
    runtime.set_character_creation_appearance(
      runtimeIntegerOrMissing(appearance.skinHue),
      runtimeIntegerOrMissing(appearance.hairStyle),
      runtimeIntegerOrMissing(appearance.hairHue),
      runtimeIntegerOrMissing(appearance.facialHairStyle),
      runtimeIntegerOrMissing(appearance.facialHairHue),
      runtimeIntegerOrMissing(appearance.shirtHue),
      runtimeIntegerOrMissing(appearance.pantsHue),
    );
    syncCharacterCreationViewFromRuntime();
    return true;
  } catch (error) {
    setText(elements.characterState, `Character appearance update failed: ${errorMessage(error)}`);
    return false;
  }
}

function updateCharacterCreationRuntime(mutator, failureLabel = "Character runtime update failed") {
  const runtime = ensurePreworldRuntime();
  if (!runtime) {
    setText(elements.characterState, "WASM character runtime not ready");
    return false;
  }
  try {
    mutator(runtime);
    syncCharacterCreationViewFromRuntime();
    return true;
  } catch (error) {
    setText(elements.characterState, `${failureLabel}: ${errorMessage(error)}`);
    return false;
  }
}

function selectedProfessionTemplate() {
  return characterCreationProfessionOptions({ visibleOnly: false }).find((profession) => profession.id === characterCreationView.professionId) || null;
}

function selectedStartingCity() {
  return characterCreationView.cityView?.selectedCity || null;
}

function characterCreationProfessionOptions(options = {}) {
  const professions = Array.isArray(characterCreationView.professionOptions) ? characterCreationView.professionOptions : [];
  return options.visibleOnly === false ? professions : professions.filter((profession) => profession?.visible !== false);
}

function characterCreationProfessionEntries(options = {}) {
  const entries = Array.isArray(characterCreationView.professionView?.entries)
    ? characterCreationView.professionView.entries
    : [];
  return options.visibleOnly === false ? entries : entries.filter((entry) => entry?.visible !== false);
}

function characterCreationTradeSkillOptions(options = {}) {
  const skills = Array.isArray(characterCreationView.tradeSkillOptions) ? characterCreationView.tradeSkillOptions : [];
  return options.visibleOnly === false ? skills : skills.filter((skill) => skill?.visible !== false);
}

function characterCreationTradeSkillSlots() {
  return Array.isArray(characterCreationView.tradeView?.skillSlots)
    ? characterCreationView.tradeView.skillSlots
    : [];
}

function characterCreationTradeSkillSlot(index) {
  return characterCreationTradeSkillSlots().find((slot) => slot?.index === index) || null;
}

function characterCreationTradeSkillOptionsForSlot(index, options = {}) {
  const slot = characterCreationTradeSkillSlot(index);
  const skills = Array.isArray(slot?.options) ? slot.options : characterCreationTradeSkillOptions({ visibleOnly: false });
  return options.visibleOnly === false ? skills : skills.filter((skill) => skill?.visible !== false);
}

function skillOptionById(skillId) {
  const numericId = normalizeNullableNumber(skillId);
  if (numericId === null) {
    return null;
  }
  const option = characterCreationTradeSkillOptions({ visibleOnly: false }).find((skill) => skill.id === numericId);
  return option ? { ...option, name: option.label || option.stableName || `Skill ${numericId}` } : { id: numericId, name: `Skill ${numericId}` };
}

function applyCharacterCreationProfession(professionId) {
  if (!preworldRuntime?.official_profession_catalog_ready()) return;
  characterCreationSkillPickerIndex = null;
  characterCreationSkillPickerScroll = 0;
  updateCharacterCreationRuntime((runtime) => {
    runtime.choose_character_creation_profession?.(professionId);
  }, "Character profession update failed");
  updateCharacterCreationStep();
}

function openCharacterCreationProfessionCategory(categoryId) {
  if (!preworldRuntime?.official_profession_catalog_ready()) return;
  updateCharacterCreationRuntime((runtime) => {
    runtime.open_character_creation_profession_category?.(String(categoryId));
  }, "Character profession category update failed");
  updateCharacterCreationStep();
}

function setCharacterCreateRace(raceId) {
  characterCreationOpenCombobox = "";
  characterCreationOpenColorPicker = "";
  updateCharacterCreationRuntime((runtime) => {
    runtime.select_character_creation_race?.(String(raceId));
  }, "Character race update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function setCharacterCreateGender(genderId) {
  characterCreationOpenCombobox = "";
  characterCreationOpenColorPicker = "";
  updateCharacterCreationRuntime((runtime) => {
    runtime.select_character_creation_gender?.(String(genderId));
  }, "Character gender update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function setCharacterCreateSkill(index, skillId) {
  if (index < 0 || index >= characterCreationView.skillIds.length) {
    return;
  }
  const nextId = normalizeNullableNumber(skillId);
  if (nextId === null) {
    return;
  }
  updateCharacterCreationRuntime((runtime) => {
    runtime.set_character_creation_skill?.(index, nextId, runtimeIntegerOrMissing(characterCreationView.skillValues[index] ?? 0));
  }, "Character skill update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function openCharacterCreationSkillPicker(index) {
  if (index < 0 || index >= characterCreationView.skillIds.length) {
    return;
  }
  const options = characterCreationTradeSkillOptionsForSlot(index);
  const currentIndex = options.findIndex((skill) => skill.id === normalizeNullableNumber(characterCreationView.skillIds[index]));
  characterCreationSkillPickerScroll = Math.max(0, currentIndex - 5);
  updateCharacterCreationRuntime((runtime) => {
    runtime.open_character_creation_skill_picker?.(index);
  }, "Character skill picker update failed");
  renderLoginGumpRuntime();
}

function chooseCharacterCreationSkill(index, skillId) {
  if (index < 0 || index >= characterCreationView.skillIds.length) {
    return;
  }
  const nextId = Number(skillId);
  characterCreationSkillPickerScroll = 0;
  updateCharacterCreationRuntime((runtime) => {
    runtime.choose_character_creation_skill?.(index, nextId);
  }, "Character skill update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function adjustCharacterCreationSkillPickerScroll(delta) {
  const visibleRows = 13;
  const maxScroll = Math.max(0, characterCreationTradeSkillOptionsForSlot(characterCreationSkillPickerIndex ?? -1).length - visibleRows);
  characterCreationSkillPickerScroll = clampInteger(characterCreationSkillPickerScroll + Number(delta || 0), 0, maxScroll, 0);
  renderLoginGumpRuntime();
}

function adjustCharacterCreateStat(field, delta) {
  const index = field === "strength" ? 0 : field === "dexterity" ? 1 : 2;
  updateCharacterCreationRuntime((runtime) => {
    runtime.adjust_character_creation_stat?.(index, Number(delta || 0));
  }, "Character stat update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function adjustCharacterCreateSkillValue(index, delta) {
  if (index < 0 || index >= characterCreationView.skillValues.length) {
    return;
  }
  updateCharacterCreationRuntime((runtime) => {
    runtime.adjust_character_creation_skill_value?.(index, Number(delta || 0));
  }, "Character skill value update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function sliderValueFromPointer(event, control) {
  const point = loginGumpLogicalPointFromEvent(event);
  if (!point) {
    return control.min;
  }

  const trackX = Number(control.trackX ?? control.x);
  const trackWidth = Math.max(1, Number(control.trackWidth ?? control.width));
  const ratio = Math.min(Math.max((point.x - trackX) / trackWidth, 0), 1);
  return clampInteger(Math.round(control.min + ratio * (control.max - control.min)), control.min, control.max, control.min);
}

function setCharacterCreateStatFromPointer(event, control) {
  const index = control.field === "strength" ? 0 : control.field === "dexterity" ? 1 : 2;
  const value = sliderValueFromPointer(event, control);
  updateCharacterCreationRuntime((runtime) => {
    runtime.set_character_creation_stat?.(index, value);
  }, "Character stat update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function setCharacterCreateSkillValueFromPointer(event, control) {
  if (control.index < 0 || control.index >= characterCreationView.skillValues.length) {
    return;
  }

  const value = sliderValueFromPointer(event, control);
  updateCharacterCreationRuntime((runtime) => {
    runtime.set_character_creation_skill_value?.(control.index, value);
  }, "Character skill value update failed");
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function loginGumpRuntimeActive() {
  if (!LOGIN_GUMP_CANVAS_SCREENS.has(loginScreen)) {
    return false;
  }

  if (loginScreen === LOGIN_SCREENS.LOADING || loginScreen === LOGIN_SCREENS.PREWORLD) {
    return loginFlowStep !== LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP && loginFlowStep !== LOGIN_FLOW_STEPS.SHARD_LAUNCHER;
  }

  return true;
}

function updateLoginGumpRuntime() {
  loginGumpRuntime.active = loginGumpRuntimeActive();
  loginGumpRuntime.screen = loginGumpRuntime.active ? loginScreen : "";
  window.openUoLoginGumpRuntime = loginGumpRuntime;

  if (loginGumpRuntime.active) {
    document.body.dataset.loginRuntime = "canvas";
    renderLoginGumpRuntime();
    return;
  }

  delete document.body.dataset.loginRuntime;
  loginGumpRuntime.controls = [];
  loginGumpRuntime.hoveredControlId = "";
  loginGumpRuntime.pressedControlId = "";
  loginGumpRuntime.pendingImageKeys = [];
  updateLoginRuntimeCursor();
  window.openUoLoginGumpRuntime = loginGumpRuntime;
}

async function prepareLoginGumpRuntimeImages(gumps) {
  loginGumpImageCache = new Map();
  loginResizePicSurfaceCache = new Map();
  const decodeTasks = [];
  for (const gump of gumps) {
    if (!gump?.key || !gump.dataUrl) {
      continue;
    }

    const image = new Image();
    const record = {
      key: gump.key,
      id: gump.id,
      source: gump.source,
      width: gump.width,
      height: gump.height,
      sampleCenter: "",
      ready: false,
      failed: false,
      image,
    };
    const decodeTask = new Promise((resolve) => {
      image.addEventListener(
        "load",
        () => {
          const decode = typeof image.decode === "function" ? image.decode().catch(() => undefined) : Promise.resolve();
          decode.then(() => {
            markLoginGumpImageReady(record);
            resolve(record);
          });
        },
        { once: true },
      );
      image.addEventListener(
        "error",
        () => {
          record.ready = false;
          record.failed = true;
          updateLoginGumpAssetFidelity();
          renderLoginGumpRuntime();
          resolve(record);
        },
        { once: true },
      );
    });
    image.src = gump.dataUrl;
    loginGumpImageCache.set(gump.key, record);
    decodeTasks.push(decodeTask);
  }

  loginGumpRuntime.imageKeys = Array.from(loginGumpImageCache.keys());
  loginGumpRuntime.imagesReady = Array.from(loginGumpImageCache.values()).filter((candidate) => candidate.ready)
    .length;
  updateLoginGumpAssetFidelity();
  window.openUoLoginGumpRuntime = loginGumpRuntime;
  await Promise.all(decodeTasks);
  updateLoginGumpAssetFidelity();
  renderLoginGumpRuntime();
  window.openUoLoginGumpRuntime = loginGumpRuntime;
  return true;
}

async function prepareCharacterCreationPaperdollGumpImages(gumps) {
  const decodeTasks = [];

  for (const gump of gumps) {
    if (!gump?.key || !gump.dataUrl) {
      continue;
    }

    const image = new Image();
    const record = {
      key: gump.key,
      id: gump.id,
      source: gump.source,
      race: gump.race,
      gender: gump.gender,
      width: gump.width,
      height: gump.height,
      ready: false,
      failed: false,
      pixels: gump.pixels ? new Uint8ClampedArray(gump.pixels) : null,
      huedImages: new Map(),
      image,
    };
    const decodeTask = new Promise((resolve) => {
      image.addEventListener(
        "load",
        () => {
          const decode = typeof image.decode === "function" ? image.decode().catch(() => undefined) : Promise.resolve();
          decode.then(() => {
            record.ready = true;
            record.failed = false;
            resolve(record);
          });
        },
        { once: true },
      );
      image.addEventListener(
        "error",
        () => {
          record.ready = false;
          record.failed = true;
          resolve(record);
        },
        { once: true },
      );
    });
    image.src = gump.dataUrl;
    characterCreationPaperdollGumpCache.set(gump.key, record);
    decodeTasks.push(decodeTask);
  }

  await Promise.all(decodeTasks);
  renderLoginGumpRuntime();
  return true;
}

function markLoginGumpImageReady(record) {
  record.ready = true;
  record.failed = false;
  record.sampleCenter = sampleDecodedImageCenter(record.image);
  loginGumpRuntime.imagesReady = Array.from(loginGumpImageCache.values()).filter((candidate) => candidate.ready)
    .length;
  updateLoginGumpAssetFidelity();
}

function sampleDecodedImageCenter(image) {
  try {
    const canvas = document.createElement("canvas");
    canvas.width = 1;
    canvas.height = 1;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    if (!context) {
      return "";
    }

    context.drawImage(
      image,
      Math.max(0, Math.floor(image.width / 2)),
      Math.max(0, Math.floor(image.height / 2)),
      1,
      1,
      0,
      0,
      1,
      1,
    );
    return Array.from(context.getImageData(0, 0, 1, 1).data).join(",");
  } catch (_error) {
    return "";
  }
}

function updateLoginGumpAssetFidelity() {
  const missingAccountLoginKeys = missingLoginGumpKeys([
    "modern-background-tile",
    "modern-flag",
    "modern-login-background",
    ...ACCOUNT_LOGIN_RESIZEPIC_KEYS,
    "classic-checkbox-off",
    "classic-checkbox-on",
    ...ACCOUNT_LOGIN_BUTTON_KEYS,
    ...ACCOUNT_LOGIN_SLIDER_KEYS,
  ]);
  loginGumpRuntime.assetFidelity.buttonMode = hasAccountLoginButtonGumps() ? "official-gump" : "fallback";
  loginGumpRuntime.assetFidelity.textInputMode = hasOfficialAccountTextInput() ? "official-resizepic" : "fallback";
  loginGumpRuntime.assetFidelity.sliderMode = hasMetalSliderGumps() ? "official-gump" : "fallback";
  loginGumpRuntime.assetFidelity.fontMode = loginFontState.ready
    ? loginFontState.hueReady
      ? "official-fonts-hues-mul"
      : "official-fonts-mul"
    : "browser-fallback";
  loginGumpRuntime.assetFidelity.caretMode = loginFontState.ready ? "official-underscore-glyph" : "underscore-glyph-fallback";
  loginGumpRuntime.assetFidelity.samplerMode = "point-clamp";
  loginGumpRuntime.assetFidelity.musicMode = loginAudioRuntime.mode;
  loginGumpRuntime.assetFidelity.missingAccountLoginKeys = missingAccountLoginKeys;
  loginGumpRuntime.assetFidelity.missingLoadingGumpKeys = missingLoginGumpKeys([
    ...(productSceneCriticalAssetPlan("loading")?.gumpKeys || []),
  ]);
  loginGumpRuntime.assetFidelity.missingCreditsGumpKeys = missingLoginGumpKeys(CREDITS_GUMP_KEYS);
  loginGumpRuntime.assetFidelity.missingServerSelectionKeys = missingLoginGumpKeys([
    ...loginBackgroundImageKeys(),
    ...SERVER_SELECTION_RESIZEPIC_KEYS,
    "server-world-picture",
    ...SERVER_SELECTION_BUTTON_KEYS,
  ]);
  loginGumpRuntime.assetFidelity.missingCharacterSelectionKeys = missingLoginGumpKeys([
    ...loginBackgroundImageKeys(),
    ...CHARACTER_SELECTION_RESIZEPIC_KEYS,
    ...CHARACTER_SELECTION_BUTTON_KEYS,
  ]);
  loginGumpRuntime.assetFidelity.missingCharacterCreationKeys = missingLoginGumpKeys([
    ...loginBackgroundImageKeys(),
    ...CHARACTER_CREATION_APPEARANCE_KEYS,
    ...CHARACTER_CREATION_PROFESSION_KEYS,
    ...creationCityCriticalKeys(characterCreationView),
  ]);
  if (characterCreationView?.step !== "appearance" && !preworldRuntime?.official_profession_catalog_ready()) {
    loginGumpRuntime.assetFidelity.missingCharacterCreationKeys.push("Prof.txt");
  }
  if (characterCreationView?.step === "profession" && (!cityTextHost.getState().ready
    || characterCreationProfessionEntries().some(entry => !entry.descriptionSource?.resolved))) {
    loginGumpRuntime.assetFidelity.missingCharacterCreationKeys.push("official-profession-descriptions");
  }
  if (characterCreationView?.step === "city" && !cityTextHost.getState().ready) {
    loginGumpRuntime.assetFidelity.missingCharacterCreationKeys.push("official-city-unicode-fonts");
  }
  loginGumpRuntime.assetFidelity.accountLoginImageSizes = loginGumpImageSizes([
    "modern-login-background",
    ...ACCOUNT_LOGIN_RESIZEPIC_KEYS,
    ...ACCOUNT_LOGIN_BUTTON_KEYS,
  ]);
  if (document.body) {
    document.body.dataset.loginButtonMode = loginGumpRuntime.assetFidelity.buttonMode;
    document.body.dataset.loginTextInputMode = loginGumpRuntime.assetFidelity.textInputMode;
    document.body.dataset.loginFontMode = loginGumpRuntime.assetFidelity.fontMode;
    document.body.dataset.loginCaretMode = loginGumpRuntime.assetFidelity.caretMode;
    document.body.dataset.loginSamplerMode = loginGumpRuntime.assetFidelity.samplerMode;
    document.body.dataset.loginHoveredControl = loginGumpRuntime.hoveredControlId || "none";
    document.body.dataset.loginPressedControl = loginGumpRuntime.pressedControlId || "none";
    document.body.dataset.loginFocusedTextEntry = loginGumpRuntime.focusedTextEntry || "none";
    if (loginGumpRuntime.focusedTextEntry) {
      const focusedState = loginTextEntryRuntimeState(loginGumpRuntime.focusedTextEntry);
      const focusedRange = loginTextEntrySelectionRange(loginGumpRuntime.focusedTextEntry);
      document.body.dataset.loginTextCaret = String(focusedState.caret);
      document.body.dataset.loginTextSelection = focusedRange.active
        ? `${focusedRange.start}-${focusedRange.end}`
        : "none";
      document.body.dataset.loginTextSelectionAnchor = String(focusedState.selectionAnchor ?? focusedState.caret);
      document.body.dataset.loginTextDragging = loginGumpRuntime.textEntryDrag?.active ? "true" : "false";
    } else {
      document.body.dataset.loginTextCaret = "none";
      document.body.dataset.loginTextSelection = "none";
      document.body.dataset.loginTextSelectionAnchor = "none";
      document.body.dataset.loginTextDragging = "false";
    }
    document.body.dataset.loginMissingAccountKeys = missingAccountLoginKeys.length > 0 ? missingAccountLoginKeys.join(",") : "none";
    document.body.dataset.loginMissingLoadingKeys =
      loginGumpRuntime.assetFidelity.missingLoadingGumpKeys.length > 0
        ? loginGumpRuntime.assetFidelity.missingLoadingGumpKeys.join(",")
        : "none";
    document.body.dataset.loginMissingCreditsKeys =
      loginGumpRuntime.assetFidelity.missingCreditsGumpKeys.length > 0
        ? loginGumpRuntime.assetFidelity.missingCreditsGumpKeys.join(",")
        : "none";
    document.body.dataset.loginMissingServerKeys =
      loginGumpRuntime.assetFidelity.missingServerSelectionKeys.length > 0
        ? loginGumpRuntime.assetFidelity.missingServerSelectionKeys.join(",")
        : "none";
    document.body.dataset.loginMissingCharacterKeys =
      loginGumpRuntime.assetFidelity.missingCharacterSelectionKeys.length > 0
        ? loginGumpRuntime.assetFidelity.missingCharacterSelectionKeys.join(",")
        : "none";
    document.body.dataset.loginMissingCharacterCreateKeys =
      loginGumpRuntime.assetFidelity.missingCharacterCreationKeys.length > 0
        ? loginGumpRuntime.assetFidelity.missingCharacterCreationKeys.join(",")
        : "none";
  }
}

function loginGumpImage(key) {
  const record = loginGumpImageCache.get(key) || loginGumpImageCache.get(LOADING_GUMP_IMAGE_ALIASES[key]);
  return record?.ready ? record.image : null;
}

function hasLoginGumpImages(keys) {
  return keys.every((key) => Boolean(loginGumpImage(key)));
}

function loginGumpResizePicKeys(key) {
  return [
    key,
    `${key}-part-1`,
    `${key}-part-2`,
    `${key}-part-3`,
    `${key}-part-4`,
    `${key}-part-5`,
    `${key}-part-6`,
    `${key}-part-7`,
    `${key}-part-8`,
  ];
}

function isLoginGumpResizePicKey(key) {
  return (
    key === "classic-text-input" ||
    key === "server-scroll-panel" ||
    key === "character-selection-panel" ||
    key === "loading-background"
  );
}

function missingLoginGumpKeys(keys) {
  return keys.filter((key) => !loginGumpImage(key));
}

function pendingLoginGumpKeys(keys) {
  return keys.filter((key) => {
    const record = loginGumpImageCache.get(key);
    return Boolean(record && !record.ready && !record.failed);
  });
}

function unavailableLoginGumpKeys(keys) {
  return keys.filter((key) => !loginGumpImage(key));
}

function parseUoClientVersion(value) {
  return String(value || "0.0.0.0")
    .split(".")
    .map((part) => Number.parseInt(part, 10) || 0)
    .slice(0, 4);
}

function parseNumericUoClientVersionParts(value) {
  const text = String(value || "")
    .replaceAll(",", ".")
    .replace(/\s+/g, "")
    .toLowerCase();
  const rawParts = text.split(".");
  const validPartCount = rawParts.length >= 3 && rawParts.length <= 4;
  const parts = [0, 0, 0, 0];
  let valid = validPartCount;

  for (let index = 0; index < parts.length; index += 1) {
    const rawPart = rawParts[index] ?? "0";
    if (!/^\d+$/.test(rawPart)) {
      valid = false;
      continue;
    }

    const part = Number.parseInt(rawPart, 10);
    if (!Number.isSafeInteger(part) || part < 0 || part > 255) {
      valid = false;
      continue;
    }

    parts[index] = part;
  }

  return {
    valid,
    parts,
    normalized: valid ? `${parts[0]}.${parts[1]}.${parts[2]}.${parts[3]}` : "",
  };
}

function compareUoClientVersion(left, right) {
  for (let index = 0; index < 4; index += 1) {
    const leftPart = left[index] || 0;
    const rightPart = right[index] || 0;
    if (leftPart !== rightPart) {
      return leftPart - rightPart;
    }
  }

  return 0;
}

function shouldUseModernLoginBackground() {
  const clientVersion = parseUoClientVersion(currentUoClientVersion());
  return compareUoClientVersion(clientVersion, MODERN_LOGIN_BACKGROUND_MIN_VERSION) >= 0;
}

function shouldUsePostHighSeasMultiFormat() {
  const clientVersion = parseUoClientVersion(currentUoClientVersion());
  return compareUoClientVersion(clientVersion, POST_HIGH_SEAS_MULTI_MIN_VERSION) >= 0;
}

function loginBackgroundImageKeys() {
  return shouldUseModernLoginBackground() ? MODERN_LOGIN_BACKGROUND_KEYS : CLASSIC_LOGIN_BACKGROUND_KEYS;
}

function loginGumpCriticalImageKeys(screen) {
  if (screen === LOGIN_SCREENS.ACCOUNT) {
    return [
      ...MODERN_LOGIN_BACKGROUND_KEYS,
      "modern-login-background",
      ...ACCOUNT_LOGIN_RESIZEPIC_KEYS,
      ...ACCOUNT_LOGIN_BUTTON_KEYS,
      ...ACCOUNT_LOGIN_SLIDER_KEYS,
      "classic-checkbox-off",
      "classic-checkbox-on",
    ];
  }

  if (screen === LOGIN_SCREENS.LOADING || screen === LOGIN_SCREENS.POPUP || screen === LOGIN_SCREENS.PREWORLD) {
    return [...(productSceneCriticalAssetPlan("loading")?.gumpKeys || [])];
  }

  if (screen === LOGIN_SCREENS.SERVER_SELECT) {
    return [
      ...loginBackgroundImageKeys(),
      ...SERVER_SELECTION_RESIZEPIC_KEYS,
      "server-world-picture",
      ...SERVER_SELECTION_BUTTON_KEYS,
    ];
  }

  if (screen === LOGIN_SCREENS.CHARACTER_SELECT) {
    return [...loginBackgroundImageKeys(), ...CHARACTER_SELECTION_RESIZEPIC_KEYS, ...CHARACTER_SELECTION_BUTTON_KEYS];
  }

  if (screen === LOGIN_SCREENS.CHARACTER_CREATE) {
    return [
      ...loginBackgroundImageKeys(),
      ...CHARACTER_CREATION_APPEARANCE_KEYS,
      ...CHARACTER_CREATION_PROFESSION_KEYS,
      ...creationCityCriticalKeys(characterCreationView),
      ...LOGIN_ARROW_BUTTON_KEYS,
    ];
  }

  if (screen === LOGIN_SCREENS.CREDITS) {
    return [...CREDITS_GUMP_KEYS];
  }

  return [];
}

function pendingLoginGumpScreenImageKeys(screen) {
  return pendingLoginGumpKeys(loginGumpCriticalImageKeys(screen));
}

function loginGumpImageSizes(keys) {
  const sizes = {};
  keys.forEach((key) => {
    const image = loginGumpImage(key);
    if (image) {
      sizes[key] = `${image.width}x${image.height}`;
    }
  });
  return sizes;
}

function hasOfficialAccountTextInput() {
  return hasLoginGumpImages(ACCOUNT_LOGIN_RESIZEPIC_KEYS);
}

function hasAccountLoginButtonGumps() {
  return hasLoginGumpImages(ACCOUNT_LOGIN_BUTTON_KEYS);
}

function hasMetalSliderGumps() {
  return hasLoginGumpImages(ACCOUNT_LOGIN_SLIDER_KEYS);
}

function renderLoginGumpRuntime() {
  if (loginScreen !== LOGIN_SCREENS.CHARACTER_CREATE || characterCreationView?.step !== "profession") {
    professionTooltipHost.clear();
  }
  if (!loginGumpRuntimeActive()) {
    return false;
  }

  const canvas = elements.canvas;
  const context = canvas?.getContext("2d");
  if (!canvas || !context) {
    return false;
  }

  resizeCanvas(canvas);
  const width = canvas.width;
  const height = canvas.height;
  const rect = canvas.getBoundingClientRect();
  const dpr = rect.width > 0 ? width / rect.width : window.devicePixelRatio || 1;
  const cssScale = Math.max(
    0.2,
    Math.min(rect.width / LOGIN_GUMP_STAGE_WIDTH, rect.height / LOGIN_GUMP_STAGE_HEIGHT),
  );
  const scale = cssScale * dpr;
  const stageWidth = LOGIN_GUMP_STAGE_WIDTH * scale;
  const stageHeight = LOGIN_GUMP_STAGE_HEIGHT * scale;
  const stageX = Math.round((width - stageWidth) / 2);
  const stageY = Math.round((height - stageHeight) / 2);

  loginGumpRuntime.stageRect = {
    x: stageX,
    y: stageY,
    width: stageWidth,
    height: stageHeight,
    scale,
  };
  loginGumpRuntime.screen = loginScreen;
  updateLoginGumpAssetFidelity();
  loginGumpRuntime.controls = [];
  loginGumpRuntime.lastRenderAt = performance.now();

  const productCriticalState = loginScreen === LOGIN_SCREENS.ACCOUNT
    ? accountLoginCriticalAssetState()
    : loginScreen === LOGIN_SCREENS.LOADING || loginScreen === LOGIN_SCREENS.PREWORLD
      ? loadingCriticalAssetState()
      : null;
  const productPresentationReady = loginScreen === LOGIN_SCREENS.ACCOUNT
    ? productCriticalState?.ready
      && accountLoginManagedReadinessReady()
    : productCriticalState?.ready !== false
      && currentProductLoadingPresentation()?.retryAllowed !== true;
  if (productCriticalState && !productPresentationReady) {
    const loading = currentProductLoadingPresentation();
    loginGumpRuntime.pendingImageKeys = [
      ...(productCriticalState.pending || []),
      ...(productCriticalState.missing || []),
      ...(productCriticalState.failed || []),
    ];
    loginGumpRuntime.controls = [];
    drawProductSceneCanvasDiagnostic(
      context,
      width,
      height,
      loading?.publicLabel || (loginScreen === LOGIN_SCREENS.ACCOUNT ? "Preparing Login" : "Loading"),
      loading?.publicDetail || "Preparing the game interface...",
      loading,
    );
    installProductLoadingRecoveryControls(loading);
    document.body.dataset.loginCriticalReady = "false";
    updateLoginRuntimeCursor();
    window.openUoLoginGumpRuntime = loginGumpRuntime;
    return true;
  }
  document.body.dataset.loginCriticalReady = characterCreationCityAssetsReady() ? "true" : "false";

  const pendingImageKeys = pendingLoginGumpScreenImageKeys(loginScreen);
  if (pendingImageKeys.length > 0) {
    loginGumpRuntime.pendingImageKeys = pendingImageKeys;
    updateLoginRuntimeCursor();
    window.openUoLoginGumpRuntime = loginGumpRuntime;
    return false;
  }

  loginGumpRuntime.pendingImageKeys = [];

  const stageContext = ensureLoginGumpStageContext();
  if (!stageContext) {
    return false;
  }

  stageContext.setTransform(1, 0, 0, 1, 0, 0);
  stageContext.clearRect(0, 0, LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT);
  stageContext.imageSmoothingEnabled = false;
  drawLoginGumpStage(stageContext);

  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, width, height);
  context.imageSmoothingEnabled = false;
  context.drawImage(
    loginGumpStageCanvas,
    0,
    0,
    LOGIN_GUMP_STAGE_WIDTH,
    LOGIN_GUMP_STAGE_HEIGHT,
    stageX,
    stageY,
    stageWidth,
    stageHeight,
  );

  updateLoginRuntimeCursor();
  window.openUoLoginGumpRuntime = loginGumpRuntime;
  return true;
}

function renderAccountTextEntriesOnly() {
  if (loginScreen !== LOGIN_SCREENS.ACCOUNT
    || !loginGumpRuntimeActive()
    || !loginGumpStageContext
    || !loginGumpStageCanvas
    || !loginGumpRuntime.stageRect
    || !elements.canvas) {
    return false;
  }
  const context = elements.canvas.getContext("2d");
  if (!context) return false;
  const spec = LOGIN_GUMP_LAYOUT_SPECS.accountLogin;
  const entries = [
    { id: "account", field: spec.accountField, text: spec.accountText, password: false },
    { id: "password", field: spec.passwordField, text: spec.passwordText, password: true },
  ];
  const controlCount = loginGumpRuntime.controls.length;
  for (const entry of entries) {
    drawResizePic(
      loginGumpStageContext,
      "classic-text-input",
      entry.field.x,
      entry.field.y,
      entry.field.width,
      entry.field.height,
    );
    drawTextEntry(loginGumpStageContext, {
      id: entry.id,
      x: entry.text.x,
      y: entry.text.y,
      width: entry.text.width,
      height: entry.text.height,
      password: entry.password,
    });
    loginGumpRuntime.controls.length = controlCount;
    const stage = loginGumpRuntime.stageRect;
    context.imageSmoothingEnabled = false;
    context.drawImage(
      loginGumpStageCanvas,
      entry.field.x,
      entry.field.y,
      entry.field.width,
      entry.field.height,
      Math.round(stage.x + entry.field.x * stage.scale),
      Math.round(stage.y + entry.field.y * stage.scale),
      Math.ceil(entry.field.width * stage.scale),
      Math.ceil(entry.field.height * stage.scale),
    );
  }
  loginGumpRuntime.lastRenderAt = performance.now();
  window.openUoLoginGumpRuntime = loginGumpRuntime;
  return true;
}

function renderLoginTextEntryUpdate() {
  if (!renderAccountTextEntriesOnly()) renderLoginGumpRuntime();
}

function ensureLoginGumpStageContext() {
  if (!loginGumpStageCanvas) {
    loginGumpStageCanvas = document.createElement("canvas");
    loginGumpStageCanvas.width = LOGIN_GUMP_STAGE_WIDTH;
    loginGumpStageCanvas.height = LOGIN_GUMP_STAGE_HEIGHT;
    loginGumpStageContext = loginGumpStageCanvas.getContext("2d", { alpha: true });
  }

  return loginGumpStageContext;
}

function drawLoginGumpStage(context) {
  drawLoginBackground(context);

  if (loginScreen === LOGIN_SCREENS.ACCOUNT) {
    drawAccountLoginGump(context);
  } else if (loginScreen === LOGIN_SCREENS.SERVER_SELECT) {
    drawServerSelectionGump(context);
  } else if (loginScreen === LOGIN_SCREENS.CHARACTER_SELECT) {
    drawCharacterSelectionGump(context);
  } else if (loginScreen === LOGIN_SCREENS.CHARACTER_CREATE) {
    drawCharacterCreationGump(context);
  } else if (loginScreen === LOGIN_SCREENS.CREDITS) {
    drawCreditsGump(context);
  } else if (loginScreen === LOGIN_SCREENS.LOADING || loginScreen === LOGIN_SCREENS.PREWORLD) {
    drawLoadingGump(context, {
      presentation: currentProductLoadingPresentation(),
      label: currentProductLoadingPresentation()?.publicLabel || "Loading",
      buttonMode: loadingCancelable ? "cancel" : "none",
    });
  } else if (loginScreen === LOGIN_SCREENS.POPUP) {
    drawLoadingGump(context, {
      label: preworldRuntimeView?.creationFeedback || preworldRuntimeView?.entryDisconnectMessage || preworldRuntimeView?.loginRejection?.message || popupMessageText,
      buttonMode: "ok",
    });
  }
}

function drawLoginBackground(context) {
  const useModernLoginBackground = shouldUseModernLoginBackground();
  const backgroundKey = useModernLoginBackground ? "modern-background-tile" : "classic-background-tile";
  const tileRecord = loginGumpImageCache.get(backgroundKey);
  const tile = loginGumpImage(backgroundKey);
  if (document.body) {
    document.body.dataset.loginBackgroundMode = useModernLoginBackground ? "modern" : "classic";
    document.body.dataset.loginBackgroundKey = backgroundKey;
    document.body.dataset.loginBackgroundSize = tile ? `${tile.width}x${tile.height}` : "missing";
    document.body.dataset.loginBackgroundGumpId = tileRecord?.id ? `0x${Number(tileRecord.id).toString(16)}` : "missing";
    document.body.dataset.loginBackgroundSampleCenter = tileRecord?.sampleCenter || "";
  }
  if (tile) {
    drawTiledImagePart(
      context,
      tile,
      0,
      0,
      tile.width,
      tile.height,
      0,
      0,
      LOGIN_GUMP_STAGE_WIDTH,
      LOGIN_GUMP_STAGE_HEIGHT,
    );
  } else {
    context.fillStyle = "#1b1b18";
    context.fillRect(0, 0, LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT);
    context.fillStyle = "rgba(255, 255, 255, 0.035)";
    for (let y = 0; y < LOGIN_GUMP_STAGE_HEIGHT; y += 24) {
      context.fillRect(0, y, LOGIN_GUMP_STAGE_WIDTH, 1);
    }
  }

  if (useModernLoginBackground) {
    drawGumpImage(context, "modern-flag", 0, 4, null, null, { fallback: false });
  } else {
    drawGumpImage(context, "classic-border", 0, 0, null, null, { fallback: false });
    drawGumpImage(context, "classic-flag", 0, 4, null, null, { fallback: false });
  }
}

function drawAccountLoginGump(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.accountLogin;
  drawGumpImage(context, "modern-login-background", 0, 0, null, null, {
    fallbackRect: { x: 50, y: 46, width: 540, height: 404 },
  });

  drawResizePic(context, "classic-text-input", spec.accountField.x, spec.accountField.y, spec.accountField.width, spec.accountField.height);
  drawResizePic(context, "classic-text-input", spec.passwordField.x, spec.passwordField.y, spec.passwordField.width, spec.passwordField.height);

  drawTextEntry(context, {
    id: "account",
    x: spec.accountText.x,
    y: spec.accountText.y,
    width: spec.accountText.width,
    height: spec.accountText.height,
    password: false,
  });
  drawTextEntry(context, {
    id: "password",
    x: spec.passwordText.x,
    y: spec.passwordText.y,
    width: spec.passwordText.width,
    height: spec.passwordText.height,
    password: true,
  });

  drawCheckbox(context, {
    id: "autologin",
    x: spec.autoLogin.x,
    y: spec.autoLogin.y,
    checked: loginCommandState.autoLogin,
    label: "Autologin",
    action: "toggleAutologin",
    width: 98,
  });

  drawCheckbox(context, {
    id: "save-account",
    x: spec.saveAccount.x,
    y: spec.saveAccount.y,
    checked: loginCommandState.rememberAccount,
    label: "Save Account",
    action: "toggleRemember",
    width: 120,
  });

  drawCheckbox(context, {
    id: "login-music",
    x: spec.music.x,
    y: spec.music.y,
    checked: loginMusicPreferences().loginMusic,
    label: "Music",
    action: "toggleLoginMusic",
    width: 72,
  });
  drawLoginVolumeSlider(context, spec.musicSlider);

  drawButton(context, {
    id: "quit",
    key: "modern-quit-button-normal",
    hoverKey: "modern-quit-button-hover",
    pressedKey: "modern-quit-button-pressed",
    x: spec.quitButton.x,
    y: spec.quitButton.y,
    width: spec.quitButton.width,
    height: spec.quitButton.height,
    label: "Quit",
    action: "quit",
    tone: "#2e6d3c",
    round: true,
  });

  drawButton(context, {
    id: "credits",
    key: "modern-credits-button-normal",
    hoverKey: "modern-credits-button-hover",
    pressedKey: "modern-credits-button-pressed",
    x: spec.creditsButton.x,
    y: spec.creditsButton.y,
    width: spec.creditsButton.width,
    height: spec.creditsButton.height,
    label: "Credits",
    action: "credits",
    tone: "#1f6c89",
  });

  drawButton(context, {
    id: "login",
    key: "modern-login-button-normal",
    hoverKey: "modern-login-button-hover",
    pressedKey: "modern-login-button-pressed",
    blinkKey: "modern-login-button-hover",
    blinkMs: 1000,
    x: spec.loginButton.x,
    y: spec.loginButton.y,
    width: 82,
    height: 32,
    label: "Login",
    disabled: false,
    action: "login",
  });

  drawLoginText(context, `UO Version ${currentUoClientVersion()}.`, 286, 453, {
    font: 14,
    hue: "#e8dec6",
    uoFont: 9,
    uoHue: 0x0481,
  });
}

function drawLoginVolumeSlider(context, rect) {
  if (!loginMusicPreferences().loginMusic) {
    return;
  }

  const volume = loginMusicPreferences().loginMusicVolume;
  const knobX = rect.x + Math.round((rect.width * volume) / 100);
  if (!drawMetalRecessedSlider(context, rect.x, rect.y, rect.width, knobX)) {
    context.save();
    context.fillStyle = "rgba(35, 32, 28, 0.92)";
    context.fillRect(rect.x, rect.y + 5, rect.width, 6);
    context.strokeStyle = "rgba(232, 222, 198, 0.5)";
    context.strokeRect(rect.x + 0.5, rect.y + 5.5, rect.width - 1, 5);
    const gradient = context.createLinearGradient(knobX - 6, rect.y, knobX + 6, rect.y + rect.height);
    gradient.addColorStop(0, "#f3dc88");
    gradient.addColorStop(1, "#75561f");
    context.fillStyle = gradient;
    context.beginPath();
    context.arc(knobX, rect.y + 8, 7, 0, Math.PI * 2);
    context.fill();
    context.restore();
  }
  drawLoginText(context, String(volume), rect.x + rect.width + 8, rect.y - 2, {
    font: 16,
    hue: LOGIN_GUMP_TEXT.white,
    uoFont: 9,
    uoHue: 0x0481,
  });
  addLoginGumpControl({
    id: "login-music-volume",
    type: "slider",
    action: "setLoginMusicVolume",
    x: rect.x - 4,
    y: rect.y - 4,
    width: rect.width + 8,
    height: rect.height + 8,
  });
}

function drawLoadingGump(context, options = {}) {
  const spec = productLoadingAssetSpec();
  if (!spec) {
    drawProductSceneCanvasDiagnostic(
      context,
      LOGIN_GUMP_STAGE_WIDTH,
      LOGIN_GUMP_STAGE_HEIGHT,
      options.presentation?.publicLabel || options.label || "Loading",
      options.presentation?.publicDetail || "Preparing the game interface...",
      options.presentation,
    );
    return;
  }
  drawResizePic(context, spec.panel.key, spec.panel.x, spec.panel.y, spec.panel.width, spec.panel.height, {
    edge: 24,
    fallbackColor: "rgba(150, 150, 138, 0.86)",
    tileCenter: true,
    requireOfficial: true,
  });

  const labelLines = String(options.presentation?.publicLabel || options.label || "Please wait").split("\n");
  labelLines.forEach((line, index) => drawLoginText(context, line, spec.label.x + spec.label.width / 2, spec.label.y + index * 22, {
    font: 18,
    hue: LOGIN_GUMP_TEXT.white,
    uoFont: spec.label.fontId,
    uoHue: spec.label.hue,
    align: "center",
  }));

  if (options.buttonMode === "cancel") {
    drawButton(context, {
      id: "loading-cancel",
      key: spec.buttons.cancel.normal,
      hoverKey: spec.buttons.cancel.hover,
      pressedKey: spec.buttons.cancel.pressed,
      x: spec.buttons.single[0],
      y: spec.buttons.single[1],
      width: 44,
      height: 34,
      label: "",
      disabled: false,
      action: "loadingCancel",
      requiredImage: true,
    });
  } else if (options.buttonMode === "ok") {
    drawButton(context, {
      id: "popup-ok",
      key: spec.buttons.ok.normal,
      hoverKey: spec.buttons.ok.hover,
      pressedKey: spec.buttons.ok.pressed,
      x: spec.buttons.single[0],
      y: spec.buttons.single[1],
      width: 44,
      height: 34,
      label: "",
      disabled: false,
      action: "popupOk",
      requiredImage: true,
    });
  } else if (options.buttonMode === "ok-cancel") {
    drawButton(context, {
      id: options.okId || "popup-ok",
      key: spec.buttons.ok.normal,
      hoverKey: spec.buttons.ok.hover,
      pressedKey: spec.buttons.ok.pressed,
      x: spec.buttons.okX,
      y: spec.buttons.single[1],
      width: 44,
      height: 34,
      label: "",
      disabled: false,
      action: options.okAction || "popupOk",
      requiredImage: true,
    });
    drawButton(context, {
      id: options.cancelId || "loading-cancel",
      key: spec.buttons.cancel.normal,
      hoverKey: spec.buttons.cancel.hover,
      pressedKey: spec.buttons.cancel.pressed,
      x: spec.buttons.cancelX,
      y: spec.buttons.single[1],
      width: 44,
      height: 34,
      label: "",
      disabled: false,
      action: options.cancelAction || "loadingCancel",
      requiredImage: true,
    });
  }
}

function drawCreditsGump(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.credits;
  const background = loginGumpImage("credits-background");
  if (background) {
    const x = Math.floor((LOGIN_GUMP_STAGE_WIDTH - background.width) / 2);
    const y = Math.floor((LOGIN_GUMP_STAGE_HEIGHT - background.height) / 2);
    context.drawImage(background, x, y);
  } else {
    drawGumpImage(context, "credits-background", 0, 0, LOGIN_GUMP_STAGE_WIDTH, LOGIN_GUMP_STAGE_HEIGHT, {
      fallbackColor: "rgba(18, 18, 16, 0.96)",
      fallbackRect: { x: 0, y: 0, width: LOGIN_GUMP_STAGE_WIDTH, height: LOGIN_GUMP_STAGE_HEIGHT },
    });
    drawLoginText(context, "missing credits-background 0x0500", LOGIN_GUMP_STAGE_WIDTH / 2, 220, {
      font: 14,
      hue: LOGIN_GUMP_TEXT.white,
      align: "center",
    });
  }

  const startedAt = loginGumpRuntime.credits.startedAt || performance.now();
  const elapsed = Math.max(0, performance.now() - startedAt);
  const lines = CREDITS_GUMP_TEXT.replace(/^\n|\n$/g, "").split("\n");
  const lineHeight = spec.textLineHeight;
  const textFont = "bold 13px Georgia, 'Times New Roman', serif";
  context.save();
  context.font = textFont;
  context.textBaseline = "top";
  context.textAlign = "left";
  const maxWidth = lines.reduce((width, line) => Math.max(width, context.measureText(line).width), 0);
  const textX = Math.round((LOGIN_GUMP_STAGE_WIDTH - maxWidth) / 2);
  let y = LOGIN_GUMP_STAGE_HEIGHT - Math.floor(elapsed / spec.textScrollMsPerPixel);
  for (const line of lines) {
    if (y > -lineHeight && y < LOGIN_GUMP_STAGE_HEIGHT + lineHeight) {
      context.fillStyle = "rgba(0, 0, 0, 0.78)";
      context.fillText(line, textX + 1, y + 1);
      context.fillStyle = "#f4efe0";
      context.fillText(line, textX, y);
    }
    y += lineHeight;
  }
  context.restore();
}

function drawServerSelectionGump(context) {
  drawServerSelectionPanel(context, {
    LOGIN_GUMP_LAYOUT_SPECS, LOGIN_GUMP_TEXT, LOGIN_GUMP_UO_HUES,
    drawLoginText, drawResizePic, selectedServerOption, serverSelectionEntries,
    drawServerEntry, drawButton, drawGumpImage, serverSelectionView, drawArrowButtons,
    connectionReady: () => gatewaySocket?.readyState === WebSocket.OPEN && Boolean(wasmApi),
  });
}

function drawCharacterSelectionGump(context) {
  if (characterDeleteConfirmation) {
    drawLoadingGump(context, {
      label: `Permanently delete character "${characterDeleteConfirmation.name}"?`,
      buttonMode: "ok-cancel",
      okId: "character-delete-ok",
      okAction: "characterDeleteConfirm",
      cancelId: "character-delete-cancel",
      cancelAction: "characterDeleteCancel",
    });
    return;
  }

  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterSelection;
  drawResizePic(context, "character-selection-panel", spec.panel.x, spec.panel.y, spec.panel.width, spec.panel.height, {
    edge: 24,
    fallbackColor: "rgba(150, 150, 138, 0.82)",
    tileCenter: true,
  });
  drawLoginText(context, "Character Selection", spec.title.x, spec.title.y, {
    font: 18,
    hue: LOGIN_GUMP_TEXT.white,
    uoFont: 2,
    uoHue: LOGIN_GUMP_UO_HUES.characterTitle,
    align: "left",
  });

  const existing = existingCharacterOptions();
  existing.forEach((character, index) => {
    const y = spec.entry.y + index * spec.entry.gap;
    drawCharacterEntry(context, character, {
      x: spec.entry.x,
      y,
      width: spec.entry.width,
      height: spec.entry.height,
      selected: Boolean(character.selected),
    });
  });

  drawButton(context, {
    id: "character-new",
    key: "character-new-normal",
    hoverKey: "character-new-hover",
    pressedKey: "character-new-pressed",
    x: spec.newButton.x,
    y: spec.newButton.y,
    width: 106,
    height: 26,
    label: "New",
    disabled: characterSelectionActionLocked() || !canCreateCharacter(),
    action: "characterNew",
  });
  drawButton(context, {
    id: "character-delete",
    key: "character-delete-normal",
    hoverKey: "character-delete-hover",
    pressedKey: "character-delete-pressed",
    x: spec.deleteButton.x,
    y: spec.deleteButton.y,
    width: 106,
    height: 26,
    label: "Delete",
    disabled: characterSelectionActionLocked() || characterSelectionView()?.canDelete === false,
    action: "characterDelete",
  });
  drawArrowButtons(context, "character");
}

function drawCharacterCreationGump(context) {
  exposeCharacterCreationView();
  const step = CHARACTER_CREATE_STEPS[characterCreationStep] || "appearance";
  if (step === "appearance") {
    drawCharacterCreationAppearance(context);
  } else if (step === "profession") {
    drawCharacterCreationProfession(context);
  } else if (step === "trade") {
    drawCharacterCreationTrade(context);
  } else {
    drawCharacterCreationCity(context);
  }
  drawCharacterCreationNavigation(context);
}

function drawCharacterCreationTopOrnaments(context) {
  drawGumpImage(context, "server-world-picture", 291, 42, null, null, { fallback: false });
  drawGumpImage(context, "character-creation-top-ornament", 214, 58, null, null, { fallback: false });
  drawGumpImage(context, "character-creation-title-ornament", 300, 51, null, null, { fallback: false });
}

function drawCharacterCreationAppearanceHeader(context) {
  drawGumpImage(context, "character-creation-appearance-top-center", 280, 53, null, null, { fallback: false });
  drawGumpImage(context, "character-creation-appearance-top-left", 240, 73, null, null, { fallback: false });
  const tile = loginGumpImage("character-creation-appearance-top-tile");
  if (tile) {
    drawTiledImagePart(context, tile, 0, 0, tile.width, tile.height, 248, 73, 215, 16);
  } else {
    drawGumpImage(context, "character-creation-appearance-top-tile", 248, 73, 215, 16, {
      fallbackRect: { x: 248, y: 73, width: 215, height: 16 },
      fallbackColor: "rgba(92, 82, 68, 0.7)",
    });
  }
  drawGumpImage(context, "character-creation-appearance-top-right", 463, 73, null, null, { fallback: false });
  drawGumpImage(context, "character-creation-appearance-title", 238, 98, null, null, { fallback: false });
}

function drawCharacterCreationAppearance(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterCreation.appearance;
  drawCharacterCreationAppearanceHeader(context);
  drawResizePic(context, "character-creation-side-panel", spec.leftPanel.x, spec.leftPanel.y, spec.leftPanel.width, spec.leftPanel.height, {
    edge: 18,
    fallbackColor: "rgba(108, 111, 104, 0.82)",
  });
  drawResizePic(context, "character-creation-side-panel", spec.rightPanel.x, spec.rightPanel.y, spec.rightPanel.width, spec.rightPanel.height, {
    edge: 18,
    fallbackColor: "rgba(108, 111, 104, 0.82)",
  });

  drawTextEntry(context, {
    id: "create-name",
    action: "focusCreateName",
    x: spec.nameText.x,
    y: spec.nameText.y,
    width: spec.nameText.width,
    height: spec.nameText.height,
    value: characterCreationView.name,
    password: false,
  });

  const hairList = {
    kind: "hair",
    title: "Hair Style",
    x: spec.hair.x,
    y: spec.hair.y - 16,
    width: 120,
    dropdownWidth: 120,
    rowHeight: 14,
    options: characterCreationHairOptions(),
    selectedIndex: characterCreationView.hairStyleIndex,
  };

  const facialOptions = characterCreationFacialOptions();
  const styleLists = [hairList];
  if (facialOptions.length > 1) {
    styleLists.push({
      kind: "facial",
      title: "Facial Hair",
      x: spec.facial.x,
      y: spec.facial.y - 15,
      width: 120,
      dropdownWidth: 190,
      rowHeight: 13,
      options: facialOptions,
      selectedIndex: characterCreationView.facialHairStyleIndex,
    });
  }
  styleLists
    .filter((list) => characterCreationOpenCombobox !== list.kind)
    .forEach((list) => drawCharacterCreationStyleList(context, list));
  styleLists
    .filter((list) => characterCreationOpenCombobox === list.kind)
    .forEach((list) => drawCharacterCreationStyleList(context, list));

  drawCharacterCreationPaperdoll(context, spec.paperdoll);
  const selectedBody = selectedBodyOption();
  const raceOptions = characterCreationRaceOptions();
  raceOptions
    .filter((option) => option.visible)
    .forEach((option) => {
      const rect = spec[option.id];
      if (!rect) {
        return;
      }
      drawCreateBodyOption(context, `race-${option.id}`, rect.x, rect.y, option.label, option.selected, option.id, {
        disabled: !option.enabled,
        disabledReason: option.disabledReason || "",
      });
    });
  const disabledSelectedRace = raceOptions.find((option) => option.visible && option.selected && !option.enabled);
  if (disabledSelectedRace?.disabledReason) {
    drawLoginText(context, disabledSelectedRace.disabledReason, spec.raceDisabledReason.x, spec.raceDisabledReason.y, {
      font: 9,
      hue: "#8b2d2d",
      uoFont: 9,
      uoHue: 0x0025,
      shadow: false,
    });
  }
  drawCreateBodyOption(context, "gender-male", spec.male.x, spec.male.y, "Male", selectedBody.gender === "male", "male");
  drawCreateBodyOption(context, "gender-female", spec.female.x, spec.female.y, "Female", selectedBody.gender === "female", "female");
  drawCharacterCreationHueChoices(context, spec.hues);
}

const CHARACTER_CREATE_BODY_BUTTONS = Object.freeze({
  "race-human": Object.freeze({
    key: "character-creation-human-normal",
    pressedKey: "character-creation-human-pressed",
    hoverKey: "character-creation-human-hover",
    action: "createSetRace",
  }),
  "race-elf": Object.freeze({
    key: "character-creation-elf-normal",
    pressedKey: "character-creation-elf-pressed",
    hoverKey: "character-creation-elf-hover",
    action: "createSetRace",
  }),
  "race-gargoyle": Object.freeze({
    key: "character-creation-gargoyle-normal",
    pressedKey: "character-creation-gargoyle-pressed",
    hoverKey: "character-creation-gargoyle-hover",
    action: "createSetRace",
  }),
  "gender-male": Object.freeze({
    key: "character-creation-male-normal",
    pressedKey: "character-creation-male-pressed",
    hoverKey: "character-creation-male-hover",
    action: "createSetGender",
  }),
  "gender-female": Object.freeze({
    key: "character-creation-female-normal",
    pressedKey: "character-creation-female-pressed",
    hoverKey: "character-creation-female-hover",
    action: "createSetGender",
  }),
});

function drawCharacterCreationStyleList(context, list) {
  const options = list.options || [];
  const rowHeight = list.rowHeight || 14;
  const titleY = list.y;
  const listY = list.y + rowHeight + 2;
  const comboHeight = 25;
  const dropdownWidth = list.dropdownWidth || list.width;
  const selectedIndex = clampInteger(Number.parseInt(String(list.selectedIndex), 10), 0, Math.max(0, options.length - 1), 0);
  const selectedOption = options[selectedIndex] || options[0] || { label: "" };
  const dropdownOpen = characterCreationOpenCombobox === list.kind;
  drawLoginText(context, list.title, list.x, titleY, {
    font: 12,
    hue: "#d7d1c2",
    uoFont: 9,
    uoHue: 0x0481,
    shadow: true,
  });

  drawCharacterCreationComboboxSurface(context, list.x, listY, list.width, comboHeight);
  drawLoginText(context, selectedOption.label, list.x + 2, listY + 5, {
    font: 11,
    hue: "#282626",
    uoFont: 9,
    uoHue: 0x0453,
    shadow: false,
  });
  drawCharacterCreationComboboxArrow(context, list.x + list.width - 18, listY + 2, dropdownOpen);
  addLoginGumpControl({
    id: `create-${list.kind}-combobox`,
    type: "choice",
    action: "createToggleCombobox",
    x: list.x,
    y: listY,
    width: list.width,
    height: comboHeight,
    comboKind: list.kind,
  });

  if (!dropdownOpen) {
    return;
  }

  const dropdownY = listY + comboHeight;
  const visibleRows = Math.min(options.length, Math.floor((430 - dropdownY) / rowHeight));
  if (visibleRows <= 0) {
    return;
  }
  drawCharacterCreationComboboxSurface(context, list.x, dropdownY, dropdownWidth, visibleRows * rowHeight);

  for (let index = 0; index < visibleRows; index += 1) {
    const option = options[index];
    const controlId = `create-${list.kind}-style-${index}`;
    const y = dropdownY + index * rowHeight;
    const selected = index === selectedIndex;
    const hovered = loginGumpRuntime.hoveredControlId === controlId;
    const pressed = loginGumpRuntime.pressedControlId === controlId;
    if (selected || hovered || pressed) {
      context.save();
      context.fillStyle = pressed ? "rgba(72, 63, 56, 0.78)" : selected ? "rgba(126, 122, 114, 0.72)" : "rgba(164, 157, 142, 0.48)";
      context.fillRect(list.x, y, dropdownWidth, rowHeight);
      context.restore();
    }
    drawLoginText(context, option.label, list.x + 6, y - 1, {
      font: 11,
      hue: "#282626",
      uoFont: 9,
      uoHue: selected || hovered ? 0x0021 : 0x0000,
      shadow: false,
    });
    addLoginGumpControl({
      id: controlId,
      type: "choice",
      action: list.kind === "facial" ? "createSelectFacial" : "createSelectHair",
      x: list.x,
      y,
      width: dropdownWidth,
      height: rowHeight,
      index,
    });
  }
}

function drawCharacterCreationComboboxArrow(context, x, y, open) {
  context.save();
  context.fillStyle = "rgba(32, 28, 24, 0.90)";
  context.beginPath();
  if (open) {
    context.moveTo(x, y + 7);
    context.lineTo(x + 5, y);
    context.lineTo(x + 10, y + 7);
  } else {
    context.moveTo(x, y);
    context.lineTo(x + 10, y);
    context.lineTo(x + 5, y + 7);
  }
  context.closePath();
  context.fill();
  context.restore();
}

function drawCharacterCreationComboboxSurface(context, x, y, width, height) {
  drawResizePic(context, "classic-text-input", x, y, width, height, {
    edge: 9,
    fallbackColor: "rgba(218, 216, 195, 0.94)",
    tileCenter: true,
  });
}

function drawCreateBodyOption(context, id, x, y, label, selected, value, options = {}) {
  const controlId = `create-${id}`;
  const button = CHARACTER_CREATE_BODY_BUTTONS[id];
  const disabled = Boolean(options.disabled);
  const hovered = loginGumpRuntime.hoveredControlId === controlId;
  const pressed = loginGumpRuntime.pressedControlId === controlId;
  context.save();
  context.globalAlpha = disabled ? 0.48 : 1;
  drawGumpImage(context, selected ? "character-creation-radio-on" : "character-creation-radio-off", x, y, null, null, {
    fallbackRect: { x, y, width: 16, height: 16 },
  });
  const imageKey = button ? chooseButtonImageKey(button, { hovered, pressed, disabled }) : "";
  const image = imageKey ? loginGumpImage(imageKey) : null;
  const labelX = x + 20;
  const labelY = y;
  let labelWidth = 72;
  let labelHeight = 18;
  if (image) {
    labelWidth = image.width;
    labelHeight = image.height;
    context.drawImage(image, labelX, labelY);
  } else {
    drawMissingGumpButton(context, labelX, labelY, labelWidth, labelHeight, imageKey || label);
    drawLoginText(context, label, labelX + labelWidth / 2, labelY + 1, {
      font: 12,
      hue: disabled ? "#806d68" : selected ? LOGIN_GUMP_TEXT.selectedHue : LOGIN_GUMP_TEXT.normalHue,
      align: "center",
    });
  }
  context.restore();
  if (disabled) {
    return;
  }
  addLoginGumpControl({
    id: controlId,
    type: "choice",
    action: button?.action || (id.startsWith("race") ? "createSetRace" : "createSetGender"),
    x,
    y: y - 2,
    width: 20 + labelWidth,
    height: Math.max(22, labelHeight + 2),
    value,
  });
}

function drawCharacterCreationHueChoices(context, hues) {
  const entries = [
    ["skin", "Skin Tone", hues.skin, characterCreationView.skinHue],
    ["shirt", "Shirt Color", hues.shirt, characterCreationView.shirtHue],
    ["pants", "Pants Color", hues.pants, characterCreationView.pantsHue],
    ["hair", "Hair Color", hues.hair, characterCreationView.hairHue],
  ];
  if (characterCreationFacialOptions().length > 1) {
    entries.push(["facial", "Facial Hair Color", hues.facial, characterCreationView.facialHairHue]);
  }
  let openPicker = null;
  let missingHues = false;
  entries.forEach(([kind, label, rect, hue]) => {
    const controlId = `create-hue-${kind}`;
    const dropdownOpen = characterCreationOpenColorPicker === kind;
    const hovered = loginGumpRuntime.hoveredControlId === controlId;
    const pressed = loginGumpRuntime.pressedControlId === controlId;
    drawLoginText(context, label, rect.x, rect.y - 15, {
      font: 12,
      hue: LOGIN_GUMP_TEXT.white,
      uoFont: 9,
      uoHue: 0x0481,
      shadow: true,
    });
    const color = characterCreationHuePreviewColor(hue);
    missingHues ||= color === null;
    drawCharacterCreationColorSwatch(context, {
      x: rect.x,
      y: rect.y,
      width: 44,
      height: 20,
      color,
      hovered,
      pressed,
    });
    addLoginGumpControl({
      id: controlId,
      type: "choice",
      action: "createToggleColorPicker",
      x: rect.x,
      y: rect.y - 15,
      width: 64,
      height: 38,
      hueKind: kind,
    });
    if (dropdownOpen) {
      openPicker = {
        kind,
        x: hues.skin.x,
        y: hues.skin.y,
        selectedHue: hue,
        palette: characterCreationHuePalette(kind, selectedBodyOption(), hue),
      };
    }
  });
  if (openPicker) {
    missingHues = !drawCharacterCreationColorPickerGrid(context, openPicker) || missingHues;
  }
  loginGumpRuntime.assetFidelity.characterCreationHues = missingHues ? "missing" : "official";
  if (missingHues) {
    drawLoginText(context, "missing hues.mul", hues.skin.x, hues.skin.y - 40, {
      uoFont: 1, uoHue: 0x03b2,
    });
  }
}

function drawCharacterCreationColorPickerGrid(context, picker) {
  const palette = picker.palette || [];
  if (palette.length === 0) {
    return true;
  }
  const colors = palette.map(characterCreationHuePreviewColor);
  if (colors.some(color => color === null)) return false;
  const clothingGrid = characterCreationAppearanceOptions().clothingGrid || {};
  const rows =
    picker.kind === "shirt" || picker.kind === "pants"
      ? Math.max(1, Number(clothingGrid.rows) || 10)
      : 8;
  const columns =
    picker.kind === "shirt" || picker.kind === "pants"
      ? Math.max(1, Number(clothingGrid.columns) || 20)
      : Math.max(1, Math.ceil(palette.length / rows));
  const cellWidth = Math.max(6, Math.floor(125 / columns));
  const cellHeight = Math.max(8, Math.floor(280 / rows));
  const width = columns * cellWidth;
  const height = rows * cellHeight;
  const x = Math.min(picker.x, LOGIN_GUMP_STAGE_WIDTH - width - 8);
  const y = Math.min(picker.y, LOGIN_GUMP_STAGE_HEIGHT - height - 8);

  context.save();
  context.fillStyle = "rgba(16, 15, 14, 0.78)";
  context.fillRect(x, y, width, height);

  palette.forEach((hue, index) => {
    const column = index % columns;
    const row = Math.floor(index / columns);
    const cellX = x + column * cellWidth;
    const cellY = y + row * cellHeight;
    const controlId = `create-hue-${picker.kind}-${index}`;
    const selected = hue === picker.selectedHue;
    const hovered = loginGumpRuntime.hoveredControlId === controlId;
    const pressed = loginGumpRuntime.pressedControlId === controlId;
    context.fillStyle = colors[index];
    context.fillRect(cellX, cellY, cellWidth, cellHeight);
    if (selected || hovered || pressed) {
      context.fillStyle = pressed || selected ? "#fff8d4" : "#d5c36d";
      context.fillRect(cellX + cellWidth / 2 - 1, cellY + cellHeight / 2 - 1, 2, 2);
    }
    addLoginGumpControl({
      id: controlId,
      type: "choice",
      action: "createSelectHue",
      x: cellX,
      y: cellY,
      width: cellWidth,
      height: cellHeight,
      hueKind: picker.kind,
      hue,
    });
  });
  context.restore();
  return true;
}


function createCharacterCreationLayerCanvas(width, height) {
  if (typeof OffscreenCanvas === "function") {
    return new OffscreenCanvas(width, height);
  }
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  return canvas;
}

function characterCreationPaperdollLayerImage(record, layer) {
  const hue = Number(layer?.hue);
  if (!Number.isInteger(hue) || hue <= 0 || !loginHueBytes || !record?.pixels) {
    return record?.image || null;
  }

  const cacheKey = `${hue}:${Boolean(layer.partialHue)}`;
  const cached = record.huedImages?.get(cacheKey);
  if (cached) {
    return cached;
  }

  const width = record.width || record.image?.width || 0;
  const height = record.height || record.image?.height || 0;
  if (width <= 0 || height <= 0 || record.pixels.length !== width * height * 4) {
    return record.image;
  }

  const layerCanvas = createCharacterCreationLayerCanvas(width, height);
  const layerContext = layerCanvas.getContext("2d");
  if (!layerContext || typeof ImageData !== "function") {
    return record.image;
  }

  const huedPixels = applyAnimationHue(record.pixels, hue, loginHueBytes, {
    partialHue: Boolean(layer.partialHue),
  });
  layerContext.putImageData(new ImageData(huedPixels, width, height), 0, 0);
  record.huedImages?.set(cacheKey, layerCanvas);
  return layerCanvas;
}

function drawCharacterCreationPaperdollLayer(context, record, layer, x, y) {
  if (!record?.ready || !record.image) {
    return false;
  }

  const image = characterCreationPaperdollLayerImage(record, layer);
  context.drawImage(image || record.image, x, y);
  return true;
}

function drawCharacterCreationPaperdoll(context, rect) {
  const plan = characterCreationView.paperdollPlan || createEmptyCharacterCreationPaperdollPlan();
  const layers = plan.layers || [];
  const missingLayers = new Set((plan.missingResources || []).map((missing) => missing.role || missing.label || "resource"));
  let drewBody = false;
  for (const layer of layers) {
    if (layer.missingResource) {
      missingLayers.add(layer.role || layer.label || "resource");
      continue;
    }
    const record = characterCreationPaperdollGumpCache.get(layer.key);
    const drawn = drawCharacterCreationPaperdollLayer(context, record, layer, rect.x, rect.y);
    if (drawn && layer.role === "body") {
      drewBody = true;
    } else if (!drawn) {
      missingLayers.add(layer.role || layer.label || "resource");
    }
    if (drawn && Number(layer.hue) > 0 && !loginHueBytes) {
      missingLayers.add("hues");
    }
  }

  if (drewBody) {
    drawLoginText(context, plan.body?.label || selectedBodyOption().label, rect.x + rect.width / 2, rect.y + rect.height - 6, {
      font: 13,
      hue: LOGIN_GUMP_TEXT.white,
      uoFont: 1,
      uoHue: LOGIN_GUMP_UO_HUES.white,
      align: "center",
      shadow: true,
    });
    if (missingLayers.size > 0) {
      drawLoginText(context, `missing ${Array.from(missingLayers).join("/")}`, rect.x + rect.width / 2, rect.y + rect.height + 10, {
        font: 9,
        hue: "#d8cba7",
        uoFont: 9,
        uoHue: 0x034f,
        align: "center",
        shadow: true,
      });
    }
    return;
  }

  context.save();
  drawLoginText(context, "Paperdoll asset", rect.x + rect.width / 2, rect.y + 86, {
    font: 12,
    hue: LOGIN_GUMP_TEXT.white,
    uoFont: 9,
    uoHue: 0x0481,
    align: "center",
    shadow: true,
  });
  drawLoginText(context, "renderer missing", rect.x + rect.width / 2, rect.y + 104, {
    font: 12,
    hue: "#d8cba7",
    uoFont: 9,
    uoHue: 0x034f,
    align: "center",
    shadow: true,
  });
  context.restore();
}

function getPreworldTextBlockPlan(role, text, x, y, width, height) {
  const value = String(text ?? "");
  const key = `${role}:${x}:${y}:${width}:${height}:${value}`;
  const cached = preworldTextBlockPlanCache.get(key);
  if (cached) {
    return cached;
  }
  if (!loginFontState.ready || !loginFontBytes || !wasmApi?.open_uo_preworld_text_block_plan_json) {
    return {
      ready: false,
      error: !loginFontState.ready
        ? `${LOGIN_FONT_FILE} not ready`
        : !loginFontBytes
          ? `${LOGIN_FONT_FILE} bytes missing`
          : "pre-world text block bridge missing",
    };
  }

  try {
    const plan = JSON.parse(
      wasmApi.open_uo_preworld_text_block_plan_json(role, value, x, y, width, height, loginFontBytes),
    );
    const ready = { ready: true, plan };
    preworldTextBlockPlanCache.set(key, ready);
    return ready;
  } catch (error) {
    const failed = { ready: false, error: errorMessage(error) };
    preworldTextBlockPlanCache.set(key, failed);
    return failed;
  }
}

function drawPreworldTextBlockText(context, role, text, x, y, width, height, options = {}) {
  const result = getPreworldTextBlockPlan(role, text, x, y, width, height);
  if (!result.ready) {
    drawPreworldTextBlockDiagnostic(context, result.error, x, y, width, height, options);
    return false;
  }
  drawPreworldTextBlockPlan(context, result.plan, options);
  return true;
}

function drawUoFontTextOfficialOnly(context, text, x, y, options = {}) {
  const font = Number.isInteger(options.uoFont) ? options.uoFont : null;
  if (font === null) {
    return { drawn: false, reason: "missing-official-font" };
  }

  const value = String(text ?? "");
  if (value.length === 0) {
    return { drawn: true, reason: "empty" };
  }

  const hue = Number.isInteger(options.uoHue) ? options.uoHue : 0;
  const entry = getUoFontCacheEntry(font, hue, value);
  if (!entry) {
    return { drawn: false, reason: "official-font-cache-unavailable" };
  }
  if (entry.failed) {
    return { drawn: false, reason: "official-font-render-failed" };
  }
  if (!entry.ready || !entry.canvas) {
    return { drawn: false, reason: "official-font-render-pending" };
  }

  let drawX = x;
  if (options.align === "center") {
    drawX = x - entry.width / 2;
  } else if (options.align === "right" || options.align === "end") {
    drawX = x - entry.width;
  }

  context.save();
  context.imageSmoothingEnabled = false;
  context.globalAlpha *= options.alpha ?? 1;
  context.drawImage(entry.canvas, Math.round(drawX), Math.round(y));
  context.restore();
  return { drawn: true, reason: "ready", width: entry.width, height: entry.height };
}

function drawPreworldTextBlockPlan(context, plan, options = {}) {
  if (!plan || !Array.isArray(plan.lines)) {
    return false;
  }
  const bounds = plan.bounds || {};
  let firstUndrawnReason = null;
  context.save();
  if (plan.clip && Number.isFinite(bounds.x) && Number.isFinite(bounds.y) && Number.isFinite(bounds.width) && Number.isFinite(bounds.height)) {
    context.beginPath();
    context.rect(bounds.x, bounds.y, bounds.width, bounds.height);
    context.clip();
  }
  if (options.disabled) {
    context.globalAlpha *= 0.58;
  }
  for (const line of plan.lines) {
    if (!line?.text) {
      continue;
    }
    const drawResult = drawUoFontTextOfficialOnly(context, line.text, line.x, line.y, {
      uoFont: Number.isInteger(line.font) ? line.font : plan.font,
      uoHue: Number.isInteger(line.hue) ? line.hue : plan.hue,
    });
    if (!drawResult.drawn && !firstUndrawnReason) {
      firstUndrawnReason = drawResult.reason;
    }
  }
  if (firstUndrawnReason) {
    const diagnosticX = Number.isFinite(bounds.x) ? bounds.x : 0;
    const diagnosticY = Number.isFinite(bounds.y) ? bounds.y : 0;
    const diagnosticWidth = Number.isFinite(bounds.width) ? bounds.width : 160;
    const diagnosticHeight = Number.isFinite(bounds.height) ? bounds.height : 28;
    drawPreworldTextBlockDiagnostic(
      context,
      `text block ${firstUndrawnReason}`,
      diagnosticX,
      diagnosticY,
      diagnosticWidth,
      diagnosticHeight,
      options,
    );
  }
  context.restore();
  return firstUndrawnReason === null;
}

function drawPreworldTextBlockDiagnostic(context, message, x, y, width, height, options = {}) {
  const diagnosticHeight = Math.min(height, 28);
  context.save();
  context.fillStyle = "rgba(40, 24, 24, 0.62)";
  context.fillRect(x, y, width, diagnosticHeight);
  context.strokeStyle = "rgba(244, 180, 150, 0.58)";
  context.strokeRect(x + 0.5, y + 0.5, width - 1, diagnosticHeight - 1);
  context.strokeStyle = "rgba(244, 180, 150, 0.38)";
  context.beginPath();
  context.moveTo(x + 3, y + diagnosticHeight - 4);
  context.lineTo(x + Math.min(width - 3, 48), y + 4);
  context.moveTo(x + 9, y + diagnosticHeight - 4);
  context.lineTo(x + Math.min(width - 3, 54), y + 4);
  context.stroke();
  drawUoFontTextOfficialOnly(
    context,
    `missing text layout: ${String(message || "unknown").slice(0, 48)}`,
    x + 4,
    y + 5,
    {
      uoFont: 1,
      uoHue: options.diagnosticUoHue ?? 0x03b2,
    },
  );
  context.restore();
}

function drawCharacterCreationProfession(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterCreation;
  const professionView = characterCreationView.professionView || createEmptyCharacterCreationProfessionView();
  drawCharacterCreationPanel(context, professionView.title || "Choose a Trade for Your Character", {
    titleRole: PREWORLD_TEXT_ROLES.professionTitle,
  });
  const entry = spec.professionEntry;
  characterCreationProfessionEntries().forEach((profession, index) => {
    const x = entry.x + (index % 2) * entry.columnGap;
    const y = entry.y + Math.floor(index / 2) * entry.rowGap;
    drawProfessionEntry(context, profession, {
      x,
      y,
      width: entry.width,
      height: entry.height,
      graphicOffsetX: entry.graphicOffsetX,
      graphicOffsetY: entry.graphicOffsetY,
      selected: profession.selected === true,
      disabled: profession.enabled === false,
    });
  });
  if (!preworldRuntime?.official_profession_catalog_ready()) {
    drawLoginText(context, "Prof.txt unavailable. Reload official assets.", 146, 423, { uoFont: 1, uoHue: 0x03b2 });
  }
  const hovered = characterCreationProfessionEntries().find(profession =>
    loginGumpRuntime.hoveredControlId === `create-profession-${profession.kind || "profession"}-${profession.id}`);
  const control = loginGumpRuntime.controls.find(control => control.id === loginGumpRuntime.hoveredControlId);
  professionTooltipHost.draw(context, hovered, control);
}

function drawProfessionEntry(context, profession, rect) {
  const kind = profession.kind || "profession";
  const controlId = `create-profession-${kind}-${profession.id}`;
  const hovered = loginGumpRuntime.hoveredControlId === controlId;
  const selected = Boolean(rect.selected);
  const disabled = Boolean(rect.disabled);
  const uoHue = disabled ? 0x0386 : hovered || selected ? LOGIN_GUMP_UO_HUES.entrySelected : 0x0000;

  drawResizePic(context, "classic-text-input", rect.x, rect.y, rect.width, 34, {
    edge: 9,
    fallbackColor: "rgba(238, 232, 206, 0.8)",
  });
  if (hovered || selected) {
    context.save();
    context.fillStyle = selected ? "rgba(126, 122, 114, 0.65)" : "rgba(154, 148, 138, 0.38)";
    context.fillRect(rect.x + 4, rect.y + 5, rect.width - 12, 24);
    context.restore();
  }
  context.save();
  if (disabled) {
    context.globalAlpha = 0.58;
  }
  drawPreworldTextBlockText(
    context,
    PREWORLD_TEXT_ROLES.professionEntryLabel,
    profession.label.toUpperCase(),
    rect.x + 7,
    rect.y + 8,
    rect.width - 14,
    20,
    { fallbackHue: disabled ? "#665f57" : "#282626" },
  );
  const graphicKey = profession.graphicKey;
  if (graphicKey) {
    drawGumpImage(context, graphicKey, rect.x + (rect.graphicOffsetX ?? 121), rect.y + (rect.graphicOffsetY ?? -12), null, null, {
      fallbackRect: { x: rect.x + 121, y: rect.y - 12, width: 52, height: 52 },
      fallbackColor: "rgba(20, 18, 17, 0.65)",
    });
  }
  context.restore();
  const action = kind === "category" ? "createOpenProfessionCategory" : "createChooseProfession";
  addLoginGumpControl({
    id: controlId, type: "choice", action, disabled,
    x: rect.x, y: rect.y, width: rect.width, height: rect.height, value: profession.id,
  });

}

function drawCharacterCreationTrade(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterCreation;
  drawCharacterCreationPanel(context, "Choose a Trade for Your Character", {
    titleRole: PREWORLD_TEXT_ROLES.professionTitle,
  });
  const stat = spec.stat;
  [
    ["strength", "Strength", 0],
    ["intelligence", "Intelligence", 2],
    ["dexterity", "Dexterity", 1],
  ].forEach(([field, label, index], row) => {
    const y = stat.y + row * stat.rowGap;
    const slider = characterCreationView.tradeView?.statSliders?.find((candidate) => candidate?.index === index);
    drawLoginText(context, label, stat.x, y, { font: 16, hue: LOGIN_GUMP_TEXT.white, uoFont: 1, uoHue: 0x0001 });
    drawCharacterCreationSlider(context, {
      id: `create-stat-${field}`,
      x: stat.sliderX,
      y: y + 26,
      width: stat.sliderWidth,
      value: slider?.value ?? characterCreationView.stats[index],
      action: "createSetStat",
      field,
      min: slider?.min ?? 10,
      max: slider?.max ?? 60,
    });
  });

  const skill = spec.skill;
  const slots = characterCreationTradeSkillSlots();
  const skillSlots = slots.length > 0
    ? slots
    : characterCreationView.skillIds.map((skillId, index) => ({
        index,
        skillId: normalizeNullableNumber(skillId),
        slider: { value: characterCreationView.skillValues[index], min: 0, max: 50 },
      }));
  skillSlots.forEach((slot, fallbackIndex) => {
    const index = Number.isInteger(slot.index) ? slot.index : fallbackIndex;
    const y = skill.y + index * skill.rowGap;
    drawCharacterCreationSkillSelector(context, {
      id: `create-skill-${index}`,
      x: skill.x,
      y,
      width: skill.width,
      height: 24,
      index,
      skillId: slot.skillId,
      label: slot.label,
      missing: slot.missing,
      duplicate: slot.duplicate,
      disabledReason: slot.disabledReason,
    });
    drawCharacterCreationSlider(context, {
      id: `create-skill-value-${index}`,
      x: skill.x,
      y: y + 28,
      width: 94,
      value: slot.slider?.value ?? characterCreationView.skillValues[index],
      action: "createSetSkillValue",
      index,
      min: slot.slider?.min ?? 0,
      max: slot.slider?.max ?? 50,
    });
  });
  drawCharacterCreationSkillPicker(context, skill);
}

function drawCharacterCreationSkillSelector(context, selector) {
  const controlId = selector.id;
  const hovered = loginGumpRuntime.hoveredControlId === controlId;
  const pressed = loginGumpRuntime.pressedControlId === controlId;
  const selected = characterCreationSkillPickerIndex === selector.index;
  const option = Number.isFinite(Number(selector.skillId)) && String(selector.skillId) !== "" ? skillOptionById(selector.skillId) : null;
  const label = selector.label || option?.name || "Click here";
  const invalid = Boolean(selector.duplicate || selector.disabledReason);
  drawResizePic(context, "classic-text-input", selector.x, selector.y, selector.width, selector.height, {
    edge: 9,
    fallbackColor: "rgba(238, 232, 206, 0.86)",
  });
  if (hovered || pressed || selected) {
    context.save();
    context.fillStyle = pressed ? "rgba(74, 68, 68, 0.62)" : selected ? "rgba(126, 122, 114, 0.52)" : "rgba(154, 148, 138, 0.38)";
    context.fillRect(selector.x + 4, selector.y + 4, selector.width - 8, selector.height - 8);
    context.restore();
  }
  drawLoginText(context, label, selector.x + 8, selector.y + 3, {
    font: 13,
    hue: invalid ? "#81776b" : "#282626",
    uoFont: 9,
    uoHue: invalid ? 0x03b2 : hovered || selected ? 0x0021 : 0x0000,
    shadow: false,
  });
  addLoginGumpControl({
    id: controlId,
    type: "choice",
    action: "createOpenSkillPicker",
    x: selector.x,
    y: selector.y,
    width: selector.width,
    height: selector.height,
    index: selector.index,
  });
}

function drawCharacterCreationSkillPicker(context, skillSpec) {
  if (characterCreationSkillPickerIndex === null) {
    return;
  }

  const options = characterCreationTradeSkillOptionsForSlot(characterCreationSkillPickerIndex);
  const x = skillSpec.x;
  const y = skillSpec.y;
  const width = skillSpec.width + 20;
  const rowHeight = 15;
  const visibleRows = 13;
  const listHeight = rowHeight * visibleRows;
  const maxScroll = Math.max(0, options.length - visibleRows);
  const scroll = clampInteger(characterCreationSkillPickerScroll, 0, maxScroll, 0);
  characterCreationSkillPickerScroll = scroll;

  context.save();
  context.fillStyle = "rgba(231, 228, 204, 0.96)";
  context.fillRect(x, y, width, listHeight);
  context.strokeStyle = "rgba(20, 18, 17, 0.85)";
  context.lineWidth = 1;
  context.strokeRect(x + 0.5, y + 0.5, width - 1, listHeight - 1);
  context.restore();

  for (let row = 0; row < visibleRows; row += 1) {
    const optionIndex = scroll + row;
    const option = options[optionIndex];
    if (!option) {
      continue;
    }
    const optionY = y + row * rowHeight;
    const controlId = `create-skill-option-${option.id}`;
    const selected = option.selected === true;
    const disabled = option.enabled === false;
    const duplicate = option.duplicate === true;
    const hovered = loginGumpRuntime.hoveredControlId === controlId;
    if (selected || hovered) {
      context.save();
      context.fillStyle = selected ? "rgba(126, 122, 114, 0.72)" : "rgba(154, 148, 138, 0.46)";
      context.fillRect(x + 2, optionY, width - 22, rowHeight);
      context.restore();
    }
    drawLoginText(context, option.label || option.name || `Skill ${option.id}`, x + 6, optionY - 1, {
      font: 11,
      hue: disabled || duplicate ? "#81776b" : "#282626",
      uoFont: 9,
      uoHue: disabled ? 0x0386 : selected || hovered ? 0x0021 : duplicate ? 0x03b2 : 0x0000,
      shadow: false,
    });
    if (!disabled) {
      addLoginGumpControl({
        id: controlId,
        type: "choice",
        action: "createChooseSkill",
        x,
        y: optionY,
        width: width - 18,
        height: rowHeight,
        index: characterCreationSkillPickerIndex,
        skillId: option.id,
      });
    }
  }

  drawCharacterCreationSkillPickerScrollButton(context, {
    id: "create-skill-scroll-up",
    x: x + width - 18,
    y,
    width: 18,
    height: 20,
    label: "▲",
    delta: -3,
    disabled: scroll <= 0,
  });
  drawCharacterCreationSkillPickerScrollButton(context, {
    id: "create-skill-scroll-down",
    x: x + width - 18,
    y: y + listHeight - 20,
    width: 18,
    height: 20,
    label: "▼",
    delta: 3,
    disabled: scroll >= maxScroll,
  });
}

function drawCharacterCreationSkillPickerScrollButton(context, button) {
  const hovered = loginGumpRuntime.hoveredControlId === button.id;
  context.save();
  context.globalAlpha = button.disabled ? 0.45 : 1;
  context.fillStyle = hovered ? "rgba(190, 165, 80, 0.82)" : "rgba(140, 111, 36, 0.82)";
  context.fillRect(button.x, button.y, button.width, button.height);
  context.strokeStyle = "rgba(244, 239, 224, 0.55)";
  context.strokeRect(button.x + 0.5, button.y + 0.5, button.width - 1, button.height - 1);
  context.restore();
  drawLoginText(context, button.label, button.x + button.width / 2, button.y + 2, {
    font: 10,
    hue: "#111",
    align: "center",
    shadow: false,
  });
  if (!button.disabled) {
    addLoginGumpControl({
      id: button.id,
      type: "choice",
      action: "createScrollSkillPicker",
      x: button.x,
      y: button.y,
      width: button.width,
      height: button.height,
      delta: button.delta,
    });
  }
}

function drawCharacterCreationSlider(context, slider) {
  const value = clampInteger(Number.parseInt(String(slider.value), 10), slider.min, slider.max, slider.min);
  const range = Math.max(1, slider.max - slider.min);
  const ratio = (value - slider.min) / range;
  const knobCenterX = slider.x + Math.round(ratio * slider.width);
  const drawn = drawMetalRecessedSlider(context, slider.x, slider.y, slider.width, knobCenterX);

  if (!drawn) {
    context.save();
    context.strokeStyle = "rgba(244, 239, 224, 0.62)";
    context.lineWidth = 2;
    context.beginPath();
    context.moveTo(slider.x, slider.y + 8);
    context.lineTo(slider.x + slider.width, slider.y + 8);
    context.stroke();
    context.fillStyle = "#c8b27a";
    context.beginPath();
    context.arc(knobCenterX, slider.y + 8, 6, 0, Math.PI * 2);
    context.fill();
    context.restore();
  }

  drawLoginText(context, String(value), slider.x + slider.width + 16, slider.y - 2, {
    font: 13,
    hue: LOGIN_GUMP_TEXT.white,
    uoFont: 1,
    uoHue: 0x0001,
    align: "left",
  });

  addLoginGumpControl({
    id: slider.id,
    type: "slider",
    action: slider.action,
    x: slider.x - 4,
    y: slider.y - 6,
    width: slider.width + 8,
    height: 28,
    trackX: slider.x,
    trackWidth: slider.width,
    min: slider.min,
    max: slider.max,
    field: slider.field,
    index: slider.index,
  });
}

function drawCharacterCreationCity(context) {
  const cityView = characterCreationView.cityView || createEmptyCharacterCreationCityView();
  const map = cityView.map || createEmptyCharacterCreationCityView().map;
  if (map.key) {
    drawGumpImage(context, map.key, map.x, map.y, null, null, {
      fallbackRect: { x: map.x, y: map.y, width: map.width, height: map.height },
      fallbackColor: "rgba(98, 103, 91, 0.68)",
    });
  }
  if (map.frameKey) {
    drawGumpImage(context, map.frameKey, map.frameX ?? 57, map.frameY ?? 49, null, null, {
      fallbackRect: { x: map.frameX ?? 57, y: map.frameY ?? 49, width: 392, height: 394 },
      fallbackColor: "rgba(244, 239, 224, 0.14)",
    });
  }
  if (map.facetLabel) {
    drawLoginText(context, map.facetLabel, 240, 440, {
      font: 13,
      hue: LOGIN_GUMP_TEXT.normalHue,
      uoFont: 0,
      uoHue: 0x0481,
      shadow: true,
    });
  }

  (cityView.entries || []).forEach((city) => {
    drawCharacterCreationCityControl(context, city, {
      selected: city.selected === true,
      hovered: loginGumpRuntime.hoveredControlId === `create-city-${city.cityIndex}`,
      normalKey: cityView.buttonNormalKey,
      pressedKey: cityView.buttonPressedKey,
      hoverKey: cityView.buttonHoverKey,
    });
  });

  preworldHtmlControlHost.draw(context);
}

function drawCharacterCreationCityControl(context, city, options = {}) {
  const controlId = `create-city-${city.cityIndex}`;
  const selected = Boolean(options.selected);
  const hovered = Boolean(options.hovered);
  const buttonKey = selected
    ? options.pressedKey
    : hovered
      ? options.hoverKey
      : options.normalKey;
  drawGumpImage(context, buttonKey, city.buttonX, city.buttonY, null, null, {
    fallbackRect: { x: city.buttonX, y: city.buttonY, width: 15, height: 15 },
    fallbackColor: selected ? "#8a1731" : "#e2d49d",
  });

  const label = city.cityName || "City";
  const labelOptions = {
    font: 13,
    hue: selected || hovered ? LOGIN_GUMP_TEXT.selectedHue : "#1d1611",
    uoFont: 3,
    uoHue: selected ? 0x0481 : hovered ? 0x0099 : 0x0058,
    shadow: true,
  };
  const width = measureLoginTextWidth(context, label, labelOptions);
  let labelX = city.labelX;
  if (labelX + width >= 383) {
    labelX -= 60;
  }
  const labelY = city.labelY;
  drawLoginText(context, label, labelX, labelY, labelOptions);

  addLoginGumpControl({
    id: controlId,
    type: "choice",
    action: "createChooseCity",
    x: Math.min(city.buttonX, labelX),
    y: labelY,
    width: Math.max(18, Math.max(city.buttonX + 20, labelX + width) - Math.min(city.buttonX, labelX)),
    height: 42,
    value: String(city.cityIndex),
  });
}

function drawCharacterCreationPanel(context, title, options = {}) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterCreation;
  drawResizePic(context, "character-selection-panel", spec.panel.x, spec.panel.y, spec.panel.width, spec.panel.height, {
    edge: 24,
    fallbackColor: "rgba(132, 132, 121, 0.82)",
    tileCenter: true,
  });
  drawCharacterCreationTopOrnaments(context);
  if (options.titleRole) {
    drawPreworldTextBlockText(context, options.titleRole, title, spec.title.x, spec.title.y, 340, 28, {
      fallbackHue: LOGIN_GUMP_TEXT.white,
    });
  } else {
    drawLoginText(context, title, spec.title.x, spec.title.y, {
      font: 18,
      hue: LOGIN_GUMP_TEXT.white,
    });
  }
}

function drawCharacterCreationNavigation(context) {
  const spec = LOGIN_GUMP_LAYOUT_SPECS.characterCreation;
  const step = CHARACTER_CREATE_STEPS[characterCreationStep] || "appearance";
  const isCity = step === "city";
  const isProfession = step === "profession";
  const locked = characterCreationActionLocked();
  drawButton(context, {
    id: "create-prev",
    key: "classic-prev-normal",
    x: spec.prev.x,
    y: spec.prev.y,
    width: 22,
    height: 28,
    label: "",
    disabled: characterActionInFlight || worldRuntimeReady(),
    action: "createPrev",
  });
  if (isProfession) {
    return;
  }
  drawButton(context, {
    id: isCity ? "create-finish" : "create-next",
    key: "classic-next-normal",
    x: spec.next.x,
    y: spec.next.y,
    width: 22,
    height: 28,
    label: "",
    disabled: locked,
    action: isCity ? "createFinish" : "createNext",
  });
}

function drawChoiceBox(context, choice) {
  const hovered = loginGumpRuntime.hoveredControlId === choice.id;
  const selected = Boolean(choice.selected);
  const disabled = Boolean(choice.disabled);
  context.save();
  context.globalAlpha = disabled ? 0.48 : 1;
  context.fillStyle = selected ? "rgba(138, 23, 49, 0.32)" : hovered ? "rgba(244, 239, 224, 0.14)" : "rgba(20, 18, 17, 0.42)";
  context.fillRect(choice.x, choice.y, choice.width, choice.height);
  context.strokeStyle = selected ? "#e8cf73" : "rgba(244, 239, 224, 0.38)";
  context.lineWidth = selected ? 2 : 1;
  context.strokeRect(choice.x + 0.5, choice.y + 0.5, choice.width - 1, choice.height - 1);
  drawLoginText(context, choice.label, choice.x + 8, choice.y + 5, {
    font: Math.min(16, Math.max(12, choice.height * 0.38)),
    hue: selected ? LOGIN_GUMP_TEXT.selectedHue : LOGIN_GUMP_TEXT.normalHue,
    shadow: true,
  });
  if (choice.subtitle) {
    drawWrappedLoginText(context, choice.subtitle, choice.x + 8, choice.y + 24, choice.width - 16, 11, "#efe2bd");
  }
  context.restore();
  if (!disabled && choice.action) {
    addLoginGumpControl({
      id: choice.id,
      type: "choice",
      action: choice.action,
      x: choice.x,
      y: choice.y,
      width: choice.width,
      height: choice.height,
      value: choice.value,
      index: choice.index,
    });
  }
}

function drawValueStepper(context, stepper) {
  drawLoginText(context, String(stepper.value), stepper.x + stepper.width / 2, stepper.y + 2, {
    font: 15,
    hue: LOGIN_GUMP_TEXT.white,
    align: "center",
  });
  drawButton(context, {
    id: `${stepper.id}-minus`,
    key: "",
    x: stepper.x,
    y: stepper.y,
    width: 24,
    height: 22,
    label: "-",
    disabled: stepper.value <= stepper.min,
    action: stepper.action,
    tone: "#7a2b32",
  });
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].delta = -5;
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].field = stepper.field;
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].index = stepper.index;
  drawButton(context, {
    id: `${stepper.id}-plus`,
    key: "",
    x: stepper.x + stepper.width - 24,
    y: stepper.y,
    width: 24,
    height: 22,
    label: "+",
    disabled: stepper.value >= stepper.max,
    action: stepper.action,
    tone: "#2e6d3c",
  });
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].delta = 5;
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].field = stepper.field;
  loginGumpRuntime.controls[loginGumpRuntime.controls.length - 1].index = stepper.index;
}

function drawWrappedLoginText(context, text, x, y, width, fontSize, hue) {
  const words = String(text || "").split(/\s+/).filter(Boolean);
  let line = "";
  let lineY = y;
  context.save();
  context.font = `700 ${fontSize}px Georgia, "Times New Roman", serif`;
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (context.measureText(candidate).width > width && line) {
      drawLoginText(context, line, x, lineY, { font: fontSize, hue, shadow: true });
      line = word;
      lineY += fontSize + 4;
    } else {
      line = candidate;
    }
  }
  if (line) {
    drawLoginText(context, line, x, lineY, { font: fontSize, hue, shadow: true });
  }
  context.restore();
}

function characterCreationCityAssetsReady() {
  if (characterCreationView?.step !== "appearance" && !preworldRuntime?.official_profession_catalog_ready()) return false;
  if (characterCreationView?.step === "city" && !cityTextHost.getState().ready) return false;
  return unavailableLoginGumpKeys(creationCityCriticalKeys(characterCreationView)).length === 0;
}

function characterCreationActionLocked() {
  return (
    gatewaySocket?.readyState !== WebSocket.OPEN ||
    !wasmApi ||
    characterActionInFlight ||
    worldRuntimeReady() ||
    !canCreateCharacter() ||
    !characterCreationCityAssetsReady()
  );
}

function drawArrowButtons(context, scope) {
  const spec =
    scope === "server" ? LOGIN_GUMP_LAYOUT_SPECS.serverSelection : LOGIN_GUMP_LAYOUT_SPECS.characterSelection;
  drawButton(context, {
    id: `${scope}-back`,
    key: "classic-prev-normal",
    hoverKey: "classic-prev-hover",
    pressedKey: "classic-prev-pressed",
    x: spec.prev.x,
    y: spec.prev.y,
    width: 22,
    height: 28,
    label: "",
    disabled: false,
    action: scope === "server" ? "serverBack" : "characterBack",
  });
  drawButton(context, {
    id: `${scope}-next`,
    key: "classic-next-normal",
    hoverKey: "classic-next-hover",
    pressedKey: "classic-next-pressed",
    x: spec.next.x,
    y: spec.next.y,
    width: 22,
    height: 28,
    label: "",
    disabled:
      scope === "server"
        ? !(gatewaySocket?.readyState === WebSocket.OPEN && Boolean(selectedServerOption()) && Boolean(wasmApi))
        : !canPlaySelectedCharacter(),
    action: scope === "server" ? "serverNext" : "characterNext",
  });
}

function drawServerEntry(context, server, rect) {
  const hovered = loginGumpRuntime.hoveredControlId === `server-${server.index}`;
  const selected = Boolean(rect.selected);
  const highlighted = hovered || selected;
  const hue = highlighted ? LOGIN_GUMP_TEXT.serverRowSelected : LOGIN_GUMP_TEXT.serverRowNormal;
  const uoHue = highlighted ? LOGIN_GUMP_UO_HUES.serverEntrySelected : LOGIN_GUMP_UO_HUES.serverEntryNormal;
  const textOptions = { font: 16, hue, uoFont: 5, uoHue, shadow: highlighted };
  const latency = server.latencyText ?? server.latency ?? "-";
  const packetLoss = server.packetLossText ?? server.packetLoss ?? "-";

  drawLoginText(context, server.name || "Shard", rect.x + 74, rect.y, textOptions);
  drawLoginText(context, String(latency), rect.x + 250, rect.y, textOptions);
  drawLoginText(context, String(packetLoss), rect.x + 320, rect.y, textOptions);
  addLoginGumpControl({
    id: `server-${server.index}`,
    type: "serverEntry",
    action: "serverSelect",
    x: rect.x,
    y: rect.y,
    width: rect.width,
    height: rect.height,
    serverIndex: server.index,
    disabled: Boolean(server.disabled) || !(gatewaySocket?.readyState === WebSocket.OPEN && Boolean(wasmApi)),
  });
}

function drawCharacterEntry(context, character, rect) {
  const hovered = loginGumpRuntime.hoveredControlId === `character-${character.slot}`;
  const selected = Boolean(rect.selected);
  const highlighted = hovered || selected;
  const hue = highlighted ? LOGIN_GUMP_TEXT.characterRowSelected : LOGIN_GUMP_TEXT.characterRowNormal;
  const uoHue = highlighted ? LOGIN_GUMP_UO_HUES.characterEntrySelected : LOGIN_GUMP_UO_HUES.characterEntryNormal;
  drawResizePic(context, "classic-text-input", rect.x, rect.y, rect.width, rect.height, {
    edge: 9,
    fallbackColor: "rgba(238, 232, 206, 0.8)",
  });
  drawLoginText(context, character.name, rect.x + 135, rect.y, {
    font: 18,
    hue,
    uoFont: 5,
    uoHue,
    align: "center",
    shadow: highlighted,
  });
  addLoginGumpControl({
    id: `character-${character.slot}`,
    type: "characterEntry",
    action: "characterSelect",
    x: rect.x,
    y: rect.y,
    width: rect.width,
    height: rect.height,
    character,
    disabled: Boolean(character.disabled) || characterSelectionActionLocked(),
  });
}

function loginTextEntryRuntimeState(textEntry) {
  return preworldTextEntryHost.runtimeState(textEntry);
}

function loginTextEntrySelectionRange(textEntry) {
  return preworldTextEntryHost.selectionRange(textEntry);
}

function updatePreworldTextEntryRuntime(action, label) {
  return preworldTextEntryHost.updateRuntime(action, label);
}

function collapseLoginTextEntrySelection(textEntry, index) {
  return preworldTextEntryHost.collapseSelection(textEntry, index);
}

function selectLoginTextEntryRange(textEntry, anchor, caret) {
  return preworldTextEntryHost.selectRange(textEntry, anchor, caret);
}

function insertLoginTextEntryText(textEntry, text) {
  return preworldTextEntryHost.insertText(textEntry, text);
}

function moveLoginTextEntryCaret(textEntry, nextCaret, extendSelection = false) {
  return preworldTextEntryHost.moveCaret(textEntry, nextCaret, extendSelection);
}

function selectAllLoginTextEntry(textEntry) {
  return preworldTextEntryHost.selectAll(textEntry);
}

function selectLoginTextEntryWord(textEntry, index = 0) {
  return preworldTextEntryHost.selectWord(textEntry, index);
}

function loginTextEntryIndexFromPoint(_context, control, point) {
  return preworldTextEntryHost.indexFromPoint(control, point);
}

function getPreworldTextEntryDrawPlan(textEntry) {
  return preworldTextEntryHost.drawPlan(textEntry);
}

function drawTextEntry(context, entry) {
  preworldTextEntryHost.draw(context, entry);
}

function drawCheckbox(context, checkbox) {
  const key = checkbox.checked ? "classic-checkbox-on" : "classic-checkbox-off";
  drawGumpImage(context, key, checkbox.x, checkbox.y, 20, 20, {
    fallbackRect: { x: checkbox.x, y: checkbox.y, width: 20, height: 20 },
  });
  if (!drawClientUiText(context, { resourceRole: "login-checkbox", text: ensurePreworldRuntime().localized_client_label(checkbox.label), x: checkbox.x + 27, y: checkbox.y + 2, width: (checkbox.width || 160) - 27, height: 18 }))
  drawLoginText(context, checkbox.label, checkbox.x + 27, checkbox.y + 2, {
    font: 14,
    hue: LOGIN_GUMP_TEXT.normalHue,
    uoFont: 9,
    uoHue: 0x0481,
  });
  addLoginGumpControl({
    id: checkbox.id,
    type: "checkbox",
    action: checkbox.action,
    x: checkbox.x,
    y: checkbox.y,
    width: checkbox.width || 160,
    height: 22,
  });
}

function drawMetalRecessedSlider(context, x, y, width, knobCenterX) {
  const left = loginGumpImage("modern-slider-left");
  const middle = loginGumpImage("modern-slider-middle");
  const right = loginGumpImage("modern-slider-right");
  const knob = loginGumpImage("modern-slider-knob");
  if (!left || !middle || !right || !knob) {
    return false;
  }

  context.drawImage(left, x, y);
  const middleX = x + left.width;
  const middleWidth = Math.max(0, width - left.width - right.width);
  drawTiledImagePart(context, middle, 0, 0, middle.width, middle.height, middleX, y, middleWidth, middle.height);
  context.drawImage(right, x + width - right.width, y);

  const knobX = Math.max(x, Math.min(x + width - knob.width, knobCenterX - Math.floor(knob.width / 2)));
  context.drawImage(knob, knobX, y);
  return true;
}

function drawButton(context, button) {
  const hovered = loginGumpRuntime.hoveredControlId === button.id;
  const pressed = loginGumpRuntime.pressedControlId === button.id;
  const disabled = Boolean(button.disabled);
  const imageKey = chooseButtonImageKey(button, { hovered, pressed, disabled });
  const image = loginGumpImage(imageKey) || loginGumpImage(button.key);
  const width = image?.width || button.width;
  const height = image?.height || button.height;

  context.save();
  context.globalAlpha = disabled ? 0.42 : 1;
  if (image) {
    if ((hovered || pressed) && imageKey === button.key) {
      context.filter = pressed ? "brightness(0.88)" : "brightness(1.16)";
    }
    context.drawImage(image, button.x, button.y, width, height);
    context.filter = "none";
  } else if (button.requiredImage) {
    drawMissingGumpButton(context, button.x, button.y, width, height, imageKey || button.key);
  } else {
    drawFallbackButton(context, button.x, button.y, width, height, button.label, {
      hovered,
      pressed,
      disabled,
      tone: button.tone,
      round: button.round,
    });
  }
  context.restore();

  if (!image && button.label) {
    drawLoginText(context, button.label, button.x + width / 2, button.y + Math.max(5, height * 0.22), {
      font: Math.min(18, Math.max(11, height * 0.55)),
      hue: disabled ? "rgba(20, 14, 8, 0.6)" : "#1c1207",
      align: "center",
      shadow: false,
    });
  }

  addLoginGumpControl({
    id: button.id,
    type: "button",
    action: button.action,
    sortKey: button.sortKey,
    x: button.x,
    y: button.y,
    width,
    height,
    disabled,
  });
}

function drawMissingGumpButton(context, x, y, width, height, key) {
  context.save();
  context.fillStyle = "rgba(18, 12, 18, 0.92)";
  context.fillRect(x, y, width, height);
  context.strokeStyle = "rgba(255, 70, 150, 0.95)";
  context.lineWidth = 1;
  context.strokeRect(x + 0.5, y + 0.5, width - 1, height - 1);
  context.fillStyle = "rgba(255, 210, 235, 0.95)";
  context.font = "8px monospace";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillText("missing", x + width / 2, y + height / 2 - 4);
  context.fillText(String(key || "gump").slice(0, 10), x + width / 2, y + height / 2 + 6);
  context.restore();
}

function chooseButtonImageKey(button, state) {
  if (!state.disabled && state.pressed && button.pressedKey) {
    return button.pressedKey;
  }
  if (!state.disabled && state.hovered && button.hoverKey) {
    return button.hoverKey;
  }
  if (!state.disabled && button.blinkKey) {
    const interval = Math.max(1, button.blinkMs || 1000);
    if (Math.floor(performance.now() / interval) % 2 === 1) {
      return button.blinkKey;
    }
  }
  return button.key;
}

function drawFallbackButton(context, x, y, width, height, label, options = {}) {
  const radius = options.round ? width / 2 : Math.min(10, height / 2);
  const gradient = context.createLinearGradient(x, y, x, y + height);
  const tone = options.tone || "#c09a49";
  gradient.addColorStop(0, options.pressed ? "#6f5426" : "#f0d276");
  gradient.addColorStop(0.52, tone);
  gradient.addColorStop(1, options.hovered ? "#e6ca70" : "#705623");
  context.fillStyle = gradient;
  roundedRect(context, x, y, width, height, radius);
  context.fill();
  context.strokeStyle = "rgba(39, 26, 9, 0.72)";
  context.lineWidth = 2;
  roundedRect(context, x, y, width, height, radius);
  context.stroke();
  if (!label) {
    context.fillStyle = "rgba(255,255,255,0.6)";
    context.beginPath();
    context.arc(x + width / 2, y + height / 2, Math.max(3, Math.min(width, height) * 0.22), 0, Math.PI * 2);
    context.fill();
  }
}

function drawGumpImage(context, key, x, y, width = null, height = null, options = {}) {
  const image = loginGumpImage(key);
  if (image) {
    context.drawImage(image, x, y, width ?? image.width, height ?? image.height);
    return true;
  }

  if (options.fallback === false) {
    return false;
  }

  const rect = options.fallbackRect || { x, y, width: width || 80, height: height || 40 };
  context.fillStyle = options.fallbackColor || "rgba(62, 54, 42, 0.72)";
  context.fillRect(rect.x, rect.y, rect.width, rect.height);
  context.strokeStyle = "rgba(218, 190, 114, 0.28)";
  context.strokeRect(rect.x + 0.5, rect.y + 0.5, rect.width - 1, rect.height - 1);
  return false;
}

function drawResizePic(context, key, x, y, width, height, options = {}) {
  if (drawOfficialResizePic(context, key, x, y, width, height)) {
    return;
  }

  if (options.requireOfficial || isLoginGumpResizePicKey(key)) {
    drawMissingResizePic(context, key, x, y, width, height, options);
    return;
  }

  const image = loginGumpImage(key);
  if (!image) {
    drawMissingResizePic(context, key, x, y, width, height, options);
    return;
  }

  const edge = Math.min(options.edge || 12, Math.floor(image.width / 3), Math.floor(image.height / 3), width / 2, height / 2);
  drawNineSlice(context, image, x, y, width, height, edge, {
    tileCenter: Boolean(options.tileCenter),
  });
}

function drawMissingResizePic(context, key, x, y, width, height, options = {}) {
  context.fillStyle = options.fallbackColor || "rgba(236, 230, 202, 0.72)";
  context.fillRect(x, y, width, height);
  context.strokeStyle = "rgba(46, 36, 20, 0.58)";
  context.strokeRect(x + 0.5, y + 0.5, width - 1, height - 1);
  context.save();
  context.font = "700 8px monospace";
  context.textAlign = "center";
  context.textBaseline = "middle";
  context.fillStyle = "rgba(50, 42, 32, 0.72)";
  context.fillText(`missing ${key}`, x + width / 2, y + height / 2);
  context.restore();
}

function drawOfficialResizePic(context, key, x, y, width, height) {
  const surface = officialResizePicSurface(key, width, height);
  if (!surface) {
    return false;
  }
  context.drawImage(surface, x, y);
  return true;
}

function officialResizePicSurface(key, width, height) {
  const surfaceWidth = Math.max(1, Math.ceil(width));
  const surfaceHeight = Math.max(1, Math.ceil(height));
  const cacheKey = `${key}:${surfaceWidth}x${surfaceHeight}`;
  const cached = loginResizePicSurfaceCache.get(cacheKey);
  if (cached) {
    return cached;
  }
  const texture0 = loginGumpImage(key);
  const texture1 = loginGumpImage(`${key}-part-1`);
  const texture2 = loginGumpImage(`${key}-part-2`);
  const texture3 = loginGumpImage(`${key}-part-3`);
  const texture4 = loginGumpImage(`${key}-part-5`);
  const texture5 = loginGumpImage(`${key}-part-6`);
  const texture6 = loginGumpImage(`${key}-part-7`);
  const texture7 = loginGumpImage(`${key}-part-8`);
  const texture8 = loginGumpImage(`${key}-part-4`);
  const textures = [texture0, texture1, texture2, texture3, texture4, texture5, texture6, texture7, texture8];
  if (textures.some((texture) => !texture)) {
    return null;
  }

  const surface = document.createElement("canvas");
  surface.width = surfaceWidth;
  surface.height = surfaceHeight;
  const context = surface.getContext("2d", { alpha: true });
  if (!context) {
    return null;
  }
  context.imageSmoothingEnabled = false;

  const offsetTop = Math.max(texture0.height, texture2.height) - texture1.height;
  const offsetBottom = Math.max(texture5.height, texture7.height) - texture6.height;
  const offsetLeft = Math.abs(Math.max(texture0.width, texture5.width) - texture2.width);
  const offsetRight = Math.max(texture2.width, texture7.width) - texture4.width;

  context.save();
  context.beginPath();
  context.rect(0, 0, surfaceWidth, surfaceHeight);
  context.clip();
  context.drawImage(texture0, 0, 0);
  drawTiledImagePart(context, texture1, 0, 0, texture1.width, texture1.height, texture0.width, 0, surfaceWidth - texture0.width - texture2.width, texture1.height);
  context.drawImage(texture2, surfaceWidth - texture2.width, offsetTop);
  drawTiledImagePart(context, texture3, 0, 0, texture3.width, texture3.height, 0, texture0.height, texture3.width, surfaceHeight - texture0.height - texture5.height);
  drawTiledImagePart(context, texture4, 0, 0, texture4.width, texture4.height, surfaceWidth - texture4.width, texture2.height, texture4.width, surfaceHeight - texture2.height - texture7.height);
  context.drawImage(texture5, 0, surfaceHeight - texture5.height);
  drawTiledImagePart(context, texture6, 0, 0, texture6.width, texture6.height, texture5.width, surfaceHeight - texture6.height - offsetBottom, surfaceWidth - texture5.width - texture7.width, texture6.height);
  context.drawImage(texture7, surfaceWidth - texture7.width, surfaceHeight - texture7.height);
  drawTiledImagePart(context, texture8, 0, 0, texture8.width, texture8.height, texture0.width, texture0.height, (surfaceWidth - texture0.width - texture2.width) + offsetLeft + offsetRight, surfaceHeight - texture2.height - texture7.height);
  context.restore();
  if (loginResizePicSurfaceCache.size >= LOGIN_RESIZE_PIC_SURFACE_CACHE_CAPACITY) {
    const oldestKey = loginResizePicSurfaceCache.keys().next().value;
    loginResizePicSurfaceCache.delete(oldestKey);
  }
  loginResizePicSurfaceCache.set(cacheKey, surface);
  return surface;
}

function drawNineSlice(context, image, x, y, width, height, edge, options = {}) {
  const sw = image.width;
  const sh = image.height;
  const centerSourceWidth = Math.max(1, sw - edge * 2);
  const centerSourceHeight = Math.max(1, sh - edge * 2);
  const centerDestWidth = Math.max(1, width - edge * 2);
  const centerDestHeight = Math.max(1, height - edge * 2);

  context.drawImage(image, 0, 0, edge, edge, x, y, edge, edge);
  if (options.tileCenter) {
    drawTiledImagePart(context, image, edge, 0, centerSourceWidth, edge, x + edge, y, centerDestWidth, edge);
  } else {
    context.drawImage(image, edge, 0, centerSourceWidth, edge, x + edge, y, centerDestWidth, edge);
  }
  context.drawImage(image, sw - edge, 0, edge, edge, x + width - edge, y, edge, edge);
  if (options.tileCenter) {
    drawTiledImagePart(context, image, 0, edge, edge, centerSourceHeight, x, y + edge, edge, centerDestHeight);
    drawTiledImagePart(
      context,
      image,
      edge,
      edge,
      centerSourceWidth,
      centerSourceHeight,
      x + edge,
      y + edge,
      centerDestWidth,
      centerDestHeight,
    );
    drawTiledImagePart(
      context,
      image,
      sw - edge,
      edge,
      edge,
      centerSourceHeight,
      x + width - edge,
      y + edge,
      edge,
      centerDestHeight,
    );
  } else {
    context.drawImage(image, 0, edge, edge, centerSourceHeight, x, y + edge, edge, centerDestHeight);
    context.drawImage(
      image,
      edge,
      edge,
      centerSourceWidth,
      centerSourceHeight,
      x + edge,
      y + edge,
      centerDestWidth,
      centerDestHeight,
    );
    context.drawImage(
      image,
      sw - edge,
      edge,
      edge,
      centerSourceHeight,
      x + width - edge,
      y + edge,
      edge,
      centerDestHeight,
    );
  }
  context.drawImage(image, 0, sh - edge, edge, edge, x, y + height - edge, edge, edge);
  if (options.tileCenter) {
    drawTiledImagePart(
      context,
      image,
      edge,
      sh - edge,
      centerSourceWidth,
      edge,
      x + edge,
      y + height - edge,
      centerDestWidth,
      edge,
    );
  } else {
    context.drawImage(image, edge, sh - edge, centerSourceWidth, edge, x + edge, y + height - edge, centerDestWidth, edge);
  }
  context.drawImage(image, sw - edge, sh - edge, edge, edge, x + width - edge, y + height - edge, edge, edge);
}

function drawTiledImagePart(context, image, sx, sy, sw, sh, dx, dy, dw, dh) {
  if (dw <= 0 || dh <= 0 || sw <= 0 || sh <= 0) {
    return;
  }

  for (let yOffset = 0; yOffset < dh; yOffset += sh) {
    const tileHeight = Math.min(sh, dh - yOffset);
    for (let xOffset = 0; xOffset < dw; xOffset += sw) {
      const tileWidth = Math.min(sw, dw - xOffset);
      context.drawImage(image, sx, sy, tileWidth, tileHeight, dx + xOffset, dy + yOffset, tileWidth, tileHeight);
    }
  }
}

function roundedRect(context, x, y, width, height, radius) {
  context.beginPath();
  context.moveTo(x + radius, y);
  context.lineTo(x + width - radius, y);
  context.quadraticCurveTo(x + width, y, x + width, y + radius);
  context.lineTo(x + width, y + height - radius);
  context.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  context.lineTo(x + radius, y + height);
  context.quadraticCurveTo(x, y + height, x, y + height - radius);
  context.lineTo(x, y + radius);
  context.quadraticCurveTo(x, y, x + radius, y);
  context.closePath();
}

function drawLoginText(context, text, x, y, options = {}) {
  if (drawUoFontText(context, text, x, y, options)) {
    return;
  }

  const fontSize = options.font || 16;
  context.save();
  context.font = `700 ${fontSize}px Georgia, "Times New Roman", serif`;
  context.textAlign = options.align || "left";
  context.textBaseline = "top";
  if (options.shadow !== false) {
    context.fillStyle = options.shadowColor || LOGIN_GUMP_TEXT.shadow;
    context.fillText(text, x + 1, y + 1);
  }
  context.fillStyle = options.hue || LOGIN_GUMP_TEXT.normalHue;
  context.fillText(text, x, y);
  context.restore();
}

function drawUoFontText(context, text, x, y, options = {}) {
  const font = Number.isInteger(options.uoFont) ? options.uoFont : null;
  if (font === null) {
    return false;
  }

  const value = String(text ?? "");
  if (value.length === 0) {
    return true;
  }

  const entry = getUoFontCacheEntry(font, options.uoHue ?? 0, value);
  if (!entry?.ready || !entry.canvas) {
    return false;
  }

  let drawX = x;
  if (options.align === "center") {
    drawX = x - entry.width / 2;
  } else if (options.align === "right" || options.align === "end") {
    drawX = x - entry.width;
  }

  context.save();
  context.imageSmoothingEnabled = false;
  context.globalAlpha = options.alpha ?? 1;
  context.drawImage(entry.canvas, Math.round(drawX), Math.round(y));
  context.restore();
  return true;
}

function measureLoginTextWidth(context, text, options = {}) {
  const value = String(text ?? "");
  if (value.length === 0) {
    return 0;
  }

  const font = Number.isInteger(options.uoFont) ? options.uoFont : null;
  if (font !== null) {
    const entry = getUoFontCacheEntry(font, options.uoHue ?? 0, value);
    if (entry?.ready) {
      return entry.width;
    }
  }

  context.save();
  context.font = `700 ${options.font || 16}px Georgia, "Times New Roman", serif`;
  const width = context.measureText(value).width;
  context.restore();
  return width;
}

function getUoFontCacheEntry(font, hue, text) {
  const runtime = ensurePreworldRuntime();
  if (!loginFontState.ready || !loginFontBytes
    || (!runtime?.render_cached_ascii_font_rgba && !wasmApi?.open_uo_render_ascii_font_rgba)) return null;

  const value = String(text ?? "");
  const key = `${font}:${hue}:${value}`;
  const cached = loginFontRenderCache.get(key);
  if (cached) {
    return cached;
  }

  const entry = {
    key,
    font,
    hue,
    text: value,
    ready: false,
    pending: true,
    failed: false,
    width: 0,
    height: 0,
    canvas: null,
  };
  loginFontRenderCache.set(key, entry);
  refreshLoginFontCacheState();
  renderUoFontCacheEntry(entry);
  return entry;
}

function renderUoFontCacheEntry(entry) {
  try {
    // Font/hue bytes are already resident. Finish this synchronous raster
    // before the caller draws; a deferred miss publishes a diagnostic tile.
    const runtime = ensurePreworldRuntime();
    const bytes = runtime?.render_cached_ascii_font_rgba
      ? runtime.render_cached_ascii_font_rgba(entry.font, entry.text, entry.hue)
      : loginHueBytes && wasmApi?.open_uo_render_ascii_font_hued_rgba
        ? wasmApi.open_uo_render_ascii_font_hued_rgba(
            entry.font,
            entry.text,
            entry.hue,
            loginFontBytes,
            loginHueBytes,
          )
        : wasmApi.open_uo_render_ascii_font_rgba(entry.font, entry.text, entry.hue, loginFontBytes);
    const image = unpackAssetRgba(bytes, "font");
    entry.canvas = assetImageCanvas(image);
    entry.width = image.width;
    entry.height = image.height;
    entry.ready = true;
  } catch (error) {
    entry.failed = true;
    console.warn(`OpenUO UO font render failed for ${entry.key}`, error);
  } finally {
    entry.pending = false;
    refreshLoginFontCacheState();
    preworldTextEntryHost.scheduleRenderCommit();
  }
}

function refreshLoginFontCacheState() {
  const entries = Array.from(loginFontRenderCache.values());
  loginFontState = {
    ...loginFontState,
    rendered: entries.filter((entry) => entry.ready).length,
    pending: entries.filter((entry) => entry.pending).length,
    failures: entries.filter((entry) => entry.failed).length,
    cacheKeys: entries.map((entry) => entry.key),
  };
  window.openUoLoginFonts = loginFontState;
  updateLoginGumpAssetFidelity();
  return true;
}

function addLoginGumpControl(control) {
  loginGumpRuntime.controls.push(control);
}

function bindLoginGumpRuntime() {
  if (!elements.canvas) {
    return;
  }

  elements.canvas.tabIndex = 0;
  elements.canvas.addEventListener("pointermove", handleLoginGumpPointerMove);
  elements.canvas.addEventListener("pointerdown", handleLoginGumpPointerDown);
  elements.canvas.addEventListener("pointerup", handleLoginGumpPointerUp);
  elements.canvas.addEventListener("pointerleave", handleLoginGumpPointerLeave);
  elements.canvas.addEventListener("dblclick", handleLoginGumpDoubleClick);
  elements.canvas.addEventListener("wheel", handleLoginGumpWheel, { passive: false });
  elements.canvas.addEventListener("contextmenu", handleLoginGumpContextMenu);
  window.addEventListener("keydown", handleLoginGumpKeyDown, true);
  window.setInterval(() => {
    if (
      loginGumpRuntimeActive() &&
      (loginScreen === LOGIN_SCREENS.ACCOUNT ||
        (loginScreen === LOGIN_SCREENS.CHARACTER_CREATE && loginGumpRuntime.focusedTextEntry === "create-name"))
    ) {
      renderLoginTextEntryUpdate();
    }
  }, 500);
  window.setInterval(() => {
    if (loginGumpRuntimeActive() && loginScreen === LOGIN_SCREENS.CREDITS) {
      renderLoginGumpRuntime();
    }
  }, LOGIN_GUMP_LAYOUT_SPECS.credits.textScrollMsPerPixel);
}

function handleLoginGumpPointerMove(event) {
  if (!loginGumpRuntimeActive()) {
    loginPointerMoveFrameHost.cancel();
    loginPointerOverlayHost.reset();
    return;
  }
  loginPointerMoveFrameHost.submit(event);
}

function processLoginGumpPointerMove(event) {

  const draggingTextEntry = loginGumpRuntime.textEntryDrag;
  if (draggingTextEntry?.active) {
    const point = loginGumpLogicalPointFromEvent(event);
    const control = loginGumpRuntime.controls.find(
      (candidate) => candidate.type === "textEntry" && candidate.textEntry === draggingTextEntry.textEntry,
    );
    const context = elements.canvas?.getContext("2d");
    if (point && control && context) {
      const caret = loginTextEntryIndexFromPoint(context, control, point);
      if (preworldTextEntryHost.selectRangeIfChanged(control.textEntry, draggingTextEntry.anchor, caret)) {
        renderLoginTextEntryUpdate();
      }
    }
    updateLoginPointerOverlay(event);
    return;
  }

  const draggingHtmlControl = loginGumpRuntime.htmlControlDrag;
  if (draggingHtmlControl?.active) {
    const point = loginGumpLogicalPointFromEvent(event);
    if (point) {
      preworldHtmlControlHost.drag(point);
      renderLoginGumpRuntime();
    }
    updateLoginPointerOverlay(event);
    return;
  }

  const control = loginGumpControlFromPointerEvent(event);
  const nextHovered = control?.id || "";
  if (nextHovered !== loginGumpRuntime.hoveredControlId) {
    const previousType = loginGumpRuntime.controls.find(
      (candidate) => candidate.id === loginGumpRuntime.hoveredControlId)?.type;
    loginGumpRuntime.hoveredControlId = nextHovered;
    if ((previousType && previousType !== "textEntry")
      || (control && control.type !== "textEntry")) renderLoginGumpRuntime();
  }
  updateLoginPointerOverlay(event);
}

function handleLoginGumpPointerDown(event) {
  loginPointerMoveFrameHost.cancel();
  if (!loginGumpRuntimeActive()) {
    return;
  }

  if (event.button === 2 && loginScreen === LOGIN_SCREENS.CREDITS) {
    event.preventDefault();
    closeCreditsGump();
    return;
  }

  if (event.button !== 0) {
    return;
  }

  void syncLoginMusicPlayback();
  const control = loginGumpControlFromPointerEvent(event);
  if (!control || control.disabled) {
    if (characterCreationOpenCombobox || characterCreationOpenColorPicker) {
      characterCreationOpenCombobox = "";
      characterCreationOpenColorPicker = "";
      renderLoginGumpRuntime();
    }
    return;
  }

  event.preventDefault();
  elements.canvas.focus();
  loginGumpRuntime.pressedControlId = control.id;
  if (control.textEntry) {
    const point = loginGumpLogicalPointFromEvent(event);
    const context = elements.canvas?.getContext("2d");
    let changed = false;
    if (point && context) {
      const caret = loginTextEntryIndexFromPoint(context, control, point);
      changed = preworldTextEntryHost.focusAt(control.textEntry, caret);
      loginGumpRuntime.textEntryDrag = { active: true, textEntry: control.textEntry, anchor: caret };
    } else {
      const state = loginTextEntryRuntimeState(control.textEntry);
      changed = preworldTextEntryHost.focusAt(control.textEntry, Number(state.caret) || 0);
    }
    if (changed) renderLoginTextEntryUpdate();
  } else if (control.type === "htmlControlScrollbar" && control.draggable) {
    const point = loginGumpLogicalPointFromEvent(event);
    loginGumpRuntime.htmlControlDrag = { active: true, controlId: control.id };
    if (point) {
      preworldHtmlControlHost.drag(point);
    }
  }
  if (!control.textEntry) renderLoginGumpRuntime();
}

function handleLoginGumpPointerUp(event) {
  loginPointerMoveFrameHost.cancel();
  if (!loginGumpRuntimeActive() || event.button !== 0) {
    return;
  }

  const pressedId = loginGumpRuntime.pressedControlId;
  const control = loginGumpControlFromPointerEvent(event);
  const wasDraggingHtmlControl = Boolean(loginGumpRuntime.htmlControlDrag?.active);
  loginGumpRuntime.textEntryDrag = { active: false, textEntry: "", anchor: 0 };
  loginGumpRuntime.htmlControlDrag = { active: false, controlId: "" };
  loginGumpRuntime.pressedControlId = "";
  if (wasDraggingHtmlControl) {
    renderLoginGumpRuntime();
    return;
  }
  if (!control || control.disabled || control.id !== pressedId) {
    renderLoginGumpRuntime();
    return;
  }

  event.preventDefault();
  if (control.type === "textEntry") {
    return;
  }
  activateLoginGumpControl(control, event);
  renderLoginGumpRuntime();
}

function handleLoginGumpPointerLeave(event) {
  loginPointerMoveFrameHost.cancel();
  if (!loginGumpRuntimeActive()) {
    return;
  }
  loginGumpRuntime.textEntryDrag = { active: false, textEntry: "", anchor: 0 };
  loginGumpRuntime.htmlControlDrag = { active: false, controlId: "" };
  loginGumpRuntime.hoveredControlId = "";
  loginGumpRuntime.pressedControlId = "";
  loginPointerOverlayHost.leave(event);
  window.openUoLoginCursor = null;
  renderLoginGumpRuntime();
}

function handleLoginGumpDoubleClick(event) {
  if (!loginGumpRuntimeActive()) {
    return;
  }

  const control = loginGumpControlFromPointerEvent(event);
  if (!control || control.disabled) {
    return;
  }

  if (control.type === "serverEntry") {
    selectServerOption(control.serverIndex);
    sendPlayServer(loginGumpEventBridge(event));
  } else if (control.type === "characterEntry") {
    selectCharacterCard(control.character);
    sendPlayCharacter(loginGumpEventBridge(event));
  } else if (control.type === "textEntry") {
    setLoginGumpTextFocus(control.textEntry, { preserveSelection: true });
    const point = loginGumpLogicalPointFromEvent(event);
    const context = elements.canvas?.getContext("2d");
    if (point && context) {
      selectLoginTextEntryWord(control.textEntry, loginTextEntryIndexFromPoint(context, control, point));
    } else {
      selectLoginTextEntryWord(control.textEntry);
    }
    renderLoginGumpRuntime();
  }
}

function handleLoginGumpContextMenu(event) {
  if (!loginGumpRuntimeActive()) {
    return;
  }

  event.preventDefault();
  if (loginScreen === LOGIN_SCREENS.CREDITS) {
    closeCreditsGump();
  }
}

function handleLoginGumpWheel(event) {
  if (!loginGumpRuntimeActive()) {
    return;
  }

  const control = loginGumpControlFromPointerEvent(event);
  if (!control || control.disabled) {
    return;
  }

  if (control.type === "htmlControl" || control.type === "htmlControlScrollbar") {
    event.preventDefault();
    preworldHtmlControlHost.wheel(event.deltaY);
    renderLoginGumpRuntime();
    return;
  }

  const delta = event.deltaY < 0 ? 1 : -1;
  if (control.action === "createSetStat") {
    event.preventDefault();
    adjustCharacterCreateStat(control.field, delta);
    renderLoginGumpRuntime();
  } else if (control.action === "createSetSkillValue") {
    event.preventDefault();
    adjustCharacterCreateSkillValue(control.index, delta);
    renderLoginGumpRuntime();
  }
}

function handleLoginGumpKeyDown(event) {
  if (!loginGumpRuntimeActive()) {
    return;
  }

  void syncLoginMusicPlayback();
  if (loginScreen === LOGIN_SCREENS.ACCOUNT) {
    handleAccountLoginGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.SERVER_SELECT) {
    handleServerLoginGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.CHARACTER_SELECT) {
    handleCharacterLoginGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.CHARACTER_CREATE) {
    handleCharacterCreateGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.LOADING || loginScreen === LOGIN_SCREENS.PREWORLD) {
    handleLoadingGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.POPUP) {
    handlePopupGumpKeyDown(event);
  } else if (loginScreen === LOGIN_SCREENS.CREDITS) {
    handleCreditsGumpKeyDown(event);
  }
}

function handleLoadingGumpKeyDown(event) {
  if (event.key === "Escape") {
    event.preventDefault();
  }
}

function handlePopupGumpKeyDown(event) {
  if (event.key === "Enter") {
    event.preventDefault();
    closePopup();
  }
}

function handleCreditsGumpKeyDown(event) {
  if (event.key === "Escape" || event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    closeCreditsGump();
  }
}

function handleAccountLoginGumpKeyDown(event) {
  if (!accountLoginCriticalAssetState().ready || !accountLoginManagedReadinessReady()) {
    return;
  }

  if (event.key === "Enter") {
    event.preventDefault();
    sendLogin(loginGumpEventBridge(event));
    return;
  }

  if (event.key === "Tab") {
    event.preventDefault();
    setLoginGumpTextFocus(loginGumpRuntime.focusedTextEntry === "account" ? "password" : "account");
    return;
  }

  if (handleLoginTextEntryShortcut(event)) {
    return;
  }

  if (event.key === "Backspace") {
    event.preventDefault();
    deleteLoginTextEntryBackward(loginGumpRuntime.focusedTextEntry);
    updateAccountLoginControls();
    renderLoginTextEntryUpdate();
    return;
  }

  if (event.key === "Delete") {
    event.preventDefault();
    deleteLoginTextEntryForward(loginGumpRuntime.focusedTextEntry);
    updateAccountLoginControls();
    renderLoginTextEntryUpdate();
    return;
  }

  if (event.key === "ArrowLeft" || event.key === "ArrowRight" || event.key === "Home" || event.key === "End") {
    event.preventDefault();
    moveLoginTextEntryFromKey(loginGumpRuntime.focusedTextEntry, event);
    renderLoginTextEntryUpdate();
    return;
  }

  if (event.key.length === 1 && !event.metaKey && !event.ctrlKey && !event.altKey) {
    event.preventDefault();
    insertLoginTextEntryText(loginGumpRuntime.focusedTextEntry, event.key);
    updateAccountLoginControls();
    renderLoginTextEntryUpdate();
  }
}

function handleLoginTextEntryShortcut(event) {
  const textEntry = loginGumpRuntime.focusedTextEntry;
  if (!textEntry || (!event.ctrlKey && !event.metaKey)) {
    return false;
  }

  const key = event.key.toLowerCase();
  if (key === "a") {
    event.preventDefault();
    selectAllLoginTextEntry(textEntry);
    renderLoginTextEntryUpdate();
    return true;
  }

  return false;
}

function deleteLoginTextEntryBackward(textEntry) {
  return preworldTextEntryHost.deleteBackward(textEntry);
}

function deleteLoginTextEntryForward(textEntry) {
  return preworldTextEntryHost.deleteForward(textEntry);
}

function moveLoginTextEntryFromKey(textEntry, event) {
  preworldTextEntryHost.moveCaretFromKey(textEntry, event);
}

function handleServerLoginGumpKeyDown(event) {
  if (event.key === "Enter") {
    event.preventDefault();
    sendPlayServer(loginGumpEventBridge(event));
    return;
  }

  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") {
    return;
  }

  event.preventDefault();
  handleServerSelectKeyDown(event);
  renderLoginGumpRuntime();
}

function handleCharacterLoginGumpKeyDown(event) {
  if (event.key === "Enter") {
    event.preventDefault();
    handleCharacterSelectKeyDown(event);
    renderLoginGumpRuntime();
    return;
  }

  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") {
    return;
  }

  event.preventDefault();
  handleCharacterSelectKeyDown(event);
  renderLoginGumpRuntime();
}

function handleCharacterCreateGumpKeyDown(event) {
  if (loginGumpRuntime.focusedTextEntry === "create-name") {
    if (handleLoginTextEntryShortcut(event)) {
      return;
    }

    if (event.key === "Backspace") {
      event.preventDefault();
      deleteLoginTextEntryBackward("create-name");
      renderLoginGumpRuntime();
      return;
    }

    if (event.key === "Delete") {
      event.preventDefault();
      deleteLoginTextEntryForward("create-name");
      renderLoginGumpRuntime();
      return;
    }

    if (event.key === "ArrowLeft" || event.key === "ArrowRight" || event.key === "Home" || event.key === "End") {
      event.preventDefault();
      moveLoginTextEntryFromKey("create-name", event);
      renderLoginGumpRuntime();
      return;
    }

    if (event.key === "Tab") {
      event.preventDefault();
      loginGumpRuntime.focusedTextEntry = "";
      ensurePreworldRuntime()?.clear_focus?.();
      syncCharacterCreationViewFromRuntime({ expose: false });
      renderLoginGumpRuntime();
      return;
    }

    if (event.key.length === 1 && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault();
      insertLoginTextEntryText("create-name", event.key);
      renderLoginGumpRuntime();
      return;
    }
  }

  if (event.key === "Enter") {
    event.preventDefault();
    if (CHARACTER_CREATE_STEPS[characterCreationStep] === "city") {
      sendCreateCharacter(loginGumpEventBridge(event));
    } else {
      nextCharacterCreationStep();
    }
  }
}

function loginGumpControlFromPointerEvent(event) {
  const point = loginGumpLogicalPointFromEvent(event);
  if (!point) {
    return null;
  }

  for (let index = loginGumpRuntime.controls.length - 1; index >= 0; index -= 1) {
    const control = loginGumpRuntime.controls[index];
    if (
      point.x >= control.x &&
      point.x <= control.x + control.width &&
      point.y >= control.y &&
      point.y <= control.y + control.height
    ) {
      return control;
    }
  }

  return null;
}

function loginGumpLogicalPointFromEvent(event) {
  const stage = loginGumpRuntime.stageRect;
  if (!stage || stage.width <= 0 || stage.height <= 0 || stage.scale <= 0) {
    return null;
  }

  const point = canvasPointFromPointerEvent(elements.canvas, event);
  const x = (point.x - stage.x) / stage.scale;
  const y = (point.y - stage.y) / stage.scale;
  if (x < 0 || y < 0 || x > LOGIN_GUMP_STAGE_WIDTH || y > LOGIN_GUMP_STAGE_HEIGHT) {
    return null;
  }

  return { x, y };
}

function activateLoginGumpControl(control, event) {
  if (
    characterCreationOpenCombobox &&
    control.action !== "createToggleCombobox" &&
    control.action !== "createSelectHair" &&
    control.action !== "createSelectFacial"
  ) {
    characterCreationOpenCombobox = "";
  }
  if (
    characterCreationOpenColorPicker &&
    control.action !== "createToggleColorPicker" &&
    control.action !== "createSelectHue"
  ) {
    characterCreationOpenColorPicker = "";
  }

  switch (control.action) {
    case "focusAccount":
      setLoginGumpTextFocus("account");
      break;
    case "focusPassword":
      setLoginGumpTextFocus("password");
      break;
    case "focusCreateName":
      setLoginGumpTextFocus("create-name");
      break;
    case "toggleRemember":
      loginCommandState.rememberAccount = !loginCommandState.rememberAccount;
      persistRememberedAccount();
      clearAutoLoginState();
      break;
    case "toggleAutologin":
      loginCommandState.autoLogin = !loginCommandState.autoLogin;
      persistRememberedAccount();
      clearAutoLoginState();
      break;
    case "toggleLoginMusic":
      clientRuntimeHost.toggleLoginMusic();
      void syncLoginMusicPlayback();
      break;
    case "setLoginMusicVolume":
      setLoginMusicVolumeFromPointer(event, control);
      updateLoginMusicVolume();
      break;
    case "login":
      sendLogin(loginGumpEventBridge(event));
      break;
    case "quit":
      quitLoginRuntime();
      break;
    case "credits":
      showCreditsGump();
      break;
    case "loadingCancel":
      stepBackFromCurrentScreen();
      break;
    case "productLoadingRetry":
      void recoverProductSceneReadiness(worldServerRuntimeReady() ? "world" : "account-login", "retry");
      break;
    case "productLoadingChangeServer":
      void recoverProductSceneReadiness("account-login", "change-server");
      break;
    case "popupOk":
      closePopup();
      break;
    case "serverBack":
    case "characterBack":
      stepBackFromCurrentScreen();
      break;
    case "serverSelect":
      selectServerOption(control.serverIndex);
      sendPlayServer(loginGumpEventBridge(event));
      break;
    case "serverSort":
      if (ensurePreworldRuntime()?.sort_servers(control.sortKey)) readPreworldRuntimeView();
      break;
    case "serverNext":
      sendPlayServer(loginGumpEventBridge(event));
      break;
    case "characterSelect":
      selectCharacterCard(control.character);
      break;
    case "characterNext":
      sendPlayCharacter(loginGumpEventBridge(event));
      break;
    case "characterNew":
      showCharacterCreation();
      break;
    case "characterDelete":
      showCharacterDeleteConfirmation();
      break;
    case "characterDeleteConfirm":
      sendDeleteCharacter(loginGumpEventBridge(event));
      break;
    case "characterDeleteCancel":
      cancelCharacterDeleteConfirmation();
      break;
    case "createSetRace":
      setCharacterCreateRace(control.value);
      break;
    case "createSetGender":
      setCharacterCreateGender(control.value);
      break;
    case "createToggleCombobox":
      toggleCharacterCreationCombobox(control.comboKind);
      break;
    case "createSelectHair":
      selectCharacterCreationStyle("hair", control.index);
      break;
    case "createSelectFacial":
      selectCharacterCreationStyle("facial", control.index);
      break;
    case "createToggleColorPicker":
      toggleCharacterCreationColorPicker(control.hueKind);
      break;
    case "createSelectHue":
      setCharacterCreationHue(control.hueKind, control.hue);
      break;
    case "createCycleHue":
      cycleCharacterCreationHue(control.hueKind, event.shiftKey ? -1 : 1);
      break;
    case "createOpenProfessionCategory":
      openCharacterCreationProfessionCategory(control.value);
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      break;
    case "createChooseProfession":
      applyCharacterCreationProfession(control.value);
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      break;
    case "createOpenSkillPicker":
      openCharacterCreationSkillPicker(control.index);
      break;
    case "createChooseSkill":
      chooseCharacterCreationSkill(control.index, control.skillId);
      break;
    case "createScrollSkillPicker":
      adjustCharacterCreationSkillPickerScroll(control.delta);
      break;
    case "createAdjustStat":
      adjustCharacterCreateStat(control.field, control.delta);
      break;
    case "createSetStat":
      setCharacterCreateStatFromPointer(event, control);
      break;
    case "createAdjustSkillValue":
      adjustCharacterCreateSkillValue(control.index, control.delta);
      break;
    case "createSetSkillValue":
      setCharacterCreateSkillValueFromPointer(event, control);
      break;
    case "createChooseCity":
      updateCharacterCreationRuntime((runtime) => {
        runtime.select_character_creation_city?.(runtimeIntegerOrMissing(control.value));
      }, "Character city update failed");
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      break;
    case "createCityDescriptionHtmlControl":
      preworldHtmlControlHost.activate(loginGumpLogicalPointFromEvent(event));
      break;
    case "createPrev":
      if (characterCreationStep === 0) {
        showCharacterSelect();
      } else {
        previousCharacterCreationStep();
      }
      break;
    case "createNext":
      nextCharacterCreationStep();
      break;
    case "createFinish":
      sendCreateCharacter(loginGumpEventBridge(event));
      break;
  }
}

function setLoginGumpTextFocus(textEntry, options = {}) {
  preworldTextEntryHost.focus(textEntry, options);
}

function clearPreworldInputForWorld() {
  const previous = loginGumpRuntime.focusedTextEntry || "";
  if (previous) {
    const previousState = loginTextEntryRuntimeState(previous);
    collapseLoginTextEntrySelection(previous, Number(previousState.caret) || 0);
  }
  updatePreworldTextEntryRuntime((runtime) => {
    runtime.clear_focus?.();
  }, "Text entry focus clear failed");
  loginGumpRuntime.focusedTextEntry = "";
  loginGumpRuntime.textEntryDrag = { active: false, textEntry: "", anchor: 0 };
  loginGumpRuntime.hoveredControlId = "";
  loginGumpRuntime.pressedControlId = "";
  document.body.dataset.loginFocusedTextEntry = "none";
  document.body.dataset.loginTextSelection = "none";
  document.body.dataset.loginTextDragging = "false";
}

function setLoginMusicVolumeFromPointer(event, control) {
  const point = loginGumpLogicalPointFromEvent(event);
  if (!point || !control?.width) {
    return;
  }
  clientRuntimeHost.setLoginMusicPointer(Math.round(point.x - control.x), Math.round(control.width));
  exposeLoginCommandState();
  updateLoginMusicVolume();
}

function quitLoginRuntime() {
  clearAutoLoginState();
  if (gatewaySocket) {
    disconnectGateway({ manual: true });
  }
  pendingProductLogin = false;
  setText(elements.loginState, "Quit");
  showProductShardLauncher({ refresh: false });
}

function loginGumpEventBridge(event) {
  return {
    preventDefault() {
      event?.preventDefault?.();
    },
  };
}

function imageDataUrl(image) {
  return assetImageCanvas(image).toDataURL("image/png");
}

function assetImageCanvas(image) {
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext("2d");
  if (!context) {
    throw new Error("2D canvas context is unavailable");
  }

  context.putImageData(new ImageData(image.pixels, image.width, image.height), 0, 0);
  return canvas;
}

function clearLoginAssetSkin() {
  if (elements.loginBackgroundArt) {
    elements.loginBackgroundArt.style.backgroundImage = "";
  }

  delete document.body.dataset.loginOfficialGumpsLoaded;
  loginOfficialGumps = [];
  window.openUoLoginGumps = loginOfficialGumps;
  loginGumpImageCache = new Map();
  loginResizePicSurfaceCache = new Map();
  renderLoginGumpRuntime();
}

function resolveAssetUrl(path) {
  return new URL(path, window.location.href).toString();
}

function sendLogin(event = {}) {
  event?.preventDefault?.();

  const blockReason = accountLoginBlockReason();
  if (blockReason) {
    updateAccountLoginControls();
    setText(elements.loginState, blockReason);
    autoLoginAttemptInFlight = false;
    return;
  }

  if (!gatewaySocket || gatewaySocket.readyState !== WebSocket.OPEN) {
    if (!devMode) {
      if (!isGatewayUrl(currentGateway())) {
        setText(elements.networkState, "Invalid URL");
        setError("Gateway URL must use ws:// or wss://");
        autoLoginAttemptInFlight = false;
        return;
      }

      if (gatewaySocket?.readyState === WebSocket.CONNECTING) {
        pendingProductLogin = true;
        ensurePreworldRuntime()?.begin_connecting?.();
        renderPreworldRuntimeView();
        setText(elements.loginState, "Waiting for gateway");
        autoLoginAttemptInFlight = false;
        return;
      }

      ensurePreworldRuntime()?.begin_connecting?.();
      renderPreworldRuntimeView();
      setText(elements.loginState, "Connecting gateway");
      connectGateway({
        afterOpen: () => {
          sendLoginPacket();
        },
      });
      return;
    }

    setText(elements.loginState, "Not connected");
    autoLoginAttemptInFlight = false;
    return;
  }

  sendLoginPacket();
}

function sendLoginPacket() {
  pendingProductLogin = false;
  autoLoginAttemptInFlight = false;
  persistRememberedAccount();

  const runtime = ensurePreworldRuntime();
  if (!runtime?.submit_account_login_json) {
    setText(elements.loginState, "WASM not ready");
    return;
  }

  try {
    const clientVersionParts = currentUoClientVersionParts();
    if (!clientVersionParts) {
      runtime.return_to_account_login?.();
      renderPreworldRuntimeView();
      setText(elements.loginState, "Client version unknown");
      setError(clientVersionState?.status || "Client version unknown");
      return;
    }

    syncPreworldRuntimeClientVersion(runtime);
    clearLoginSessionPresentation();
    preferenceHosts.ensureScope(runtime);
    const receipt = clientRuntimeHost.submitAccountLogin();
    const sentBytes = receipt.sentEffects.reduce((total, sent) => total + sent.bytes.length, 0);
    if (receipt.failedEffects.length > 0) {
      throw new Error("Account Login transport unavailable");
    }
    setText(
      elements.loginState,
      `Login Server Seed ${currentUoClientVersion()} + Account Login sent (${sentBytes} bytes)`,
    );
    setError("");
  } catch (error) {
    setText(elements.loginState, "Login submit failed");
    setError(errorMessage(error));
  }
}

function sendGameLogin(event) {
  event?.preventDefault?.();

  if (!ensurePreworldRuntime()?.submit_game_login_json) {
    setText(elements.loginState, "WASM not ready");
    return;
  }

  try {
    const receipt = clientRuntimeHost.submitGameLogin();
    const sentBytes = receipt.sentEffects.reduce((total, sent) => total + sent.bytes.length, 0);
    if (receipt.failedEffects.length > 0) {
      throw new Error("Game Login transport unavailable");
    }
    gameLoginInFlight = true;
    setGameLoginControls(false);
    setText(elements.loginState, `Game Login seed + packet sent (${sentBytes} bytes)`);
    setError("");
  } catch (error) {
    setText(elements.loginState, "Game Login submit failed");
    setError(errorMessage(error));
  }
}

function sendPlayServer(event) {
  event.preventDefault();

  if (!gatewaySocket || gatewaySocket.readyState !== WebSocket.OPEN) {
    setText(elements.loginState, "Not connected");
    return;
  }

  const runtime = ensurePreworldRuntime();
  if (!runtime?.submit_server_selection_json) {
    setText(elements.loginState, "WASM not ready");
    return;
  }

  try {
    clearGameLoginInfo();
    clearCharacterLobby();
    const receipt = clientRuntimeHost.submitServerSelection();
    const sentBytes = receipt.sentEffects.reduce((total, sent) => total + sent.bytes.length, 0);
    if (receipt.failedEffects.length > 0) {
      throw new Error("Play Server transport unavailable");
    }
    setText(elements.loginState, `Play Server sent (${sentBytes} bytes)`);
    setError("");
  } catch (error) {
    setText(elements.loginState, "Play Server encode failed");
    setError(errorMessage(error));
  }
}

function sendPlayCharacter(event) {
  event.preventDefault();
  submitWorldEntry(false);
}

function submitWorldEntry(creating) {
  if (characterActionInFlight) return;
  const label = creating ? "Create Character" : "Play Character";
  if (!gatewaySocket || gatewaySocket.readyState !== WebSocket.OPEN) {
    setText(elements.characterState, "Not connected");
    return;
  }
  if (!ensurePreworldRuntime()) {
    setText(elements.characterState, "WASM not ready");
    return;
  }
  try {
    if (liveEntryObservability) {
      publishLiveEntryTrace(liveEntryObservability.begin(
        creating ? Number(preworldRuntimeView?.characterCreation?.characterSlot) : currentLiveEntrySlotOrdinal(),
        liveEntryRuntimeView(),
        creating ? "create" : "play",
      ));
      liveEntryPlaySubmissionInFlight = true;
    }
    characterActionInFlight = true;
    clearWorldSession();
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    const receipt = creating ? clientRuntimeHost.submitCreateCharacter() : clientRuntimeHost.submitPlayCharacter();
    liveEntryPlaySubmissionInFlight = false;
    if (liveEntryObservability) {
      publishLiveEntryTrace(liveEntryObservability.observeOutbound(receipt));
      publishLiveEntryTrace(liveEntryObservability.observeRuntime(liveEntryRuntimeView()));
    }
    const sentBytes = receipt.sentEffects.reduce((total, sent) => total + sent.bytes.length, 0);
    if (receipt.failedEffects.length > 0) {
      throw new Error(`${label} transport unavailable`);
    }
    setText(elements.characterState, `${label} sent (${sentBytes} bytes)`);
    setError("");
  } catch (error) {
    liveEntryPlaySubmissionInFlight = false;
    if (liveEntryObservability?.view().active) {
      publishLiveEntryTrace(liveEntryObservability.finish("submission-failed"));
    }
    characterActionInFlight = false;
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    setText(elements.characterState, `${label} encode failed`);
    setError(errorMessage(error));
  }
}

function showCharacterDeleteConfirmation() {
  try {
    ensurePreworldRuntime()?.confirm_selected_character_delete?.();
    readPreworldRuntimeView();
  } catch (error) {
    setText(elements.characterState, errorMessage(error));
    return;
  }
  setText(elements.characterState, `Confirm delete ${characterDeleteConfirmation?.name || "character"}`);
  renderLoginGumpRuntime();
}

function cancelCharacterDeleteConfirmation() {
  ensurePreworldRuntime()?.clear_delete_character?.();
  readPreworldRuntimeView();
  setText(elements.characterState, "Character Select");
  renderLoginGumpRuntime();
}

function sendDeleteCharacter(event) {
  event.preventDefault();

  if (!gatewaySocket || gatewaySocket.readyState !== WebSocket.OPEN) {
    setText(elements.characterState, "Not connected");
    return;
  }

  const runtime = ensurePreworldRuntime();
  if (!runtime?.submit_delete_character_json) {
    setText(elements.characterState, "WASM not ready");
    return;
  }

  try {
    characterActionInFlight = true;
    const receipt = clientRuntimeHost.submitDeleteCharacter();
    const sentBytes = receipt.sentEffects.reduce((total, sent) => total + sent.bytes.length, 0);
    if (receipt.failedEffects.length > 0) {
      throw new Error("Delete Character transport unavailable");
    }
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    setText(elements.characterState, `Delete Character sent (${sentBytes} bytes)`);
    setError("");
    renderLoginGumpRuntime();
  } catch (error) {
    characterActionInFlight = false;
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    setText(elements.characterState, "Delete Character encode failed");
    setError(errorMessage(error));
  }
}

function sendCreateCharacter(event) {
  event.preventDefault();
  if (characterCreationStep !== CHARACTER_CREATE_STEPS.length - 1) {
    nextCharacterCreationStep();
    return;
  }
  if (!characterCreationCityAssetsReady()) return;
  submitWorldEntry(true);
}

function processLoginBytes(bytes) {
  if (!ensurePreworldRuntime()?.dispatch_network_bytes_json) {
    setText(elements.loginState, "WASM not ready");
    return;
  }

  try {
    const receipt = clientRuntimeHost.dispatchNetworkBytes(bytes);
    if (Number(receipt.result?.processedPacketCount || 0) === 0 && worldRuntimeBufferedBytes > 0) {
      setText(elements.loginState, `Buffered ${worldRuntimeBufferedBytes} byte(s)`);
    }
  } catch (error) {
    const dispatchError = classifyNetworkDispatchError(error);
    if (dispatchError.kind !== "packet-framing") {
      lastWorldFramingError = "";
      console.warn(`[OpenUO] server packet runtime rejected: ${dispatchError.message}`, {
        incomingByteLength: bytes.length,
        incomingFirstOpcode: bytes[0] ?? null,
        bufferedByteLength: worldRuntimeBufferedBytes,
      });
      setText(elements.loginState, "Server packet runtime deferred");
      return;
    }
    const framingError = dispatchError.message;
    lastWorldOpcode = bytes[0] ?? null;
    lastWorldFramingError = framingError;
    console.error(`[OpenUO] server packet framing failed: ${framingError}`, {
      incomingByteLength: bytes.length,
      incomingFirstOpcode: lastWorldOpcode,
      bufferedByteLength: worldRuntimeBufferedBytes,
    });
    setText(elements.loginState, "Server packet framing failed");
    showErrorPopup("Packet Framing Error", `Server packet framing failed: ${framingError}`);
  }
}

function handleClientRuntimePacketReport(report) {
  const bytes = Uint8Array.from(report?.bytes || []);
  if (bytes.length === 0) {
    return;
  }
  if (liveEntryObservability) {
    publishLiveEntryTrace(liveEntryObservability.observeIncoming({
      kind: report?.kind,
      opcode: report?.opcode,
      subcommand: report?.subcommand,
      length: bytes.length,
      applied: report?.applied === true,
    }, liveEntryRuntimeView()));
  }
  if (report.kind === "world") {
    handleClientRuntimeWorldPacketReport(report, bytes);
    return;
  }
  describeLoginPacket(bytes);
}

function handleClientRuntimeWorldPacketReport(report, packet) {
  worldReceivedByteCount += packet.length;
  worldFramedPacketCount += 1;
  lastWorldOpcode = Number(report.opcode ?? packet[0] ?? 0);
  lastWorldFramingError = "";
  if (!report.applied) {
    worldUnsupportedPacketCount += 1;
  }
  const summary = summarizeWorldPacket(packet);
  if (lastWorldOpcode === 0xd6 || lastWorldOpcode === 0xdc) {
    const responseCount = Number(document.body.dataset.worldTooltipResponseCount || 0);
    document.body.dataset.worldTooltipResponseCount = String(responseCount + 1);
    document.body.dataset.worldTooltipResponseOpcode = `0x${lastWorldOpcode
      .toString(16)
      .padStart(2, "0")}`;
    document.body.dataset.worldTooltipResponseApplied = report.applied ? "1" : "0";
  }
  worldPacketSummaries.unshift(summary);
  worldPacketSummaries = worldPacketSummaries.slice(0, MAX_WORLD_PACKET_SUMMARIES);
  const handledPingAck = applyWorldPingAck(packet);
  if (!handledPingAck) {
    const legacyReport = readLegacyWorldPacketUpdateReport(packet);
    applyWorldUpdateReport(legacyReport);
  }
  renderWorldPacketLog();
}

function updateWorldBufferStatus() {
  const parts = [
    `${worldReceivedByteCount} byte(s)`,
    `${worldFramedPacketCount} packet(s)`,
    `${worldRuntimeBufferedBytes} pending`,
  ];

  if (lastWorldOpcode !== null) {
    parts.push(`last opcode 0x${lastWorldOpcode.toString(16).padStart(2, "0")}`);
  }

  if (worldUnsupportedPacketCount > 0) {
    parts.push(`${worldUnsupportedPacketCount} unframed`);
  }

  if (lastWorldFramingError) {
    parts.push(lastWorldFramingError);
  }

  setText(elements.worldBufferState, parts.join(", "));
  updateWorldShell();
}

function summarizeWorldPacket(packet) {
  if (!wasmApi?.open_uo_world_packet_summary_json) {
    return fallbackWorldPacketSummary(packet, "WASM summary unavailable");
  }

  try {
    return JSON.parse(wasmApi.open_uo_world_packet_summary_json(packet));
  } catch (error) {
    return fallbackWorldPacketSummary(packet, errorMessage(error));
  }
}

function fallbackWorldPacketSummary(packet, error) {
  const opcode = packet[0] ?? 0;
  return {
    opcode: `0x${opcode.toString(16).padStart(2, "0")}`,
    name: "World Packet",
    category: "World",
    length: packet.length,
    decodeStatus: "decode-error",
    error,
  };
}

function readLegacyWorldPacketUpdateReport(packet) {
  if (!wasmApi?.open_uo_world_packet_update_json) {
    return null;
  }

  const playerSerial = worldSessionInfo?.player?.serial ?? 0;
  try {
    return JSON.parse(wasmApi.open_uo_world_packet_update_json(packet, playerSerial));
  } catch (error) {
    return {
      applied: false,
      action: "legacy-world-report-error",
      reason: errorMessage(error),
    };
  }
}

function applyWorldUpdateReport(report) {
  if (!report?.applied) {
    return;
  }

  if (report.action === "container-open" && report.container) {
    applyContainerOpenReport(report);
  } else if (report.action === "paperdoll-open" && report.paperdoll) {
    applyPaperdollOpenReport(report);
  } else if (report.action === "container-content" && Array.isArray(report.items)) {
    applyContainerContentReport(report);
  } else if (report.action === "container-content-update" && report.item) {
    applyContainerContentUpdateReport(report);
  }
}

function applyContainerOpenReport(report) {
  const container = normalizeContainerOpen(report.container);
  const key = serialStateKey(container.serial, container.serialHex);
  if (!key) {
    return;
  }

  const opened = new Map(containerState.opened);
  opened.set(key, container);
  containerState = {
    ...containerState,
    opened,
    lastOpened: container,
    lastUpdate: `container-open ${container.serialHex || container.serial}`,
    updateCount: containerState.updateCount + 1,
  };
  window.openUoContainerState = containerState;
}

function applyPaperdollOpenReport(report) {
  const paperdoll = normalizePaperdollOpen(report.paperdoll);
  const key = serialStateKey(paperdoll.serial, paperdoll.serialHex);
  if (!key) {
    return;
  }

}

function applyContainerContentReport(report) {
  const fallbackContainer = containerState.lastOpened;
  const serial = normalizeNullableNumber(report.containerSerial ?? fallbackContainer?.serial);
  const serialHex = report.containerSerialHex || fallbackContainer?.serialHex || serialHexLabel(serial);
  const key = serialStateKey(serial, serialHex) || "unknown";
  const items = report.items.map(normalizeContainerItem);
  const content = {
    serial,
    serialHex,
    format: report.format || "unknown",
    itemCount: Number(report.itemCount ?? items.length),
    items,
    updatedAt: Date.now(),
  };
  const contents = new Map(containerState.contents);
  contents.set(key, content);
  containerState = {
    ...containerState,
    contents,
    lastContent: content,
    lastUpdate: `container-content ${serialHex || key}`,
    updateCount: containerState.updateCount + 1,
  };
  window.openUoContainerState = containerState;
}

function applyContainerContentUpdateReport(report) {
  const item = normalizeContainerItem(report.item);
  const serial = normalizeNullableNumber(report.containerSerial ?? item.containerSerial ?? containerState.lastOpened?.serial);
  const serialHex = report.containerSerialHex || item.containerSerialHex || containerState.lastOpened?.serialHex || serialHexLabel(serial);
  const key = serialStateKey(serial, serialHex) || "unknown";
  const previous = containerState.contents.get(key) || {
    serial,
    serialHex,
    format: report.format || "unknown",
    itemCount: 0,
    items: [],
    updatedAt: 0,
  };
  const nextItems = upsertContainerItem(previous.items, item);
  const content = {
    ...previous,
    serial,
    serialHex,
    format: report.format || previous.format || "unknown",
    itemCount: nextItems.length,
    items: nextItems,
    updatedAt: Date.now(),
  };
  const contents = new Map(containerState.contents);
  contents.set(key, content);
  containerState = {
    ...containerState,
    contents,
    lastContent: content,
    lastUpdate: `container-content-update ${item.itemSerialHex || item.itemSerial}`,
    updateCount: containerState.updateCount + 1,
  };
  window.openUoContainerState = containerState;
}

function normalizeContainerOpen(container) {
  const serial = normalizeNullableNumber(container?.serial);
  return {
    serial,
    serialHex: container?.serialHex || serialHexLabel(serial),
    gumpId: normalizeNullableNumber(container?.gumpId),
    gumpIdHex: container?.gumpIdHex || "",
    format: container?.format || "unknown",
    containerType: container?.containerType ?? null,
    openedAt: Date.now(),
  };
}

function normalizePaperdollOpen(paperdoll) {
  const serial = normalizeNullableNumber(paperdoll?.serial);
  return {
    serial,
    serialHex: paperdoll?.serialHex || serialHexLabel(serial),
    title: paperdoll?.title || "",
    flags: normalizeNullableNumber(paperdoll?.flags) ?? 0,
    canLift: Boolean(paperdoll?.canLift),
    openedAt: Date.now(),
  };
}

function normalizeContainerItem(item) {
  const itemSerial = normalizeNullableNumber(item?.itemSerial);
  const containerSerial = normalizeNullableNumber(item?.containerSerial);
  return {
    itemSerial,
    itemSerialHex: item?.itemSerialHex || serialHexLabel(itemSerial),
    itemId: normalizeNullableNumber(item?.itemId),
    itemIdOffset: normalizeNullableNumber(item?.itemIdOffset) ?? 0,
    amount: normalizeNullableNumber(item?.amount) ?? 0,
    x: normalizeNullableNumber(item?.x) ?? 0,
    y: normalizeNullableNumber(item?.y) ?? 0,
    gridLocation: item?.gridLocation ?? null,
    containerSerial,
    containerSerialHex: item?.containerSerialHex || serialHexLabel(containerSerial),
    hue: normalizeNullableNumber(item?.hue) ?? 0,
  };
}

function upsertContainerItem(items, item) {
  const key = serialStateKey(item.itemSerial, item.itemSerialHex);
  const next = Array.isArray(items) ? [...items] : [];
  const index = next.findIndex((candidate) => serialStateKey(candidate.itemSerial, candidate.itemSerialHex) === key);
  if (index >= 0) {
    next[index] = item;
  } else {
    next.push(item);
  }
  return next;
}

function currentContainerContent() {
  if (containerState.lastContent) {
    return containerState.lastContent;
  }

  const first = containerState.contents.values().next();
  return first.done ? null : first.value;
}

function setWorldPlayerRenderState(next) {
  worldPlayerRenderState = next || createEmptyWorldPlayerRenderState();
  window.openUoWorldPlayerRender = worldPlayerRenderState;
  worldRenderer = {
    ...worldRenderer,
    playerRenderReady: Boolean(worldPlayerRenderState.ready),
    playerBody: worldPlayerRenderState.body,
    playerBodyHue: worldPlayerRenderState.bodyHue ?? 0,
    playerEquipmentLayers: worldPlayerRenderState.equipmentLayerCount ?? 0,
    playerEquipmentAnimationIds: worldPlayerRenderState.equipmentAnimationIds || [],
    mobileAnimationMode: worldPlayerRenderState.animationMode || "pending",
    playerMissingResources: worldPlayerRenderState.missingResources?.length ?? 0,
  };
  window.openUoRenderer = worldRenderer;
  refreshWorldPlayerMarkerRenderState();
  updateRendererStatus();
}

async function refreshWorldPlayerRenderState(lastRefreshReason = "world-state") {
  const generation = ++worldPlayerRenderGeneration;
  await Promise.resolve();
  if (generation !== worldPlayerRenderGeneration) {
    return;
  }
  setWorldPlayerRenderState({
    ...createEmptyWorldPlayerRenderState(),
    source: "rust-world-projection",
    animationMode: "rust-frame-plan",
    missingResources: [],
    lastRefreshReason,
  });
}

async function ensureWorldTileDataBytes() {
  const runtime = ensurePreworldRuntime();
  if (!runtime) {
    throw new Error("World terrain runtime unavailable");
  }
  worldTileDataBytes = await worldTerrainTiledataHost.ensure(runtime);
  return worldTileDataBytes;
}

async function ensureWorldAnimDataBytes() {
  if (worldAnimDataBytes) {
    return worldAnimDataBytes;
  }
  if (!worldAnimDataBytesPromise) {
    worldAnimDataBytesPromise = officialRuntimeAssets.readAnimDataBytes?.();
  }
  worldAnimDataBytes = await worldAnimDataBytesPromise;
  return worldAnimDataBytes;
}

function refreshWorldPlayerMarkerRenderState() {
  if (!worldTerrainScene.ready || !worldTerrainScene.playerMarker) {
    return;
  }

  worldTerrainScene = withWorldDrawLayer({
    ...worldTerrainScene,
    playerMarker: {
      ...worldTerrainScene.playerMarker,
      renderState: worldPlayerRenderState,
      body: worldPlayerRenderState.body,
      bodyHue: worldPlayerRenderState.bodyHue ?? 0,
      equipmentLayerCount: worldPlayerRenderState.equipmentLayerCount ?? 0,
      animationTextureKeys: playerAnimationTextureKeys(worldPlayerRenderState),
      animationMode: worldPlayerRenderState.animationMode,
      missingResources: worldPlayerRenderState.missingResources || [],
    },
  });
  window.openUoTerrainScene = worldTerrainScene;

  if (worldRenderer.running) {
    scheduleWorldRenderFrame();
  }
}

function serialStateKey(serial, serialHex) {
  if (serialHex) {
    return String(serialHex).toLowerCase();
  }
  const numeric = normalizeNullableNumber(serial);
  return numeric === null ? "" : serialHexLabel(numeric);
}

function serialHexLabel(serial) {
  const numeric = normalizeNullableNumber(serial);
  return numeric === null ? "" : `0x${numeric.toString(16).padStart(8, "0")}`;
}

function normalizeNullableNumber(value) {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  return null;
}

function setMovementState(next) {
  movementState = next || createEmptyMovementState();
  window.openUoMovementState = movementState;
  updateWorldShell();
}

function setMovementHostState(next) {
  movementHostState = next || createEmptyMovementHostState();
  window.openUoMovementInputState = movementHostState;
  window.openUoAutoWalkState = movementHostState.autoWalk;
  updateWorldShell();
}

function applyMovementRuntimeView(next) {
  const previousCounters = movementState.counters || {};
  const nextState = next || createEmptyMovementState();
  const nextCounters = nextState.counters || {};
  setMovementState(nextState);

  if (Number(nextCounters.acknowledged || 0) > Number(previousCounters.acknowledged || 0)) {
    const sequence = nextState.lastAck?.sequence;
    continueAutoWalkAfterAck(sequence);
  }

  if (Number(nextCounters.rejected || 0) > Number(previousCounters.rejected || 0)) {
    const sequence = nextState.lastRejection?.sequence;
    if (movementHostState.autoWalk?.active) {
      stopAutoWalk(`Movement rejected #${sequence}`);
    }
  }

  if (Number(nextCounters.resyncRequired || 0) > Number(previousCounters.resyncRequired || 0)) {
    if (movementHostState.autoWalk?.active) {
      stopAutoWalk("Movement resync required");
    }
  }
}

function movementDirectionLabel(direction) {
  const baseDirection = direction & MOVEMENT_BASE_DIRECTION_MASK;
  const label = MOVEMENT_DIRECTION_LABELS[baseDirection] || `Direction ${baseDirection}`;
  return movementDirectionRunning(direction) ? `Run ${label}` : label;
}

function movementDirectionRunning(direction) {
  return (direction & MOVEMENT_RUN_FLAG) !== 0;
}

function canSendMovementRequest() {
  return (
    loginScreen === LOGIN_SCREENS.WORLD &&
    worldRuntimeReady() &&
    movementState.ready === true &&
    gatewaySocket?.readyState === WebSocket.OPEN &&
    Boolean(ensurePreworldRuntime()?.dispatch_movement_intent_json)
  );
}

function sendMovementRequest(direction, options = {}) {
  const label = movementDirectionLabel(direction);
  const source = options.source || "direct";
  if (!canSendMovementRequest()) {
    setMovementHostState({
      ...movementHostState,
      lastError: "Movement unavailable",
    });
    return false;
  }

  let receipt = null;
  try {
    receipt = clientRuntimeHost.dispatchMovement(direction, 0);
  } catch (error) {
    setMovementHostState({
      ...movementHostState,
      lastError: errorMessage(error),
    });
    setText(elements.worldState, "Movement reserve failed");
    return false;
  }

  const reservedMovement = receipt?.result?.worldView?.movement;
  const pending = Array.isArray(reservedMovement?.pending) ? reservedMovement.pending : [];
  const reservedRequest = pending[pending.length - 1] || null;
  const sentEffect = receipt?.sentEffects?.find(
    (sent) => sent.effect?.purpose === "movement-request",
  );
  if (!reservedRequest || !sentEffect || receipt.failedEffects.length > 0) {
    setMovementHostState({
      ...movementHostState,
      lastError: movementState.lastOutcome || "Movement unavailable",
    });
    return false;
  }

  const sequence = Number(reservedRequest.sequence);
  const request = {
    sequence,
    direction,
    label,
    running: movementDirectionRunning(direction),
    source,
    byteLength: sentEffect.bytes.length,
  };
  setMovementHostState({
    ...movementHostState,
    activeDirection: direction,
    lastInputDirection: direction,
    inputSource: source,
    running: request.running,
    prediction: {
      active: true,
      source,
      direction,
      label,
      running: request.running,
      mouseRange: 0,
    },
    lastIntent: request,
    lastError: "",
  });
  setText(elements.worldState, `Movement ${label} sent seq ${sequence}`);
  return true;
}

function canSendWorldPing() {
  return (
    loginScreen === LOGIN_SCREENS.WORLD &&
    worldRuntimeReady() &&
    gatewaySocket?.readyState === WebSocket.OPEN &&
    Boolean(wasmApi?.open_uo_encode_ping_request)
  );
}

function setWorldPingState(next) {
  worldPingState = next;
  window.openUoWorldPingState = worldPingState;
  document.body.dataset.worldPingActive = worldPingState.active ? "1" : "0";
  document.body.dataset.worldPingReady = worldPingState.ready ? "1" : "0";
  document.body.dataset.worldPingSent = String(worldPingState.sentCount);
  document.body.dataset.worldPingAck = String(worldPingState.ackCount);
  document.body.dataset.worldPingRtt = worldPingState.lastRttMs === null ? "" : String(worldPingState.lastRttMs);
}

function startWorldPingLoop() { worldPingHost.start(); }
function stopWorldPingLoop(reason = "") { worldPingHost.stop(reason); }
function applyWorldPingAck(packet) { return worldPingHost.applyAck(packet); }

function startAutoWalkFromPreview(preview, options = {}) {
  const plan = buildAutoWalkPlanFromPreview(preview, {
    running: Boolean(options.running ?? preview?.running),
  });

  if (!plan.ok) {
    const reason = plan.error || "Auto-walk target unavailable";
    stopAutoWalk(reason);
    setMovementTargetPreview({
      ...(preview || createEmptyMovementTargetPreview()),
      error: reason,
    });
    return false;
  }

  const autoWalk = createEmptyAutoWalkState({
    active: true,
    targetWorldX: plan.targetWorldX,
    targetWorldY: plan.targetWorldY,
    targetZ: plan.targetZ,
    originWorldX: plan.originWorldX,
    originWorldY: plan.originWorldY,
    originZ: plan.originZ,
    remaining: plan.steps,
    totalSteps: plan.steps.length,
    startedAt: Date.now(),
    truncated: plan.truncated,
    lastTrigger: "click",
  });

  setMovementHostState({
    ...movementHostState,
    autoWalk,
    activeDirection: null,
    inputSource: "auto-walk",
    running: false,
    prediction: createEmptyMovementPrediction(),
    repeatActive: false,
    lastError: "",
  });

  const sent = sendNextAutoWalkStep("start");
  setMovementTargetPreview({
    ...preview,
    sentAt: sent ? Date.now() : null,
    error: sent ? "" : movementHostState.lastError || "Auto-walk pending",
  });
  return sent;
}

function buildAutoWalkPlanFromPreview(preview, options = {}) {
  if (!preview?.active) {
    return { ok: false, error: preview?.error || "No terrain tile under pointer" };
  }

  const player = worldSessionInfo?.player;
  if (!player) {
    return { ok: false, error: "Player position unavailable" };
  }

  const originWorldX = Number(player.x);
  const originWorldY = Number(player.y);
  const originZ = Number(player.z);
  const targetWorldX = Number(preview.worldX);
  const targetWorldY = Number(preview.worldY);
  const targetZ = Number(preview.z);
  if (![originWorldX, originWorldY, targetWorldX, targetWorldY].every(Number.isFinite)) {
    return { ok: false, error: "Auto-walk coordinates unavailable" };
  }

  const steps = buildAutoWalkDirectionQueue(originWorldX, originWorldY, targetWorldX, targetWorldY, {
    running: Boolean(options.running),
  });
  if (steps.length === 0) {
    return { ok: false, error: "Target is current tile" };
  }

  return {
    ok: true,
    originWorldX,
    originWorldY,
    originZ: Number.isFinite(originZ) ? originZ : null,
    targetWorldX,
    targetWorldY,
    targetZ: Number.isFinite(targetZ) ? targetZ : null,
    steps,
    truncated: Math.max(Math.abs(targetWorldX - originWorldX), Math.abs(targetWorldY - originWorldY)) > steps.length,
  };
}

function buildAutoWalkDirectionQueue(originWorldX, originWorldY, targetWorldX, targetWorldY, options = {}) {
  let currentX = Math.trunc(originWorldX);
  let currentY = Math.trunc(originWorldY);
  const targetX = Math.trunc(targetWorldX);
  const targetY = Math.trunc(targetWorldY);
  const steps = [];

  while ((currentX !== targetX || currentY !== targetY) && steps.length < MAX_AUTO_WALK_STEPS) {
    const stepX = Math.sign(targetX - currentX);
    const stepY = Math.sign(targetY - currentY);
    const baseDirection = movementVectorDirection({ x: stepX, y: stepY });
    if (baseDirection === null) {
      break;
    }

    steps.push(options.running ? baseDirection | MOVEMENT_RUN_FLAG : baseDirection);
    currentX += stepX;
    currentY += stepY;
  }

  return steps;
}

function continueAutoWalkAfterAck(sequence) {
  const autoWalk = movementHostState.autoWalk;
  if (!autoWalk?.active) {
    return false;
  }

  if (movementState.pendingCount > 0) {
    return true;
  }

  return sendNextAutoWalkStep(`ack #${sequence}`);
}

function sendNextAutoWalkStep(trigger = "auto-walk") {
  const autoWalk = movementHostState.autoWalk;
  if (!autoWalk?.active) {
    return false;
  }

  const remaining = Array.isArray(autoWalk.remaining) ? autoWalk.remaining : [];
  if (remaining.length === 0) {
    completeAutoWalk("Arrived at target");
    return false;
  }

  const [direction, ...nextRemaining] = remaining;
  const nextAutoWalk = createEmptyAutoWalkState({
    ...autoWalk,
    active: true,
    remaining: nextRemaining,
    nextIndex: autoWalk.nextIndex + 1,
    lastDirection: direction,
    lastTrigger: trigger,
    lastError: "",
  });
  setMovementHostState({
    ...movementHostState,
    autoWalk: nextAutoWalk,
  });

  const sent = sendMovementRequest(direction, { source: "auto-walk" });
  if (!sent) {
    stopAutoWalk(movementHostState.lastError || "Auto-walk movement send failed");
  }
  return sent;
}

function completeAutoWalk(reason = "Arrived at target") {
  setMovementHostState({
    ...movementHostState,
    autoWalk: stoppedAutoWalkState(movementHostState.autoWalk, reason, {
      completed: true,
      clearRemaining: true,
    }),
    activeDirection: null,
    inputSource: "auto-walk",
    repeatActive: false,
  });
}

function stopAutoWalk(reason = "Auto-walk stopped") {
  if (!movementHostState.autoWalk?.active) {
    return false;
  }

  setMovementHostState({
    ...movementHostState,
    autoWalk: stoppedAutoWalkState(movementHostState.autoWalk, reason),
    repeatActive: false,
  });
  return true;
}

function stoppedAutoWalkState(autoWalk, reason, options = {}) {
  const now = Date.now();
  return createEmptyAutoWalkState({
    ...(autoWalk || createEmptyAutoWalkState()),
    active: false,
    remaining: options.clearRemaining ? [] : autoWalk?.remaining || [],
    stoppedAt: now,
    completedAt: options.completed ? now : autoWalk?.completedAt ?? null,
    lastStopReason: reason || "Auto-walk stopped",
    lastError: options.error || "",
  });
}

function handleMovementKeyDown(event) {
  if (event.defaultPrevented) {
    return;
  }
  if (
    event.key === "Escape" && !event.isComposing && event.keyCode !== 229 &&
    loginScreen === LOGIN_SCREENS.WORLD
  ) {
    event.preventDefault();
    try {
      worldObjectInteractionHost.cancelTarget();
    } catch (error) {
      setUseObjectState({ ...useObjectState, lastError: errorMessage(error) });
    }
    return;
  }
  if (loginScreen !== LOGIN_SCREENS.WORLD) return;
  try {
    const result = worldLocomotionInputHost.keyDown(event);
    exposeWorldLocomotionRawKey(event, "down", result);
    if (result.handled) {
      event.preventDefault();
      stopAutoWalk("Manual keyboard movement");
    }
  } catch (error) {
    document.body.dataset.worldLocomotionInputDiagnostic = errorMessage(error);
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
}

function handleMovementKeyUp(event) {
  if (loginScreen !== LOGIN_SCREENS.WORLD) return;
  try {
    const result = worldLocomotionInputHost.keyUp(event);
    exposeWorldLocomotionRawKey(event, "up", result);
    if (result.handled) event.preventDefault();
  } catch (error) {
    document.body.dataset.worldLocomotionInputDiagnostic = errorMessage(error);
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
}

function exposeWorldLocomotionRawKey(event, phase, result) {
  document.body.dataset.worldLocomotionRawKeyPhase = phase;
  document.body.dataset.worldLocomotionRawKeyCode = result?.code
    || String(event?.code || event?.key || "unknown");
  document.body.dataset.worldLocomotionRawKeyHandled = result?.handled ? "1" : "0";
  document.body.dataset.worldLocomotionRawKeyGeneration = String(result?.view?.generation || "0");
  document.body.dataset.worldLocomotionRawKeyIntent = result?.view?.direction === null
    || result?.view?.direction === undefined
    ? "none"
    : String(result.view.direction);
}

function handleMovementBlur() {
  if (loginScreen !== LOGIN_SCREENS.WORLD) {
    worldLocomotionInputHost.reset();
    worldChatInputHost.reset();
  worldScreenMessagesHost.reset();
    return;
  }
  try {
    worldLocomotionInputHost.focus(false);
    worldChatInputHost.blur();
  } catch (error) {
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
  const autoWalk = movementHostState.autoWalk?.active
    ? stoppedAutoWalkState(movementHostState.autoWalk, "Window blur")
    : movementHostState.autoWalk;
  setMovementHostState({
    ...movementHostState,
    activeDirection: null,
    inputSource: "none",
    running: false,
    heldKeys: [],
    mouseActive: false,
    mouseDirection: null,
    mouseRange: 0,
    mouseRunning: false,
    autoWalk,
    prediction: createEmptyMovementPrediction(),
    repeatActive: false,
  });
}

function handleMovementFocus() {
  if (loginScreen !== LOGIN_SCREENS.WORLD) return;
  try {
    worldLocomotionInputHost.focus(true);
  } catch (error) {
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
}

function handleMovementVisibilityChange() {
  if (document.visibilityState === "visible" && document.hasFocus()) {
    handleMovementFocus();
  } else {
    handleMovementBlur();
  }
}

function setMovementTargetPreview(next) {
  movementTargetPreview = next;
  window.openUoMovementTargetPreview = movementTargetPreview;
  worldRenderer = {
    ...worldRenderer,
    movementTarget: Boolean(next.active),
  };
  window.openUoRenderer = worldRenderer;
  updateWorldShell();
  if (worldRenderer.running) {
    scheduleWorldRenderFrame();
  }
}

function canSendSpeechRequest() {
  return (
    loginScreen === LOGIN_SCREENS.WORLD &&
    worldRuntimeReady() &&
    gatewaySocket?.readyState === WebSocket.OPEN &&
    typeof wasmApi?.open_uo_encode_speech_request === "function"
  );
}

function sendSpeechRequest(text) {
  if (!canSendSpeechRequest()) {
    return false;
  }

  try {
    const bytes = wasmApi.open_uo_encode_speech_request(text);
    gatewaySocket.send(bytes);
    return true;
  } catch {
    return false;
  }
}

function renderWorldGumpUnicodeText(line, unicodeFontBytes) {
  return assetImageCanvas(unpackAssetRgba(renderWorldGumpTextRgba(wasmApi, line, unicodeFontBytes, loginFontBytes, loginHueBytes), "world gump text"));
}

function bindWorldCanvasPointer() {
  if (!elements.worldCanvas) return;
  elements.worldCanvas.tabIndex = 0;
  bindWorldCanvasPointerInput(elements.worldCanvas.parentElement, window, {
    cursor: handleWorldCanvasCursorMove,
    pointerdown: handleWorldCanvasPointerDown, pointermove: handleWorldCanvasPointerMove,
    pointerleave: handleWorldCanvasPointerLeave, pointerup: handleWorldCanvasPointerUp,
    pointercancel: handleWorldCanvasPointerCancel, click: handleWorldCanvasClick,
    dblclick: handleWorldCanvasDoubleClick, contextmenu: handleWorldCanvasContextMenu,
  });
}

function handleWorldCanvasCursorMove(event) {
  if (elements.worldCanvas.parentElement.contains(event.target) && loginScreen === LOGIN_SCREENS.WORLD) {
    // Chorded mouse buttons arrive as pointermove. Route them before an item
    // consumes motion; Rust still decides whether movement is allowed here.
    worldLocomotionInputHost.routeButtonChange(event, handleWorldCanvasPointerDown, handleWorldCanvasPointerUp);
    worldCursorMoveFrameHost.submit(event);
    if (worldLocomotionInputHost.current().mouseActive) {
      worldPointerMoveFrameHost.submit(event);
    }
  }
}

function handleWorldCanvasPointerDown(event) {
  worldCursorMoveFrameHost.cancel();
  worldPointerMoveFrameHost.cancel();
  updateWorldCursorFromPointerEvent(event);
  const pointer = worldPointerSnapshotFromEvent(event);
  if (event.button !== MOUSE_MOVEMENT_BUTTON || !pointer || worldDesktopHost.captured()) {
    return;
  }

  event.preventDefault();
  stopAutoWalk("Manual mouse movement");
  try {
    worldLocomotionInputHost.pointerDown(event, pointer);
    event.currentTarget?.setPointerCapture?.(event.pointerId);
  } catch (error) {
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
}

function handleWorldCanvasPointerMove(event) {
  if (worldLocomotionInputHost.current().mouseActive) {
    event.preventDefault();
    return; // The captured hold was queued before gumps consumed this event.
  }
  worldPointerMoveFrameHost.submit(event);
}

function processWorldCanvasPointerMove(event) {
  if (worldLocomotionInputHost.current().mouseActive) {
    event.preventDefault();
    try {
      worldLocomotionInputHost.pointerMove(event);
    } catch (error) {
      setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
    }
  }
  const pointer = worldPointerSnapshotFromEvent(event);
  if (!pointer) {
    return;
  }
  if (worldGumpHost.hitFromEvent(event)?.result?.hit) { worldGumpHost.refreshPointerHover(event); return; }
  const preview = movementTargetFromPointerEvent(event, pointer);
  setMovementTargetPreview(preview);
  const hoverHit = updateUseObjectHoverFromPointerEvent(event, pointer);
  recordWorldTooltipHover(hoverHit, pointer);
  try {
    worldObjectPropertyTooltipHost.pointerMove(hoverHit.target, event, worldGumpHost.pointFromEvent(event) || pointer);
  } catch (error) {
    setError(errorMessage(error));
  }
}

function handleWorldCanvasPointerLeave(event) {
  worldCursorMoveFrameHost.cancel();
  worldPresentedInputHost.cancel("pointer-left");
  worldPointerMoveFrameHost.cancel();
  clearWorldCursorState(event);
  setMovementTargetPreview(createEmptyMovementTargetPreview());
  clearUseObjectHover("Pointer left world canvas");
  try {
    if (worldRuntimeReady()) worldObjectPropertyTooltipHost.leave();
  } catch (error) {
    setError(errorMessage(error));
  }
  if (worldLocomotionInputHost.current().mouseActive) {
    try {
      worldLocomotionInputHost.pointerLeave(event);
    } catch (error) {
      setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
    }
  }
}

function handleWorldCanvasPointerUp(event) {
  worldPointerMoveFrameHost.cancel();
  if (worldLocomotionInputHost.current().mouseActive
    && isWorldLocomotionReleaseEvent(event, MOUSE_MOVEMENT_BUTTON)) {
    try {
      const view = worldLocomotionInputHost.pointerUp(event);
      if (!view.mouseActive) {
        event.preventDefault();
        if (!event.buttons) elements.worldCanvas?.parentElement?.releasePointerCapture?.(event.pointerId);
      }
    } catch (error) {
      setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
    }
  }
}

function handleWorldCanvasPointerCancel(event) {
  worldCursorMoveFrameHost.cancel();
  worldPointerMoveFrameHost.cancel();
  clearWorldCursorState(event);
  if (!worldLocomotionInputHost.current().mouseActive) return;
  try {
    worldLocomotionInputHost.pointerCancel(event);
  } catch (error) {
    setMovementHostState({ ...movementHostState, lastError: errorMessage(error) });
  }
}

function handleWorldCanvasClick(event) {
  if (event.button !== 0) {
    return;
  }

  updateWorldCursorFromPointerEvent(event);
  const pointer = worldPointerSnapshotFromEvent(event);
  const hitTest = useObjectHitTestFromPointerEvent(event, pointer);
  if (hitTest.target) {
    event.preventDefault();
    applyUseObjectHitTestResult(hitTest);
    try {
      if (hitTest.target.kind === "handle") {
        worldObjectHandleHost.singleClick(hitTest.target, event);
      } else {
        worldObjectInteractionHost.singleClick(hitTest.target, event.detail, event);
      }
    } catch (error) {
      setUseObjectState({ ...useObjectState, lastError: errorMessage(error) });
    }
    return;
  }

  const preview = movementTargetFromPointerEvent(event, pointer);
  if (!preview.active) {
    setMovementTargetPreview(preview);
    return;
  }

  event.preventDefault();
  if (preview.direction === null) {
    setMovementTargetPreview({
      ...preview,
      error: preview.error || "Target is current tile",
    });
    return;
  }

  const sent = startAutoWalkFromPreview(preview, { running: Boolean(event.shiftKey) });
  setMovementTargetPreview({
    ...preview,
    sentAt: sent ? Date.now() : null,
    error: sent ? "" : movementHostState.lastError || "Auto-walk pending",
  });
}

function handleWorldCanvasContextMenu(event) {
  event.preventDefault();
  updateWorldCursorFromPointerEvent(event);
  const pointer = worldPointerSnapshotFromEvent(event);
  const hitTest = useObjectHitTestFromPointerEvent(event, pointer);
  if (hitTest.target?.kind === "handle") {
    try {
      worldObjectHandleHost.close(hitTest.target, event);
    } catch (error) {
      setUseObjectState({ ...useObjectState, lastError: errorMessage(error) });
    }
    return;
  }
  if (hitTest.target) {
    try {
      worldServerPopupHost.requestFromEvent(hitTest.target, event);
      if (worldViewportSmokeSocket) {
        worldViewportSmokePopupRequestCount += 1;
      }
    } catch (error) {
      if (worldViewportSmokeSocket) {
        worldViewportSmokePopupRequestError = errorMessage(error);
      }
      setUseObjectState({ ...useObjectState, lastError: errorMessage(error) });
    }
  }
}

function handleWorldCanvasDoubleClick(event) {
  if (event.button !== 0) {
    return;
  }

  updateWorldCursorFromPointerEvent(event);
  const pointer = worldPointerSnapshotFromEvent(event);
  const hitTest = useObjectHitTestFromPointerEvent(event, pointer);
  if (!hitTest.target) {
    applyUseObjectHitTestResult(hitTest, {
      lastError: hitTest.missReason || "No object under pointer",
    });
    return;
  }

  event.preventDefault();
  applyUseObjectHitTestResult(hitTest);
  try {
    if (hitTest.target.kind === "handle") {
      worldObjectHandleHost.doubleClick(hitTest.target, event);
    } else {
      worldObjectInteractionHost.doubleClick(hitTest.target, event.detail);
    }
  } catch (error) {
    setUseObjectState({ ...useObjectState, lastError: errorMessage(error) });
  }
}

function clearWorldCursorState(event = {}) {
  try {
    if (worldRuntimeReady()) worldPointerOverlayHost.leave(event);
    else worldPointerOverlayHost.reset();
  } catch (error) {
    worldPointerOverlayHost.reset();
    document.body.dataset.worldPointerDiagnostic = errorMessage(error);
  }
  window.openUoWorldCursor = null;
}

function updateWorldCursorFromPointerEvent(event) {
  if (loginScreen !== LOGIN_SCREENS.WORLD) {
    clearWorldCursorState();
    return null;
  }
  try {
    const current = worldPointerOverlayHost.move(event);
    window.openUoWorldCursor = current;
    return current.snapshot;
  } catch (error) {
    window.openUoWorldCursor = worldPointerOverlayHost.current();
    document.body.dataset.worldPointerDiagnostic = errorMessage(error);
    return null;
  }
}

function movementTargetFromPointerEvent(event, pointer = null) {
  if (loginScreen !== LOGIN_SCREENS.WORLD || !worldTerrainScene.ready || !worldTerrainScene.camera) {
    return createEmptyMovementTargetPreview({
      error: "World terrain unavailable",
    });
  }

  const point = pointer || worldPointerSnapshotFromEvent(event);
  if (!point) {
    return createEmptyMovementTargetPreview({
      error: "World viewport publication pending",
    });
  }
  const origin = terrainSceneOrigin(
    worldTerrainScene,
    point.viewportWidth,
    point.viewportHeight,
  );
  const localX = point.x - origin.x;
  const localY = point.y - origin.y;
  const projected = unprojectTerrainScreenPosition(localX, localY, worldTerrainScene.camera.z, worldTerrainScene.camera);
  const tile = nearestTerrainTile(projected.worldX, projected.worldY);
  if (!tile) {
    return createEmptyMovementTargetPreview({
      error: "No terrain tile under pointer",
    });
  }

  const direction = movementDirectionFromTarget(tile.worldX, tile.worldY, Boolean(event.shiftKey));
  return createEmptyMovementTargetPreview({
    active: true,
    worldX: tile.worldX,
    worldY: tile.worldY,
    z: tile.z,
    screenX: tile.screenX,
    screenY: tile.screenY - TERRAIN_TILE_HALF_HEIGHT,
    direction,
    label: direction === null ? "Current tile" : movementDirectionLabel(direction),
    running: direction !== null && movementDirectionRunning(direction),
  });
}

function canvasPointFromPointerEvent(canvas, event, viewport = null) {
  const rect = canvas.getBoundingClientRect();
  const backingWidth = viewport?.backingWidth ?? canvas.width;
  const backingHeight = viewport?.backingHeight ?? canvas.height;
  const scaleX = rect.width > 0 ? backingWidth / rect.width : 1;
  const scaleY = rect.height > 0 ? backingHeight / rect.height : 1;
  return {
    x: (event.clientX - rect.left) * scaleX,
    y: (event.clientY - rect.top) * scaleY,
  };
}

function nearestTerrainTile(worldX, worldY) {
  if (!Array.isArray(worldTerrainScene.tiles) || worldTerrainScene.tiles.length === 0) {
    return null;
  }

  const roundedX = Math.round(worldX);
  const roundedY = Math.round(worldY);
  let best = null;
  let bestDistance = Number.POSITIVE_INFINITY;
  worldTerrainScene.tiles.forEach((tile) => {
    const distance = Math.abs(tile.worldX - roundedX) + Math.abs(tile.worldY - roundedY);
    if (distance < bestDistance) {
      best = tile;
      bestDistance = distance;
    }
  });

  return bestDistance <= 2 ? best : null;
}

function setUseObjectState(nextState) {
  useObjectState = nextState;
  window.openUoUseObjectState = useObjectState;
  updateWorldShell();
}

function useObjectTargetFromPointerEvent(event) {
  return useObjectHitTestFromPointerEvent(event).target;
}

function useObjectHitTestFromPointerEvent(event, pointer = null) {
  if (loginScreen !== LOGIN_SCREENS.WORLD || !worldTerrainScene.ready || !worldTerrainScene.camera) {
    return emptyUseObjectHitTest("World terrain unavailable");
  }

  const canvas = elements.worldCanvas;
  if (!canvas) {
    return emptyUseObjectHitTest("World canvas unavailable");
  }

  const point = pointer || worldPointerSnapshotFromEvent(event);
  if (!point) {
    return emptyUseObjectHitTest("World viewport publication pending");
  }
  return nearestWorldObjectTarget(point);
}

function worldLogicalPointFromPointerEvent(event) {
  const pointer = worldPointerSnapshotFromEvent(event);
  return pointer ? { x: pointer.x, y: pointer.y } : null;
}

function recordWorldTooltipHover(hitTest, pointer) {
  const target = hitTest?.target || null;
  worldFrameDiagnosticDataset.worldTooltipHoverTarget = target
    ? `${target.kind}:${target.serialText || target.serial || "unknown"}`
    : "none";
  worldFrameDiagnosticDataset.worldTooltipHoverCandidates = String(hitTest?.candidateCount || 0);
  worldFrameDiagnosticDataset.worldTooltipHoverMiss = target ? "" : String(hitTest?.missReason || "");
  worldFrameDiagnosticDataset.worldTooltipHoverProjection = String(target?.projectionId || "");
  worldFrameDiagnosticDataset.worldTooltipHoverSource = String(target?.sourceId || "");
  worldFrameDiagnosticDataset.worldTooltipHoverPointer = pointer
    ? `${Math.trunc(pointer.x)},${Math.trunc(pointer.y)}`
    : "unavailable";
}

function recordWorldTooltipMutation(receipt) {
  const sent = (receipt?.sentEffects || []).filter((entry) => {
    const purpose = entry?.packet?.purpose || entry?.effect?.purpose || "";
    return purpose === "object-property-request";
  });
  if (sent.length > 0) {
    const queryCount = Number(document.body.dataset.worldTooltipQueryCount || 0);
    document.body.dataset.worldTooltipQueryCount = String(queryCount + sent.length);
    const bytes = sent[sent.length - 1]?.bytes || [];
    document.body.dataset.worldTooltipQueryBytes = Array.from(bytes)
      .map((byte) => Number(byte).toString(16).padStart(2, "0"))
      .join(" ");
  }
  worldFrameDiagnosticDataset.worldTooltipRuntimeAction = String(
    receipt?.result?.view?.lastAction || "",
  );
  delete document.body.dataset.worldTooltipRuntimeError;
}

function worldPointerSnapshotFromEvent(event) {
  try {
    return committedWorldPointerSnapshot({ canvas: elements.worldCanvas,
      viewport: committedWorldViewportForInput(elements.worldCanvas),
      projectionId: presentedWorldProjectionId(), event,
      visualViewport: window.visualViewport, window });
  } catch (_) {
    return null;
  }
}

let worldPointerOverlayRefreshPending = false;

function refreshWorldPointerOverlayAfterCommit() {
  try {
    const refreshed = worldPointerOverlayHost.refresh();
    if (refreshed) {
      window.openUoWorldCursor = refreshed;
    }
    worldLocomotionInputHost.refresh();
    return true;
  } catch (error) {
    document.body.dataset.worldPointerDiagnostic = errorMessage(error);
    return false;
  }
}

function committedWorldViewportForInput(canvas) {
  return committedWorldInputViewport(canvas, worldViewportHost.current(), worldTerrainScene.viewportRevision);
}

function emptyUseObjectHitTest(missReason = "") {
  return {
    target: null,
    candidateCount: 0,
    missReason,
  };
}

function presentedWorldProjectionId() {
  return resolvePresentedWorldProjectionId({
    projectionId: worldProjectionFrame?.projectionId,
    active: worldRendererTerrainResources?.framePublication?.active,
    presentedIdentity: presentedWorldFrameIdentity,
    width: elements.worldCanvas?.width,
    height: elements.worldCanvas?.height,
  });
}

function finishWorldInputPresentation(identity) {
  presentedWorldFrameIdentity = identity;
  worldObjectHoverHost.refresh();
  if (presentedWorldProjectionId() && worldPointerOverlayRefreshPending) {
    worldPointerOverlayRefreshPending = !refreshWorldPointerOverlayAfterCommit();
  }
  worldPresentedInputHost.flush();
}

function nearestWorldObjectTarget(point) {
  if (!worldViewportSmokeHarnessActive && worldSessionInfo?.active && (
    worldTerrainScene.mapGeneration !== worldMapBlock.mapGeneration
    || !worldMapContainsPlayer(worldMapBlock, worldSessionInfo?.player, worldSessionInfo?.map?.facet, worldSessionInfo?.map?.revision)
  )) {
    return emptyUseObjectHitTest("World destination presentation pending");
  }
  if (!presentedWorldProjectionId()) {
    return emptyUseObjectHitTest("World frame presentation pending");
  }
  const runtime = ensurePreworldRuntime();
  if (!runtime || !worldProjectionFrame.active) {
    return emptyUseObjectHitTest("World projection unavailable");
  }
  try {
    return worldExtractionAdapter.pickPixel(runtime, point.x, point.y);
  } catch (error) {
    return emptyUseObjectHitTest(errorMessage(error));
  }
}

function movementDirectionFromTarget(worldX, worldY, running) {
  const player = worldSessionInfo?.player;
  if (!player) {
    return null;
  }

  const baseDirection = movementVectorDirection({
    x: Math.sign(worldX - Number(player.x)),
    y: Math.sign(worldY - Number(player.y)),
  });
  if (baseDirection === null) {
    return null;
  }

  return running ? baseDirection | MOVEMENT_RUN_FLAG : baseDirection;
}

function movementStatus() {
  const ready = canSendMovementRequest() ? "ready" : "idle";
  const source = movementHostState.inputSource ? `source ${movementHostState.inputSource}` : "source none";
  const mouse =
    movementHostState.mouseActive
      ? `mouse ${Math.round(movementHostState.mouseRange || 0)}px ${
          movementHostState.mouseDirection === null || movementHostState.mouseDirection === undefined
            ? "dead-zone"
            : movementDirectionLabel(movementHostState.mouseDirection)
        }`
      : "mouse idle";
  const prediction = movementHostState.prediction?.active
    ? `prediction ${movementHostState.prediction.source} ${movementHostState.prediction.label}`
    : "prediction none";
  const pending = movementState.pendingCount > 0
    ? `pending ${movementState.pending.map((request) => `#${request.sequence}`).join(",")}`
    : "no pending";
  const sent = movementHostState.lastIntent
    ? `sent ${movementHostState.lastIntent.label} #${movementHostState.lastIntent.sequence} ${movementHostState.lastIntent.source || "input"}`
    : "sent none";
  const ack = movementState.lastAck ? `ack #${movementState.lastAck.sequence}` : "ack none";
  const rejected = movementState.lastRejection ? `reject #${movementState.lastRejection.sequence}` : "reject none";
  const target = movementTargetPreview.active
    ? `target ${movementTargetPreview.worldX},${movementTargetPreview.worldY} ${movementTargetPreview.label || "none"}`
    : movementTargetPreview.error
      ? `target ${movementTargetPreview.error}`
      : "target none";
  const autoWalk = movementHostState.autoWalk?.active
    ? `auto-walk ${movementHostState.autoWalk.nextIndex}/${movementHostState.autoWalk.totalSteps} -> ${movementHostState.autoWalk.targetWorldX},${movementHostState.autoWalk.targetWorldY}, remaining ${movementHostState.autoWalk.remaining.length}`
    : movementHostState.autoWalk?.lastStopReason
      ? `auto-walk stopped ${movementHostState.autoWalk.lastStopReason}`
      : "auto-walk idle";
  const error = movementHostState.lastError ? `, ${movementHostState.lastError}` : "";
  return `movement ${ready}/${movementState.phase}, next #${movementState.nextSequence}, ${source}, ${mouse}, ${prediction}, ${pending}, ${sent}, ${ack}, ${rejected}, ${target}, ${autoWalk}${error}`;
}

function useObjectStatus() {
  const runtime = useObjectState.runtimeView;
  const ready = worldRuntimeReady() ? "runtime" : "idle";
  const target = useObjectState.hoverTarget
    ? `target ${useObjectState.hoverTarget.kind} ${useObjectState.hoverTarget.serialText} ${useObjectState.hoverTarget.hitMode || "hit"}`
    : "target none";
  const selected = runtime?.selectedSerial === null || runtime?.selectedSerial === undefined
    ? "selected none"
    : `selected ${serialHexLabel(runtime.selectedSerial)}`;
  const targetState = runtime?.target ? `target-id ${runtime.target.targetId}` : "target-id none";
  const outcome = runtime?.lastOutcome ? `outcome ${runtime.lastOutcome}` : "outcome idle";
  const hit = `hit ${useObjectState.lastHitMode || "none"}, candidates ${useObjectState.candidateCount || 0}`;
  const error = useObjectState.lastError ? `, ${useObjectState.lastError}` : "";
  return `use ${ready}, ${target}, ${hit}, ${selected}, ${targetState}, ${outcome}${error}`;
}

function updateWorldStateDisplays(options = {}) {
  if (options.refreshProjection !== false) {
    refreshWorldObjectSprites();
  }
  setText(elements.worldEntityState, worldEntitySummary());
  updateWorldShell();
}

function worldEntitySummary() {
  return `${worldStateMirror.mobiles.size} mobile(s), ${worldStateMirror.items.size} item(s), ${worldStateMirror.appliedPackets} update(s), ${worldStateMirror.unmappedPackets} unmapped`;
}

function renderWorldPacketLog() {
  if (!elements.worldPacketLog) {
    return;
  }

  if (worldPacketSummaries.length === 0) {
    elements.worldPacketLog.replaceChildren();
    return;
  }

  elements.worldPacketLog.replaceChildren(
    ...worldPacketSummaries.map((summary) => {
      const row = document.createElement("div");
      const opcode = document.createElement("span");
      const detail = document.createElement("strong");
      const status = document.createElement("em");
      row.className = "world-packet-row";
      row.dataset.decodeStatus = summary.decodeStatus || "unknown";
      opcode.textContent = summary.opcode || "0x??";
      detail.textContent = `${summary.name || "Unknown"} (${summary.category || "Unknown"}, ${summary.length ?? 0} bytes)`;
      status.textContent =
        summary.decodeStatus === "decoded" ? "decoded" : summary.error || summary.decodeStatus || "unknown";
      row.append(opcode, detail, status);
      return row;
    }),
  );
}

function worldPlayerStatus(info) {
  const player = info?.player;
  if (!player) {
    return "No player state";
  }

  return `${player.serialHex} body ${player.body} at ${player.x},${player.y},${player.z} dir ${player.direction}`;
}

function enterWorldShell(detail = "World ready") {
  loadingCancelable = false;
  clearPreworldInputForWorld();
  setLoginScreen(LOGIN_SCREENS.WORLD, {
    flowStep: LOGIN_FLOW_STEPS.WORLD,
  });
  worldTopBarHost.open();
  setMovementHostState({
    ...movementHostState,
    lastError: "",
  });
  if (elements.worldCanvas) {
    elements.worldCanvas.style.visibility = "";
    elements.worldCanvas.style.pointerEvents = "";
    elements.worldCanvas.dataset.presentationReady = "true";
    elements.worldCanvas.focus({ preventScroll: true });
  }
  setText(elements.phaseState, detail);
  startWorldPingLoop();
  refreshWorldResourcePreloadState("enter-world", { updateStatus: false });
  startWorldRenderer();
  worldViewportHost.schedule("enter-world");
  updateWorldShell();
}

async function enterWorldShellWhenPrepared(detail = "World ready", generation = null) {
  if (productSceneReadinessPreparing || worldRuntimeReady() || !worldServerRuntimeReady()) {
    return worldRuntimeReady();
  }
  productSceneReadinessPreparing = true;
  setLoginScreen(LOGIN_SCREENS.LOADING, {
    flowStep: LOGIN_FLOW_STEPS.ENTERING_WORLD,
    loading: "Entering Britannia",
    detail: "Preparing complete world",
    cancelable: false,
  });
  setText(elements.phaseState, "Preparing complete world");
  try {
    beginHiddenWorldCandidatePresentation();
    const publication = await productSceneReadinessHost.publish(
      "world",
      async () => prepareWorldViewportRuntime({
        retryResources: detail === "user-retry",
        readinessGeneration: generation,
      }),
      generation,
    );
    exposeWorldSceneReadinessPublication(document.body.dataset, publication);
    if (!publication.committed) {
      renderLoginGumpRuntime();
      return false;
    }
    enterWorldShell(detail);
    return true;
  } catch (error) {
    console.warn("OpenUO world viewport preparation failed", error);
    renderLoginGumpRuntime();
    return false;
  } finally {
    productSceneReadinessPreparing = false;
  }
}

async function prepareWorldViewportRuntime(options = {}) {
  if (worldViewportSmokeReadinessPrepare) {
    if (worldViewportSmokeReadinessFailures > 0) {
      worldViewportSmokeReadinessFailures -= 1;
      throw new Error("controlled world readiness candidate failure");
    }
    return worldViewportSmokeReadinessPrepare();
  }
  beginHiddenWorldCandidatePresentation();
  if (options.retryResources) {
    const store = browserAssetStore;
    let directory;
    await repairMissingWorldEntryAssets({
      store,
      currentStore: () => browserAssetStore,
      async downloadVerified(baseUrl, resource) {
        directory ??= await openBrowserAssetStorageDirectory();
        await navigator.locks.request("open-uo-cdn-sync", async () => {
          const applied = await readAppliedAssetManifest(directory);
          const active = applied?.resourcesByName?.get(resource.name);
          if (active && active.sha256 !== resource.sha256) throw new Error("World entry asset version changed");
          if (await manifestResourceNeedsDownload(directory, resource, null)) {
            const bytes = await downloadAndVerifyManifestResource(baseUrl, resource);
            await writeBytesToBrowserStore(directory, resource.name, bytes);
          }
        });
      },
      scanInventory: () => scanBrowserAssetStorageDirectory(directory),
    });
    if (browserAssetStore !== store
      || clientRuntimeView?.productSceneReadiness?.world?.generation !== options.readinessGeneration) {
      throw new Error("World entry resource recovery was superseded");
    }
    // Negative animation reads belong to the old resource generation. Keep the
    // authoritative character and refresh only the host's derived resources.
    worldMobileAnimationHost.reset(worldMobileAnimationHost.ticket() + 1);
  }
  await ensureWorldTileDataBytes();
  await ensureWorldAnimDataBytes();
  await worldSkillsHost.ensure();
  if (!worldTileDataBytes || !worldAnimDataBytes) {
    throw new Error("World static animation resources unavailable");
  }
  ensurePreworldRuntime().configure_world_static_animations(worldTileDataBytes, worldAnimDataBytes);
  await refreshWorldPlayerRenderState("world-prewarm");
  await bootstrapWorldMapResources();
  const viewportPublication = await publishWorldReadinessFrame();
  if (!viewportPublication?.committed && viewportPublication?.reason !== "viewport-current") {
    const detail = productScenePublicationFailureDetail(viewportPublication);
    throw new Error(`world viewport candidate failed: ${detail}`);
  }
  if (!worldTerrainScene.ready || !worldProjectionFrame.active) {
    throw new Error("world paired frame is unavailable");
  }

  await Promise.all([
    primeTerrainTextureCache(worldTerrainScene),
    primeStaticArtTextureCache(worldTerrainScene),
    primePlayerAnimationTextureCache(),
  ]);
  prepareWorldRendererUploads();
  refreshWorldResourcePreloadState("world-prewarm", { updateStatus: false });
  renderPreparedWorldCandidate();
  refreshWorldResourcePreloadState("world-prewarm-rendered", { updateStatus: false });
  return evaluateCommittedWorldReadiness({
    frame: worldProjectionFrame,
    scene: worldTerrainScene,
    viewport: worldViewportHost.current(),
    preload: worldResourcePreload,
    mobileCache: playerAnimationTextureCache,
    mobileAtlas: playerAnimationAtlas,
  });
}

function beginHiddenWorldCandidatePresentation() {
  const canvas = elements.worldCanvas;
  if (!canvas) {
    throw new Error("world canvas is unavailable");
  }
  canvas.hidden = false;
  canvas.style.visibility = "hidden";
  canvas.style.pointerEvents = "none";
  canvas.dataset.presentationReady = "false";
}

async function publishWorldReadinessFrame() {
  return publishWorldReadinessFrameWhenSettled({
    viewportHost: worldViewportHost, preparePendingTerrain: decodeCurrentWorldMapBlock,
    monotonicNow: productSceneMonotonicNow,
  });
}

function renderPreparedWorldCandidate() {
  const gl = ensureWorldRendererContext();
  const canvas = elements.worldCanvas;
  if (!gl || !canvas) {
    throw new Error("world WebGL candidate is unavailable");
  }
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0.025, 0.038, 0.034, 1);
  gl.clear(gl.COLOR_BUFFER_BIT);
  renderTerrainScene(gl, canvas.width, canvas.height);
  const error = gl.getError?.() ?? gl.NO_ERROR;
  if (error !== gl.NO_ERROR) {
    throw new Error(`world candidate WebGL error 0x${Number(error).toString(16)}`);
  }
}

async function runWorldViewportSmokeHarness() {
  const smokeState = {
    ready: false,
    status: "starting",
    startedAt: Date.now(),
    finishedAt: null,
    error: "",
  };
  window.openUoWorldSmoke = smokeState;
  document.body.dataset.worldSmoke = "starting";
  const previousSmokeSocket = worldViewportSmokeSocket;
  const previousSmokeMonotonicNow = worldViewportSmokeMonotonicNow;
  const serverPopupPackets = [];
  const playableMovementSequences = new Set();
  const playableEquipmentBySerial = new Map(
    PLAYABLE_EQUIPMENT_ITEMS.map((item) => [item.serial, item]),
  );
  const playableEquipmentTrace = [];
  const playableEquipmentByLayer = new Map();
  let playableEquipmentMode = "accept";
  let playablePlayerSerial = 1;
  let smokeStatusRequest = null;
  let smokeRuntime = null;
  let playableTransportActive = false;
  worldViewportSmokePopupRequestCount = 0;
  worldViewportSmokePopupRequestError = "";
  worldViewportSmokeHarnessActive = true;
  worldFrameDiagnosticDatasetHost.setEnabled(true);
  worldViewportSmokeSocket = Object.freeze({
    readyState: WebSocket.OPEN,
    send(bytes) {
      const view = bytes instanceof Uint8Array
        ? bytes
        : ArrayBuffer.isView(bytes)
          ? new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength)
          : new Uint8Array(bytes);
      serverPopupPackets.push(Uint8Array.from(view));
      if (playableTransportActive && view[0] === 0x02 && smokeRuntime) {
        const sequence = Number(view[2]) & 0xff;
        if (!playableMovementSequences.has(sequence)) {
          playableMovementSequences.add(sequence);
          window.setTimeout(() => {
            try {
              smokeRuntime.dispatch_network_bytes_json(
                Uint8Array.from([0x22, sequence, 1]),
                worldViewportSmokeMonotonicNow?.() ?? performance.now(),
              );
              document.body.dataset.playableMovementAckCount = String(
                playableMovementSequences.size,
              );
            } catch (error) {
              document.body.dataset.playableMovementAckError = errorMessage(error);
            }
          }, 25);
        }
      }
      if (playableTransportActive && view[0] === 0x13 && smokeRuntime) {
        const data = new DataView(view.buffer, view.byteOffset, view.byteLength);
        const serial = data.getUint32(1, false);
        const requestedLayer = view[5];
        const item = playableEquipmentBySerial.get(serial);
        pushPlayableEquipmentTrace(playableEquipmentTrace, {
          kind: "equip-request",
          serial,
          layer: requestedLayer,
          mode: playableEquipmentMode,
        });
        if (item && playableEquipmentMode === "accept") {
          window.setTimeout(() => {
            const displaced = [];
            const sameLayer = playableEquipmentByLayer.get(item.layer);
            if (sameLayer && sameLayer.serial !== item.serial) displaced.push(sameLayer);
            if (item.category === "two-handed") {
              const oneHanded = playableEquipmentByLayer.get(0x01);
              if (oneHanded) displaced.push(oneHanded);
            }
            const packets = [playableEquipmentEquipUpdatePacket(item, playablePlayerSerial)];
            for (const previous of displaced) {
              playableEquipmentByLayer.delete(previous.layer);
              packets.push(playableEquipmentContainerUpdatePacket(previous));
            }
            playableEquipmentByLayer.set(item.layer, item);
            settlePlayableEquipmentPacket(
              smokeRuntime,
              concatenateBytes(packets),
              playableEquipmentTrace,
              {
                kind: "equip-authority",
                serial,
                layer: item.layer,
                displaced: displaced.map((entry) => entry.serial),
              },
            );
          }, 250);
        } else if (playableEquipmentMode === "reject") {
          playableEquipmentMode = "accept";
          window.setTimeout(() => settlePlayableEquipmentPacket(
            smokeRuntime,
            Uint8Array.from([0x27, 0x00]),
            playableEquipmentTrace,
            { kind: "equip-rejected", serial, layer: requestedLayer },
          ), 250);
        }
      }
      if (playableTransportActive && view[0] === 0x08 && smokeRuntime) {
        const data = new DataView(view.buffer, view.byteOffset, view.byteLength);
        const serial = data.getUint32(1, false);
        const item = playableEquipmentBySerial.get(serial);
        pushPlayableEquipmentTrace(playableEquipmentTrace, {
          kind: "drop-request",
          serial,
          mode: playableEquipmentMode,
        });
        if (item && playableEquipmentMode === "accept") {
          window.setTimeout(() => {
            if (playableEquipmentByLayer.get(item.layer)?.serial === item.serial) {
              playableEquipmentByLayer.delete(item.layer);
            }
            settlePlayableEquipmentPacket(
              smokeRuntime,
              playableEquipmentContainerUpdatePacket(item),
              playableEquipmentTrace,
              { kind: "container-authority", serial, layer: item.layer },
            );
          }, 250);
        } else if (playableEquipmentMode === "reject") {
          playableEquipmentMode = "accept";
          window.setTimeout(() => settlePlayableEquipmentPacket(
            smokeRuntime,
            Uint8Array.from([0x27, 0x00]),
            playableEquipmentTrace,
            { kind: "drop-rejected", serial, layer: item?.layer ?? null },
          ), 250);
        }
      }
    },
  });

  try {
    const runtime = ensurePreworldRuntime();
    smokeRuntime = runtime;
    let smokeMonotonicMs = performance.now();
    const currentSmokeMonotonic = () => {
      smokeMonotonicMs = alignWorldSmokeMonotonic(
        runtime,
        smokeMonotonicMs,
        smokeMonotonicMs,
      );
      return smokeMonotonicMs;
    };
    worldViewportSmokeMonotonicNow = currentSmokeMonotonic;
    const preworldAssets = worldViewportSmokePreworldAssets();
    installWorldViewportSmokeCursorVariants();
    await captureProductAccountReadinessEvidence(runtime, preworldAssets);
    smokeMonotonicMs = currentSmokeMonotonic();
    const fixture = installWorldViewportSmokeRuntime(runtime, smokeMonotonicMs);
    loginFontBytes = fixture.fontBytes;
    loginHueBytes = fixture.hueBytes;
    worldViewportSmokeAssetFiles = new Map([
      ["unifont.mul", fixture.unicodeFontBytes],
      ["unifont1.mul", fixture.unicodeFontBytes],
      ["unifont2.mul", fixture.unicodeFontBytes],
      ["unifont3.mul", fixture.unicodeFontBytes],
      ["skills.idx", fixture.skillsIndexBytes],
      ["skills.mul", fixture.skillsDataBytes],
    ]);
    const skillsAssetControl = Object.freeze({
      malformed: () => worldViewportSmokeAssetFiles.set("skills.idx", new Uint8Array([1])),
      restore: () => {
        worldViewportSmokeAssetFiles.set("skills.idx", fixture.skillsIndexBytes);
        worldViewportSmokeAssetFiles.set("skills.mul", fixture.skillsDataBytes);
      },
    });
    worldViewportSmokeAnimationRecord = fixture.animationRecordBytes;
    worldViewportSmokeAnimationSurface = fixture.animationFrameSurface;
    worldViewportSmokeGumpAssets = fixture.gumpAssets;
    setLoginFontState({
      ready: true,
      source: "world-viewport-smoke",
      hueReady: true,
      error: "",
    });
    readClientRuntimeView();
    if (!worldServerRuntimeReady() || worldRuntimeReady()) {
      throw new Error("Rust world server/presentation readiness phases were not separated");
    }
    setLoginScreen(LOGIN_SCREENS.LOADING, {
      flowStep: LOGIN_FLOW_STEPS.ENTERING_WORLD,
      loading: "Entering Britannia",
      detail: "Preparing complete world",
      cancelable: false,
    });
    beginHiddenWorldCandidatePresentation();
    document.body.dataset.productWorldServerReadyGate = "1";
    applyWorldSessionView(fixture.world, "world-viewport-smoke-runtime");
    worldViewportSmokeReadinessDeferred = true;
    installWorldViewportSmokeScene(fixture);
    worldViewportSmokeReadinessFailures = 1;
    worldViewportSmokeReadinessPrepare = () => prepareWorldViewportSmokeReadiness(fixture);
    await runWorldViewportBrowserSmoke({
      state: smokeState,
      runtime,
      viewportHost: worldViewportHost,
      frame: () => worldProjectionFrame,
      scene: () => worldTerrainScene,
      cache: () => staticArtTextureCache,
      playerAnimationCache: () => playerAnimationTextureCache,
      playerAnimationAtlas: () => playerAnimationAtlas,
      mobileAnimationHostView: () => worldMobileAnimationHost.view(),
      animationRecordControl: fixture.animationRecordControl,
      renderer: () => worldRenderer,
      gl: () => worldRendererContext,
      canvas: elements.worldCanvas,
      pointerCanvas: elements.worldPointerCanvas,
      pointerState: () => worldPointerOverlayHost.current(),
      tooltipCanvas: worldTooltipOverlay.canvas,
      gumpCanvas: elements.worldGumpCanvas,
      gumpHost: worldGumpHost,
      skillsHost: worldSkillsHost,
      skillsAssetControl,
      transportPackets: serverPopupPackets,
      gumpAssetControl: fixture.gumpAssetControl,
      serverPopupPackets,
      serverPopupRequestState: () => Object.freeze({
        count: worldViewportSmokePopupRequestCount,
        error: worldViewportSmokePopupRequestError,
      }),
      pickWorldFromEvent: useObjectHitTestFromPointerEvent,
      pickAt: (x, y) => worldExtractionAdapter.pickBounds(runtime, x, y),
      pickPixelAt: (x, y) => worldExtractionAdapter.pickPixel(runtime, x, y),
      cancelTarget: () => worldObjectInteractionHost.cancelTarget(),
      fontBytes: fixture.fontBytes,
      statusRequest: () => smokeStatusRequest,
      devPanel: elements.devPanel,
      devMode,
      monotonicNow: currentSmokeMonotonic,
      publishFrameAt: async (monotonicMs) => {
        smokeMonotonicMs = Math.trunc(alignWorldSmokeMonotonic(
          runtime,
          smokeMonotonicMs,
          monotonicMs,
        ));
        const result = await publishWorldViewportSmokeFrameWhenIdle(smokeMonotonicMs);
        if (result?.committed) renderPreparedWorldCandidate();
        return result;
      },
      advanceInputAt: async (monotonicMs) => {
        smokeMonotonicMs = Math.trunc(alignWorldSmokeMonotonic(
          runtime,
          smokeMonotonicMs,
          monotonicMs,
        ));
        worldLocomotionInputHost.tick(smokeMonotonicMs);
        const result = await publishWorldViewportSmokeFrameWhenIdle(smokeMonotonicMs);
        if (result?.committed) renderPreparedWorldCandidate();
        return result;
      },
      drawCommitted: (drawOptions = {}) => {
        const gl = worldRendererContext;
        const canvas = elements.worldCanvas;
        if (!gl || !canvas) throw new Error("World smoke renderer is unavailable");
        gl.viewport(0, 0, canvas.width, canvas.height);
        gl.clearColor(0.025, 0.038, 0.034, 1);
        gl.clear(gl.COLOR_BUFFER_BIT);
        return renderTerrainScene(gl, canvas.width, canvas.height, drawOptions);
      },
      requestFrame: (callback) => window.requestAnimationFrame((timestamp) => {
        // The deterministic harness freezes business time but still owns host
        // display turns. Observer requests no longer publish synchronously.
        if (worldEffectFrameDriver.metrics().queued) {
          worldEffectFrameDriver.advance(currentSmokeMonotonic(), false, true, false);
        }
        callback(timestamp);
      }),
      setDprOverride: (value) => { worldViewportDevicePixelRatioOverride = value; },
      scheduleRender: scheduleWorldRenderFrame,
      enterWorld: async () => {
        document.body.dataset.productWorldSmokePhase = "readiness-request";
        invalidateProductSceneReadiness("world");
        worldViewportSmokeReadinessDeferred = false;
        const completion = requestProductSceneReadiness("world", "smoke-production-enter-world");
        void completion.then((result) => {
          document.body.dataset.productWorldCompletion = result.committed
            ? "ready"
            : `failed:${result.reason}`;
        });
        renderLoginGumpRuntime();
        const worldLoadingColors = canvasColorCount(elements.canvas);
        if (
          worldRuntimeReady()
          || elements.worldCanvas.style.pointerEvents !== "none"
          || loginGumpRuntime.controls.length !== 0
          || worldLoadingColors < 2
        ) {
          throw new Error("Incomplete world candidate escaped the canvas Loading gate");
        }
        const readiness = await completion;
        document.body.dataset.productWorldSmokePhase = "readiness-complete";
        if (
          !readiness.committed
          || readiness.attempts !== 2
          || worldViewportSmokeReadinessFailures !== 0
          || !worldRuntimeReady()
        ) {
          throw new Error(`Production World retry did not recover: ${readiness.reason}`);
        }
        document.body.dataset.productWorldAutoRetry = "1";
        document.body.dataset.productWorldControlledFailure = "1";
        document.body.dataset.productWorldRetryAttemptCount = String(readiness.attempts);
        document.body.dataset.productWorldFailedCandidateRetained = "1";
        document.body.dataset.productWorldLoadingColors = String(worldLoadingColors);
        document.body.dataset.productWorldSmokePhase = "controls-activate";
        const activated = await activateWorldViewportSmokeControls(fixture);
        document.body.dataset.productWorldSmokePhase = "controls-active";
        smokeStatusRequest = activated.statusRequest;
      },
      publishFailure: (viewport, monotonicMs) => publishWorldViewportSmokeFailure(
        runtime,
        viewport,
        monotonicMs,
      ),
      exerciseCommittedConsumers: () => {
        prepareWorldRendererUploads();
        const rect = elements.worldCanvas.getBoundingClientRect();
        const init = {
          bubbles: true,
          clientX: rect.left + rect.width / 2,
          clientY: rect.top + rect.height / 2,
          button: 0,
          buttons: 0,
          pointerId: 91,
          pointerType: "mouse",
        };
        elements.worldCanvas.dispatchEvent(new PointerEvent("pointermove", init));
        elements.worldCanvas.dispatchEvent(new PointerEvent("pointerup", init));
        elements.worldCanvas.dispatchEvent(new MouseEvent("click", init));
      },
    });

    const readyWorldColors = Number(document.body.dataset.worldSmokePixelColors || 0);
    if (readyWorldColors < 2) {
      throw new Error("Complete World publication did not produce non-black pixels");
    }
    document.body.dataset.productWorldReadyPixelColors = String(readyWorldColors);
    document.body.dataset.productWorldTimeline = "server-ready>loading>complete-world";

    if (new URLSearchParams(window.location.search).get("playable") === "1") {
      await closePlayableSmokeGumps();
    }

    smokeState.ready = true;
    smokeState.status = "ready";
    smokeState.finishedAt = Date.now();
    document.body.dataset.worldSmoke = "ready";
    if (new URLSearchParams(window.location.search).get("playable") === "1") {
      const externalRuntimeAt = Number(JSON.parse(runtime.client_runtime_view_json()).monotonicMs);
      const externalBrowserAt = performance.now();
      worldViewportSmokeMonotonicNow = () => Math.trunc(
        externalRuntimeAt + Math.max(0, performance.now() - externalBrowserAt),
      );
      playableTransportActive = true;
      playablePlayerSerial = Number(fixture.player.serial);
      window.openUoPlayableBrowserServer = Object.freeze({
        items: PLAYABLE_EQUIPMENT_ITEMS,
        isGumpFree(clientX, clientY) {
          return !worldGumpHost.hitFromEvent({ clientX, clientY })?.result?.hit;
        },
        committedGumpHit(clientX, clientY) {
          return worldGumpHost.hitFromEvent({ clientX, clientY })?.result?.hit || null;
        },
        async startEquipmentFixture() {
          worldViewportSmokeStaticArtAssets = playableEquipmentStaticArtAssets;
          worldViewportSmokeTileDataBytes = fixture.tiledataBytes;
          worldTerrainTiledataHost.invalidate(runtime);
          worldTileDataBytes = await worldTerrainTiledataHost.ensure(runtime);
          worldMobileAnimationHost.reset(worldMobileAnimationHost.ticket() + 1);
          worldEffectResourcePublicationHost.invalidateResources();
          clientRuntimeHost.dispatchNetworkBytes(playableEquipmentSetupPacket(fixture.player));
          await new Promise((resolve) => window.requestAnimationFrame(resolve));
          const gumpsCommitted = await worldGumpHost.render();
          if (!gumpsCommitted) {
            throw new Error(
              `playable equipment gump publication failed: ${document.body.dataset.worldGumpDiagnostic || "none"}:`
                + `${document.body.dataset.worldGumpError || "none"}`,
            );
          }
          await publishWorldViewportSmokeFrameWhenIdle(worldViewportSmokeMonotonicNow());
          publishPlayableEquipmentSnapshot(playableEquipmentTrace, runtime);
          document.body.dataset.playableEquipmentFixture = "ready";
          return true;
        },
        setEquipmentMode(mode) {
          if (mode !== "accept" && mode !== "reject" && mode !== "timeout") {
            throw new Error("unsupported playable equipment server mode");
          }
          playableEquipmentMode = mode;
        },
        async openSkills() {
          if (!await worldSkillsHost.open()) {
            throw new Error("playable skills assets are unavailable");
          }
          await new Promise((resolve) => window.requestAnimationFrame(resolve));
          await worldGumpHost.render();
          return publishPlayableEquipmentSnapshot(playableEquipmentTrace, runtime);
        },
        snapshot: () => publishPlayableEquipmentSnapshot(playableEquipmentTrace, runtime),
        trace: () => Object.freeze(playableEquipmentTrace.map((entry) => Object.freeze({ ...entry }))),
      });
      document.body.dataset.playableEquipmentFixture = "available";
    }
  } catch (error) {
    smokeState.ready = false;
    smokeState.status = "failed";
    smokeState.error = errorMessage(error);
    smokeState.finishedAt = Date.now();
    document.body.dataset.worldSmoke = "failed";
    document.body.dataset.worldSmokeError = smokeState.error;
    setError(smokeState.error);
    console.warn("OpenUO world viewport smoke failed", error);
  } finally {
    worldViewportSmokeHarnessActive = false;
    worldFrameDiagnosticDatasetHost.setEnabled(false);
    worldViewportSmokeReadinessDeferred = false;
    worldViewportSmokeReadinessFailures = 0;
    worldViewportSmokeReadinessPrepare = null;
    const retainPlayableFixture = smokeState.ready
      && new URLSearchParams(window.location.search).get("playable") === "1";
    if (!retainPlayableFixture) {
      worldViewportSmokeSocket = previousSmokeSocket;
      worldViewportSmokeMonotonicNow = previousSmokeMonotonicNow;
    }
  }
}

function pushPlayableEquipmentTrace(trace, entry) {
  trace.push(Object.freeze({ ...entry, at: worldViewportSmokeMonotonicNow?.() ?? 0 }));
  if (trace.length > 256) {
    trace.splice(0, trace.length - 256);
  }
  document.body.dataset.playableEquipmentTraceCount = String(trace.length);
}

async function closePlayableSmokeGumps() {
  for (let attempt = 0; attempt < 16; attempt += 1) {
    const snapshot = worldGumpHost.committedSnapshot();
    const entry = [...(snapshot?.plan?.entries || [])]
      .reverse()
      .find((candidate) => !candidate.noClose);
    if (!entry) {
      document.body.dataset.playableCommittedGumps = (snapshot?.plan?.entries || [])
        .map((candidate) => `${candidate.kind}:${candidate.instanceId}:${candidate.x},${candidate.y}`)
        .join("|") || "none";
      return;
    }
    worldGumpHost.dispatchCommittedAction(
      { kind: "escape", instanceId: entry.instanceId },
      worldViewportSmokeMonotonicNow?.() ?? performance.now(),
    );
    await worldGumpHost.render();
  }
  throw new Error("playable browser gump cleanup exceeded its bounded limit");
}

function concatenateBytes(values) {
  const length = values.reduce((total, value) => total + value.length, 0);
  const combined = new Uint8Array(length);
  let offset = 0;
  for (const value of values) {
    combined.set(value, offset);
    offset += value.length;
  }
  return combined;
}

function settlePlayableEquipmentPacket(runtime, packet, trace, entry) {
  try {
    const networkResult = clientRuntimeHost.dispatchNetworkBytes(packet);
    pushPlayableEquipmentTrace(trace, entry);
    pushPlayableEquipmentTrace(trace, {
      kind: "equipment-network-applied",
      runtimePhase: networkResult?.runtimeView?.phase || "unknown",
      worldFrameHandle: Number(worldProjectionFrame?.handle || 0),
    });
    void worldGumpHost.render().then(async () => {
      let publication = null;
      for (let attempt = 0; attempt < 3; attempt += 1) {
        const beforeHandle = Number(worldProjectionFrame?.handle || 0);
        publication = await publishWorldViewportSmokeFrameWhenIdle(
          worldViewportSmokeMonotonicNow?.() ?? performance.now(),
        );
        const frameSettled = playableEquipmentFrameSettled(entry);
        pushPlayableEquipmentTrace(trace, {
          kind: "equipment-frame-publication",
          attempt: attempt + 1,
          committed: Boolean(publication?.committed),
          authoritative: frameSettled,
          reason: publication?.reason || "none",
          error: errorMessage(
            publication?.error
              || publication?.publication?.error
              || publication?.publication?.publication?.error
              || "",
          ),
          beforeHandle,
          afterHandle: Number(worldProjectionFrame?.handle || 0),
          equipmentCommands: (worldProjectionFrame?.commands || []).filter(
            (command) => command.animation?.role === "equipment",
          ).length,
          frameDiagnostics: (worldProjectionFrame?.diagnostics || []).slice(-8),
          animationDiagnostics: worldMobileAnimationHost.view().diagnostics.slice(-4),
        });
        if (publication?.committed && frameSettled) {
          document.body.dataset.playableEquipmentPublicationAttempts = String(attempt + 1);
          publishPlayableEquipmentSnapshot(trace, runtime);
          return;
        }
        await new Promise((resolve) => window.requestAnimationFrame(resolve));
      }
      document.body.dataset.playableEquipmentServerError = [
        "paired-world-publication-failed",
        publication?.reason || "unknown",
      ].join(":");
      document.body.dataset.playableEquipmentSnapshot = "publication-failed";
    }).catch((error) => {
      document.body.dataset.playableEquipmentServerError = errorMessage(error);
    });
  } catch (error) {
    document.body.dataset.playableEquipmentServerError = errorMessage(error);
  }
}

function playableEquipmentFrameSettled(entry) {
  const equipment = (worldProjectionFrame?.commands || []).filter(
    (command) => command.animation?.role === "equipment",
  );
  if (entry?.kind === "equip-authority") {
    return equipment.some((command) => Number(command.serial) === Number(entry.serial))
      && (entry.displaced || []).every((serial) => (
        !equipment.some((command) => Number(command.serial) === Number(serial))
      ));
  }
  if (entry?.kind === "container-authority") {
    return !equipment.some((command) => Number(command.serial) === Number(entry.serial));
  }
  return true;
}

function publishPlayableEquipmentSnapshot(trace, runtime = ensurePreworldRuntime()) {
  const snapshot = worldGumpHost.committedSnapshot();
  if (!snapshot) {
    document.body.dataset.playableEquipmentSnapshot = "unavailable";
    return null;
  }
  const entries = snapshot.rendererPlans.map((entry) => ({
    instanceId: entry.instanceId,
    kind: entry.plan.kind,
    x: Number(entry.x),
    y: Number(entry.y),
    plan: entry.plan,
  }));
  const container = entries.find((entry) => entry.kind === "container") || null;
  const paperdoll = entries.find((entry) => entry.kind === "paperdoll") || null;
  const skills = entries.find((entry) => entry.kind === "skills") || null;
  const topbar = entries.find((entry) => entry.kind === "topbar") || null;
  const containerBackground = container?.plan?.background?.bounds || null;
  const equipment = paperdoll?.plan?.sprites?.filter((sprite) => sprite.role === "equipment") || [];
  const paperdollBackground = paperdoll?.plan?.sprites?.find(
    (sprite) => sprite.role === "background",
  ) || null;
  const worldEquipment = (worldProjectionFrame.commands || [])
    .filter((command) => command.animation?.role === "equipment")
    .map((command) => Object.freeze({
      serial: command.serial,
      layer: command.animation.equipmentLayer,
      hue: command.hue,
      partialHue: command.partialHue,
      sourceId: command.sourceId,
      bounds: command.hitBounds,
    }));
  const pickSerials = new Set((worldProjectionFrame.pickEntries || []).map((entry) => entry.serial));
  const value = Object.freeze({
    handle: snapshot.handle,
    generation: snapshot.plan.generation,
    container: container ? Object.freeze({
      instanceId: container.instanceId,
      x: container.x,
      y: container.y,
      drop: Object.freeze({
        x: container.x + containerBackground.x + Math.max(1, containerBackground.width - 8),
        y: container.y + containerBackground.y + Math.min(8, Math.max(1, containerBackground.height - 1)),
      }),
      items: Object.freeze(container.plan.items.map((item) => Object.freeze({
        serial: item.serial,
        x: container.x + item.bounds.x + Math.max(1, Math.floor(item.bounds.width / 2)),
        y: container.y + item.bounds.y + Math.max(1, Math.floor(item.bounds.height / 2)),
        graphicId: item.graphicId,
        hue: item.hue,
      }))),
    }) : null,
    paperdoll: paperdoll ? Object.freeze({
      instanceId: paperdoll.instanceId,
      x: paperdoll.x,
      y: paperdoll.y,
      bounds: paperdollBackground ? Object.freeze({ ...paperdollBackground.bounds }) : null,
      drop: paperdollBackground ? Object.freeze({
        x: paperdoll.x + paperdollBackground.bounds.x
          + Math.max(1, Math.floor(paperdollBackground.bounds.width / 2)),
        y: paperdoll.y + paperdollBackground.bounds.y
          + Math.max(1, Math.floor(paperdollBackground.bounds.height / 2)),
      }) : null,
      equipment: Object.freeze(equipment.map((sprite) => Object.freeze({
        serial: sprite.serial,
        layer: sprite.layer,
        gumpId: sprite.gumpId,
        hue: sprite.hue,
        partialHue: sprite.partialHue,
        x: paperdoll.x + sprite.bounds.x + Math.max(1, Math.floor(sprite.bounds.width / 2)),
        y: paperdoll.y + sprite.bounds.y + Math.max(1, Math.floor(sprite.bounds.height / 2)),
      }))),
    }) : null,
    topbar: topbar ? Object.freeze({
      instanceId: topbar.instanceId,
      x: topbar.x,
      y: topbar.y,
      buttons: Object.freeze((topbar.plan.buttons || []).map((button) => Object.freeze({
        role: button.role,
        enabled: button.enabled,
        x: topbar.x + button.bounds.x + Math.max(1, Math.floor(button.bounds.width / 2)),
        y: topbar.y + button.bounds.y + Math.max(1, Math.floor(button.bounds.height / 2)),
      }))),
    }) : null,
    skills: skills ? Object.freeze({ instanceId: skills.instanceId, x: skills.x, y: skills.y }) : null,
    worldEquipmentLayers: Number(document.body.dataset.rendererPlayerEquipmentLayers || 0),
    worldEquipment: Object.freeze(worldEquipment),
    worldEquipmentPickSerials: Object.freeze(
      worldEquipment.filter((entry) => pickSerials.has(entry.serial)).map((entry) => entry.serial),
    ),
    dragPhase: JSON.parse(runtime.client_runtime_view_json()).worldItemDrag?.phase || "none",
    trace: Object.freeze(trace.map((entry) => Object.freeze({ ...entry }))),
  });
  window.openUoPlayableBrowserEquipmentSnapshot = value;
  document.body.dataset.playableEquipmentSnapshot = "ready";
  document.body.dataset.playableEquipmentContainerItems = String(value.container?.items.length || 0);
  document.body.dataset.playableEquipmentPaperdollItems = String(value.paperdoll?.equipment.length || 0);
  document.body.dataset.playableEquipmentDragPhase = value.dragPhase;
  document.body.dataset.playableEquipmentGeneration = String(value.generation);
  return value;
}

function installWorldViewportSmokeCursorVariants() {
  const variants = worldViewportSmokeCursorVariants(
    JSON.parse(wasmApi?.open_uo_preworld_cursor_resources_json?.() || "[]"),
    wasmApi?.open_uo_world_cursor_resources?.() || [],
  );
  loginOfficialCursors = new Map([...variants.preworld].map(([role, cursor]) => [
    role,
    Object.freeze({ ...cursor, dataUrl: cursorImageDataUrl(cursor) }),
  ]));
  worldOfficialCursors = new Map([...variants.world].map(([artId, cursor]) => [
    artId,
    Object.freeze({ ...cursor, dataUrl: cursorImageDataUrl(cursor) }),
  ]));
  applyOfficialCursorVariants(loginOfficialCursors);
  applyOfficialWorldCursorVariants(worldOfficialCursors);
}

async function captureProductAccountReadinessEvidence(runtime, assets) {
  const plan = productSceneCriticalAssetPlan("account-login");
  if (!plan?.gumpKeys?.length) {
    throw new Error("Rust account critical asset plan is unavailable");
  }
  loginFontBytes = assets.fontBytes;
  loginHueBytes = assets.hueBytes;
  setLoginFontState({
    ready: true,
    source: "product-readiness-smoke",
    hueReady: true,
    error: "",
  });
  loginGumpImageCache = new Map();
  loginResizePicSurfaceCache = new Map();
  setLoginScreen(LOGIN_SCREENS.ACCOUNT, { flowStep: LOGIN_FLOW_STEPS.ACCOUNT });
  const beforeInput = JSON.parse(runtime.preworld_view_json()).account.username;
  invalidateProductSceneReadiness("account-login");
  const coldGate = await requestProductSceneReadiness("account-login", "smoke-cold-missing");
  if (coldGate?.committed || coldGate?.reason !== "ineligible") {
    throw new Error(`Incomplete Account candidate did not stay ineligible: ${coldGate?.reason || "unknown"}`);
  }
  renderLoginGumpRuntime();
  window.dispatchEvent(new KeyboardEvent("keydown", { key: "x", bubbles: true }));
  const afterBlockedInput = JSON.parse(runtime.preworld_view_json()).account.username;
  const nativeOfficialInputs = document.querySelectorAll(".login-scene input").length;
  if (
    document.body.dataset.loginCriticalReady !== "false"
    || loginGumpRuntime.controls.length !== 0
    || afterBlockedInput !== beforeInput
    || nativeOfficialInputs !== 0
  ) {
    throw new Error("Account Login exposed incomplete controls or native input");
  }
  const diagnosticPixels = canvasColorCount(elements.canvas);
  if (diagnosticPixels < 2) {
    throw new Error("Account Login first-frame diagnostic is blank");
  }

  installProductReadinessSmokeGumps(plan.gumpKeys);
  const ready = await requestProductSceneReadiness("account-login", "smoke-cold-ready");
  renderLoginGumpRuntime();
  const readyPixels = canvasColorCount(elements.canvas);
  const accountControl = loginGumpRuntime.controls.find(
    (control) => control.type === "textEntry" && control.textEntry === "account",
  );
  if (
    !ready.committed
    || !accountControl
    || readyPixels < 2
    || document.body.dataset.loginCriticalReady !== "true"
  ) {
    throw new Error("Complete Account Login candidate did not publish atomically");
  }
  const pointerEvidence = await captureLoginPointerEvidence(accountControl);
  const playableBrowserInput = new URLSearchParams(window.location.search).get("playable") === "1";
  if (playableBrowserInput) {
    document.body.dataset.productAccountExternalInputBounds = [
      accountControl.x,
      accountControl.y,
      accountControl.width,
      accountControl.height,
    ].join(",");
    document.body.dataset.productAccountExternalInput = "pending";
    await waitForPlayableAccountInput(runtime, beforeInput);
  } else {
    dispatchLoginSmokePointer(accountControl);
    window.dispatchEvent(new KeyboardEvent("keydown", {
      key: "a",
      ctrlKey: true,
      bubbles: true,
    }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "p", bubbles: true }));
  }
  const focusedTextEntry = loginGumpRuntime.focusedTextEntry;
  const typedValue = JSON.parse(runtime.preworld_view_json()).account.username;
  if (typedValue !== "p") {
    throw new Error(
      `Canvas Account Login input did not reach Rust authority (focus=${focusedTextEntry || "none"})`,
    );
  }
  document.body.dataset.productAccountExternalInput = playableBrowserInput ? "received" : "synthetic";
  window.dispatchEvent(new KeyboardEvent("keydown", { key: "Backspace", bubbles: true }));
  const warm = await publishAccountLoginReadiness("smoke-warm-cache");
  if (!warm || loginGumpRuntime.controls.length === 0) {
    throw new Error("Warm Account Login publication was not stable");
  }
  disconnectClientRuntimeForSceneReadiness();
  const beforeReconnectInput = JSON.parse(runtime.preworld_view_json()).account.username;
  const reconnect = reconnectClientRuntimeForSceneReadiness("smoke-warm-reconnect");
  renderLoginGumpRuntime();
  window.dispatchEvent(new KeyboardEvent("keydown", { key: "x", bubbles: true }));
  const pendingReconnectInput = JSON.parse(runtime.preworld_view_json()).account.username;
  if (
    clientRuntimeView?.productSceneReadiness?.accountLogin?.status === "ready"
    || loginGumpRuntime.controls.length !== 0
    || pendingReconnectInput !== beforeReconnectInput
  ) {
    throw new Error("Warm reconnect exposed Account controls before Rust readiness");
  }
  const reconnectReadiness = await reconnect;
  renderLoginGumpRuntime();
  if (
    !reconnectReadiness.committed
    || clientRuntimeView?.productSceneReadiness?.accountLogin?.status !== "ready"
    || loginGumpRuntime.controls.length === 0
  ) {
    throw new Error(`Warm Account Login reconnect did not recover: ${reconnectReadiness.reason}`);
  }
  document.body.dataset.productAccountDomInputs = String(nativeOfficialInputs);
  document.body.dataset.productAccountColdGate = "1";
  document.body.dataset.productAccountCandidateGate = "1";
  document.body.dataset.productAccountWarmReady = "1";
  document.body.dataset.productAccountWarmReconnect = "1";
  document.body.dataset.productAccountReconnectAttempts = String(reconnectReadiness.attempts);
  document.body.dataset.productAccountReconnectInputGate = "1";
  document.body.dataset.productAccountRustInput = "1";
  document.body.dataset.productAccountRealBrowserInput = playableBrowserInput ? "1" : "0";
  document.body.dataset.productAccountDiagnosticColors = String(diagnosticPixels);
  document.body.dataset.productAccountReadyColors = String(readyPixels);
  document.body.dataset.productAccountTimeline = "loading>login";
  document.body.dataset.productAccountTextCursor = pointerEvidence.text ? "1" : "0";
  document.body.dataset.productAccountNormalCursor = pointerEvidence.normal ? "1" : "0";
  document.body.dataset.productAccountCursorPixels = String(pointerEvidence.visiblePixels);
}

async function waitForPlayableAccountInput(runtime, initialValue, frameLimit = 600) {
  for (let frame = 0; frame < frameLimit; frame += 1) {
    const view = JSON.parse(runtime.preworld_view_json());
    if (view.account.username !== initialValue) {
      return;
    }
    await new Promise((resolve) => window.requestAnimationFrame(resolve));
  }
  throw new Error("External browser Account Login input did not arrive within its bounded deadline");
}

function installProductReadinessSmokeGumps(keys) {
  loginGumpImageCache = new Map(keys.map((key, index) => {
    const image = document.createElement("canvas");
    image.width = 32;
    image.height = 32;
    const context = image.getContext("2d");
    context.fillStyle = `rgb(${48 + index % 96},${72 + index % 80},${96 + index % 64})`;
    context.fillRect(0, 0, image.width, image.height);
    return [key, {
      key,
      id: index,
      source: "product-readiness-smoke",
      width: image.width,
      height: image.height,
      sampleCenter: "",
      ready: true,
      failed: false,
      image,
    }];
  }));
  loginResizePicSurfaceCache = new Map();
  loginGumpRuntime.imageKeys = [...keys];
  loginGumpRuntime.imagesReady = keys.length;
}

function dispatchLoginSmokePointer(control) {
  const rect = elements.canvas.getBoundingClientRect();
  const point = {
    clientX: rect.left + ((control.x + Math.max(1, control.width) / 2) / 640) * rect.width,
    clientY: rect.top + ((control.y + Math.max(1, control.height) / 2) / 480) * rect.height,
  };
  const init = {
    bubbles: true,
    button: 0,
    buttons: 1,
    pointerId: 701,
    pointerType: "mouse",
    ...point,
  };
  elements.canvas.dispatchEvent(new PointerEvent("pointerdown", init));
  elements.canvas.dispatchEvent(new PointerEvent("pointerup", { ...init, buttons: 0 }));
}

async function captureLoginPointerEvidence(control) {
  const rect = elements.canvas.getBoundingClientRect();
  const eventAt = (logicalX, logicalY, pointerId) => new PointerEvent("pointermove", {
    bubbles: true,
    clientX: rect.left + ((logicalX + 0.5) / 640) * rect.width,
    clientY: rect.top + ((logicalY + 0.5) / 480) * rect.height,
    pointerId,
    pointerType: "mouse",
    buttons: 0,
  });
  const textX = Math.trunc(control.x + Math.max(1, control.width) / 2);
  const textY = Math.trunc(control.y + Math.max(1, control.height) / 2);
  elements.canvas.dispatchEvent(eventAt(textX, textY, 702));
  await new Promise((resolve) => window.requestAnimationFrame(resolve));
  document.body.dataset.productAccountTextCursorObserved = [
    document.body.dataset.loginPointerRole || "none",
    document.body.dataset.loginPointerArtId || "none",
    document.body.dataset.loginPointerPresentation || "none",
    loginGumpRuntime.hoveredControlId || "none",
  ].join(":");
  const text = document.body.dataset.loginPointerRole === "editable-text"
    && document.body.dataset.loginPointerArtId === "0x2078"
    && document.body.dataset.loginPointerPresentation === "native-css"
    && elements.canvas.style.cursor !== "none"
    && elements.worldPointerCanvas.hidden;
  elements.canvas.dispatchEvent(eventAt(2, 2, 703));
  await new Promise((resolve) => window.requestAnimationFrame(resolve));
  document.body.dataset.productAccountNormalCursorObserved = [
    document.body.dataset.loginPointerRole || "none",
    document.body.dataset.loginPointerArtId || "none",
    document.body.dataset.loginPointerPresentation || "none",
    loginGumpRuntime.hoveredControlId || "none",
  ].join(":");
  const normal = document.body.dataset.loginPointerRole === "normal"
    && document.body.dataset.loginPointerArtId === "0x2073"
    && document.body.dataset.loginPointerPresentation === "native-css"
    && elements.canvas.style.cursor !== "none"
    && elements.worldPointerCanvas.hidden;
  const visiblePixels = Number(loginPointerOverlayHost.current()?.visiblePixels || 0);
  elements.canvas.dispatchEvent(eventAt(textX, textY, 704));
  await new Promise((resolve) => window.requestAnimationFrame(resolve));
  document.body.dataset.productAccountCursorPixelsObserved = String(visiblePixels);
  if (!text || !normal || visiblePixels === 0) {
    throw new Error(
      `Account Login official normal/text native cursor evidence failed (${text}/${normal}/${visiblePixels})`,
    );
  }
  return Object.freeze({ text, normal, visiblePixels });
}

function canvasColorCount(canvas) {
  const context = canvas?.getContext("2d", { willReadFrequently: true });
  if (!context) return 0;
  const pixels = context.getImageData(0, 0, canvas.width, canvas.height).data;
  const colors = new Set();
  for (let offset = 0; offset < pixels.length; offset += 64) {
    colors.add(`${pixels[offset]},${pixels[offset + 1]},${pixels[offset + 2]},${pixels[offset + 3]}`);
    if (colors.size >= 4) break;
  }
  return colors.size;
}

async function prepareWorldViewportSmokeReadiness() {
  beginHiddenWorldCandidatePresentation();
  const viewportPublication = await publishWorldReadinessFrame();
  if (!viewportPublication?.committed && viewportPublication?.reason !== "viewport-current") {
    throw new Error(`smoke world viewport failed: ${viewportPublication?.reason || "unknown"}`);
  }
  await Promise.all([
    primeTerrainTextureCache(worldTerrainScene),
    primeStaticArtTextureCache(worldTerrainScene),
    primePlayerAnimationTextureCache(),
  ]);
  prepareWorldRendererUploads();
  refreshWorldResourcePreloadState("world-readiness-smoke", { updateStatus: false });
  renderPreparedWorldCandidate();
  refreshWorldResourcePreloadState("world-readiness-smoke-rendered", { updateStatus: false });
  return evaluateCommittedWorldReadiness({
    frame: worldProjectionFrame,
    scene: worldTerrainScene,
    viewport: worldViewportHost.current(),
    preload: worldResourcePreload,
    mobileCache: playerAnimationTextureCache,
    mobileAtlas: playerAnimationAtlas,
  });
}

async function activateWorldViewportSmokeControls(fixture) {
  document.body.dataset.productWorldPreloadReady = worldResourcePreload.ready ? "1" : "0";
  document.body.dataset.productWorldAnimationSignature = worldResourcePreload.animationRequestSignature;
  document.body.dataset.productWorldFrameHandle = String(worldProjectionFrame.handle);
  document.body.dataset.productWorldReady = "1";
  const previousHandle = worldProjectionFrame.handle;
  const activated = fixture.activateProductControls(productSceneMonotonicNow());
  document.body.dataset.productWorldControlsPhase = "publish";
  const controlsFrame = await publishWorldViewportSmokeFrameWhenIdle(productSceneMonotonicNow());
  document.body.dataset.productWorldControlsPhase = "published";
  if (!controlsFrame?.committed) {
    throw new Error(
      `Post-readiness Product controls did not publish a paired frame (${controlsFrame?.reason || "unknown"})`,
    );
  }
  let controlsIdentity = null;
  for (let attempt = 0; attempt < 16; attempt += 1) {
    try {
      const identity = requireCommittedProjectionViewport(
        worldViewportHost.current(),
        worldProjectionFrame,
        worldTerrainScene,
      );
      if (identity.frameHandle !== previousHandle) {
        controlsIdentity = identity;
        document.body.dataset.productWorldControlsPhase = "active";
        break;
      }
    } catch {
      // The controls frame has not become the active paired publication yet.
    }
    await new Promise((resolve) => window.requestAnimationFrame(resolve));
  }
  if (!controlsIdentity) {
    throw new Error("Post-readiness Product controls did not become the active paired frame");
  }
  document.body.dataset.productWorldControlsFrameHandle = String(controlsIdentity.frameHandle);
  document.body.dataset.productWorldControlsViewportRevision = String(controlsIdentity.revision);
  return activated;
}

function installWorldViewportSmokeScene(fixture) {
  const texture = fixture.terrainTexture;
  setTerrainTextureCache(createEmptyTerrainTextureCache({
    ready: true,
    source: "viewport-smoke",
    status: "Synthetic browser smoke terrain",
    generation: terrainTextureCache.generation + 1,
    requestSignature: "land:3",
    requested: 1,
    loaded: 1,
    cachedKeys: ["land:3"],
    requestedKeys: ["land:3"],
    textures: new Map([["land:3", texture]]),
  }));
  worldStaticArtResourceCache = createEmptyStaticArtTextureCache({
    ready: true,
    source: "viewport-smoke",
    status: "Synthetic browser smoke item surface",
    generation: worldStaticArtResourceCache.generation + 1,
    requestSignature: "visible:static:3821|static:8198;sources:",
    requested: 2,
    loaded: 2,
    requestedKeys: ["static:3821", "static:8198"],
    cachedKeys: ["static:3821", "static:8198"],
    textures: new Map([
      ["static:3821", fixture.itemTexture],
      ["static:8198", fixture.corpseTexture],
    ]),
    effectSources: new Map(),
  });
  resetWorldProjectionResourceCache();
  setWorldMapBlock({ ...fixture.mapBlock, mapGeneration: worldMapDecodeGeneration });
  document.body.dataset.worldSmokeMapEntry = "setWorldMapBlock";
}

function publishWorldViewportSmokeFailure(runtime, viewport, monotonicMs) {
  return worldEffectResourcePublicationHost.publish({
    runtime,
    adapter: worldExtractionAdapter,
    monotonicMs,
    frameOptions: {
      projectionId: worldProjectionSequence + 1,
      viewportWidth: 0,
      viewportHeight: viewport.backingHeight,
      camera: worldTerrainScene.camera,
    },
    baseScene: worldTerrainScene,
    committedCache: currentWorldProjectionResourceCache(),
    dependencies: worldTextureCacheDependencies(),
    viewport,
  });
}

function updateWorldShell() {
  setText(elements.worldState, worldSessionInfo ? worldPlayerStatus(worldSessionInfo) : "World ready");
}

function describeLoginPacket(bytes) {
  if (!wasmApi?.open_uo_describe_server_packet) {
    setText(elements.loginState, "WASM not ready");
    return null;
  }

  try {
    const summary = wasmApi.open_uo_describe_server_packet(bytes);
    setText(elements.loginState, summary);
    if (summary.startsWith("login-rejected:")) {
      clearAutoLoginState();
      return summary;
    } else if (summary.startsWith("server-list:")) {
      persistRememberedAccount({ credentials: true });
      renderShardOptions(bytes);
      continueAutoEntry(ensurePreworldRuntime(), sendPlayServer, sendPlayCharacter);
    } else if (summary.startsWith("play-server-ack:")) {
      renderPlayServerAck(bytes);
    } else if (summary.startsWith("supported-features:")) {
      applySupportedFeatures(bytes);
    } else if (summary.startsWith("character-list:") || summary.startsWith("character-list-update:")) {
      gameLoginInFlight = false;
      setGameLoginControls(gatewaySocket?.readyState === WebSocket.OPEN);
      setText(elements.characterState, summary);
      renderCharacterLobby(bytes);
      continueAutoEntry(ensurePreworldRuntime(), sendPlayServer, sendPlayCharacter);
    } else if (summary.startsWith("character-delete-result:")) {
      characterActionInFlight = false;
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      setText(elements.characterState, summary);
    } else if (summary.startsWith("login-confirmation:")) {
      characterActionInFlight = false;
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      setText(elements.phaseState, "Entering world");
      setText(elements.worldState, worldPlayerStatus(worldSessionInfo));
      void refreshWorldPlayerRenderState("login-confirmation");
      void bootstrapWorldMapResources();
      setText(elements.characterState, summary);
    } else if (summary.startsWith("login-complete:")) {
      characterActionInFlight = false;
      if (!worldSessionInfo?.active) {
        setText(elements.worldState, "Login complete, waiting for player state");
      }
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      setText(elements.characterState, summary);
    }
    setError("");
    return summary;
  } catch (error) {
    setText(elements.loginState, "Server packet decode failed");
    showErrorPopup("Packet Decode Error", `Server packet decode failed: ${errorMessage(error)}`);
    return null;
  }
}

function renderPlayServerAck(bytes) {
  if (!wasmApi?.open_uo_play_server_ack_json) {
    return;
  }

  try {
    JSON.parse(wasmApi.open_uo_play_server_ack_json(bytes));
    setGameLoginControls(gatewaySocket?.readyState === WebSocket.OPEN);
    renderPreworldRuntimeView({ view: preworldRuntimeView, expose: false });
  } catch (error) {
    clearGameLoginInfo();
    showErrorPopup("Relay Decode Error", `Play Server Ack decode failed: ${errorMessage(error)}`);
  }
}

function applySupportedFeatures(bytes) {
  if (!wasmApi?.open_uo_supported_features_json) {
    return;
  }

  try {
    const features = JSON.parse(wasmApi.open_uo_supported_features_json(bytes));
    document.body.dataset.serverSupportedFeatures = String(features.flagsHex || features.flags || 0);
    renderPreworldRuntimeView({ view: preworldRuntimeView, expose: false });
  } catch (error) {
    showErrorPopup("Feature Decode Error", `Supported Features decode failed: ${errorMessage(error)}`);
  }
}

function renderShardOptions(bytes) {
  if (!wasmApi?.open_uo_server_list_options_json) {
    return;
  }

  try {
    const options = JSON.parse(wasmApi.open_uo_server_list_options_json(bytes));
    serverListOptions = options.map((server) => ({
      ...server,
      index: Number(server.index),
      fullPercent: Number(server.fullPercent || 0),
    }));
    window.openUoServerListOptions = serverListOptions;
    renderServerList();
    setShardControls(gatewaySocket?.readyState === WebSocket.OPEN);
    renderPreworldRuntimeView({ view: preworldRuntimeView, expose: false });
  } catch (error) {
    clearShardOptions();
    showErrorPopup("Server List Error", `Server List decode failed: ${errorMessage(error)}`);
  }
}

function handleServerSelectKeyDown(event) {
  if (loginScreen !== LOGIN_SCREENS.SERVER_SELECT) {
    return;
  }

  if (event.key === "Enter") {
    event.preventDefault();
    sendPlayServer(event);
    return;
  }

  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") {
    return;
  }

  const entries = serverSelectionEntries();
  const selected = selectedServerOption();
  const currentPosition = selected
    ? entries.findIndex((server) => Number(server.index) === Number(selected.index))
    : -1;
  if (currentPosition < 0) {
    return;
  }

  event.preventDefault();
  const delta = event.key === "ArrowDown" ? 1 : -1;
  const runtime = ensurePreworldRuntime();
  if (runtime?.select_next_server) {
    try {
      runtime.select_next_server(delta);
      readPreworldRuntimeView();
      updateServerSelectionView();
      return;
    } catch (error) {
      setText(elements.loginState, errorMessage(error));
    }
  }
  const nextPosition = Math.min(Math.max(currentPosition + delta, 0), entries.length - 1);
  selectServerOption(entries[nextPosition].index);
}

function renderCharacterLobby(bytes) {
  if (!wasmApi?.open_uo_character_list_json) {
    return;
  }

  try {
    characterListInfo = JSON.parse(wasmApi.open_uo_character_list_json(bytes));
    characterActionInFlight = false;

    renderCharacterSlots();
    renderCreateOptions();
    setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
    if (existingCharacterOptions().length === 0 && canCreateCharacter()) {
      showCharacterCreation({ auto: true });
    } else {
      renderPreworldRuntimeView();
    }
  } catch (error) {
    clearCharacterLobby();
    setText(elements.characterState, "Character List decode failed");
    showErrorPopup("Character List Error", `Character List decode failed: ${errorMessage(error)}`);
  }
}

function renderCharacterSlots() {
  updateCharacterSelectionView();
}

function selectCharacterCard(character) {
  ensurePreworldRuntime()?.select_character?.(character.slot, character.name);
  readPreworldRuntimeView();
  renderCharacterSlots();
  setText(elements.characterState, `Selected ${character.name}`);
  setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
}

function handleCharacterSelectKeyDown(event) {
  if (loginScreen !== LOGIN_SCREENS.CHARACTER_SELECT) {
    return;
  }

  if (characterDeleteConfirmation) {
    if (event.key === "Enter") {
      event.preventDefault();
      sendDeleteCharacter(event);
    } else if (event.key === "Escape") {
      event.preventDefault();
      cancelCharacterDeleteConfirmation();
    }
    return;
  }

  if (event.key === "Enter") {
    event.preventDefault();
    sendPlayCharacter(event);
    return;
  }

  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") {
    return;
  }

  const delta = event.key === "ArrowDown" ? 1 : -1;
  event.preventDefault();
  const runtime = ensurePreworldRuntime();
  if (runtime?.select_next_character) {
    try {
      runtime.select_next_character(delta);
      readPreworldRuntimeView();
      renderCharacterSlots();
      setCharacterControls(gatewaySocket?.readyState === WebSocket.OPEN);
      return;
    } catch (error) {
      setText(elements.characterState, errorMessage(error));
    }
  }

  const existing = existingCharacterOptions();
  if (existing.length === 0) {
    return;
  }
  const selectedSlot = characterSelectionView()?.selectedCharacter?.slot;
  const currentPosition =
    selectedSlot !== undefined && selectedSlot !== null
      ? existing.findIndex((character) => Number(character.slot) === Number(selectedSlot))
      : -1;
  const nextPosition =
    currentPosition < 0 ? 0 : Math.min(Math.max(currentPosition + delta, 0), existing.length - 1);
  selectCharacterCard(existing[nextPosition]);
}

function selectedCharacterFromListEntry(character) {
  return {
    slot: character.slot,
    name: character.name,
  };
}

function renderCreateOptions() {
  renderCreateCityList();
}

function renderCreateCityList() {
  updateCharacterCreationView();
}

function errorMessage(error) {
  if (error instanceof Error) {
    return error.message;
  }

  return String(error);
}

function resizeCanvas(canvas = elements.canvas) {
  if (!canvas) {
    return;
  }

  const rect = canvas.getBoundingClientRect();
  const scale = window.devicePixelRatio || 1;
  const width = Math.max(1, Math.floor(rect.width * scale));
  const height = Math.max(1, Math.floor(rect.height * scale));

  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
}

function startWorldRenderer() {
  const canvas = elements.worldCanvas;
  if (!canvas) {
    worldRenderer = {
      ...createWorldRendererState(),
      backend: "unavailable",
      error: "canvas missing",
    };
    updateRendererStatus();
    return;
  }

  // A lost context is temporarily unavailable; preserve the intent to render.
  if (worldGlContextRecovery?.isLost()) {
    worldRenderer = { ...worldRenderer, running: true };
    return;
  }

  worldRendererContext = ensureWorldRendererContext();

  if (!worldRendererContext) {
    worldRenderer = {
      ...createWorldRendererState(),
      backend: "unavailable",
      error: "WebGL2 unavailable",
    };
    document.body.dataset.rendererBackend = "unavailable";
    updateRendererStatus();
    return;
  }

  worldRenderer = {
    ...worldRenderer,
    backend: "webgl2",
    running: true,
    error: "",
  };
  document.body.dataset.rendererBackend = "webgl2";
  window.openUoRenderer = worldRenderer;
  scheduleWorldRenderFrame();
  updateRendererStatus();
}

function prepareWorldRendererUploads() {
  if (!worldTerrainScene.ready) {
    return;
  }

  const gl = ensureWorldRendererContext();
  if (!gl) {
    return;
  }

  const viewport = worldViewportHost.current();
  const canvas = elements.worldCanvas;
  if (
    !viewport?.available
    || !canvas
    || canvas.width !== viewport.backingWidth
    || canvas.height !== viewport.backingHeight
    || Number(worldTerrainScene.viewportRevision) !== viewport.revision
  ) {
    return;
  }

  const resources = ensureTerrainRendererResources(gl);
  ensureTerrainAtlas(gl, resources);
  ensureStaticArtAtlas(gl, resources);
  ensurePlayerAnimationAtlas(gl, resources);
}

function ensureWorldRendererContext() {
  const canvas = elements.worldCanvas;
  if (!canvas) {
    return null;
  }

  if (!worldRendererContext) {
    worldRendererContext = canvas.getContext("webgl2", {
      alpha: false,
      antialias: false,
      depth: false,
      stencil: false,
      preserveDrawingBuffer: false,
    });
    if (worldRendererContext && !worldGlContextRecovery) {
      worldGlContextRecovery = createWorldGlContextRecovery(canvas, {
        onLost() {
          document.body.dataset.worldGlContext = "lost";
          dropWorldGlObjects();
        },
        onRestored() {
          document.body.dataset.worldGlContext = "restored";
          dropWorldGlObjects();
          if (worldRenderer.running) startWorldRenderer();
        },
      });
    }
  }

  if (worldGlContextRecovery?.isLost()) {
    return null;
  }

  return worldRendererContext;
}

function dropWorldGlObjects() {
  worldRendererTerrainResources = null;
  terrainAtlas = createEmptyTerrainAtlas({ dirty: true, sourceGeneration: -1 });
  staticArtAtlas = createEmptyStaticArtAtlas({ dirty: true, sourceGeneration: -1 });
  playerAnimationAtlas = createEmptyPlayerAnimationAtlas({ dirty: true, sourceGeneration: -1 });
}

function stopWorldRenderer() {
  presentedWorldFrameIdentity = null;
  worldPresentedInputHost.cancel("renderer-stopped");
  if (worldRendererAnimationFrame) {
    window.cancelAnimationFrame(worldRendererAnimationFrame);
    worldRendererAnimationFrame = 0;
  }
  if (
    worldRendererContext
    && worldRendererTerrainResources?.framePublication
    && !worldGlContextRecovery?.isLost()
  ) {
    releaseWorldFramePublication(
      worldRendererContext,
      worldRendererTerrainResources.framePublication,
    );
  }

  worldRenderer = {
    ...worldRenderer,
    running: false,
    backend: worldRenderer.backend === "webgl2" ? "stopped" : worldRenderer.backend,
  };
  document.body.dataset.rendererBackend = worldRenderer.backend;
  window.openUoRenderer = worldRenderer;
  updateRendererStatus();
}

function scheduleWorldRenderFrame() {
  if (!worldRenderer.running || worldRendererAnimationFrame) {
    return;
  }

  worldRendererAnimationFrame = window.requestAnimationFrame(renderWorldFrame);
}

function renderWorldFrame(timestamp = 0) {
  worldRendererAnimationFrame = 0;

  if (!worldRenderer.running || !worldRendererContext || worldGlContextRecovery?.isLost()) {
    return;
  }
  const frameStartedAt = performance.now();
  const canvas = elements.worldCanvas;
  let locomotionRuntimeActive = false;
  if (!worldViewportSmokeHarnessActive) {
    const runtime = ensurePreworldRuntime();
    const frameMonotonicMs = worldViewportSmokeMonotonicNow?.() ?? Math.max(timestamp > 0 ? timestamp : worldFrameMonotonicNow(), Number(runtime.client_runtime_monotonic_ms()));
    locomotionRuntimeActive = Boolean(runtime?.world_locomotion_active?.());
    worldFrameDiagnosticDataset.worldLocomotionRuntimeActive = locomotionRuntimeActive ? "1" : "0";
    const advance = advanceWorldFrameAfterViewport({
      viewportHost: worldViewportHost,
      frameDriver: worldEffectFrameDriver,
      monotonicMs: frameMonotonicMs,
      monotonicNow: worldFrameMonotonicNow,
      reason: "animation-frame",
    });
    worldFrameDiagnosticDataset.worldEffectFrameAdvance = advance?.reason
      || (advance?.pending ? "pending" : advance?.advanced ? "advanced" : "idle");
    if (advance?.pending && advance.publication) {
      void advance.publication.then((result) => {
        worldFrameDiagnosticDataset.worldEffectFrameSettlement = result?.reason
          || (result?.advanced ? "advanced" : "idle");
      });
    }
  }
  const advanceFinishedAt = performance.now();
  const width = canvas?.width ?? 0;
  const height = canvas?.height ?? 0;
  const playerTextured = playerAnimationAtlas.ready && playerAnimationAtlas.loaded > 0;
  const playerMissingResources = playerTextured
    ? (worldPlayerRenderState.missingResources || []).filter((resource) => resource !== "mobile-animation-decoder")
    : worldPlayerRenderState.missingResources || [];
  const playerScreen = worldTerrainScene.ready
    ? {
        x: width * WORLD_CAMERA_ANCHOR_X,
        y: height * WORLD_CAMERA_ANCHOR_Y,
      }
    : null;
  const committedPlayer = worldTerrainScene.ready ? worldTerrainScene.playerMarker : null;
  const committedRemoteMobile = worldTerrainScene.ready
    ? worldTerrainScene.objectSprites.find((entry) => entry.kind === "mobile") || null
    : null;
  if (worldTerrainScene.ready && worldTerrainScene.animatedSurfaceCount > 0) {
    worldTerrainScene = attachWorldVisualEffects(worldTerrainScene);
    window.openUoTerrainScene = worldTerrainScene;
  }
  const mobileStats = worldMobileSpriteStats(worldTerrainScene);
  const visualFinishedAt = performance.now();
  renderTerrainScene(worldRendererContext, width, height);
  const drawFinishedAt = performance.now();
  if (new URLSearchParams(window.location.search).get("playable") === "1") {
    try {
      window.openUoPlayableBrowserFrameObserver?.({
        gl: worldRendererContext,
        canvas,
        projectionId: worldProjectionFrame?.projectionId,
        frameHandle: worldProjectionFrame?.handle,
        viewportRevision: worldTerrainScene?.viewportRevision,
        rendererFrameId: worldRenderer.frameId + 1,
      });
    } catch {
      // Test-only observability must not affect Product frame publication.
    }
  }

  worldRenderer = {
    ...worldRenderer,
    frameId: worldRenderer.frameId + 1,
    width,
    height,
    renderMode: worldTerrainScene.renderMode || "pending",
    terrainTiles: worldTerrainScene.ready ? worldTerrainScene.tileCount : 0,
    terrainTextures: terrainTextureCache.loaded,
    terrainTextureRequests: terrainTextureCache.requested,
    terrainAtlasTextures: terrainAtlas.loaded,
    terrainAtlasCapacity: terrainAtlas.capacity,
    staticArtTextures: staticArtTextureCache.loaded,
    staticArtTextureRequests: staticArtTextureCache.requested,
    staticArtAtlasTextures: staticArtAtlas.loaded,
    multiComponentSets: worldMultiComponentCache.loaded,
    multiComponentRequests: worldMultiComponentCache.requested,
    multiComponents: worldTerrainScene.ready ? worldTerrainScene.multiComponentOverlayCount : 0,
    playerAnimationTextures: playerAnimationTextureCache.loaded,
    playerAnimationTextureRequests: playerAnimationTextureCache.requested,
    playerAnimationAtlasTextures: playerAnimationAtlas.loaded,
    staticOverlays: worldTerrainScene.ready ? worldTerrainScene.staticOverlayCount : 0,
    staticOverlayTotal: worldTerrainScene.ready ? worldTerrainScene.staticOverlayTotal : 0,
    objectSprites: worldTerrainScene.ready ? worldTerrainScene.objectSpriteCount : 0,
    objectSpriteTotal: worldTerrainScene.ready ? worldTerrainScene.objectSpriteTotal : 0,
    multiComponentOverlays: worldTerrainScene.ready ? worldTerrainScene.multiComponentOverlayCount : 0,
    lightSources: worldProjectionFrame.lightCommands?.length || 0,
    animatedSurfaces: worldTerrainScene.ready ? worldTerrainScene.animatedSurfaceCount : 0,
    effectDrawEntries: worldTerrainScene.ready ? worldTerrainScene.effectDrawEntryCount : 0,
    activeEffects: worldTerrainScene.effectDrawEntryCount || 0,
    unsupportedEffects: 0,
    worldDrawLayer: worldTerrainScene.ready ? worldTerrainScene.worldDrawLayerCount : 0,
    cameraAnchorX: WORLD_CAMERA_ANCHOR_X,
    cameraAnchorY: WORLD_CAMERA_ANCHOR_Y,
    playerScreenX: playerScreen?.x ?? null,
    playerScreenY: playerScreen?.y ?? null,
    playerWorldXMilli: committedPlayer?.worldXMilli ?? null,
    playerWorldYMilli: committedPlayer?.worldYMilli ?? null,
    playerLocomotionStepId: committedPlayer?.locomotionStepId ?? null,
    playerLocomotionProgressMilli: committedPlayer?.locomotionProgressMilli ?? null,
    playerAnimationFrameIndex: committedPlayer?.animation?.frameIndex ?? null,
    remoteMobileSerial: committedRemoteMobile?.serial ?? null,
    remoteMobileWorldXMilli: committedRemoteMobile?.worldXMilli ?? null,
    remoteMobileWorldYMilli: committedRemoteMobile?.worldYMilli ?? null,
    remoteMobileLocomotionStepId: committedRemoteMobile?.locomotionStepId ?? null,
    remoteMobileLocomotionProgressMilli: committedRemoteMobile?.locomotionProgressMilli ?? null,
    remoteMobileAnimationFrameIndex: committedRemoteMobile?.animation?.frameIndex ?? null,
    worldCursorDirection: worldPointerOverlayHost.current()?.plan?.direction ?? null,
    worldCursorArtId: worldPointerOverlayHost.current()?.plan?.artId ?? null,
    worldCursorOppositePlayerFacing: true,
    playerRenderReady: Boolean(worldPlayerRenderState.ready),
    playerBody: worldPlayerRenderState.body,
    playerBodyHue: worldPlayerRenderState.bodyHue ?? 0,
    playerEquipmentLayers: worldPlayerRenderState.equipmentLayerCount ?? 0,
    playerEquipmentAnimationIds: worldPlayerRenderState.equipmentAnimationIds || [],
    mobileSprites: mobileStats.count,
    equippedMobileSprites: mobileStats.equipped,
    mobileEquipmentLayers: mobileStats.equipmentLayers,
    mobileAnimationMode: playerTextured
      ? "legacy-animation-frame"
      : worldPlayerRenderState.animationMode || "pending",
    playerMissingResources: playerMissingResources.length,
    terrainBlockId: worldTerrainScene.blockId,
    terrainBlocks: worldTerrainScene.ready ? worldTerrainScene.blockCount : 0,
    terrainWindowRadius: worldTerrainScene.ready ? worldTerrainScene.windowRadius : 0,
    playerMarker: Boolean(worldTerrainScene.playerMarker),
    movementTarget: false,
    locomotionRuntimeActive,
  };
  window.openUoRenderer = worldRenderer;
  updateRendererStatus();
  const statusFinishedAt = performance.now();
  recordWorldRenderTiming({
    totalMs: statusFinishedAt - frameStartedAt,
    advanceMs: advanceFinishedAt - frameStartedAt,
    visualMs: visualFinishedAt - advanceFinishedAt,
    drawMs: drawFinishedAt - visualFinishedAt,
    statusMs: statusFinishedAt - drawFinishedAt,
  });
  scheduleWorldRenderFrame();
}

function recordWorldRenderTiming(sample) {
  clientDiagnosticMeasurements.recordFrame(sample);
  worldRenderTiming.frames += 1;
  worldRenderTiming.totalMs += sample.totalMs;
  worldRenderTiming.maxMs = Math.max(worldRenderTiming.maxMs, sample.totalMs);
  worldRenderTiming.advanceMs += sample.advanceMs;
  worldRenderTiming.visualMs += sample.visualMs;
  worldRenderTiming.drawMs += sample.drawMs;
  worldRenderTiming.statusMs += sample.statusMs;
}

function renderTerrainScene(gl, backingWidth, backingHeight, options = {}) {
  const viewport = currentWorldViewportSize();
  const width = worldProjectionFrame?.viewportWidth || viewport.width;
  const height = worldProjectionFrame?.viewportHeight || viewport.height;
  if (width <= 0 || height <= 0) return;
  const framebufferViewport = { width, height, backingWidth, backingHeight };
  const resources = ensureTerrainRendererResources(gl);
  let framebufferCandidate = null;
  try {
    prepareWorldHuePalette(gl, resources, worldProjectionFrame?.commands, loginHueBytes,
      (hue) => ensurePreworldRuntime().cached_official_hue_palette_rgba(hue));
    const identity = [
      worldProjectionFrame?.projectionId || "unavailable",
      `${width}x${height}`,
      worldLightWeatherHost.activeIdentity() || "full-bright",
    ].join("|");
    framebufferCandidate = beginWorldFramePublication(
      gl,
      resources.framePublication,
      backingWidth,
      backingHeight,
      identity,
    );
    gl.clearColor(0.025, 0.038, 0.034, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!worldTerrainScene.ready || worldTerrainScene.tiles.length === 0) {
      const diagnostic = worldProjectionDiagnostic || worldTerrainScene.diagnostic;
      const diagnosticBatches = buildWorldDiagnosticBatches(diagnostic, width, height);
      if (diagnosticBatches.length > 0) {
        drawWorldRenderBatches(gl, resources, width, height, diagnosticBatches);
      }
      const published = commitWorldFramePublication(gl, resources.framePublication, framebufferCandidate);
      framebufferCandidate = null;
      finishWorldInputPresentation(published.identity);
      return;
    }
    const atlas = ensureTerrainAtlas(gl, resources);
    const staticAtlas = ensureStaticArtAtlas(gl, resources);
    const playerAtlas = options.omitPlayerAnimation
      ? createEmptyPlayerAnimationAtlas()
      : ensurePlayerAnimationAtlas(gl, resources);
    const renderBatches = buildWorldRenderBatches(worldTerrainScene, width, height, atlas, staticAtlas, playerAtlas, {
      movementTargetPreview, vertexWorkspace: resources.worldVertices,
      omitPlayerAnimation: options.omitPlayerAnimation === true,
    });
    if (renderBatches.length > 0) {
      drawWorldRenderBatches(gl, resources, width, height, renderBatches, worldProjectionFrame.deathPalette);
    }
    const environmentPlan = buildWorldEnvironmentPlan(
      worldProjectionFrame,
      worldLightWeatherHost,
      width,
      height,
    );
    if (!environmentPlan.ready) {
      throw new Error(environmentPlan.diagnostic?.message || "world light frame is incomplete");
    }
    if (environmentPlan.batches.length > 0) {
      drawWorldEnvironment(gl, resources, width, height, environmentPlan);
    }
    const projectionDiagnosticBatches = buildWorldDiagnosticBatches(
      worldProjectionDiagnostic || worldMultiComponentCache.diagnostic,
      width,
      height,
    );
    if (projectionDiagnosticBatches.length > 0) {
      drawWorldRenderBatches(gl, resources, width, height, projectionDiagnosticBatches);
    }
    const zoom = worldViewportHost.current()?.worldZoom || 1, speechBatches = buildWorldScreenOverlayRenderBatches(worldTerrainScene, width, height, staticAtlas, { includeTooltip: false, zoom });
    if (speechBatches.length > 0) drawWorldRenderBatches(gl, resources, width / zoom, height / zoom, speechBatches);
    const framebufferPublication = commitWorldFramePublication(
      gl,
      resources.framePublication,
      framebufferCandidate,
    );
    framebufferCandidate = null;
    finishWorldInputPresentation(framebufferPublication.identity);
    const tooltipPresentation = worldTooltipOverlay.present(worldDesktopHost.current() || framebufferViewport, worldTerrainScene, staticArtTextureCache, overheadSpeechSurfaceKey);
    worldFrameDiagnosticDataset.worldLightCompositor = "ready";
    worldFrameDiagnosticDataset.worldLightCompositorIdentity = framebufferPublication.identity;
    publishCommittedWorldTooltipEvidence(
      worldFrameDiagnosticDataset,
      worldTerrainScene,
      staticArtTextureCache,
      overheadSpeechSurfaceKey,
      tooltipPresentation,
    );
    const activeDiagnostic = worldProjectionDiagnostic || worldMultiComponentCache.diagnostic || environmentPlan.diagnostic;
    if (activeDiagnostic) {
      worldRenderer = {
        ...worldRenderer,
        error: activeDiagnostic.message,
      };
      window.openUoRenderer = worldRenderer;
    } else if (worldRenderer.error) {
      worldRenderer = {
        ...worldRenderer,
        error: "",
      };
      window.openUoRenderer = worldRenderer;
    }
    return Object.freeze({ tooltipPresentation });
  } catch (error) {
    const retained = discardWorldFramePublication(
      gl,
      resources.framePublication,
      framebufferCandidate,
      backingWidth,
      backingHeight,
    );
    worldFrameDiagnosticDataset.worldLightCompositor = retained.retained
      ? "retained-last-good"
      : "safe-full-bright";
    finishWorldInputPresentation(retained.retained ? retained.identity : null);
    if (!retained.retained) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, backingWidth, backingHeight);
      gl.clearColor(0.18, 0.2, 0.18, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      const diagnostic = Object.freeze({
        domain: "world-light-compositor",
        code: "world-light-compositor-failed",
        message: errorMessage(error),
      });
      const diagnosticBatches = buildWorldDiagnosticBatches(diagnostic, width, height);
      if (diagnosticBatches.length > 0) {
        try {
          drawWorldRenderBatches(gl, resources, width, height, diagnosticBatches);
        } catch {
          // The full-bright clear remains the bounded first-frame fallback.
        }
      }
    }
    worldTooltipOverlay.clear();
    clearWorldTooltipPresentationEvidence(document.body.dataset, "final-compositor-failed");
    worldRenderer = {
      ...worldRenderer,
      error: errorMessage(error),
    };
    window.openUoRenderer = worldRenderer;
    console.warn("OpenUO terrain render failed", error);
    return Object.freeze({
      tooltipPresentation: Object.freeze({ presented: false, reason: errorMessage(error) }),
    });
  }
}

function worldMobileSpriteStats(scene) {
  const sprites = Array.isArray(scene?.objectSprites) ? scene.objectSprites : [];
  const mobiles = sprites.filter((sprite) => sprite.kind === "mobile");
  return mobiles.reduce(
    (stats, sprite) => {
      const layerCount = Number(sprite.equipmentLayerCount) || 0;
      stats.equipmentLayers += layerCount;
      if (layerCount > 0) {
        stats.equipped += 1;
      }
      return stats;
    },
    {
      count: mobiles.length,
      equipped: 0,
      equipmentLayers: 0,
    },
  );
}

function ensureTerrainRendererResources(gl) {
  if (worldRendererTerrainResources) {
    return worldRendererTerrainResources;
  }

  worldRendererTerrainResources = createWorldRendererResources(gl);
  return worldRendererTerrainResources;
}

function ensureTerrainAtlas(gl, resources) {
  setTerrainAtlasState(ensureTerrainAtlasUpload(gl, resources, terrainTextureCache, terrainAtlas));
  return terrainAtlas;
}
function ensurePlayerAnimationAtlas(gl, resources) {
  const result = ensurePlayerAnimationAtlasUpload(gl, resources, playerAnimationTextureCache, playerAnimationAtlas, {
    errorMessage,
    onDiagnostic: (diagnostic) => {
      worldRenderer = {
        ...worldRenderer,
        playerAnimationAtlasDiagnostic: diagnostic.message,
      };
      window.openUoRenderer = worldRenderer;
    },
  });
  if (result.atlas !== playerAnimationAtlas) {
    setPlayerAnimationAtlasState(result.atlas);
  }
  if (!result.diagnostic && worldRenderer.playerAnimationAtlasDiagnostic) {
    worldRenderer = {
      ...worldRenderer,
      playerAnimationAtlasDiagnostic: "",
    };
    window.openUoRenderer = worldRenderer;
  }
  return result.atlas;
}

function drawProductSceneCanvasDiagnostic(context, width, height, title, detail, presentation = null) {
  const spec = productLoadingAssetSpec();
  if (!spec) {
    context.save();
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.fillStyle = "#050505";
    context.fillRect(0, 0, width, height);
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillStyle = "#d8d0b8";
    context.font = `${Math.max(15, Math.round(width / 42))}px serif`;
    context.fillText(String(title || "Loading"), Math.round(width / 2), Math.round(height / 2));
    context.restore();
    return;
  }
  drawLoadingFeedbackDiagnostic(context, {
    width,
    height,
    title,
    detail,
    presentation,
    spec,
  });
}

function installProductLoadingRecoveryControls(presentation) {
  const spec = productLoadingAssetSpec();
  const stage = loginGumpRuntime.stageRect;
  if (!spec || !stage) {
    return;
  }
  const layout = loadingFeedbackLayoutPlan(spec, stage.width, stage.height);
  for (const control of loadingRecoveryDrawPlan(presentation, layout)) {
    addLoginGumpControl({
      id: control.id,
      type: "button",
      action: control.action,
      x: control.logicalBounds.x,
      y: control.logicalBounds.y,
      width: control.logicalBounds.width,
      height: control.logicalBounds.height,
    });
  }
}

function ensureStaticArtAtlas(gl, resources) {
  const result = ensureStaticArtAtlasUpload(gl, resources, staticArtTextureCache, staticArtAtlas, { errorMessage });
  if (result.atlas !== staticArtAtlas) setStaticArtAtlasState(result.atlas);
  return result.atlas;
}

function updateRendererStatus() {
  syncWorldRendererSmokeDataset();
  if (!devMode) {
    return;
  }
  const viewport = worldRenderer.width > 0 && worldRenderer.height > 0 ? `${worldRenderer.width}x${worldRenderer.height}` : "viewport pending";
  const blockSummary =
    worldRenderer.terrainBlocks > 1
      ? `${worldRenderer.terrainBlocks} blocks r${worldRenderer.terrainWindowRadius ?? 0}`
      : `block #${worldRenderer.terrainBlockId}`;
  const terrain =
    worldRenderer.terrainTiles > 0
      ? `, terrain ${worldRenderer.terrainTiles} tile(s) ${blockSummary}`
      : "";
  const staticOverlay =
    worldRenderer.staticOverlays > 0
      ? `, statics ${worldRenderer.staticOverlays}/${worldRenderer.staticOverlayTotal} overlay(s)`
      : "";
  const texture =
    worldRenderer.terrainTextureRequests > 0
      ? `, textures ${worldRenderer.terrainTextures}/${worldRenderer.terrainTextureRequests}`
      : "";
  const terrainAtlasSummary =
    worldRenderer.terrainTextureRequests > 0 || worldRenderer.terrainAtlasTextures > 0
      ? `, atlas ${worldRenderer.terrainAtlasTextures}/${worldRenderer.terrainAtlasCapacity}`
      : "";
  const staticArtTexture =
    worldRenderer.staticArtTextureRequests > 0
      ? `, static art ${worldRenderer.staticArtTextures}/${worldRenderer.staticArtTextureRequests} atlas ${worldRenderer.staticArtAtlasTextures}`
      : "";
  const playerAnimationTexture =
    worldRenderer.playerAnimationTextureRequests > 0
      ? `, player anim ${worldRenderer.playerAnimationTextures}/${worldRenderer.playerAnimationTextureRequests} atlas ${worldRenderer.playerAnimationAtlasTextures}`
      : "";
  const objects =
    worldRenderer.objectSprites > 0
      ? `, objects ${worldRenderer.objectSprites}/${worldRenderer.objectSpriteTotal}`
      : "";
  const multis =
    worldRenderer.multiComponentRequests > 0 || worldRenderer.multiComponentOverlays > 0
      ? `, multis ${worldRenderer.multiComponents}/${worldRenderer.multiComponentRequests} set(s)`
      : "";
  const effects =
    worldRenderer.activeEffects > 0 || worldRenderer.lightSources > 0 || worldRenderer.animatedSurfaces > 0
      ? `, effects ${worldRenderer.activeEffects} lights ${worldRenderer.lightSources} animated ${worldRenderer.animatedSurfaces}`
      : "";
  const drawLayer = worldRenderer.worldDrawLayer > 0 ? `, draw layer ${worldRenderer.worldDrawLayer}` : "";
  const anchor =
    Number.isFinite(worldRenderer.cameraAnchorX) && Number.isFinite(worldRenderer.cameraAnchorY)
      ? `, anchor ${Math.round(worldRenderer.cameraAnchorX * 100)}%/${Math.round(worldRenderer.cameraAnchorY * 100)}%`
      : "";
  const marker = worldRenderer.playerMarker ? ", player marker" : "";
  const playerScreen =
    Number.isFinite(worldRenderer.playerScreenX) && Number.isFinite(worldRenderer.playerScreenY)
      ? `, player screen ${Math.round(worldRenderer.playerScreenX)},${Math.round(worldRenderer.playerScreenY)}`
      : "";
  const playerRender = worldRenderer.playerRenderReady
    ? `, player body ${worldRenderer.playerBody} equip ${worldRenderer.playerEquipmentLayers} ${worldRenderer.mobileAnimationMode}`
    : "";
  const mobileRender =
    worldRenderer.mobileSprites > 0
      ? `, mobiles ${worldRenderer.equippedMobileSprites}/${worldRenderer.mobileSprites} equip layers ${worldRenderer.mobileEquipmentLayers}`
      : "";
  const playerMissing =
    worldRenderer.playerMissingResources > 0 ? `, player missing ${worldRenderer.playerMissingResources}` : "";
  const preload =
    worldRenderer.preloadMapBlocks > 0 || worldRenderer.preloadLandArtRequests > 0
      ? `, preload ${worldRenderer.preloadReady ? "ready" : "pending"} blocks ${worldRenderer.preloadMapBlocks} land ${worldRenderer.preloadLandArtRequests} static ${worldRenderer.preloadStaticArtRequests} effect ${worldRenderer.preloadEffectArtRequests} missing ${worldRenderer.preloadMissingResources}`
      : "";
  const cursor =
    worldRenderer.worldCursorDirection !== null && worldRenderer.worldCursorDirection !== undefined
      ? `, cursor ${worldRenderer.worldCursorDirection} art 0x${Number(worldRenderer.worldCursorArtId).toString(16)}`
      : "";
  const target =
    worldRenderer.movementTarget && movementTargetPreview.active
      ? `, target ${movementTargetPreview.worldX},${movementTargetPreview.worldY} ${movementTargetPreview.label}`
      : "";
  const mode = worldRenderer.renderMode && worldRenderer.renderMode !== "pending" ? `, ${worldRenderer.renderMode}` : "";
  const error = worldRenderer.error ? `, ${worldRenderer.error}` : "";
  const status =
    worldRenderer.backend === "webgl2"
      ? `WebGL2 frame ${worldRenderer.frameId}, ${viewport}${terrain}${staticOverlay}${texture}${terrainAtlasSummary}${staticArtTexture}${playerAnimationTexture}${objects}${multis}${effects}${drawLayer}${anchor}${marker}${playerScreen}${playerRender}${mobileRender}${playerMissing}${preload}${cursor}${target}${mode}${error}`
      : `${worldRenderer.backend}${worldRenderer.error ? `: ${worldRenderer.error}` : ""}`;
  const now = performance.now();
  if (!worldRenderer.running || now - worldRendererStatusUpdatedAt >= 250) {
    setText(elements.rendererState, status);
    worldRendererStatusUpdatedAt = now;
  }
}

function syncWorldRendererSmokeDataset() {
  const dataset = worldFrameDiagnosticDataset;
  dataset.rendererBackend = worldRenderer.backend || "";
  dataset.rendererRunning = worldRenderer.running ? "1" : "0";
  dataset.rendererWidth = Number.isFinite(worldRenderer.width) ? String(worldRenderer.width) : "";
  dataset.rendererHeight = Number.isFinite(worldRenderer.height) ? String(worldRenderer.height) : "";
  dataset.rendererTerrainTiles = Number.isFinite(worldRenderer.terrainTiles) ? String(worldRenderer.terrainTiles) : "";
  dataset.rendererTerrainBlocks = Number.isFinite(worldRenderer.terrainBlocks) ? String(worldRenderer.terrainBlocks) : "";
  dataset.rendererTerrainWindowRadius = Number.isFinite(worldRenderer.terrainWindowRadius)
    ? String(worldRenderer.terrainWindowRadius)
    : "";
  dataset.rendererStaticItems = Number.isFinite(worldRenderer.staticOverlays) ? String(worldRenderer.staticOverlays) : "";
  dataset.rendererTerrainTextures = Number.isFinite(worldRenderer.terrainTextures) ? String(worldRenderer.terrainTextures) : "";
  dataset.rendererTerrainTextureRequests = Number.isFinite(worldRenderer.terrainTextureRequests)
    ? String(worldRenderer.terrainTextureRequests)
    : "";
  dataset.rendererStaticArtTextures = Number.isFinite(worldRenderer.staticArtTextures)
    ? String(worldRenderer.staticArtTextures)
    : "";
  dataset.rendererStaticArtTextureRequests = Number.isFinite(worldRenderer.staticArtTextureRequests)
    ? String(worldRenderer.staticArtTextureRequests)
    : "";
  dataset.rendererStaticArtAtlasTextures = Number.isFinite(worldRenderer.staticArtAtlasTextures)
    ? String(worldRenderer.staticArtAtlasTextures)
    : "";
  dataset.rendererMultiComponentSets = Number.isFinite(worldRenderer.multiComponentSets)
    ? String(worldRenderer.multiComponentSets)
    : "";
  dataset.rendererMultiComponentRequests = Number.isFinite(worldRenderer.multiComponentRequests)
    ? String(worldRenderer.multiComponentRequests)
    : "";
  dataset.rendererMultiComponents = Number.isFinite(worldRenderer.multiComponents)
    ? String(worldRenderer.multiComponents)
    : "";
  dataset.rendererMultiComponentOverlays = Number.isFinite(worldRenderer.multiComponentOverlays)
    ? String(worldRenderer.multiComponentOverlays)
    : "";
  dataset.rendererLightSources = Number.isFinite(worldRenderer.lightSources) ? String(worldRenderer.lightSources) : "";
  dataset.rendererAnimatedSurfaces = Number.isFinite(worldRenderer.animatedSurfaces)
    ? String(worldRenderer.animatedSurfaces)
    : "";
  dataset.rendererEffectDrawEntries = Number.isFinite(worldRenderer.effectDrawEntries)
    ? String(worldRenderer.effectDrawEntries)
    : "";
  dataset.rendererActiveEffects = Number.isFinite(worldRenderer.activeEffects) ? String(worldRenderer.activeEffects) : "";
  dataset.rendererUnsupportedEffects = Number.isFinite(worldRenderer.unsupportedEffects)
    ? String(worldRenderer.unsupportedEffects)
    : "";
  dataset.rendererPlayerAnimationTextures = Number.isFinite(worldRenderer.playerAnimationTextures)
    ? String(worldRenderer.playerAnimationTextures)
    : "";
  dataset.rendererPlayerAnimationTextureRequests = Number.isFinite(worldRenderer.playerAnimationTextureRequests)
    ? String(worldRenderer.playerAnimationTextureRequests)
    : "";
  dataset.rendererPlayerAnimationAtlasTextures = Number.isFinite(worldRenderer.playerAnimationAtlasTextures)
    ? String(worldRenderer.playerAnimationAtlasTextures)
    : "";
  dataset.rendererPlayerAnimationNonTransparentPixels = Number.isFinite(
    worldRenderer.playerAnimationNonTransparentPixels,
  )
    ? String(worldRenderer.playerAnimationNonTransparentPixels)
    : "";
  dataset.rendererPlayerAnimationAtlasNonTransparentPixels = Number.isFinite(
    worldRenderer.playerAnimationAtlasNonTransparentPixels,
  )
    ? String(worldRenderer.playerAnimationAtlasNonTransparentPixels)
    : "";
  dataset.rendererPlayerAnimationSurfaceIntegrity = worldRenderer.playerAnimationSurfaceIntegrity ? "1" : "0";
  dataset.rendererPlayerScreenX = Number.isFinite(worldRenderer.playerScreenX) ? String(worldRenderer.playerScreenX) : "";
  dataset.rendererPlayerScreenY = Number.isFinite(worldRenderer.playerScreenY) ? String(worldRenderer.playerScreenY) : "";
  dataset.rendererPlayerWorldXMilli = Number.isFinite(worldRenderer.playerWorldXMilli)
    ? String(worldRenderer.playerWorldXMilli)
    : "";
  dataset.rendererPlayerWorldYMilli = Number.isFinite(worldRenderer.playerWorldYMilli)
    ? String(worldRenderer.playerWorldYMilli)
    : "";
  dataset.rendererPlayerLocomotionStepId = worldRenderer.playerLocomotionStepId === null
    || worldRenderer.playerLocomotionStepId === undefined
    ? ""
    : String(worldRenderer.playerLocomotionStepId);
  dataset.rendererPlayerLocomotionProgressMilli = Number.isFinite(worldRenderer.playerLocomotionProgressMilli)
    ? String(worldRenderer.playerLocomotionProgressMilli)
    : "";
  dataset.rendererPlayerAnimationFrameIndex = Number.isFinite(worldRenderer.playerAnimationFrameIndex)
    ? String(worldRenderer.playerAnimationFrameIndex)
    : "";
  dataset.rendererRemoteMobileSerial = worldRenderer.remoteMobileSerial || "";
  dataset.rendererRemoteMobileWorldXMilli = Number.isFinite(worldRenderer.remoteMobileWorldXMilli)
    ? String(worldRenderer.remoteMobileWorldXMilli)
    : "";
  dataset.rendererRemoteMobileWorldYMilli = Number.isFinite(worldRenderer.remoteMobileWorldYMilli)
    ? String(worldRenderer.remoteMobileWorldYMilli)
    : "";
  dataset.rendererRemoteMobileLocomotionStepId = worldRenderer.remoteMobileLocomotionStepId === null
    || worldRenderer.remoteMobileLocomotionStepId === undefined
    ? ""
    : String(worldRenderer.remoteMobileLocomotionStepId);
  dataset.rendererRemoteMobileLocomotionProgressMilli = Number.isFinite(
    worldRenderer.remoteMobileLocomotionProgressMilli,
  )
    ? String(worldRenderer.remoteMobileLocomotionProgressMilli)
    : "";
  dataset.rendererRemoteMobileAnimationFrameIndex = Number.isFinite(worldRenderer.remoteMobileAnimationFrameIndex)
    ? String(worldRenderer.remoteMobileAnimationFrameIndex)
    : "";
  dataset.rendererPlayerEquipmentLayers = Number.isFinite(worldRenderer.playerEquipmentLayers)
    ? String(worldRenderer.playerEquipmentLayers)
    : "";
  dataset.rendererMobileSprites = Number.isFinite(worldRenderer.mobileSprites) ? String(worldRenderer.mobileSprites) : "";
  dataset.rendererEquippedMobileSprites = Number.isFinite(worldRenderer.equippedMobileSprites)
    ? String(worldRenderer.equippedMobileSprites)
    : "";
  dataset.rendererMobileEquipmentLayers = Number.isFinite(worldRenderer.mobileEquipmentLayers)
    ? String(worldRenderer.mobileEquipmentLayers)
    : "";
  dataset.rendererMobileAnimationMode = worldRenderer.mobileAnimationMode || "";
  dataset.rendererPreloadReady = worldRenderer.preloadReady ? "1" : "0";
  dataset.rendererPreloadRawReady = worldRenderer.preloadRawReady ? "1" : "0";
  dataset.rendererPreloadRawRequested = String(worldRenderer.preloadRawRequested || 0);
  dataset.rendererPreloadRawLoaded = String(worldRenderer.preloadRawLoaded || 0);
  dataset.rendererPreloadRawFailed = String(worldRenderer.preloadRawFailed || 0);
  dataset.rendererPreloadRawStatus = worldRenderer.preloadRawStatus || "";
  dataset.rendererPreloadRawMissing = Array.isArray(worldRenderer.preloadRawMissing)
    ? worldRenderer.preloadRawMissing.join(" | ")
    : "";
  dataset.rendererPreloadRawPhase = worldMapDecodePhase;
  dataset.rendererPreloadRawGeneration = String(worldMapDecodeGeneration);
  const pendingMapDecode = worldMapDecodeCoordinator.pending();
  dataset.rendererPreloadRawCoordinator = pendingMapDecode
    ? `${pendingMapDecode.generation}:${pendingMapDecode.key}`
    : "idle";
  dataset.rendererPreloadRawMapStatus = worldMapBlock.status || "";
  dataset.rendererPreloadRawBootstrap = [
    worldMapBootstrap.ready ? "ready" : "pending",
    worldMapBootstrap.status || "",
    worldMapBootstrap.mapSource || "none",
  ].join(":");
  const candidateViewport = worldViewportHost.candidate();
  const committedViewport = worldViewportHost.current();
  dataset.rendererPreloadRawCandidateViewport = candidateViewport?.available
    ? `${candidateViewport.logicalWidth}x${candidateViewport.logicalHeight}:${candidateViewport.source}`
    : "unavailable";
  dataset.rendererPreloadRawCommittedViewport = committedViewport?.available
    ? `${committedViewport.logicalWidth}x${committedViewport.logicalHeight}:${committedViewport.source}`
    : "unavailable";
  dataset.rendererPreloadDecodedReady = worldRenderer.preloadDecodedReady ? "1" : "0";
  dataset.rendererPreloadAtlasReady = worldRenderer.preloadAtlasReady ? "1" : "0";
  dataset.rendererPreloadMapBlocks = Number.isFinite(worldRenderer.preloadMapBlocks)
    ? String(worldRenderer.preloadMapBlocks)
    : "";
  dataset.rendererPreloadStaticBlocks = Number.isFinite(worldRenderer.preloadStaticBlocks)
    ? String(worldRenderer.preloadStaticBlocks)
    : "";
  dataset.rendererPreloadLandArtRequests = Number.isFinite(worldRenderer.preloadLandArtRequests)
    ? String(worldRenderer.preloadLandArtRequests)
    : "";
  dataset.rendererPreloadStaticArtRequests = Number.isFinite(worldRenderer.preloadStaticArtRequests)
    ? String(worldRenderer.preloadStaticArtRequests)
    : "";
  dataset.rendererPreloadEffectArtRequests = Number.isFinite(worldRenderer.preloadEffectArtRequests)
    ? String(worldRenderer.preloadEffectArtRequests)
    : "";
  dataset.rendererPreloadMissingResources = Number.isFinite(worldRenderer.preloadMissingResources)
    ? String(worldRenderer.preloadMissingResources)
    : "";
  dataset.rendererPreloadRenderTimeOnlyDiscovery = worldRenderer.preloadRenderTimeOnlyDiscovery ? "1" : "0";
  dataset.rendererPreloadAnimationCacheSignatureMatch = worldResourcePreload.animationRequestSignature
    === playerAnimationTextureCache.requestSignature
    ? "1"
    : "0";
  dataset.rendererPreloadAnimationAtlasSignatureMatch = worldResourcePreload.animationRequestSignature
    === playerAnimationAtlas.requestSignature
    ? "1"
    : "0";
  dataset.rendererPreloadAnimationCacheReady = playerAnimationTextureCache.ready ? "1" : "0";
  dataset.rendererPreloadAnimationAtlasPublished = playerAnimationAtlas.ready ? "1" : "0";
  dataset.rendererPreloadAnimationCacheMissing = Array.isArray(playerAnimationTextureCache.missingRequired)
    ? playerAnimationTextureCache.missingRequired.join(" | ")
    : "";
}

function handleViewportResize() {
  if (worldRenderer.running) {
    worldViewportHost.schedule("window-resize");
    scheduleWorldRenderFrame();
    return;
  }

  if (loginGumpRuntimeActive()) {
    renderLoginGumpRuntime();
    return;
  }

  renderPlaceholder();
}

function refreshWorldMapWindowForViewport() {
  if (!worldMapBootstrap.ready || document.body.dataset.loginScreen !== LOGIN_SCREENS.WORLD) {
    return;
  }

  const viewport = currentWorldViewportSize();
  if (worldMapBlock.ready && worldMapBlock.viewportKey === `${viewport.width}:${viewport.height}`) {
    return;
  }

  void decodeCurrentWorldMapBlock();
}

function renderPlaceholder() {
  const canvas = elements.canvas;
  const context = canvas?.getContext("2d");
  if (!canvas || !context) {
    return;
  }

  resizeCanvas();

  const width = canvas.width;
  const height = canvas.height;
  const horizon = height * 0.56;

  context.clearRect(0, 0, width, height);
  const sky = context.createLinearGradient(0, 0, 0, height);
  sky.addColorStop(0, "#101a24");
  sky.addColorStop(0.48, "#172520");
  sky.addColorStop(1, "#080b0c");
  context.fillStyle = sky;
  context.fillRect(0, 0, width, height);

  drawRidges(context, width, height, horizon);
  drawKeep(context, width, height, horizon);
  drawForeground(context, width, height, horizon);
}

function drawRidges(context, width, height, horizon) {
  context.fillStyle = "#1f302b";
  context.beginPath();
  context.moveTo(0, horizon);
  context.lineTo(width * 0.12, horizon - height * 0.15);
  context.lineTo(width * 0.27, horizon - height * 0.08);
  context.lineTo(width * 0.43, horizon - height * 0.18);
  context.lineTo(width * 0.62, horizon - height * 0.06);
  context.lineTo(width * 0.78, horizon - height * 0.16);
  context.lineTo(width, horizon - height * 0.05);
  context.lineTo(width, height);
  context.lineTo(0, height);
  context.closePath();
  context.fill();

  context.fillStyle = "#14211f";
  context.beginPath();
  context.moveTo(0, horizon + height * 0.07);
  context.lineTo(width * 0.2, horizon - height * 0.04);
  context.lineTo(width * 0.38, horizon + height * 0.03);
  context.lineTo(width * 0.58, horizon - height * 0.05);
  context.lineTo(width * 0.82, horizon + height * 0.02);
  context.lineTo(width, horizon - height * 0.03);
  context.lineTo(width, height);
  context.lineTo(0, height);
  context.closePath();
  context.fill();
}

function drawKeep(context, width, height, horizon) {
  const center = width * 0.67;
  const base = horizon + height * 0.08;
  const towerWidth = width * 0.055;
  const towerHeight = height * 0.27;
  const wallWidth = width * 0.18;

  context.fillStyle = "#0d1415";
  context.fillRect(center - wallWidth * 0.5, base - height * 0.1, wallWidth, height * 0.1);
  context.fillRect(center - wallWidth * 0.55, base - towerHeight, towerWidth, towerHeight);
  context.fillRect(center + wallWidth * 0.32, base - towerHeight * 0.82, towerWidth, towerHeight * 0.82);

  context.fillStyle = "#182422";
  context.fillRect(center - wallWidth * 0.55, base - towerHeight, towerWidth, height * 0.018);
  context.fillRect(center + wallWidth * 0.32, base - towerHeight * 0.82, towerWidth, height * 0.018);

  context.fillStyle = "#d7b45a";
  context.globalAlpha = 0.42;
  context.fillRect(center - wallWidth * 0.43, base - towerHeight * 0.72, width * 0.008, height * 0.035);
  context.fillRect(center + wallWidth * 0.44, base - towerHeight * 0.54, width * 0.008, height * 0.035);
  context.globalAlpha = 1;
}

function drawForeground(context, width, height, horizon) {
  const ground = context.createLinearGradient(0, horizon, 0, height);
  ground.addColorStop(0, "#12201d");
  ground.addColorStop(1, "#060808");
  context.fillStyle = ground;
  context.fillRect(0, horizon + height * 0.08, width, height);

  context.strokeStyle = "rgba(215, 180, 90, 0.2)";
  context.lineWidth = Math.max(1, width * 0.0012);
  for (let i = 0; i < 7; i += 1) {
    const y = horizon + height * (0.16 + i * 0.08);
    context.beginPath();
    context.moveTo(width * 0.05, y);
    context.bezierCurveTo(width * 0.3, y - height * 0.05, width * 0.62, y + height * 0.04, width * 0.96, y);
    context.stroke();
  }
}

function bindGatewayForm() {
  elements.gatewayUrl.value = configuredGateway();

  elements.gatewayForm.addEventListener("submit", (event) => {
    event.preventDefault();

    const gateway = currentGateway();
    if (!isGatewayUrl(gateway)) {
      setText(elements.networkState, "Invalid URL");
      setError("Gateway URL must use ws:// or wss://");
      return;
    }

    window.localStorage.setItem(`${STORAGE_KEYS.gatewayUrl}.${selectedProductShard?.id || "openuo"}`, gateway);
    setText(elements.networkState, "Configured");
    setError("");
  });
}

function bindGatewayConnection() {
  setConnectionControls(false);
  elements.connectGateway.addEventListener("click", () => connectGateway());
  elements.disconnectGateway.addEventListener("click", disconnectGateway);
  elements.sendProbe.addEventListener("click", sendProbe);
}

function bindAssetCdnForm() {
  if (!elements.assetCdnForm || !elements.assetCdnUrl) {
    return;
  }

  try {
    const assetCdn = configuredAssetCdn();
    elements.assetCdnUrl.value = assetCdn;
    setAssetCdnState(assetCdn ? `Configured ${assetCdn}` : "No asset CDN configured");
  } catch (error) {
    setAssetCdnState("Invalid asset CDN URL");
    setError(errorMessage(error));
  }

  elements.assetCdnForm.addEventListener("submit", (event) => {
    event.preventDefault();
    void applyAssetCdnConfig();
  });
}

async function applyAssetCdnConfig() {
  try {
    const normalized = normalizeAssetCdnUrl(elements.assetCdnUrl.value);
    if (!normalized) {
      window.localStorage.removeItem(STORAGE_KEYS.assetCdnUrl);
      setAssetCdnState("No asset CDN configured");
      return;
    }

    elements.assetCdnUrl.value = normalized;
    window.localStorage.setItem(STORAGE_KEYS.assetCdnUrl, normalized);
    setAssetCdnState("Syncing asset CDN");
    const synced = await syncBrowserAssetStoreFromConfiguredCdn();
    setAssetCdnState(synced ? "Asset CDN synced" : "Asset CDN sync incomplete");
  } catch (error) {
    setAssetCdnState("Asset CDN sync failed");
    setError(errorMessage(error));
  }
}

function setAssetCdnState(message) {
  setText(elements.assetCdnState, message);
}

function bindLoginForm() {
  elements.productShardList?.addEventListener("click", (event) => {
    const shardButton = event.target.closest("[data-product-shard-id]");
    if (!shardButton) {
      return;
    }

    event.preventDefault();
    void launchProductShard(shardButton.dataset.productShardId);
  });
}

function start() {
  applyShellMode();
  setLoginRecoveryPolicy();
  loadRememberedAccount();
  setLoginScreen(LOGIN_SCREENS.LOADING, {flowStep: LOGIN_FLOW_STEPS.ASSET_BOOTSTRAP, cancelable: false});
  initializeSkillOptions();
  initializeLocalAssetDirectoryPicker();
  bindGatewayForm();
  bindAssetCdnForm();
  bindGatewayConnection();
  bindLoginForm(); siteLauncher.bind();
  bindLoginGumpRuntime();
  bindWorldCanvasPointer();
  worldViewportHost.bind();
  worldChatInputHost.bind();
  worldCombatInputHost.bind();
  window.addEventListener("keydown", handleMovementKeyDown);
  window.addEventListener("keyup", handleMovementKeyUp);
  window.addEventListener("blur", handleMovementBlur);
  window.addEventListener("focus", handleMovementFocus);
  document.addEventListener("visibilitychange", handleMovementVisibilityChange);
  renderPlaceholder();
  window.addEventListener("resize", handleViewportResize);
  void loadWasm().then(async () => {
    window.openUoStartup.finish();
    if (worldViewportSmokeEnabled()) {
      await bootstrapAssetsBeforeLogin({
        allowLocalFallback: false,
        showAccount: false,
      });
      await runWorldViewportSmokeHarness();
      return;
    }

    if (devMode) {
      await bootstrapAssetsBeforeLogin({
        allowLocalFallback: true,
      });
      return;
    }

    showProductShardLauncher({ refresh: true });
  }).catch(window.openUoStartup.fail);
}

function initializeSkillOptions() {
  exposeCharacterCreationView();
}

start();
