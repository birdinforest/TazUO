// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Game.GameObjects;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.SkaraHybridLab;

internal readonly struct SkaraViewportCamera
{
    private const float Far = 88f;
    private const float Near = .1f;
    private const float PerspectiveDistance = 40f;
    private const float PerspectiveNear = 8f;
    private const float PerspectiveFar = 120f;
    private const float PixelsPerTile = 31.1f;
    private readonly int _width, _height;
    private readonly float _rasterScale;
    private readonly float _orthographicDepthSlope;
    internal Matrix Projection { get; }
    internal bool Perspective { get; }

    // A left/up drag turns the view left/up around the screen-center pivot.
    internal static Vector2 DragAngles(float yaw, float pitch, Point delta) => new(
        MathHelper.WrapAngle(yaw - delta.X * .008f),
        Math.Clamp(pitch + delta.Y * .006f, .43f, 1.24f));

    internal SkaraViewportCamera(Vector3 focus, float yaw, float pitch, int width, int height, float rasterScale,
        bool perspective = false)
    {
        _width = width;
        _height = height;
        _rasterScale = rasterScale;
        _orthographicDepthSlope = -RenderDepth.FarPlane * MathF.Tan(pitch) / ((Far - Near) * PixelsPerTile);
        Perspective = perspective;
        float horizontal = MathF.Cos(pitch);
        var towardsCamera = new Vector3(horizontal * MathF.Sin(yaw), MathF.Sin(pitch), horizontal * MathF.Cos(yaw));
        float scale = PixelsPerTile * rasterScale;
        float distance = perspective ? PerspectiveDistance : 34f;
        // Match the orthographic framing at the orbit pivot in both axes.
        var lens = perspective
            ? Matrix.CreatePerspective(width / scale * (PerspectiveNear / distance),
                height / scale * (PerspectiveNear / distance), PerspectiveNear, PerspectiveFar)
            : Matrix.CreateOrthographic(width / scale, height / scale, Near, Far);
        Projection = Matrix.CreateLookAt(focus + towardsCamera * distance, focus, Vector3.Up) * lens;
    }

    internal Matrix WithPivotScale(Vector3 pivot, float factor)
    {
        if (factor == 1f)
            return Projection;

        // Scale the projected local rider around its feet, preserving its clip depth.
        Vector3 clip = TransformPoint(pivot, Projection);
        return Projection * Matrix.CreateScale(factor, factor, 1f) *
            Matrix.CreateTranslation(clip.X * (1f - factor), clip.Y * (1f - factor), 0f);
    }

    internal Vector3 Project(Vector3 world)
    {
        var p = TransformPoint(world, Projection);
        return new Vector3((p.X + 1) * _width / 2, (1 - p.Y) * _height / 2, (1 - p.Z) * RenderDepth.FarPlane);
    }

    internal (float Scale, float DepthSlope) SpritePlane(Vector3 feet, Vector3 projectedFeet)
    {
        if (!Perspective)
            return (1f, _orthographicDepthSlope);

        var top = Project(feet + Vector3.Up);
        float rise = top.Y - projectedFeet.Y;
        float slope = MathF.Abs(rise) < .01f ? 0f : (top.Z - projectedFeet.Z) * _rasterScale / rise;
        return (PerspectiveDistance / Vector4.Transform(feet, Projection).W, slope);
    }

    internal static Vector3 TransformPoint(Vector3 point, Matrix matrix)
    {
        var transformed = Vector4.Transform(point, matrix);
        return new Vector3(transformed.X, transformed.Y, transformed.Z) / transformed.W;
    }

    internal (Vector3 Start, Vector3 Direction, float Length) Ray(Vector2 pixel)
    {
        var inverse = Matrix.Invert(Projection);
        var clip = new Vector3(2 * pixel.X / _width - 1, 1 - 2 * pixel.Y / _height, 0);
        var near = TransformPoint(clip, inverse);
        var delta = TransformPoint(clip + Vector3.UnitZ, inverse) - near;
        return (near, Vector3.Normalize(delta), delta.Length());
    }
}
