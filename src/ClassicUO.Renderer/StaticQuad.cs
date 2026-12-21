// SPDX-License-Identifier: BSD-2-Clause

using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

// One template per atlas entry, shared by all placements. The offsets are
// relative to the original sprite, not the cropped rectangle's centre.
public sealed class StaticQuad
{
    public readonly Vector4 Corners;
    public readonly Vector4 UV;
    public readonly int SourceHeight;

    // Unscaled original art uses the same UV arithmetic as Draw + SetVertex.
    // Normalizing the right edge in a single division can round differently.
    public StaticQuad(Rectangle source, int pageWidth, int pageHeight)
    {
        float x = source.X / (float)pageWidth;
        float y = source.Y / (float)pageHeight;
        float w = source.Width / (float)pageWidth;
        float h = source.Height / (float)pageHeight;
        Corners = new Vector4(0, 0, source.Width, source.Height);
        UV = new Vector4(x, y, w + x, h + y);
        SourceHeight = source.Height;
    }

    public StaticQuad(Rectangle source, Rectangle bounds, int pageWidth, int pageHeight, int scale)
    {
        Corners = new Vector4(bounds.Left, bounds.Top, bounds.Right, bounds.Bottom) / scale;
        UV = new Vector4((source.X + bounds.Left) / (float)pageWidth, (source.Y + bounds.Top) / (float)pageHeight,
            (source.X + bounds.Right) / (float)pageWidth, (source.Y + bounds.Bottom) / (float)pageHeight);
        SourceHeight = source.Height;
    }
}

public sealed unsafe partial class UltimaBatcher2D
{
    public bool TryDrawStatic(Texture2D texture, StaticQuad quad, Vector2 position, Vector3 hue,
        float depth, float farBlend, SurfaceLighting surface)
    {
        if (quad == null || _spriteDepthSlope != 0 || _spritePlaneScale != 1f || _customEffect != null ||
            texture.IsDisposed || _projectionZFar != 0f)
            return false;

        EnsureSize();
        WriteStatic(ref _vertexInfo[_numSprites], quad, position, hue, depth, farBlend, surface);
        return PushSprite(texture, surfaceSet: true);
    }

    private static void WriteStatic(ref PositionNormalTextureColor4 v, StaticQuad quad, Vector2 position,
        Vector3 hue, float depth, float farBlend, SurfaceLighting surface)
    {
        var xy = quad.Corners;
        var uv = quad.UV;
        v.Position0 = new Vector3(position.X + xy.X, position.Y + xy.Y, depth);
        v.Position1 = new Vector3(position.X + xy.Z, position.Y + xy.Y, depth);
        v.Position2 = new Vector3(position.X + xy.X, position.Y + xy.W, depth);
        v.Position3 = new Vector3(position.X + xy.Z, position.Y + xy.W, depth);
        v.TextureCoordinate0 = new Vector3(uv.X, uv.Y, 0);
        v.TextureCoordinate1 = new Vector3(uv.Z, uv.Y, 0);
        v.TextureCoordinate2 = new Vector3(uv.X, uv.W, 0);
        v.TextureCoordinate3 = new Vector3(uv.Z, uv.W, 0);
        v.Hue0 = v.Hue1 = v.Hue2 = v.Hue3 = hue;
        v.Normal0 = v.Normal1 = v.Normal2 = v.Normal3 = Vector3.UnitZ;
        // Never derive the far image's offset from the cropped height.
        SetFarVariant(ref v, quad.SourceHeight, farBlend);
        SetSurface(ref v, surface);
    }
}
