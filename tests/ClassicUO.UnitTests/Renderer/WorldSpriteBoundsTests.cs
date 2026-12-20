// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Renderer;

public class WorldSpriteBoundsTests
{
    [Fact]
    public void RetainsCrossingSpritesAndTwoPixelMarginAtEveryEdge()
    {
        var m = Matrix.CreateScale(2) * Matrix.CreateTranslation(-50, -10, 0);
        var bounds = new WorldSpriteBounds(m, 100, 80);
        Assert.False(bounds.Outside(0, 0, 99, 99));
        Assert.False(bounds.Outside(-20, -20, 24, 4));
        Assert.False(bounds.Outside(76, 46, 90, 90));
        Assert.True(bounds.Outside(0, 10, 23, 40));
        Assert.True(bounds.Outside(77, 10, 120, 40));
        Assert.True(bounds.Outside(25, -20, 65, 3));
        Assert.True(bounds.Outside(25, 47, 65, 90));
    }

    [Fact]
    public void DisabledOrRotatedPassDoesNotRejectSprites()
    {
        Assert.False(default(WorldSpriteBounds).Outside(999, 999, 1099, 1099));
        var bounds = new WorldSpriteBounds(Matrix.CreateRotationZ(1), 100, 80);
        Assert.False(bounds.Outside(999, 999, 1099, 1099));
    }
}
