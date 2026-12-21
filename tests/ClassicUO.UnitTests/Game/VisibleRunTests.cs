// SPDX-License-Identifier: BSD-2-Clause
using System.Runtime.CompilerServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Map;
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
}
