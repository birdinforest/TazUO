// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;
using Quad = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Game;

public sealed class LandQuadTests
{
    [Theory]
    [InlineData(2048, 2048, 1871, 1871, 0f, false)]
    [InlineData(4096, 2048, 3919, 1691, 1f, true)]
    [InlineData(1009, 997, 723, 391, .375f, true)]
    public void MatchesUnitScaleDiamond(int width, int height, int x, int y, float blend, bool maps)
    {
        var quad = new FlatLandQuad(new Rectangle(x, y, 176, 176), width, height);
        var origin = new Vector2(-38.5f, 102.25f);
        var hue = new Vector3(.8f, 14, 1);
        var light = new Vector4(612, 524, 8, .75f);
        var surface = new SurfaceLighting(Vector3.UnitZ, .82f, -12, light, maps, Terrain: true);
        var actual = new Quad();
        UltimaBatcher2D.WriteFlatLand(ref actual, quad, origin, hue, 1234.5f, blend, surface);

        float u = (float)x / width, v = (float)y / height;
        float du = 176f / width, dv = 176f / height;
        float far = blend > 0 ? 178f + blend * .5f : 0;
        var expected = new Quad
        {
            Position0 = new Vector3(-16.5f, 102.25f, 1234.5f),
            Position1 = new Vector3(5.5f, 124.25f, 1234.5f),
            Position2 = new Vector3(-38.5f, 124.25f, 1234.5f),
            Position3 = new Vector3(-16.5f, 146.25f, 1234.5f),
            TextureCoordinate0 = new Vector3(u + du * .5f, v, far),
            TextureCoordinate1 = new Vector3(du + u, v + dv * .5f, far),
            TextureCoordinate2 = new Vector3(u, v + dv * .5f, far),
            TextureCoordinate3 = new Vector3(u + du * .5f, dv + v, far)
        };
        expected.Hue0 = expected.Hue1 = expected.Hue2 = expected.Hue3 = hue;
        expected.Normal0 = expected.Normal1 = expected.Normal2 = expected.Normal3 = Vector3.UnitZ;
        expected.Surface0 = expected.Surface1 = expected.Surface2 = expected.Surface3 =
            new Vector4(maps ? -1 : 1, .82f, 1, -12);
        expected.PointLight0 = expected.PointLight1 = expected.PointLight2 = expected.PointLight3 = light;
        Assert.True(UltimaBatcher2D.SameVertices([expected], [actual]));
    }

    [Fact]
    public void ReusingAtlasEntryRefreshesCameraAndClearsPreviousLightingAndFarVariant()
    {
        var quad = new FlatLandQuad(new Rectangle(1, 1, 176, 176), 4096, 4096);
        var vertex = new Quad();
        var lit = new SurfaceLighting(Vector3.UnitY, .82f, 20, Vector4.One, true, Terrain: true);
        UltimaBatcher2D.WriteFlatLand(ref vertex, quad, Vector2.Zero, Vector3.One, 1, 1, lit);
        Assert.Equal(Vector3.UnitY, vertex.Normal0);
        Assert.Equal(178.5f, vertex.TextureCoordinate3.Z);

        var position = new Vector2(44, -22);
        UltimaBatcher2D.WriteFlatLand(ref vertex, quad, position, Vector3.Zero, 2, 0, default);
        var fresh = new Quad();
        UltimaBatcher2D.WriteFlatLand(ref fresh, quad, position, Vector3.Zero, 2, 0, default);
        Assert.True(UltimaBatcher2D.SameVertices([fresh], [vertex]));
        Assert.Equal(new Vector3(66, -22, 2), vertex.Position0);
        Assert.Equal(Vector3.UnitZ, vertex.Normal1);
        Assert.Equal(Vector4.Zero, vertex.Surface2);
        Assert.Equal(Vector4.Zero, vertex.PointLight3);
        Assert.Equal(0f, vertex.TextureCoordinate0.Z);
    }
}
