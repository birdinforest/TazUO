// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer;

public sealed unsafe partial class UltimaBatcher2D
{
    // Reserve CPU staging space only. The existing Flush still owns the
    // 2048-sprite GPU chunks and all texture page assignments.
    public bool TryReserveWorldBatch(int count)
    {
        if (!_started || _customEffect != null || _projectionZFar != 0f ||
            _spriteDepthSlope != 0f || _spritePlaneScale != 1f || count < 0)
            return false;

        long required = (long)_numSprites + count;
        if (required <= _vertexInfo.Length) return true;
        long capacity = (required + MAX_SPRITES - 1) / MAX_SPRITES * MAX_SPRITES;
        if (capacity > Array.MaxLength) return false;

        var vertices = new PositionNormalTextureColor4[(int)capacity];
        var textures = new Texture2D[(int)capacity];
        if (_numSprites > 0)
        {
            Array.Copy(_vertexInfo, vertices, _numSprites);
            Array.Copy(_textureInfo, textures, _numSprites);
        }
        _vertexInfo = vertices;
        _textureInfo = textures;
        return true;
    }

    // Call while the reserved world projection and sprite plane are active.
    // Interleaved ordinary draws may emit extra sprites or resize the arrays.
    // Always append at the live cursor and check capacity even after reserving.
    public void AppendWorldStatic(Texture2D texture, StaticQuad quad, Vector2 position, Vector3 hue,
        float depth, float farBlend, SurfaceLighting surface)
    {
        if (texture == null || texture.IsDisposed) return;
        EnsureSize();
        if (_residentStart >= 0 && _pending != null && _numSprites < _pending.Length)
            _pending[_numSprites] = new WorldCommand(quad, position, hue, depth, farBlend, surface);
        else
            WriteStatic(ref _vertexInfo[_numSprites], quad, position, hue, depth, farBlend, surface);
        _textureInfo[_numSprites++] = texture;
    }

    public void AppendWorldLand(Texture2D texture, FlatLandQuad quad, Vector2 position, Vector3 hue,
        float depth, float farBlend, SurfaceLighting surface)
    {
        if (texture == null || texture.IsDisposed) return;
        EnsureSize();
        if (_residentStart >= 0 && _pending != null && _numSprites < _pending.Length)
            _pending[_numSprites] = new WorldCommand(quad, position, hue, depth, farBlend, surface);
        else
            WriteFlatLand(ref _vertexInfo[_numSprites], quad, position, hue, depth, farBlend, surface);
        _textureInfo[_numSprites++] = texture;
    }
}
