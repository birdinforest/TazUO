// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials
{
    internal static readonly bool CacheGeometry = Environment.GetEnvironmentVariable("TAZUO_STATIC_GEOMETRY") != "0";
    private static readonly bool CropGeometry = Environment.GetEnvironmentVariable("TAZUO_STATIC_CROP") != "0";

    // The 8x8 chunk owns Static objects and their placement references. A
    // block reload drops just those placements. All copies of a graphic can
    // share its local vertices and UVs, including across adjacent chunks.
    internal sealed record Geometry(object Generation, string Material, int Graphic, SpriteInfo Sprite, StaticQuad Quad, int Density = Scale)
    {
        // Switching tint ON leaves the old, untinted page alive. Texture
        // lifetime alone cannot tell us which of the two pages to sample.
        internal bool Matches(string tint, object tinted, object untinted)
            => Generation == (Material == tint ? tinted : untinted);
    }

    internal bool CanShareCommand(int x, int y) =>
        _enabled && _global && !DrawOriginal && !InSample(new Point(x, y));
    internal bool HasStaticTile(ushort graphic) => _tiles.ContainsKey(("static", graphic));

    private readonly Dictionary<SpriteKey, Geometry> _geometry = new();
    private object _generation = new();
    private readonly object _untintedGeneration = new();

    private void InvalidateTintedGeometry()
    {
        _generation = new();
        foreach (var key in _tintedSprites.Keys)
            _geometry.Remove(key);
    }

    private void CacheQuad(SpriteKey key, SpriteInfo sprite, Prepared image)
    {
        Rectangle bounds = CropGeometry && image.Ink != Rectangle.Empty
            ? image.Ink : new Rectangle(0, 0, image.Width, image.Height);
        var quad = new StaticQuad(sprite.UV, bounds, sprite.Texture.Width, sprite.Texture.Height, key.Density);
        _geometry[key] = new Geometry(key.Tinted ? _generation : _untintedGeneration, key.Material, key.Graphic, sprite, quad, key.Density);
    }

    internal SpriteInfo GetPlacedStatic(Static item, SpriteInfo original, ushort graphic, Point point, out StaticQuad quad)
    {
        quad = null;
        if (!_enabled || DrawOriginal || original.Texture == null || !_global || InSample(point))
            return GetStatic(original, graphic, point, item.Z);

        Geometry entry = item.HdGeometry;
        if (entry == null || entry.Graphic != graphic || entry.Sprite.Texture.IsDisposed ||
            !entry.Matches(_tintMaterial, _generation, _untintedGeneration) ||
            (!_halfStatics && entry.Density != Scale) ||
            entry.Sprite.UV.Width != original.UV.Width * entry.Density || entry.Sprite.UV.Height != original.UV.Height * entry.Density)
        {
            var replacement = GetStatic(original, graphic, point, item.Z);
            if (replacement.Texture == original.Texture || !_tiles.TryGetValue(("static", graphic), out var tile) ||
                !_geometry.TryGetValue(StaticKey(tile, point, item.Z), out entry))
                return replacement;
            item.HdGeometry = entry;
        }

        quad = entry.Quad;
        var sprite = entry.Sprite;
        sprite.Center = original.Center;
        return sprite;
    }

    internal static Rectangle InkBounds(ReadOnlySpan<uint> packed, int width, int height, bool far, int density = Scale)
    {
        // Input is the *actual* premultiplied upload, including its one-texel
        // gutters. Ignore the gutters themselves. Union both zoom variants.
        int stride = width + 2;
        int delta = far ? stride * (height + 2) : 0;
        int left = width, right = -1, top = height, bottom = -1;
        for (int y = 0; y < height; y++)
        {
            int row = (y + 1) * stride + 1;
            int x = 0;
            while (x < width && ((packed[row + x] | packed[row + delta + x]) >> 24) == 0) x++;
            if (x == width) continue;
            left = Math.Min(left, x);
            top = Math.Min(top, y);
            bottom = y;
            x = width - 1;
            while (((packed[row + x] | packed[row + delta + x]) >> 24) == 0) x--;
            right = Math.Max(right, x);
        }
        if (right < 0) return Rectangle.Empty;

        // Two filtering texels plus outward rounding to whole logical pixels.
        left = Math.Max(0, left - 2) / density * density;
        top = Math.Max(0, top - 2) / density * density;
        right = Math.Min(width, (right + 3 + density - 1) / density * density);
        bottom = Math.Min(height, (bottom + 3 + density - 1) / density * density);
        return new Rectangle(left, top, right - left, bottom - top);
    }
}
