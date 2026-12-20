// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Runtime.InteropServices;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Xunit;
using Quad = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Renderer;

public class OrderedPageTests
{
    [Fact]
    public void QuadMatchesVertexDeclaration()
    {
        Assert.Equal(Quad.SIZE_IN_BYTES, Marshal.SizeOf<Quad>());
        Assert.Equal(Quad.SIZE_IN_BYTES / 4, ((IVertexType)new Quad()).VertexDeclaration.VertexStride);
    }

    [Theory]
    [InlineData(2, 2)]
    [InlineData(4, 1)]
    public void ReusesPagesWithoutSorting(int limit, int expected)
    {
        object a = new(), b = new(), c = new();
        object[] textures = [a, b, a, c, b];
        Assert.Equal(expected, Verify(textures, limit));
    }

    [Theory]
    [InlineData(2)]
    [InlineData(4)]
    public void PreservesEveryTextureAndAttributeAcrossBoundaries(int limit)
    {
        var rng = new Random(43);
        object[] atlas = [new(), new(), new(), new(), new(), new(), new()];
        var textures = new object[2048];
        for (int i = 0; i < textures.Length; i++) textures[i] = atlas[rng.Next(atlas.Length)];
        Verify(textures, limit);
        for (int i = 0; i < textures.Length; i++) textures[i] = new();
        Assert.Equal(textures.Length / limit, Verify(textures, limit));
    }

    private static int Verify(object[] textures, int limit)
    {
        var vertices = new Quad[textures.Length];
        for (int i = 0; i < vertices.Length; ++i)
            vertices[i] = new Quad {
                Position0 = new Vector3(i),
                TextureCoordinate1 = new Vector3(.1f, .5f, i + .21f),
                Surface2 = new Vector4(-2, .7f, 1, i),
                PointLight3 = new Vector4(i), Hue0 = new Vector3(i, 2, .66f)
            };
        var runs = new UltimaBatcher2D.PageRun[(vertices.Length + 1) / 2];
        int count = UltimaBatcher2D.AssignPages<object>(textures, vertices, runs, limit, out int switches);
        int i0 = 0, expectedSwitches = 0;
        for (int batch = 0; batch < count; ++batch)
        {
            var group = runs[batch];
            Assert.InRange(group.End, i0 + 1, vertices.Length);
            for (; i0 < group.End; ++i0)
            {
                ref var v = ref vertices[i0];
                Assert.Equal(v.Page0, v.Page1);
                Assert.Equal(v.Page0, v.Page2);
                Assert.Equal(v.Page0, v.Page3);
                Assert.InRange((int)v.Page0, 0, limit - 1);
                Assert.Same(textures[i0], textures[group[(int)v.Page0]]);
                Assert.Equal(new Vector3(i0), v.Position0);
                Assert.Equal(new Vector3(.1f, .5f, i0 + .21f), v.TextureCoordinate1);
                Assert.Equal(new Vector4(-2, .7f, 1, i0), v.Surface2);
                Assert.Equal(new Vector4(i0), v.PointLight3);
                Assert.Equal(new Vector3(i0, 2, .66f), v.Hue0);
                if (i0 > 0 && textures[i0] != textures[i0 - 1]) ++expectedSwitches;
            }
        }
        Assert.Equal(vertices.Length, i0);
        Assert.Equal(expectedSwitches, switches);
        return count;
    }
}
