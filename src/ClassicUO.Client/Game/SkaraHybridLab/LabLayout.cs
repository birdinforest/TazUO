// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using System.Text.Json;
using ClassicUO.Game.GameObjects;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.SkaraHybridLab;

internal sealed class LabLayout
{
    internal const float HeightScale = 8;
    internal const float PixelsPerTile = 22;
    internal const float PixelsPerHeight = HeightScale * 4;
    internal static readonly JsonSerializerOptions JsonOptions = new() { IncludeFields = true };

    public int Map;
    public int[] Bounds;
    public int[] ExperimentBounds;
    public int[] Origin;
    public int[] LakeBounds;
    public int LakeZ;
    public LabObject[] Objects;
    internal LabObject Pillar { get; private set; }

    internal static LabLayout Read(string root)
    {
        var layout = JsonSerializer.Deserialize<LabLayout>(File.ReadAllText(Path.Combine(root, "scene.json")), JsonOptions);
        if (layout?.Bounds?.Length != 4 || layout.Origin?.Length != 3 || layout.LakeBounds?.Length != 4 ||
            layout.Objects?.Length is null or 0 || layout.Map != 0 ||
            layout.Bounds[0] >= layout.Bounds[2] || layout.Bounds[1] >= layout.Bounds[3] ||
            layout.Bounds[2] - layout.Bounds[0] > 64 || layout.Bounds[3] - layout.Bounds[1] > 64 ||
            layout.LakeBounds[0] > layout.LakeBounds[2] || layout.LakeBounds[1] > layout.LakeBounds[3] ||
            !layout.Contains(layout.Map, layout.LakeBounds[0], layout.LakeBounds[1]) ||
            !layout.Contains(layout.Map, layout.LakeBounds[2], layout.LakeBounds[3]) ||
            (layout.LakeBounds[2] - layout.LakeBounds[0] + 1) * (layout.LakeBounds[3] - layout.LakeBounds[1] + 1) >
                LabLake.MaxTiles)
            throw new InvalidDataException("Invalid Skara exhibit map bounds, origin or object list.");

        var ids = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
        foreach (LabObject item in layout.Objects)
            if (string.IsNullOrWhiteSpace(item.Id) || !ids.Add(item.Id) || item.Position?.Length != 3 ||
                item.Size?.Length != 3 || Array.Exists(item.Size, value => !(value > 0 && float.IsFinite(value))) ||
                Array.Exists(item.Position, value => !float.IsFinite(value)) || !float.IsFinite(item.Yaw) ||
                (item.Graphic == 0 && string.IsNullOrWhiteSpace(item.Mesh)))
                throw new InvalidDataException($"Invalid Skara lab object '{item.Id}'.");
        layout.ExperimentBounds ??=
        [
            Math.Min(layout.Bounds[0], SkaraHouseModel.West), Math.Min(layout.Bounds[1], SkaraHouseModel.North),
            Math.Max(layout.Bounds[2], SkaraHouseModel.East), Math.Max(layout.Bounds[3], SkaraHouseModel.South)
        ];
        if (layout.ExperimentBounds.Length != 4 ||
            layout.ExperimentBounds[2] - layout.ExperimentBounds[0] > 128 ||
            layout.ExperimentBounds[3] - layout.ExperimentBounds[1] > 128 ||
            !layout.ContainsExperiment(layout.Map, layout.Bounds[0], layout.Bounds[1]) ||
            !layout.ContainsExperiment(layout.Map, layout.Bounds[2], layout.Bounds[3]) ||
            !layout.ContainsExperiment(layout.Map, SkaraHouseModel.West, SkaraHouseModel.North) ||
            !layout.ContainsExperiment(layout.Map, SkaraHouseModel.East, SkaraHouseModel.South))
            throw new InvalidDataException("Invalid Skara experiment bounds.");
        layout.Pillar = Array.Find(layout.Objects, item => item.Id == "pillar" && item.Mesh == "cylinder");
        return layout;
    }

    internal static Vector3 Point(float[] point) => new(point[0], point[1], point[2]);

    internal Vector3 Local(int x, int y, int z) => new(x - Origin[0], (z - Origin[2]) / HeightScale, y - Origin[1]);

    internal bool Contains(int map, int x, int y, int margin = 0) =>
        map == Map && x >= Bounds[0] - margin && y >= Bounds[1] - margin &&
        x <= Bounds[2] + margin && y <= Bounds[3] + margin;

    internal bool ContainsExperiment(int map, int x, int y, int margin = 0) =>
        map == Map && x >= ExperimentBounds[0] - margin && y >= ExperimentBounds[1] - margin &&
        x <= ExperimentBounds[2] + margin && y <= ExperimentBounds[3] + margin;

    // Match the native batcher's pixel coordinates and depth before its camera transform.
    internal Matrix GameProjection(Point offset) => new(
        PixelsPerTile, PixelsPerTile, 1, 0,
        0, -PixelsPerHeight, HeightScale * RenderDepth.ElevationScale, 0,
        -PixelsPerTile, PixelsPerTile, 1, 0,
        (Origin[0] - Origin[1]) * PixelsPerTile - offset.X,
        (Origin[0] + Origin[1]) * PixelsPerTile - Origin[2] * 4 - offset.Y,
        RenderDepth.At(Origin[0] + Origin[1], Origin[2]) + RenderDepth.Surface + .03f, 1);

    // A land diamond reaches half a tile in X and Y on either side of its
    // screen anchor. Its depth diagonal changes by one between center and tips.
    internal static Vector4 TerrainCornerDepths(int x, int y, float top, float right, float left, float bottom)
    {
        int row = x + y;
        return new Vector4(RenderDepth.At(row - 1, top), RenderDepth.At(row, right),
            RenderDepth.At(row, left), RenderDepth.At(row + 1, bottom)) + new Vector4(RenderDepth.Land);
    }

    internal static Vector2 Project(Vector3 point) =>
        new((point.X - point.Z) * PixelsPerTile, (point.X + point.Z) * PixelsPerTile - point.Y * PixelsPerHeight);

    internal static Vector3 OnSpritePlane(Vector3 origin, Vector2 offset, string axis)
    {
        float across = offset.X / PixelsPerTile;
        if (axis == "horizontal")
        {
            float along = offset.Y / PixelsPerTile;
            return origin + new Vector3((along + across) / 2, 0, (along - across) / 2);
        }
        Vector3 lateral = axis switch
        {
            "x" => new Vector3(across, 0, 0),
            "z" => new Vector3(0, 0, -across),
            _ => new Vector3(across * .5f, 0, -across * .5f)
        };
        lateral.Y = (PixelsPerTile * (lateral.X + lateral.Z) - offset.Y) / PixelsPerHeight;
        return origin + lateral;
    }
}

internal sealed class LabObject
{
    public string Id;
    public ushort Graphic;
    public ushort Hue;
    public string Axis;
    public string Mesh;
    public string Material;
    public bool Dynamic;
    public bool Arched;
    public bool Walkable = true;
    public float Yaw;
    public float[] Position;
    public float[] Size;

    internal Vector3 Anchor => LabLayout.Point(Position);
    internal Vector3 Dimensions => LabLayout.Point(Size);
    internal bool Roof => Axis == "roof";
}
