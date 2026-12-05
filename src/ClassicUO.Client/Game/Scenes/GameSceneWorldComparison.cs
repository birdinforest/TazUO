// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Configuration;
using ClassicUO.Input;
using ClassicUO.Renderer;
using ClassicUO.Game.WorldModels;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private readonly StaticWorldModels _staticWorldModels = new();

    internal bool WorldModelsActive => ProfileManager.CurrentProfile.WorldModels3D && !WorldComparisonActive;

    internal float StaticWorldModelAmbient
    {
        get => _staticWorldModels.AmbientLight;
        set => _staticWorldModels.AmbientLight = value;
    }

    internal bool StaticWorldModelSpecular
    {
        get => _staticWorldModels.SpecularEnabled;
        set => _staticWorldModels.SpecularEnabled = value;
    }

    internal bool TryDrawStaticWorldModel(UltimaBatcher2D batcher, ushort graphic, Vector2 anchor, float depth) =>
        WorldModelsActive && !SkaraCameraRotated &&
        _staticWorldModels.Draw(batcher, graphic, anchor, depth, _worldRtMatrix);

    private float WorldComparisonSplit => Math.Clamp(ProfileManager.CurrentProfile.WorldComparisonPercent, 0, 100) / 100f;
    private bool _draggingWorldComparison;
    private bool _skipComparisonLightCollection;

    private bool WorldComparisonActive => !SkaraCameraRotated &&
        ProfileManager.CurrentProfile.SkaraCompareMaterials;

    private int WorldComparisonX => Camera.Bounds.Left +
        Math.Clamp((int)MathF.Round(Camera.Bounds.Width * WorldComparisonSplit), 0, Math.Max(0, Camera.Bounds.Width - 1));

    private bool IsOverWorldComparisonDivider() => WorldComparisonActive &&
        Camera.Bounds.Contains(Mouse.Position) && Math.Abs(Mouse.Position.X - WorldComparisonX) <= 7;

    private void UpdateWorldComparisonSplit()
    {
        if (WorldComparisonActive && Camera.Bounds.Width > 0)
        {
            float percent = 100f * (Mouse.Position.X - Camera.Bounds.Left) / Camera.Bounds.Width;
            ProfileManager.CurrentProfile.WorldComparisonPercent = Math.Clamp((int)MathF.Round(percent), 0, 100);
        }
    }

    private void DrawWorldComparisonDivider(UltimaBatcher2D batcher)
    {
        var bounds = Camera.Bounds;
        int x = WorldComparisonX;
        int middle = bounds.Center.Y;
        var dark = SolidColorTextureCache.GetTexture(Color.Black);
        var light = SolidColorTextureCache.GetTexture(Color.White);
        var hue = new Vector3(0, 0, 1);
        batcher.Begin();
        if (batcher.ClipBeginViewport(bounds))
        {
            batcher.Draw(dark, new Rectangle(x - 1, bounds.Top, 3, bounds.Height), hue);
            batcher.Draw(light, new Rectangle(x, bounds.Top, 1, bounds.Height), hue);
            batcher.Draw(dark, new Rectangle(x - 7, middle - 15, 15, 30), hue);
            batcher.Draw(light, new Rectangle(x - 3, middle - 7, 2, 14), hue);
            batcher.Draw(light, new Rectangle(x + 2, middle - 7, 2, 14), hue);
            batcher.FlushBatch();
            batcher.ClipEnd();
        }
        batcher.End();
    }

    private void DrawWorldComparison(UltimaBatcher2D batcher, Rectangle crop)
    {
        int width = _worldRenderTarget.Width;
        int height = _worldRenderTarget.Height;
        int split = Math.Clamp(crop.X + (int)MathF.Round(crop.Width * WorldComparisonSplit), 0, width);
        bool collectedLights = DrawWorldComparisonHalf(batcher, new Rectangle(0, 0, split, height), true);
        _skipComparisonLightCollection = collectedLights;
        try
        {
            DrawWorldComparisonHalf(batcher, new Rectangle(split, 0, width - split, height), false);
        }
        finally
        {
            _skipComparisonLightCollection = false;
        }
    }

    private bool DrawWorldComparisonHalf(UltimaBatcher2D batcher, Rectangle bounds, bool original)
    {
        if (!batcher.ClipBeginViewport(bounds))
            return false;

        SkaraSample.Hd.DrawOriginal = original;
        try
        {
            DrawWorldObjects(batcher);
        }
        finally
        {
            batcher.FlushBatch();
            SkaraSample.Hd.DrawOriginal = false;
            batcher.ClipEnd();
        }
        return true;
    }
}
