// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

public sealed unsafe partial class UltimaBatcher2D
{
    private static readonly bool ResidentEnabled =
        Environment.GetEnvironmentVariable("TAZUO_RESIDENT_PAGES") != "0";

    // Geometry templates are immutable and do not own textures. Keep the
    // shader's original screen coordinates: they also drive local lights.
    internal readonly record struct WorldCommand(object Quad, Vector2 Position, Vector3 Hue,
        float Depth, float Far, SurfaceLighting Surface)
    {
        internal void Expand(ref PositionNormalTextureColor4 vertex)
        {
            if (Quad is StaticQuad sprite)
                WriteStatic(ref vertex, sprite, Position, Hue, Depth, Far, Surface);
            else if (Quad is FlatLandQuad land)
                WriteFlatLand(ref vertex, land, Position, Hue, Depth, Far, Surface);
        }
    }

    private sealed class ResidentPage(GraphicsDevice device)
    {
        internal readonly DynamicVertexBuffer Buffer =
            new(device, typeof(PositionNormalTextureColor4), MAX_VERTICES, BufferUsage.WriteOnly);
        internal readonly WorldCommand[] Commands = new WorldCommand[MAX_SPRITES];
        internal readonly Texture2D[] Textures = new Texture2D[MAX_SPRITES];
        internal readonly PageRun[] Runs = new PageRun[MAX_SPRITES / 2];
        internal PositionNormalTextureColor4[] Legacy = [];
        internal int Count, Limit, Groups, Switches;
    }

    private readonly ResidentPage[] _residentPages = new ResidentPage[16];
    private WorldCommand[] _pending = [];
    private int _residentStart = -1;
    private int _pageHits, _pageUploads, _reusedSprites;
    public int ResidentHits { get; private set; }
    public int ResidentUploads { get; private set; }
    public int ResidentSprites { get; private set; }

    public void BeginResidentWorld(bool ground)
    {
        if (!ResidentEnabled || RetainStaticPages || _numSprites != 0 || _customEffect != null || _projectionZFar != 0f) return;
        _residentStart = ground ? 0 : 8;
        // If a fallback appends extra sprites it must not split the last
        // deferred page between the resident and immediate paths.
        int size = Math.Min(8, _vertexInfo.Length / MAX_SPRITES) * MAX_SPRITES;
        if (_pending.Length < size) Array.Resize(ref _pending, size);
    }

    private void FinishResidentPass(bool first)
    {
        ResidentHits = (first ? 0 : ResidentHits) + _pageHits;
        ResidentUploads = (first ? 0 : ResidentUploads) + _pageUploads;
        ResidentSprites = (first ? 0 : ResidentSprites) + _reusedSprites;
        _pageHits = _pageUploads = _reusedSprites = 0;
    }

    private int BindResident(int start, int count)
    {
        var page = _residentPages[_residentStart + start / MAX_SPRITES] ??= new ResidentPage(GraphicsDevice);
        var commands = _pending.AsSpan(start, count);
        var textures = _textureInfo.AsSpan(start, count);
        var vertices = _vertexInfo.AsSpan(start, count);
        int limit = _basicUOEffect.PageCount;
        bool same = page.Count == count && page.Limit == limit && !page.Buffer.IsContentLost;
        int legacy = 0;
        for (int i = 0; same && i < count; i++)
        {
            if (!ReferenceEquals(textures[i], page.Textures[i]) || textures[i] == null ||
                textures[i].IsDisposed || commands[i] != page.Commands[i])
                same = false;
            else if (commands[i].Quad == null)
                same = SameVertices(page.Legacy.AsSpan(legacy++, 1), vertices.Slice(i, 1));
        }

        if (same)
        {
            ++_pageHits;
            _reusedSprites += count - legacy;
            TextureSwitches += page.Switches;
            page.Runs.AsSpan(0, page.Groups).CopyTo(_pageRuns);
        }
        else
        {
            page.Count = 0;
            legacy = 0;
            for (int i = 0; i < count; ++i)
            {
                if (commands[i].Quad != null)
                    commands[i].Expand(ref vertices[i]);
                else
                {
                    // Compare legacy sprites before AssignPages writes page IDs.
                    if (legacy == page.Legacy.Length)
                        Array.Resize(ref page.Legacy, Math.Max(16, legacy * 2));
                    page.Legacy[legacy++] = vertices[i];
                }
            }
            int switches = TextureSwitches;
            page.Groups = PreparePages(start, count);
            page.Switches = TextureSwitches - switches;
            _pageRuns.AsSpan(0, page.Groups).CopyTo(page.Runs);
            fixed (PositionNormalTextureColor4* data = vertices)
                page.Buffer.SetDataPointerEXT(0, (IntPtr)data, count * PositionNormalTextureColor4.SIZE_IN_BYTES,
                    SetDataOptions.Discard);
            textures.CopyTo(page.Textures);
            commands.CopyTo(page.Commands);
            Array.Clear(page.Textures, count, MAX_SPRITES - count);
            Array.Clear(page.Commands, count, MAX_SPRITES - count);
            page.Limit = limit;
            page.Count = count;
            ++_pageUploads;
        }
        commands.Clear();
        GraphicsDevice.SetVertexBuffer(page.Buffer);
        return page.Groups;
    }
}
