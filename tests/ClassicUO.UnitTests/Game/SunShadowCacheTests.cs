using ClassicUO.Assets;
using ClassicUO.Game.Map;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class SunShadowCacheTests
{
    [Fact]
    public void ChunkKeepsSignedSourceElevationUntilReloadOrMapChange()
    {
        var chunk = new Chunk(null) { X = 3, Y = 6 };
        var source = new object();
        MapCellsArray cells = default;
        cells[29].Z = -17;
        chunk.CaptureShadowHeights(source, cells);
        cells[29].Z = 38;
        Assert.True(chunk.TryShadowHeight(source, 29, 51, out var z));
        Assert.Equal((sbyte)-17, z);
        Assert.False(chunk.TryShadowHeight(source, 37, 51, out _));
        Assert.False(chunk.TryShadowHeight(new object(), 29, 51, out _));
        chunk.IsLoading = true;
        Assert.False(chunk.TryShadowHeight(source, 29, 51, out _));
        chunk.IsLoading = false;
        chunk.ClearForReload();
        Assert.False(chunk.TryShadowHeight(source, 29, 51, out _));
        chunk.CaptureShadowHeights(source, cells);
        Assert.True(chunk.TryShadowHeight(source, 29, 51, out z));
        Assert.Equal((sbyte)38, z);
        chunk.InvalidateShadowHeights();
        Assert.False(chunk.TryShadowHeight(source, 29, 51, out _));
    }

    [Fact]
    public void OffscreenCastIsKeptWhenItsFootprintReachesTheView()
    {
        var bounds = new WorldSpriteBounds(Matrix.Identity, 100, 100);
        var center = new Vector2(150, 30);
        var half = new Vector2(22, 22);
        Assert.True(GameScene.ShadowOutside(bounds, center, half, new Vector2(60, 0)));
        Assert.False(GameScene.ShadowOutside(bounds, center, half, new Vector2(-30, 10)));
        Assert.False(GameScene.ShadowOutside(default, center, half, Vector2.Zero));
    }
}
