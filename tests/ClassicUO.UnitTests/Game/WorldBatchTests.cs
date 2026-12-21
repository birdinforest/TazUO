// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Runtime.CompilerServices;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Xunit;
using Quad = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Game;

public sealed class WorldBatchTests
{
    // Exercise the real staging methods without creating a graphics device.
    [UnsafeAccessor(UnsafeAccessorKind.Field, Name = "_vertexInfo")]
    private static extern ref Quad[] Vertices(UltimaBatcher2D batcher);

    [UnsafeAccessor(UnsafeAccessorKind.Field, Name = "_textureInfo")]
    private static extern ref Texture2D[] Textures(UltimaBatcher2D batcher);

    [UnsafeAccessor(UnsafeAccessorKind.Field, Name = "_numSprites")]
    private static extern ref int Count(UltimaBatcher2D batcher);

    private static UltimaBatcher2D CreateBatch()
    {
        var batch = (UltimaBatcher2D)RuntimeHelpers.GetUninitializedObject(typeof(UltimaBatcher2D));
        Vertices(batch) = new Quad[2048];
        Textures(batch) = new Texture2D[2048];
        batch.SetSpritePlane(Vector2.Zero, 0);
        batch.SetProjectionDepthRange(-10000, 0);
        batch.Begin();
        return batch;
    }

    private static Texture2D Texture(int width = 4096, int height = 4096)
    {
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        typeof(Texture2D).GetProperty(nameof(Texture2D.Width))!.SetValue(texture, width);
        typeof(Texture2D).GetProperty(nameof(Texture2D.Height))!.SetValue(texture, height);
        return texture;
    }

    [Fact]
    public void ReserveRejectsNonWorldStatesWithoutGrowingOrStartingABatch()
    {
        var batch = CreateBatch();
        var original = Vertices(batch);
        batch.SetSpritePlane(Vector2.Zero, .25f);
        Assert.False(batch.TryReserveWorldBatch(2049));
        batch.SetSpritePlane(Vector2.Zero, 0, 2f);
        Assert.False(batch.TryReserveWorldBatch(2049));
        batch.SetSpritePlane(Vector2.Zero, 0);
        Assert.False(batch.TryReserveWorldBatch(-1));
        Assert.False(batch.TryReserveWorldBatch(int.MaxValue));
        batch.ResetProjectionDepthRange();
        Assert.False(batch.TryReserveWorldBatch(2049));
        batch.SetProjectionDepthRange(-10000, 0);
        batch.End();
        Assert.False(batch.TryReserveWorldBatch(2049));
        Assert.Same(original, Vertices(batch));
        Assert.Equal(0, Count(batch));
    }

    [Fact]
    public void ReserveIncludesPendingSpritesAndPreservesBothStreams()
    {
        var batch = CreateBatch();
        var texture = Texture();
        var quad = new StaticQuad(new Rectangle(1, 1, 44, 44), 4096, 4096);
        batch.AppendWorldStatic(texture, quad, Vector2.One, Vector3.One, 123, 0, default);
        var first = Vertices(batch)[0];
        var original = Vertices(batch);
        Assert.True(batch.TryReserveWorldBatch(2047));
        Assert.Same(original, Vertices(batch));
        Assert.True(batch.TryReserveWorldBatch(4096));
        Assert.Equal(6144, Vertices(batch).Length);
        Assert.Equal(6144, Textures(batch).Length);
        Assert.Equal(1, Count(batch));
        Assert.Same(texture, Textures(batch)[0]);
        Assert.True(UltimaBatcher2D.SameVertices([first], Vertices(batch).AsSpan(0, 1)));
    }

    [Fact]
    public void InterleavedDrawsCanExceedReservationAcrossPageBoundary()
    {
        var batch = CreateBatch();
        var a = Texture();
        var b = Texture();
        var source = new Rectangle(1, 1, 44, 44);
        var art = new StaticQuad(source, 4096, 4096);
        var land = new FlatLandQuad(new Rectangle(1, 1, 176, 176), 4096, 4096);
        Assert.True(batch.TryReserveWorldBatch(2048));
        for (int i = 0; i < 2047; ++i)
            batch.AppendWorldStatic(a, art, Vector2.Zero, Vector3.One, i, 0, default);
        batch.Draw(b, Vector2.One, source, Vector3.One, 0, Vector2.Zero, Vector2.One,
            SpriteEffects.None, 2047);
        batch.AppendWorldLand(a, land, Vector2.Zero, Vector3.One, 2048, 1, default);
        batch.AppendWorldStatic(b, art, Vector2.Zero, Vector3.One, 2049, 0, default);
        Assert.Equal(2050, Count(batch));
        Assert.Equal(4096, Vertices(batch).Length);
        Assert.Equal(4096, Textures(batch).Length);
        for (int i = 2046; i < 2050; ++i)
        {
            Assert.Same(i % 2 == 0 ? a : b, Textures(batch)[i]);
            Assert.Equal((float)i, Vertices(batch)[i].Position0.Z);
        }
        Assert.Equal(22f, Vertices(batch)[2048].Position0.X);
        Assert.Equal(178.5f, Vertices(batch)[2048].TextureCoordinate0.Z);
    }

    [Fact]
    public void ReusedSlotsMatchOrdinaryDrawsWithChangingSurfaceAndCamera()
    {
        var batch = CreateBatch();
        var texture = Texture(1009, 997);
        var source = new Rectangle(593, 379, 103, 231);
        var art = new StaticQuad(source, texture.Width, texture.Height);
        var land = new FlatLandQuad(new Rectangle(10, 50, 176, 176), texture.Width, texture.Height);
        var pos = new Vector2(-50.25f, 107.5f);
        var hue = new Vector3(2, 0, .75f);
        var lit = new SurfaceLighting(Vector3.UnitY, .72f, -8, Vector4.One, true, GroundY: 130);
        batch.Draw(texture, pos, source, hue, 0, Vector2.Zero, Vector2.One, SpriteEffects.None, 420, .25f, lit);
        batch.DrawFlatLand(texture, land, pos, hue, 310, 0, default);
        var expected = Vertices(batch).AsSpan(0, 2).ToArray();

        Count(batch) = 0;
        Assert.True(batch.TryReserveWorldBatch(2));
        batch.AppendWorldLand(texture, land, Vector2.Zero, Vector3.Zero, 1, 1, lit);
        batch.AppendWorldStatic(texture, art, Vector2.Zero, Vector3.Zero, 2, 1, lit);
        Count(batch) = 0;
        batch.AppendWorldStatic(texture, art, pos, hue, 420, .25f, lit);
        batch.AppendWorldLand(texture, land, pos, hue, 310, 0, default);
        Assert.True(UltimaBatcher2D.SameVertices(expected, Vertices(batch).AsSpan(0, 2)));
    }
}
