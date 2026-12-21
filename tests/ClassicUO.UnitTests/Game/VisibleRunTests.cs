// SPDX-License-Identifier: BSD-2-Clause
using System.Runtime.CompilerServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Map;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class VisibleRunTests
{
    [Fact]
    public void ReuseRequiresAdjacentViewAndUnchangedCells()
    {
        var chunk = new Chunk(null);
        var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
        Assert.True(chunk.HasOpaqueRun(0, land));
        Assert.True(chunk.HasOpaqueRun(63, land));
        chunk.StoreVisibleRuns(24, ulong.MaxValue);
        Assert.Equal(1UL | (1UL << 63), chunk.PreviousVisibleRuns(24));
        Assert.Equal(0UL, chunk.PreviousVisibleRuns(0));
        Assert.Equal(0UL, chunk.PreviousVisibleRuns(25));
        chunk.InvalidateRenderCell(7, 7);
        Assert.True(chunk.HasOpaqueRun(63, land));
        Assert.Equal(1UL, chunk.PreviousVisibleRuns(24));
        chunk.StoreVisibleRuns(25, 0);
        Assert.Equal(0UL, chunk.PreviousVisibleRuns(25));
    }

    [Theory]
    [InlineData(-4, 13)]
    [InlineData(0, 0)]
    [InlineData(-128, 127)]
    public void MovingInteriorRequiresAllHeightsInsideClip(int low, int high)
    {
        var chunk = new Chunk(null) { X = 22, Y = 27 };
        for (int i = 0; i < 64; ++i)
        {
            var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
            land.Z = (sbyte)(i % 2 == 0 ? low : high);
            chunk.AddGameObject(land, i & 7, i >> 3);
        }
        var min = new Vector2(-60.5f, -99.5f);
        var max = new Vector2(142.75f, 108.25f);
        for (int dx = -220; dx <= 220; dx += 11)
        for (int dy = -330; dy <= 330; dy += 11)
        {
            var offset = new Point((chunk.X - chunk.Y) * 176 - 22 + dx, (chunk.X + chunk.Y) * 176 - 22 + dy);
            ulong expected = 0;
            for (int i = 0; i < 64; ++i)
            {
                int x = ((i & 7) - (i >> 3)) * 22 - dx;
                int y = ((i & 7) + (i >> 3)) * 22 - dy;
                if (x >= min.X && x <= max.X && y - high * 4 >= min.Y && y - low * 4 <= max.Y)
                    expected |= 1UL << i;
            }
            Assert.Equal(expected, chunk.InteriorCells(offset, min, max));
        }
    }
}
