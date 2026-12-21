// SPDX-License-Identifier: BSD-2-Clause
using System.Runtime.CompilerServices;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class WorldBatchEligibilityTests
{
    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void SelectedAndModifiedObjectsStayInPlaceOnLegacyPath(bool ground)
    {
        var obj = (GameObject)RuntimeHelpers.GetUninitializedObject(ground ? typeof(Land) : typeof(Static));
        obj.AllowedToDraw = true;
        obj.AlphaHue = 255;
        Assert.True(GameScene.PlainWorldObject(obj, null));
        Assert.False(GameScene.PlainWorldObject(obj, obj));
        obj.AlphaHue = 254;
        Assert.False(GameScene.PlainWorldObject(obj, null));
        obj.AlphaHue = 255;
        obj.Hue = 3;
        Assert.False(GameScene.PlainWorldObject(obj, null));
        obj.Hue = 0;
        obj.OutlineColor = Color.White;
        Assert.False(GameScene.PlainWorldObject(obj, null));
        obj.OutlineColor = null;
        obj.AllowedToDraw = false;
        Assert.False(GameScene.PlainWorldObject(obj, null));
    }
}
