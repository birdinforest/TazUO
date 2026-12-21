// SPDX-License-Identifier: BSD-2-Clause
using System.Runtime.CompilerServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Map;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class ChunkVisibilityTests
{
    [Fact]
    public void OrderedMaskMatchesCellProjectionDuringCameraPan()
    {
        var chunk = new Chunk(null) { X = 372, Y = 130 };
        for (int i = 0; i < 64; ++i)
        {
            var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
            land.X = (ushort)(chunk.X * 8 + (i & 7));
            land.Y = (ushort)(chunk.Y * 8 + (i >> 3));
            chunk.AddGameObject(land, i & 7, i >> 3);
            Assert.True(chunk.HasOpaqueRun(i, land));
        }

        ulong previous = ulong.MaxValue;
        for (int shift = -320; shift <= 320; shift++)
        {
            var eye = new Point((chunk.X - chunk.Y) * 176 + shift, (chunk.X + chunk.Y) * 176 - shift);
            var actual = chunk.VisibleCells(true, eye, new Vector2(-80, -131), new Vector2(80, 131), out var returning);
            ulong expected = 0;
            for (int i = 0; i < 64; ++i)
            {
                int x = i & 7, y = i >> 3;
                int px = (x - y) * 22 - shift - 22;
                int py = (x + y) * 22 + shift - 22;
                if (px is >= -80 and <= 80 && py is >= -131 and <= 131) expected |= 1UL << i;
            }
            Assert.Equal(expected, actual);
            Assert.Equal(expected & ~previous, returning);
            previous = actual;
        }
        Assert.Equal(ulong.MaxValue, chunk.VisibleCells(false, default, default, default, out var all));
        Assert.Equal(~previous, all);
    }

    [Fact]
    public void SlopeAndNewActorCannotBeClippedByFlatLandBounds()
    {
        var chunk = new Chunk(null);
        var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
        land.IsStretched = true;
        land.MinZ = -128;
        land.Z = 127;
        chunk.AddGameObject(land, 0, 0);
        Assert.True(chunk.HasOpaqueRun(0, land));
        var edge = new Vector2(-22, 490);
        Assert.Equal(1UL, chunk.VisibleCells(true, default, edge, edge, out _) & 1);
        Assert.Equal(0UL, chunk.VisibleCells(true, default, default, default, out _) & 1);
        chunk.AddGameObject((Mobile)RuntimeHelpers.GetUninitializedObject(typeof(Mobile)), 0, 0);
        Assert.Equal(1UL, chunk.VisibleCells(true, default, default, default, out var reentered) & 1);
        Assert.Equal(1UL, reentered);
    }
}
