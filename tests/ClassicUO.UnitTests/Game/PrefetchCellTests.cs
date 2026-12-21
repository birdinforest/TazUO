// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Runtime.CompilerServices;
using ClassicUO.Game;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Map;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class PrefetchCellTests
{
    [Theory]
    [InlineData(-128, 127)]
    [InlineData(0, 0)]
    [InlineData(-3, 40)]
    public void BandIncludesEveryLayerThroughTurns(int low, int high)
    {
        var chunk = new Chunk(null);
        var generation = new object();
        for (int i = 0; i < 64; ++i)
        {
            var land = (Land)RuntimeHelpers.GetUninitializedObject(typeof(Land));
            land.Z = (sbyte)(i % 2 == 0 ? low : high);
            chunk.AddGameObject(land, i & 7, i >> 3);
        }
        var min = new Vector2(-160, -96);
        var max = new Vector2(160, 96);
        for (int j = -800; j <= 800; j += 3)
        {
            int left = j / 2, top = -j;
            int lead = 8 + Math.Abs(j % 7);
            ulong candidates = chunk.PrefetchCandidates(generation, left, top, min, max, lead * 22);
            for (int i = 0; i < 64; ++i)
            {
                int x = left + ((i & 7) - (i >> 3)) * 22;
                int y = top + ((i & 7) + (i >> 3)) * 22 - (i % 2 == 0 ? low : high) * 4;
                int dx = x - Math.Clamp(x, -160, 160);
                int dy = y - Math.Clamp(y, -96, 96);
                if (SkaraHdMaterials.EdgePriority(dx, dy, Math.Sign(dx), Math.Sign(dy), lead) >= 0)
                    Assert.NotEqual(0UL, candidates & (1UL << i));
            }
        }
    }

    [Fact]
    public void OnlyResolvedCellsAreSkippedUntilSpliceAtlasOrSeasonChange()
    {
        var chunk = new Chunk(null);
        object generation = new();
        ulong Scan() => chunk.PrefetchCandidates(generation, 0, 22, new Vector2(-200, -100), new Vector2(200, 0), 330);
        Assert.Equal(ulong.MaxValue, Scan());
        for (int i = 0; i < 64; i++) chunk.MarkResident(i);
        Assert.Equal(0UL, Scan());
        chunk.InvalidateRenderCell(7, 7);
        Assert.Equal(1UL << 63, Scan());
        generation = new object();
        Assert.Equal(ulong.MaxValue, Scan());
        chunk.MarkResident(0);
        Assert.Equal(ulong.MaxValue - 1, Scan());
        chunk.ResetResidency();
        Assert.Equal(ulong.MaxValue, Scan());
    }
}
