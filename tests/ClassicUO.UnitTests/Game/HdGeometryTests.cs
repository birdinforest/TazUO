// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class HdGeometryTests
{
    [Fact]
    public void BoundsIncludeFarOnlyAndNearlyTransparentPixelsWithoutGutters()
    {
        const int w = 64, h = 48, stride = w + 2, size = stride * (h + 2);
        uint[] data = new uint[size * 2];
        data[0] = data[^1] = 0xffffffff;
        Assert.Equal(Rectangle.Empty, SkaraHdMaterials.InkBounds(data, w, h, true));
        data[10 * stride + 15] = 0x01000000;
        data[size + 40 * stride + 57] = 0x01000000;
        Assert.Equal(new Rectangle(12, 4, 8, 8), SkaraHdMaterials.InkBounds(data, w, h, false));
        Assert.Equal(new Rectangle(12, 4, 48, 40), SkaraHdMaterials.InkBounds(data, w, h, true));
        var quad = new StaticQuad(new Rectangle(127, 219, w, h),
            SkaraHdMaterials.InkBounds(data, w, h, true), 4096, 2048, 4);
        Assert.Equal(new Vector4(3, 1, 15, 11), quad.Corners);
        Assert.Equal(new Vector4(139f / 4096, 223f / 2048, 187f / 4096, 263f / 2048), quad.UV);
        Assert.Equal(h, quad.SourceHeight);
    }

    [Fact]
    public void FilterFootprintStaysInsideQuadAtEveryEdge()
    {
        const int w = 24, h = 20;
        var data = new uint[(w + 2) * (h + 2)];
        for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
        {
            Array.Clear(data);
            data[(y + 1) * (w + 2) + x + 1] = 0x01000000;
            var ink = SkaraHdMaterials.InkBounds(data, w, h, false);
            Assert.InRange(ink.Left, 0, Math.Max(0, x - 2));
            Assert.InRange(ink.Top, 0, Math.Max(0, y - 2));
            Assert.InRange(ink.Right, Math.Min(w, x + 3), w);
            Assert.InRange(ink.Bottom, Math.Min(h, y + 3), h);
        }
    }

    [Fact]
    public void LiveTintInvalidatesOnlyAffectedPlacements()
    {
        object plain = new(), tint = new();
        var old = new SkaraHdMaterials.Geometry(plain, "wood", 123, default, null);
        Assert.True(old.Matches(null, tint, plain));
        Assert.True(old.Matches("stone", tint, plain));
        Assert.False(old.Matches("wood", tint, plain));
        var painted = old with { Generation = tint };
        Assert.True(painted.Matches("wood", tint, plain));
        Assert.False(painted.Matches("wood", new object(), plain));
        Assert.False(painted.Matches(null, tint, plain));
        Assert.False(old.Matches(null, tint, new object()));
    }

    [Fact]
    public void DepthFollowsLocalPlacementAndDynamicOffsets()
    {
        var item = new Static(null) { X = 2999, Y = 1044, PriorityZ = -5 };
        item.CacheDepth();
        Assert.Equal(item.CalculateDepthZ(), item.PlacementDepth());
        item.PriorityZ = 18;
        Assert.Equal(item.CalculateDepthZ(), item.PlacementDepth());
        item.X++;
        Assert.Equal(item.CalculateDepthZ(), item.PlacementDepth());
        item.Offset = new Vector3(1, 2, 3);
        Assert.Equal(item.CalculateDepthZ(), item.PlacementDepth());
    }
}
