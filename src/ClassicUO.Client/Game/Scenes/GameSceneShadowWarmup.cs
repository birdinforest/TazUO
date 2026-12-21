// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly bool WarmShadows = Environment.GetEnvironmentVariable("TAZUO_SHADOW_WARMUP") != "0";
    private bool _warmedProjection;
    private int _projectionAttempts;
    private int _lampDiscoveryFrames;
    private readonly bool[] _queuedLights = new bool[LightsLoader.MAX_LIGHTS_DATA_INDEX_COUNT];
    private readonly byte[] _warmLights = new byte[LightsLoader.MAX_LIGHTS_DATA_INDEX_COUNT];
    private int _nextWarmLight, _warmLightCount;

    private static bool FixedLightShape(ushort graphic) =>
        graphic is >= 0x3E02 and <= 0x3E0B or >= 0x3914 and <= 0x3929 or 0x0B1D;

    internal static int WarmLightIndex(ushort graphic, byte layer, bool colored)
    {
        int id = FixedLightShape(graphic) ? 2 : colored && layer > 200 ? 1 : layer;
        return id < LightsLoader.MAX_LIGHTS_DATA_INDEX_COUNT ? id : -1;
    }

    private void ObserveStaticLight(Static lamp)
    {
        int id = WarmLightIndex(lamp.Graphic, lamp.ItemData.Layer, ProfileManager.CurrentProfile.UseColoredLights);
        if (id < 0 || _queuedLights[id]) return;
        _queuedLights[id] = true;
        _warmLights[_warmLightCount++] = (byte)id;
    }

    // Called on the render thread with the world target bound, immediately
    // before the normal clear. Never change the clock, selected object, the
    // current scene's lighting preview or live emitters.
    private void WarmProjection(UltimaBatcher2D batcher)
    {
        if (!WarmShadows || !SkaraSample.Hd.Enabled || SkaraCameraRotated ||
            !ProfileManager.CurrentProfile.ShadowsEnabled || _renderListStatics.Count == 0) return;
        if (LightingPreview.OverrideTime)
        {
            // The live pass will create everything it actually uses.
            _warmedProjection = true;
            _lampDiscoveryFrames = 0;
            _nextWarmLight = _warmLightCount;
            return;
        }

        if (_warmedProjection)
        {
            if (_lampDiscoveryFrames > 0) --_lampDiscoveryFrames;
            if (_nextWarmLight < _warmLightCount)
            {
                // Never decode an entire neighbourhood in one movement frame.
                using var light = Profiler.Measure("WarmLightTexture");
                Client.Game.UO.Lights.GetLight(_warmLights[_nextWarmLight++]);
                Profiler.Count("WarmLightUploads");
            }
            return;
        }

        if (_collectSunShadows || _projectedShadows.Count != 0 || _buildingShadowColumns.Count != 0) return;
        // The first nonempty list may contain only ground while map
        // chunks stream in. Wait briefly for already-rendered static art.
        // Keep a bounded fallback for wilderness and empty maps.
        // During the initial fade even opaque walls and props are in the
        // transparent list. Sample the two lists without concatenating them.
        int opaqueCount = _renderListStatics.Count;
        int total = opaqueCount + _renderListTransparentObjects.Count;
        int stride = Math.Max(1, (total + 511) / 512);
        int first = 0;
        while (first < total && CachedCaster(first) == null)
            first += stride;
        if (first >= total && ++_projectionAttempts < 16) return;

        using var warm = Profiler.Measure("WarmProjection");
        _warmedProjection = true;
        _lampDiscoveryFrames = 16;
        int capacity = Math.Min(total, 24576);
        _shadowLand.EnsureCapacity(capacity);
        _buildingShadowColumns.EnsureCapacity(capacity / 4);
        _projectedShadows.EnsureCapacity(capacity / 8);

        var preview = new LightingPreview { OverrideTime = true, Minute = 20 * 60 };
        preview.Update(1f, null);
        var origin = new Vector2(24, 24);
        var mounted = LightingPreview.ProjectMountedShadow(origin, origin - Vector2.One, 2, 2,
            preview.GetMobileShadowDirection());

        var white = SolidColorTextureCache.GetTexture(Color.White);
        var black = SolidColorTextureCache.GetTexture(Color.Black);
        var pixel = new Rectangle(0, 0, 1, 1);
        var hue = new Vector3(0, 0, 1);
        batcher.Begin();
        try
        {
            batcher.SetProjectionDepthRange(-RenderDepth.FarPlane, 0f);
            // Two distinct textures exercise the same multi-page pipeline as
            // the world. An empty flush does not compile a Metal pipeline.
            Mark(_markShadowGround);
            Mark(_maskShadowObjects);
            Mark(_maskTransparentShadowObjects);
            // Exercise the actual queues on resident sprites, without
            // loading extra art or retaining any references after the clear.
            _projectedShadows.Add(new(white, pixel, mounted.Bottom, false, mounted.Top,
                preview.MobileShadowOpacity, 1f, mounted.Bottom.Y, mounted.Right));
            _buildingShadowColumns.Add(new LightCell(-1, -1), new BuildingColumn(origin, 0, 1));
            int count = 0;
            for (int i = first; i < total && count < 128; i += stride)
            {
                if (CachedCaster(i) is not { } obj) continue;
                ref readonly var art = ref Client.Game.UO.Arts.GetArt(obj.Graphic);
                if (art.Texture == null) continue;
                CollectCaster(preview, obj, obj.Graphic, obj.ItemData, art, origin, origin, true);
                ++count;
            }
            Profiler.Count("WarmCasters", count);
            DrawSunShadows(batcher, preview);
            batcher.SetStencil(null);
            batcher.ResetProjectionDepthRange();
            batcher.SetBlendState(BlendState.Additive);
            batcher.Draw(white, origin, hue);
            batcher.SetBlendState(_darknessBlend.Value);
            batcher.Draw(white, origin, hue);
        }
        finally
        {
            _projectedShadows.Clear();
            _buildingShadowColumns.Clear();
            batcher.SetBlendState(null);
            batcher.SetStencil(null);
            batcher.ResetProjectionDepthRange();
            batcher.End();
        }

        Static CachedCaster(int index)
        {
            var candidate = index < opaqueCount
                ? _renderListStatics[index]
                : _renderListTransparentObjects[index - opaqueCount];
            // Bounds are recorded only after the atlas upload. Canopies
            // may look up and load a neighbouring trunk during projection.
            if (candidate is not Static obj || obj.ItemData.IsFoliage || obj.ItemData.IsWet ||
                obj.ItemData.IsInternal || obj.ItemData.IsTranslucent) return null;
            var bounds = Client.Game.UO.Arts.GetRealArtBounds(obj.Graphic);
            return bounds.Width > 0 && bounds.Height > 0 ? obj : null;
        }

        void Mark(DepthStencilState stencil)
        {
            batcher.SetStencil(stencil);
            batcher.Draw(white, origin, hue);
            batcher.Draw(black, origin + Vector2.One, hue);
        }
    }
}
