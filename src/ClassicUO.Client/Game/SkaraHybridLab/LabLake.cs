// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class LabLake
{
    private const int Segments = 3;
    internal const int MaxTiles = short.MaxValue / ((Segments + 1) * (Segments + 1));
    private readonly HashSet<Point> _tiles;
    private readonly VertexPositionNormalTexture[] _vertices;
    internal float Level { get; }
    internal int TileCount => _tiles.Count;

    internal LabLake(float level, HashSet<Point> tiles)
    {
        Level = level;
        _tiles = tiles;
        _vertices = new VertexPositionNormalTexture[tiles.Count * (Segments + 1) * (Segments + 1)];
        Indices = new short[tiles.Count * Segments * Segments * 6];

        int start = 0, index = 0;
        foreach (Point tile in tiles)
        {
            for (int z = 0; z <= Segments; z++)
            for (int x = 0; x <= Segments; x++)
            {
                float px = tile.X - .5f + x / (float)Segments;
                float pz = tile.Y - .5f + z / (float)Segments;
                _vertices[start + z * (Segments + 1) + x] = new VertexPositionNormalTexture(
                    new Vector3(px, level, pz), Vector3.Up, new Vector2(px, pz) * .23f);
            }

            for (int z = 0; z < Segments; z++)
            for (int x = 0; x < Segments; x++)
            {
                int a = start + z * (Segments + 1) + x;
                int c = a + Segments + 2;
                Indices[index++] = (short)a;
                Indices[index++] = (short)(a + 1);
                Indices[index++] = (short)c;
                Indices[index++] = (short)a;
                Indices[index++] = (short)c;
                Indices[index++] = (short)(c - 1);
            }
            start += (Segments + 1) * (Segments + 1);
        }
    }

    internal short[] Indices { get; }
    internal bool ContainsTile(int x, int z) => _tiles.Contains(new Point(x, z));

    internal bool TryHeight(float x, float z, float seconds, out float level)
    {
        level = Level + Waves(x, z, seconds, out _);
        return ContainsTile((int)MathF.Floor(x + .5f), (int)MathF.Floor(z + .5f));
    }

    internal VertexPositionNormalTexture[] Animate(float seconds)
    {
        for (int i = 0; i < _vertices.Length; i++)
        {
            ref var vertex = ref _vertices[i];
            vertex.Position.Y = Level + Waves(vertex.Position.X, vertex.Position.Z, seconds, out vertex.Normal);
        }
        return _vertices;
    }

    private static float Waves(float x, float z, float seconds, out Vector3 normal)
    {
        float longWave = 1.6f * x + .9f * z - seconds * 1.7f;
        float ripple = -.9f * x + 3.1f * z + seconds * 2.5f;
        float along = .036f * MathF.Cos(longWave);
        float across = .014f * MathF.Cos(ripple);
        normal = Vector3.Normalize(new Vector3(-1.6f * along + .9f * across, 1, -.9f * along - 3.1f * across));
        return .036f * MathF.Sin(longWave) + .014f * MathF.Sin(ripple);
    }
}
