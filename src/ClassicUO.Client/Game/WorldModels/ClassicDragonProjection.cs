// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.SkaraHybridLab;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.WorldModels;

internal static class ClassicDragonProjection
{
    internal const float MaxGroundZoom = 1.30f;
    private static readonly float FullHeightResponse = 1f - MathF.Exp(-DragonFlightState.MaxAltitude / 40f);
    private const float PixelsPerTile = LabLayout.PixelsPerTile;
    private static readonly float FloorRise = PixelsPerTile * MathF.Sin(SkaraCameraGump.DefaultPitch);
    private static readonly float HeightRise = PixelsPerTile * MathF.Sqrt(2) * MathF.Cos(SkaraCameraGump.DefaultPitch);

    // The map anchor and depth remain in Classic coordinates. The dragon's geometry
    // uses perpendicular image axes, each with the same pixels-per-unit.
    internal static Matrix At(Vector2 anchor, float depth, float size) => new(
        PixelsPerTile * size, FloorRise * size, 1, 0,
        0, -HeightRise * size, LabLayout.HeightScale * RenderDepth.ElevationScale, 0,
        -PixelsPerTile * size, FloorRise * size, 1, 0,
        anchor.X, anchor.Y, depth, 1);

    internal static float GroundZoom(float heightAboveTakeoff, float landingProgress = 0)
    {
        float height = Math.Clamp(heightAboveTakeoff, 0f, DragonFlightState.MaxAltitude);
        float response = (1f - MathF.Exp(-height / 40f)) / FullHeightResponse;
        float landing = Math.Clamp(landingProgress, 0f, 1f);
        return 1f + (MaxGroundZoom - 1f) * response * (1f - landing);
    }
}
