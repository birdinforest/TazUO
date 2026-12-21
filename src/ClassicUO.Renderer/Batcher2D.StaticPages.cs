// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Runtime.InteropServices;
using ClassicUO.Utility;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

public sealed unsafe partial class UltimaBatcher2D
{
    // Retain only the end-of-pass opaque stream. Live textures, render states,
    // stencil, matrices, uniforms and page runs are still bound by Flush.
    private static readonly bool RetainStaticPages =
        Environment.GetEnvironmentVariable("TAZUO_STATIC_PAGES") == "1";

    private sealed class StaticVertexPage(GraphicsDevice device)
    {
        internal readonly DynamicVertexBuffer Buffer =
            new(device, typeof(PositionNormalTextureColor4), MAX_VERTICES, BufferUsage.WriteOnly);
        internal readonly PositionNormalTextureColor4[] Snapshot = new PositionNormalTextureColor4[MAX_SPRITES];
        internal int Count;
    }

    // ~10.5 MiB per side at the limit. Never keep sprite or atlas references.
    private readonly StaticVertexPage[] _staticPages = new StaticVertexPage[16];
    private int _staticPage = -1;

    public void SubmitStaticPass(DepthStencilState next, bool first)
    {
        if (!RetainStaticPages || _customEffect != null || _projectionZFar != 0f)
        {
            SetStencil(next);
            FinishResidentPass(first);
            return;
        }
        _staticPage = first ? 0 : _nextStaticPage;
        try
        {
            SetStencil(next);
            _nextStaticPage = _staticPage;
        }
        finally
        {
            _staticPage = -1;
        }
    }

    private int _nextStaticPage;

    internal static bool SameVertices(ReadOnlySpan<PositionNormalTextureColor4> previous,
        ReadOnlySpan<PositionNormalTextureColor4> current) =>
        MemoryMarshal.AsBytes(previous).SequenceEqual(MemoryMarshal.AsBytes(current));

    private int BindVertexPage(int start, int count)
    {
        if ((uint)_staticPage >= _staticPages.Length || count < 128)
        {
            if (_staticPage >= 0) GraphicsDevice.SetVertexBuffer(_vertexBuffer);
            return UpdateVertexBuffer(start, count);
        }

        var page = _staticPages[_staticPage++] ??= new StaticVertexPage(GraphicsDevice);
        var current = _vertexInfo.AsSpan(start, count);
        // Compare the final 4 vertices, including page numbers, hue, height and
        // local lighting. Even a single changed attribute requires a new upload.
        if (page.Count == count && !page.Buffer.IsContentLost &&
            SameVertices(page.Snapshot.AsSpan(0, count), current))
        {
            Profiler.Count("StaticPageHits");
            Profiler.Count("StaticBytesReused", count * PositionNormalTextureColor4.SIZE_IN_BYTES);
        }
        else
        {
            page.Count = 0;
            fixed (PositionNormalTextureColor4* data = current)
                page.Buffer.SetDataPointerEXT(0, (IntPtr)data, count * PositionNormalTextureColor4.SIZE_IN_BYTES,
                    SetDataOptions.Discard);
            current.CopyTo(page.Snapshot);
            page.Count = count;
            Profiler.Count("StaticPageUploads");
        }
        GraphicsDevice.SetVertexBuffer(page.Buffer);
        return 0;
    }
}
