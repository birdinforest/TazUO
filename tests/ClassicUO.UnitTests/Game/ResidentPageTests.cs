// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Xunit;
using Command = ClassicUO.Renderer.UltimaBatcher2D.WorldCommand;
using Vertices = ClassicUO.Renderer.UltimaBatcher2D.PositionNormalTextureColor4;

namespace ClassicUO.UnitTests.Game;

public sealed class ResidentPageTests
{
    [Fact]
    public void ScreenSpaceAndLocalLightingInvalidateResidentCommands()
    {
        var quad = new StaticQuad(new Rectangle(0, 0, 32, 64), 512, 512);
        var surface = new SurfaceLighting(Vector3.UnitZ, .3f, 4, Vector4.Zero);
        var command = new Command(quad, Vector2.One, Vector3.UnitZ, 42, .25f, surface);
        Assert.Equal(command, command with { Surface = surface });
        Assert.NotEqual(command, command with { Position = Vector2.Zero });
        Assert.NotEqual(command, command with { Surface = surface with { LocalLight = Vector4.One } });
        Assert.NotEqual(command, command with { Depth = 43 });
        Assert.NotEqual(command, command with { Far = 0 });
        Assert.NotEqual(command, command with { Hue = Vector3.Zero });
        Assert.NotEqual(command, command with { Quad = new StaticQuad(new Rectangle(0, 0, 32, 64), 512, 512) });
    }

    [Fact]
    public void PageMissExpandsLandAndLeavesInterleavedLegacyVerticesIntact()
    {
        var quad = new FlatLandQuad(new Rectangle(16, 8, 44, 44), 256, 256);
        var command = new Command(quad, new Vector2(17, 34), Vector3.UnitZ, 12, .5f, default);
        Vertices expected = default, current = default;
        UltimaBatcher2D.WriteFlatLand(ref expected, quad, command.Position, command.Hue, 12, .5f, default);
        command.Expand(ref current);
        Assert.True(UltimaBatcher2D.SameVertices([expected], [current]));
        default(Command).Expand(ref current);
        Assert.True(UltimaBatcher2D.SameVertices([expected], [current]));
        var sprite = command with { Quad = new StaticQuad(new Rectangle(8, 16, 8, 32), 64, 64) };
        sprite.Expand(ref current);
        Assert.Equal(new Vector3(17, 34, 12), current.Position0);
        Assert.Equal(new Vector3(25, 66, 12), current.Position3);
    }
}
