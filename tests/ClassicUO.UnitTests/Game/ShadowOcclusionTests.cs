// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Collections.Generic;
using ClassicUO.Game;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;
using Cell = ClassicUO.Game.Scenes.GameScene.LightCell;
using Column = ClassicUO.Game.Scenes.GameScene.BuildingColumn;

namespace ClassicUO.UnitTests.Game;

public sealed class ShadowOcclusionTests
{
    [Fact]
    public void DifferentHeightsOffsetsAndOpenEdgesKeepFaces()
    {
        var c = new Column(Vector2.Zero, 1, 25);
        var columns = new Dictionary<Cell, Column> { [default] = c };
        var east = new Cell(1, 0);
        var match = c with { Ground = new Vector2(22, 22) };
        foreach (var other in new[] { c, match with { GroundZ = 2 }, match with { TopZ = 24 } })
        {
            columns[east] = other;
            Assert.False(GameScene.SharedShadowFace(columns, default, c, 2, Vector2.UnitX));
        }
        columns[east] = match;
        Assert.True(GameScene.SharedShadowFace(columns, default, c, 2, Vector2.UnitX));
        Assert.False(GameScene.SharedShadowFace(columns, default, c, 2, -Vector2.UnitX));
        Assert.False(GameScene.SharedShadowFace(columns, default, c, 0, Vector2.UnitX));
        Assert.False(GameScene.SharedShadowFace(columns, default, c, 1, Vector2.UnitX));
    }

    [Theory]
    [InlineData(120, 17)]
    [InlineData(-93, 26)]
    [InlineData(44, -70)]
    [InlineData(-31, -78)]
    [InlineData(33, 33)]
    [InlineData(0, 94)]
    public void ExtrudedLShapedFootprintRetainsCoverage(int dx, int dy)
    {
        var cells = new Dictionary<Cell, Column>();
        foreach (var key in new[] { new Cell(0, 0), new Cell(1, 0), new Cell(2, 0), new Cell(0, 1) })
            cells[key] = new Column(new Vector2((key.X - key.Y) * 22, (key.X + key.Y) * 22), 0, 20);
        var delta = new Vector2(dx, dy);
        var quads = new SunShadowQuad[4];
        var full = new List<SunShadowQuad>();
        var perimeter = new List<SunShadowQuad>();
        foreach (var (key, value) in cells)
        {
            LightingPreview.ProjectBuildingColumn(value.Ground, delta, quads);
            for (int i = 0; i < 4; ++i)
            {
                full.Add(quads[i]);
                if (!GameScene.SharedShadowFace(cells, key, value, i, delta)) perimeter.Add(quads[i]);
            }
        }
        Assert.True(perimeter.Count < full.Count);
        for (int y = -112; y <= 166; y += 2)
        for (int x = -152; x <= 194; x += 2)
        {
            var point = new Vector2(x + .5f, y + .25f);
            Assert.Equal(Covers(full, point), Covers(perimeter, point));
        }
    }

    private static bool Covers(List<SunShadowQuad> faces, Vector2 point)
    {
        static float Cross(Vector2 a, Vector2 b) => a.X * b.Y - a.Y * b.X;
        foreach (var q in faces)
        {
            float area = Cross(q.Right, q.Top);
            if (area == 0) continue;
            var v = point - q.Origin;
            float a = Cross(v, q.Top) / area;
            float b = Cross(q.Right, v) / area;
            if (a is >= 0 and <= 1 && b is >= 0 and <= 1) return true;
        }
        return false;
    }
}
