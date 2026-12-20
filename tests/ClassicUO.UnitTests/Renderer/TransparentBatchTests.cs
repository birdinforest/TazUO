// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;
using Quad = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Renderer;

public class TransparentBatchTests
{
    private static Quad Sprite(int id, float x, float y) => new()
    {
        Position0 = new Vector3(x, y, id),
        Position1 = new Vector3(x + 10, y, id),
        Position2 = new Vector3(x, y + 10, id),
        Position3 = new Vector3(x + 10, y + 10, id),
        PointLight2 = new Vector4(id),
        Surface3 = new Vector4(id)
    };

    [Fact]
    public void CullsOnlyOutsidePaddedViewportAndChecksAllFourCorners()
    {
        var m = Matrix.CreateScale(2) * Matrix.CreateTranslation(-50, -10, 0);
        Quad[] vertices = [Sprite(1, 76, 10), Sprite(2, 77, 10), Sprite(3, 78, 10), Sprite(4, 10, 5)];
        vertices[2].Position1.X = 72;
        var n = UltimaBatcher2D.CompactTransparent(new object[4], vertices, 4, m, 100, 100, out _);
        Assert.Equal(2, n);
        Assert.Equal(1f, vertices[0].Position0.Z);
        Assert.Equal(3f, vertices[1].Position0.Z);
    }

    [Fact]
    public void SkipsUnsupportedTransforms()
    {
        object[] textures = [new(), new(), new()];
        textures[2] = textures[0];
        Quad[] vertices = [Sprite(1, 0, 0), Sprite(2, 30, 0), Sprite(3, 200, 0)];
        var n = UltimaBatcher2D.CompactTransparent(textures, vertices, 3, Matrix.CreateRotationZ(1), 100, 100, out int merged);
        Assert.Equal(3, n);
        Assert.Equal(0, merged);
    }

    [Fact]
    public void ReorderingPreservesEveryOverlappingPairAndAttachedLighting()
    {
        var random = new Random(123);
        object[] atlas = [new(), new(), new(), new()];
        var textures = new object[256];
        var vertices = new Quad[textures.Length];
        for (int i = 0; i < vertices.Length; i++)
        {
            textures[i] = atlas[i % atlas.Length];
            vertices[i] = Sprite(i, random.Next(65), random.Next(65));
        }

        var n = UltimaBatcher2D.CompactTransparent(textures, vertices, vertices.Length, Matrix.Identity, 100, 100, out int merged);
        Assert.Equal(vertices.Length, n);
        Assert.True(merged > 0);
        var found = new bool[n];
        for (int i = 0; i < n; i++)
        {
            var p = vertices[i].Position0;
            int id = (int)p.Z;
            Assert.False(found[id]);
            found[id] = true;
            Assert.Same(atlas[id % atlas.Length], textures[i]);
            Assert.Equal(new Vector4(id), vertices[i].PointLight2);
            Assert.Equal(new Vector4(id), vertices[i].Surface3);
            for (int j = 0; j < i; j++)
            {
                var q = vertices[j].Position0;
                if (Math.Abs(p.X - q.X) <= 14 && Math.Abs(p.Y - q.Y) <= 14)
                    Assert.True(q.Z < p.Z);
            }
        }
    }
}
