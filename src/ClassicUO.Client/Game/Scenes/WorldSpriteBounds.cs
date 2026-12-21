// SPDX-License-Identifier: BSD-2-Clause

using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

// Inverse of the non-rotated world pass. Use the entire target, including
// any margins sampled by post-processing. The default value never rejects.
internal readonly record struct WorldSpriteBounds
{
    private readonly float _left, _top, _right, _bottom;
    private readonly bool _active;

    internal WorldSpriteBounds(in Matrix m, int width, int height)
    {
        if (!(m.M11 > 0 && m.M22 > 0) || m.M12 != 0 || m.M21 != 0 ||
            m.M31 != 0 || m.M32 != 0 || m.M14 != 0 || m.M24 != 0 ||
            m.M34 != 0 || m.M44 != 1 || width <= 0 || height <= 0)
            return;

        // Allow for the shader's subpixel offset and rasterization rounding.
        const float pad = 2f;
        _left = (-pad - m.M41) / m.M11;
        _top = (-pad - m.M42) / m.M22;
        _right = (width + pad - m.M41) / m.M11;
        _bottom = (height + pad - m.M42) / m.M22;
        _active = true;
    }

    internal bool Outside(float left, float top, float right, float bottom) =>
        _active && (right < _left || left > _right || bottom < _top || top > _bottom);
}
