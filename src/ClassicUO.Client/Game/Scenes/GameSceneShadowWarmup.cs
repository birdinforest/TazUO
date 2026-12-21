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
    // current scene's lighting preview, shadow queues or live emitters.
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

        using var warm = Profiler.Measure("WarmProjection");
        _warmedProjection = true;
        _lampDiscoveryFrames = 16;
        int capacity = Math.Min(_renderListStatics.Count, 24576);
        _shadowLand.EnsureCapacity(capacity);
        _buildingShadowColumns.EnsureCapacity(capacity / 4);
        _projectedShadows.EnsureCapacity(capacity / 8);

        var preview = new LightingPreview { OverrideTime = true, Minute = 20 * 60 };
        preview.Update(1f, null);
        var origin = new Vector2(24, 24);
        var projected = LightingPreview.ProjectStaticShadow(origin, 2, 2, 26, preview.GetShadowTop(1));
        var mounted = LightingPreview.ProjectMountedShadow(origin, origin - Vector2.One, 2, 2,
            preview.GetMobileShadowDirection());
        Span<SunShadowQuad> column = stackalloc SunShadowQuad[4];
        LightingPreview.ProjectBuildingColumn(origin, preview.ShadowPerPixel, column);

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
            batcher.SetStencil(_drawGroundShadow);
            Shadow(projected);
            Shadow(new SunShadowQuad(mounted.Bottom, mounted.Right, mounted.Top));
            foreach (var quad in column) Shadow(quad);
            batcher.SetStencil(null);
            batcher.ResetProjectionDepthRange();
            batcher.SetBlendState(BlendState.Additive);
            batcher.Draw(white, origin, hue);
            batcher.SetBlendState(_darknessBlend.Value);
            batcher.Draw(white, origin, hue);
        }
        finally
        {
            batcher.SetBlendState(null);
            batcher.SetStencil(null);
            batcher.ResetProjectionDepthRange();
            batcher.End();
        }

        void Mark(DepthStencilState stencil)
        {
            batcher.SetStencil(stencil);
            batcher.Draw(white, origin, hue);
            batcher.Draw(black, origin + Vector2.One, hue);
        }

        void Shadow(SunShadowQuad quad) =>
            batcher.DrawShadow(white, quad.Origin, pixel, false, 0, quad.Top, preview.ShadowOpacity,
                1f, quad.Origin.Y, quad.Right);
    }
}
