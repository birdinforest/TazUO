// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly bool CacheShadowLand =
        Environment.GetEnvironmentVariable("TAZUO_SHADOW_LAND") != "0";
    private int _landCommandHits;

    internal bool TryDrawShadowLand(UltimaBatcher2D batcher, Land land, int x, int y, float depth, out bool drawn)
    {
        drawn = false;
        if (!CacheShadowLand || !_collectSunShadows || SkaraCameraRotated || !_surfaceLighting ||
            !UseWorldMaterials || !_materials.Dry || land.TileData.IsWet) return false;
        var hd = SkaraSample.Hd;
        var command = hd.FlatCommand(land, _materials, out bool hit);
        if (command == null) return false;
        if (hit) ++_landCommandHits;
        // Atlas insertion must precede clipping even for offscreen cells.
        if (SpriteBounds.Outside(x, y, x + 44, y + 44)) return true;

        var art = command.Sprite;
        var position = new Vector2(x, y);
        var lighting = LandLighting(land, art, false);
        float z = depth + RenderDepth.Land;
        float far = hd.FarBlend(art);
        if (command.Diamond != null)
            batcher.DrawFlatLand(art.Texture, command.Diamond, position, command.Hue, z, far, lighting);
        else
            batcher.Draw(art.Texture, position, art.UV, command.Hue, 0f, Vector2.Zero, Vector2.One,
                SpriteEffects.None, z, far, lighting);

        drawn = true;
        return true;
    }
}
