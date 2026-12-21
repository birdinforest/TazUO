// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly bool CacheStaticCommands =
        Environment.GetEnvironmentVariable("TAZUO_STATIC_COMMANDS") != "0";

    // One command per original graphic in this scene. HD pages remain owned
    // by the placement cache, which validates tint, density and texture life.
    private sealed record StaticCommand(SpriteInfo Original, Vector2 Anchor, Vector3 Normal,
        float Roughness, bool HasReplacement)
    {
        internal readonly StaticQuad OriginalQuad = new(Original.UV, Original.Texture.Width, Original.Texture.Height);
    }

    private readonly StaticCommand[] _staticCommands = new StaticCommand[ushort.MaxValue + 1];
    private int _staticCommandHits;

    internal static bool CanReplayStatic(bool animated, bool wet, bool foliage, int offset, bool special) =>
        !animated && !wet && !foliage && offset == 0 && !special;

    internal bool TryReplayStatic(UltimaBatcher2D batcher, Static obj, int x, int y, Vector3 hue, float depth)
    {
        var hd = SkaraSample.Hd;
        if (!CacheStaticCommands || !SkaraHdMaterials.CacheGeometry || !_surfaceLighting ||
            !UseWorldMaterials || !_materials.Dry || SkaraCameraRotated || WorldModelsActive ||
            !hd.CanShareCommand(obj.X, obj.Y)) return false;

        return DrawStaticCommand(batcher, obj, x, y, hue, depth, false);
    }

    private bool DrawStaticCommand(UltimaBatcher2D batcher, Static obj, int x, int y, Vector3 hue, float depth, bool batch)
    {
        var hd = SkaraSample.Hd;
        ushort graphic = obj.Graphic;
        ref var data = ref obj.ItemData;
        ref var index = ref Client.Game.UO.FileManager.Arts.File.GetValidRefEntry(graphic + 0x4000);
        if (!CanReplayStatic(data.IsAnimated, data.IsWet, data.IsFoliage, index.AnimOffset,
            data.IsInternal || data.IsLight || data.IsDoor)) return false;
        var cmd = _staticCommands[graphic];
        if (cmd == null || cmd.Original.Texture.IsDisposed)
        {
            if (StaticFilters.IsRock(graphic) ||
                StaticFilters.IsTree(graphic, out _) || graphic == Constants.TREE_REPLACE_GRAPHIC ||
                _materials.Resolve(obj, graphic, data.Name, false, false) != 0) return false;

            var original = Client.Game.UO.Arts.GetArt(graphic);
            if (original.Texture == null || original.Texture.IsDisposed) return false;
            cmd = new StaticCommand(original, new Vector2((original.UV.Width >> 1) - 22, original.UV.Height - 44),
                SpriteNormal(obj, graphic, data), DefaultRoughness(data), hd.HasStaticTile(graphic));
            // A transient load failure can return the shared fallback sprite.
            // Only an actual atlas insertion records this graphic's bounds.
            if (Client.Game.UO.Arts.GetRealArtBounds(graphic) != Rectangle.Empty)
                _staticCommands[graphic] = cmd;
        }
        else ++_staticCommandHits;

        var art = cmd.Original;
        StaticQuad quad = null;
        if (cmd.HasReplacement)
            art = hd.GetPlacedStatic(obj, cmd.Original, graphic, new Point(obj.X, obj.Y), out quad);

        // Keep the original hit-test rectangle, not the cropped HD rectangle.
        index.Width = (short)cmd.Anchor.X;
        index.Height = (short)cmd.Anchor.Y;
        var origin = new Vector2(x, y);
        var pos = origin - cmd.Anchor;
        if (LightingPreview.OverrideTime)
            QueueStaticSunShadow(obj, graphic, data, cmd.Original, pos, origin, false);
        if (SpriteBounds.Outside(pos.X, pos.Y, pos.X + cmd.Original.UV.Width, pos.Y + cmd.Original.UV.Height))
            return true;

        // In the reserved batch the cropped quad is guaranteed to be used.
        // Its shadow has already been queued and can reach into the viewport.
        if (batch && CullShadowFaces && quad != null)
        {
            var edge = quad.Corners;
            if (SpriteBounds.Outside(pos.X + edge.X, pos.Y + edge.Y, pos.X + edge.Z, pos.Y + edge.W))
                return true;
        }

        var local = SurfaceLocalLight(obj);
        var surface = new SurfaceLighting(cmd.Normal, cmd.Roughness, obj.Z * 4f, local,
            UseMaps(obj, local, false, art.HasSurfaceMaps),
            GroundY: data.IsSurface && !data.IsRoof ? float.NaN : origin.Y + 44);
        float far = hd.FarBlend(art);
        float z = depth + RenderDepth.Surface;
        if (batch && (quad != null || art.Texture == cmd.Original.Texture))
        {
            batcher.AppendWorldStatic(art.Texture, quad ?? cmd.OriginalQuad, pos, hue, z, far, surface);
            ++_batchStatics;
        }
        else if (quad == null || !batcher.TryDrawStatic(art.Texture, quad, pos, hue, z, far, surface))
        {
            var scale = new Vector2((float)cmd.Original.UV.Width / art.UV.Width,
                (float)cmd.Original.UV.Height / art.UV.Height);
            batcher.Draw(art.Texture, pos, art.UV, hue, 0f, Vector2.Zero, scale, SpriteEffects.None, z, far, surface);
            return true;
        }
        if (Profiler.Enabled && quad != null)
        {
            Profiler.Count("StaticQuads");
            var bounds = quad.Corners;
            if (bounds.Z - bounds.X < cmd.Original.UV.Width || bounds.W - bounds.Y < cmd.Original.UV.Height)
                Profiler.Count("CroppedQuads");
        }
        return true;
    }
}
