// SPDX-License-Identifier: BSD-2-Clause
using System;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private static readonly bool IncrementalShadows =
        Environment.GetEnvironmentVariable("TAZUO_INCREMENTAL_SHADOWS") != "0";
    private readonly CasterShape[] _casterShapes = IncrementalShadows ? new CasterShape[ushort.MaxValue + 1] : null;
    private readonly ColumnShape[] _columnShapes = IncrementalShadows ? new ColumnShape[512] : null;
    private int _shadowCasterHits, _shadowColumnHits;

    // Share the extrusion, never the winning roof, visibility or stencil pixels.
    // A change of sunlight refreshes each height lazily on its first use.
    internal sealed class ColumnShape
    {
        private Vector2 _delta;
        private readonly SunShadowQuad[] _quads = new SunShadowQuad[4];
        private bool _ready;

        internal ReadOnlySpan<SunShadowQuad> Get(Vector2 delta, out bool hit)
        {
            hit = _ready && _delta == delta;
            if (!hit)
            {
                LightingPreview.ProjectBuildingColumn(new Vector2(0, 22), delta, _quads);
                _delta = delta;
                _ready = true;
            }
            return _quads;
        }
    }

    internal sealed class CasterShape
    {
        private readonly string _name;
        private readonly bool _namedTrunk;
        private Vector2 _direction;
        private float _width, _near, _far;
        private SunShadowQuad _shape;

        internal CasterShape(string name)
        {
            _name = name;
            _namedTrunk = NamedTrunk(name);
        }

        internal bool IsTrunk(string name) =>
            ReferenceEquals(name, _name) ? _namedTrunk : NamedTrunk(name);

        internal SunShadowQuad Project(Vector2 topLeft, int width, int height, float rootY,
            Vector2 direction, out bool hit)
        {
            // Preserve the original order of floating-point operations for
            // fractional positions. Ground height and crop can change per use.
            float near = Math.Max(0, rootY - (topLeft.Y + height));
            float far = Math.Max(near + 1, rootY - topLeft.Y);
            hit = _direction == direction && _width == width && _near == near && _far == far;
            if (!hit)
            {
                _direction = direction;
                _width = width;
                _near = near;
                _far = far;
                _shape = LightingPreview.StaticShape(width, near, far, direction);
            }
            return _shape with { Origin = new Vector2(topLeft.X, rootY) + _shape.Origin };
        }
    }
}
