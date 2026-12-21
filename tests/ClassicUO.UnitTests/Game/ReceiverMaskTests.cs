// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class ReceiverMaskTests
{
    [Fact]
    public void SlotCollisionsAndSeasonOrPriorityChangesRequireNewReceiver()
    {
        var a = new GameScene.ReceiverKey(2999, 1044, 1002, 0);
        var b = a with { X = 3127 };
        Assert.Equal(a.Slot, b.Slot);
        Assert.NotEqual(a, b);
        Assert.NotEqual(a, a with { Graphic = 1003 });
        Assert.NotEqual(a, a with { Priority = -1 });
    }

    [Fact]
    public void ChangingViewportOrTransformInvalidatesCoverage()
    {
        var a = new WorldSpriteBounds(Matrix.Identity, 100, 100);
        Assert.Equal(a, new WorldSpriteBounds(Matrix.Identity, 100, 100));
        Assert.NotEqual(a, new WorldSpriteBounds(Matrix.Identity, 101, 100));
        Assert.NotEqual(a, new WorldSpriteBounds(Matrix.CreateTranslation(1, 0, 0), 100, 100));
        Assert.NotEqual(a, default);
    }
}
