// SPDX-License-Identifier: BSD-2-Clause
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

// Shared by placements of the same atlas entry. The logical diamond is
// always 44 pixels wide, independently of the source image's resolution.
public sealed class FlatLandQuad
{
    internal readonly Vector2 TopUV, RightUV, LeftUV, BottomUV;
    internal readonly int SourceHeight;

    public FlatLandQuad(Rectangle source, int pageWidth, int pageHeight)
    {
        // Match DrawStretchedLand's zero-inset arithmetic, including rounding
        // the source extent before adding it to the normalized origin.
        float x = source.X / (float)pageWidth;
        float y = source.Y / (float)pageHeight;
        float w = source.Width / (float)pageWidth;
        float h = source.Height / (float)pageHeight;
        float midX = x + w * .5f;
        float midY = y + h * .5f;
        TopUV = new Vector2(midX, y);
        RightUV = new Vector2(w + x, midY);
        LeftUV = new Vector2(x, midY);
        BottomUV = new Vector2(midX, h + y);
        SourceHeight = source.Height;
    }
}

public sealed unsafe partial class UltimaBatcher2D
{
    public void DrawFlatLand(Texture2D texture, FlatLandQuad quad, Vector2 position, Vector3 hue,
        float depth, float farBlend, SurfaceLighting surface)
    {
        if (texture == null || texture.IsDisposed) return;

        EnsureSize();
        WriteFlatLand(ref _vertexInfo[_numSprites], quad, position, hue, depth, farBlend, surface);
        PushSprite(texture, surfaceSet: true);
    }

    internal static void WriteFlatLand(ref PositionNormalTextureColor4 vertex, FlatLandQuad quad,
        Vector2 position, Vector3 hue, float depth, float farBlend, SurfaceLighting surface)
    {
        // DrawStretchedLand with unit scale, zero offsets and a single depth.
        float centerX = position.X + 22f;
        float centerY = position.Y + 22f;
        vertex.Position0 = new Vector3(centerX, position.Y, depth);
        vertex.Position1 = new Vector3(position.X + 44f, centerY, depth);
        vertex.Position2 = new Vector3(position.X, centerY, depth);
        vertex.Position3 = new Vector3(centerX, position.Y + 44f, depth);
        vertex.TextureCoordinate0 = new Vector3(quad.TopUV, 0);
        vertex.TextureCoordinate1 = new Vector3(quad.RightUV, 0);
        vertex.TextureCoordinate2 = new Vector3(quad.LeftUV, 0);
        vertex.TextureCoordinate3 = new Vector3(quad.BottomUV, 0);
        SetFarVariant(ref vertex, quad.SourceHeight, farBlend);
        vertex.Normal0 = vertex.Normal1 = vertex.Normal2 = vertex.Normal3 = Vector3.UnitZ;
        vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = hue;
        SetSurface(ref vertex, surface);
    }
}
