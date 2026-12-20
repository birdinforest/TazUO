// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Game.GameObjects;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class GrassSurfaceTests
{
    [Theory]
    [InlineData(3, 3, .82f, false, true)]
    [InlineData(4, 4, .82f, false, true)]
    [InlineData(5, 5, .82f, false, true)]
    [InlineData(6, 6, .82f, false, true)]
    [InlineData(3, 3, .82f, true, false)]
    [InlineData(3, 3, 0f, false, false)]
    [InlineData(3, 9, .82f, false, false)]
    [InlineData(9, 9, .82f, false, false)]
    public void OnlySurfaceLitClassicGrassUsesProjectedArt(ushort graphic, ushort texId,
        float roughness, bool hd, bool expected)
    {
        Assert.Equal(expected, Land.UseOriginalGrassArt(graphic, texId, roughness, hd));
    }
}
