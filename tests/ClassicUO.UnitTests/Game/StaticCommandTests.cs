// SPDX-License-Identifier: BSD-2-Clause
using System.Collections.Generic;
using ClassicUO.Game.Scenes;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public sealed class StaticCommandTests
{
    [Theory]
    [InlineData(false, false, false, 0, false, true)]
    [InlineData(true, false, false, 0, false, false)]
    [InlineData(false, true, false, 0, false, false)]
    [InlineData(false, false, true, 0, false, false)]
    [InlineData(false, false, false, 1, false, false)]
    [InlineData(false, false, false, 0, true, false)]
    public void DynamicTilesBypassReplay(bool animation, bool water, bool leaves, int offset, bool special, bool valid) =>
        Assert.Equal(valid, GameScene.CanReplayStatic(animation, water, leaves, offset, special));

    [Fact]
    public void LightCellsSeparateAnEntireIsometricRow()
    {
        var hashes = new HashSet<int>();
        for (int x = -5; x < 252; x++)
            Assert.True(hashes.Add(new GameScene.LightCell(x, 4096 - x).GetHashCode()));
    }
}
