// SPDX-License-Identifier: BSD-2-Clause

using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

public sealed unsafe partial class UltimaBatcher2D
{
    // Indices into the current chunk, never references that retain an atlas.
    internal struct PageRun
    {
        internal int End, A, B, C, D;
        internal readonly int this[int slot] => slot switch { 0 => A, 1 => B, 2 => C, _ => D };
    }

    private readonly PageRun[] _pageRuns = new PageRun[MAX_SPRITES / 2];

    private int PreparePages(int start, int count)
    {
        int limit = _basicUOEffect.PageCount;
        if (limit == 1 || count < 2 || _customEffect != null || _projectionZFar != 0f)
            return 0;

        var textures = _textureInfo.AsSpan(start, count);
        var vertices = _vertexInfo.AsSpan(start, count);
        bool mixed = false;
        for (int i = 0; i < count; ++i)
        {
            var texture = textures[i];
            // Special neighbour reads and mip derivatives use the original pass.
            if (texture == null || texture.IsDisposed || texture.LevelCount != 1 ||
                (int)vertices[i].Hue0.Y is ShaderHueTranslator.SHADER_OUTLINE or 17 or 18)
                return 0;
            mixed |= texture != textures[0];
        }
        if (!mixed) return 0;

        int groups = AssignPages<Texture2D>(textures, vertices, _pageRuns, limit, out int switches);
        TextureSwitches += switches;
        return groups;
    }

    // Page identity is the albedo reference. Its surface and filter are
    // resolved at submission exactly as in InternalDraw. A run ends only
    // when the next sprite would need a new page beyond the device limit.
    internal static int AssignPages<T>(ReadOnlySpan<T> textures, Span<PositionNormalTextureColor4> vertices,
        Span<PageRun> runs, int limit, out int switches) where T : class
    {
        switches = 0;
        int count = 0, i = 0;
        while (i < textures.Length)
        {
            var run = new PageRun { A = i, B = -1, C = -1, D = -1 };
            for (; i < textures.Length; ++i)
            {
                T t = textures[i];
                int page;
                if (textures[run.A] == t) page = 0;
                else if (run.B < 0) { run.B = i; page = 1; }
                else if (textures[run.B] == t) page = 1;
                else if (limit == 2) break;
                else if (run.C < 0) { run.C = i; page = 2; }
                else if (textures[run.C] == t) page = 2;
                else if (run.D < 0) { run.D = i; page = 3; }
                else if (textures[run.D] == t) page = 3;
                else break;
                if (i != 0 && t != textures[i - 1]) ++switches;
                ref var v = ref vertices[i];
                v.Page0 = v.Page1 = v.Page2 = v.Page3 = page;
            }
            run.End = i;
            runs[count++] = run;
        }
        return count;
    }

    private void DrawPages(int count, int offset, int baseSprite, ref int binds, ref int calls, ref int surfaces)
    {
        int first = 0;
        for (int i = 0; i < count; ++i)
        {
            ref readonly var run = ref _pageRuns[i];
            Vector4 dy = Vector4.Zero;
            for (int p = 0; p < _basicUOEffect.PageCount; ++p)
            {
                int index = run[p];
                int colorSlot = p == 0 ? 0 : 3 + 2 * p;
                int mapSlot = SurfaceTextureSlot + 2 * p;
                var color = index < 0 ? null : _textureInfo[offset + index];
                Texture2D maps = null;
                var filter = _sampler;
                if (color != null)
                {
                    ++binds;
                    if (_surfaceMaps.TryGetValue(color, out maps)) ++surfaces;
                    if (_linearTextures.Contains(color)) filter = SamplerState.LinearClamp;
                    float height = 1f / color.Height;
                    switch (p)
                    {
                        case 0: dy.X = height; break;
                        case 1: dy.Y = height; break;
                        case 2: dy.Z = height; break;
                        case 3: dy.W = height; break;
                    }
                }
                GraphicsDevice.Textures[colorSlot] = color;
                GraphicsDevice.Textures[mapSlot] = maps;
                GraphicsDevice.SamplerStates[colorSlot] = GraphicsDevice.SamplerStates[mapSlot] = filter;
            }
            _basicUOEffect.PageTexelHeight.SetValue(dy);
            _basicUOEffect.PagePass.Apply();
            int n = run.End - first;
            GraphicsDevice.DrawIndexedPrimitives(PrimitiveType.TriangleList, (baseSprite + first) << 2,
                0, n << 2, 0, n << 1);
            ++calls;
            first = run.End;
        }
    }
}
