// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game.Scenes;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class ShadowWarmupTests
{
    [Theory]
    [InlineData(0x3E02, 253, true, 2)]
    [InlineData(0x3929, 0, false, 2)]
    [InlineData(0x0B1D, 0, true, 2)]
    [InlineData(0x0B1E, 201, true, 1)]
    [InlineData(0x0B1E, 201, false, -1)]
    [InlineData(0x0B1E, 100, true, -1)]
    [InlineData(0x0B1E, 99, false, 99)]
    public void OnlyScheduleValidLampShapes(ushort graphic, byte layer, bool colored, int expected) =>
        Assert.Equal(expected, GameScene.WarmLightIndex(graphic, layer, colored));
}
