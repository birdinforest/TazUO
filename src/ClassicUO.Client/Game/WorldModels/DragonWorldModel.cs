// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using ClassicUO.Game.SkaraHybridLab;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.WorldModels;

internal sealed class DragonWorldModel : IDisposable
{
    internal const string AssetFolder = "mob.dragon.normal";

    private readonly record struct Clip(string Name, float Start, float End, float LoopStart, float LoopEnd, bool Loop)
    {
        internal float Time(float age, float frameDuration)
        {
            float time = Start + MathF.Max(0, age);
            if (Loop && time >= LoopEnd)
                time = LoopStart + (time - LoopStart) % (LoopEnd - LoopStart);
            return Math.Min(End, Start + MathF.Floor((time - Start) / frameDuration + .0001f) * frameDuration);
        }
    }

    private static readonly string[] ClipNames =
    [
        "Idle_Breathe_v7", "Walk_v3", "Takeoff_v4_inplace", "Hover_v10_inplace", "Fly_v5_inplace", "Land_v5_inplace",
        "Roar_v10", "Idle_LookAround_v7", "Idle_Stretch_v10", "Idle_WingShake_v7", "Attack_Fire_v6", "Attack_AirFire_v8_inplace"
    ];

    private readonly Matrix[] _placement = new Matrix[8];
    private readonly Clip[] _clips = new Clip[ClipNames.Length];
    private readonly LabRenderer _renderer;
    private readonly DragonGlb _mesh;
    private readonly Vector3 _forward, _left;
    private readonly Matrix _classicUniformMetric;
    private readonly BoundingBox _groundBounds, _airBounds;
    private readonly float _frameDuration;
    private readonly (float Start, float End)[] _fireWindows = new (float, float)[2];
    internal Vector3 FirePosition { get; private set; }
    internal Vector3 FireDirection { get; private set; }
    internal Texture2D GroundShadow { get; }
    internal bool CastsShadow { get; }
    private readonly Point _groundShadowSize, _airShadowSize;

    internal DragonWorldModel(GraphicsDevice device, string folder, string shaderFolder)
    {
        using var manifest = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder, "manifest.json")));
        var info = manifest.RootElement;
        if (info.GetProperty("schemaVersion").GetInt32() != 1 || info.GetProperty("id").GetString() != AssetFolder ||
            info.GetProperty("source").GetProperty("graphic").GetString() != "0x003D")
            throw new InvalidDataException("Unsupported dragon world-model manifest.");

        var file = info.GetProperty("files").GetProperty("model");
        string name = file.GetProperty("path").GetString();
        if (string.IsNullOrWhiteSpace(name) || Path.GetFileName(name) != name || !name.EndsWith(".glb", StringComparison.Ordinal))
            throw new InvalidDataException("Invalid dragon model path.");
        string path = Path.Combine(folder, name);
        long size = new FileInfo(path).Length;
        if (size is <= 0 or > 64 * 1024 * 1024 || size != file.GetProperty("bytes").GetInt64())
            throw new InvalidDataException("Dragon GLB length differs from its manifest.");
        byte[] bytes = File.ReadAllBytes(path);
        if (!Convert.ToHexString(SHA256.HashData(bytes)).Equals(file.GetProperty("sha256").GetString(), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Dragon GLB SHA-256 differs from its manifest.");

        var transform = info.GetProperty("transform");
        var axes = transform.GetProperty("axes").GetProperty("gltf");
        _forward = DragonGlb.Vector(axes.GetProperty("forward"));
        _left = DragonGlb.Vector(axes.GetProperty("left"));
        var anchor = ModelVector(DragonGlb.Vector(transform.GetProperty("footAnchor").GetProperty("uoAnchorPoint")));
        var scale = transform.GetProperty("uoScale");
        var metric = Matrix.CreateScale(
            1f / scale.GetProperty("uoTileEdgeUnitsHorizontalFit").GetSingle(),
            scale.GetProperty("uoZPerUnit").GetSingle() / LabLayout.HeightScale,
            1f / scale.GetProperty("uoTileEdgeUnitsHorizontalFit").GetSingle());
        _classicUniformMetric = Matrix.CreateScale(1f, metric.M11 / metric.M22, 1f);
        var animation = info.GetProperty("animation");
        _frameDuration = 1f / animation.GetProperty("fps").GetSingle();
        float facing = MathF.Atan2(_forward.X, _forward.Z);
        foreach (var direction in animation.GetProperty("directions").GetProperty("map").EnumerateArray())
        {
            int index = direction.GetProperty("uoDirection").GetInt32();
            float yaw = MathHelper.ToRadians(direction.GetProperty("cameraAzimuthDeg").GetSingle() - 45f) - facing;
            _placement[index] = Matrix.CreateTranslation(-anchor) * metric * Matrix.CreateRotationY(yaw);
        }

        var clips = info.GetProperty("animations").EnumerateArray()
            .ToDictionary(clip => clip.GetProperty("name").GetString(), StringComparer.Ordinal);
        for (int i = 0; i < ClipNames.Length; i++)
        {
            string clipName = ClipNames[i];
            var clip = clips[clipName];
            var time = clip.GetProperty("glbTimeRangeSec");
            float start = time[0].GetSingle(), end = time[1].GetSingle();
            var loop = clip.GetProperty("loop");
            bool looping = loop.GetProperty("enabled").GetBoolean();
            float loopStart = start, loopEnd = end;
            if (looping)
            {
                var range = loop.GetProperty("range");
                int firstFrame = clip.GetProperty("frames").GetProperty("start").GetInt32();
                loopStart = start + (range[0].GetInt32() - firstFrame) * _frameDuration;
                loopEnd = start + (range[1].GetInt32() - firstFrame + 1) * _frameDuration;
                if (loopEnd <= loopStart)
                    throw new InvalidDataException("Invalid dragon animation loop.");
            }
            _clips[i] = new Clip(clipName, start, end, loopStart, loopEnd, looping);
        }

        for (int i = 0; i < _fireWindows.Length; i++)
        {
            var fire = clips[ClipNames[10 + i]];
            int firstFrame = fire.GetProperty("frames").GetProperty("start").GetInt32();
            int on = -1, off = -1;
            foreach (var marker in fire.GetProperty("events").EnumerateArray())
            {
                if (marker.GetProperty("name").GetString() == "vfx_fire_on")
                    on = marker.GetProperty("frame").GetInt32();
                else if (marker.GetProperty("name").GetString() == "vfx_fire_off")
                    off = marker.GetProperty("frame").GetInt32();
            }
            if (on < firstFrame || off <= on || off > fire.GetProperty("frames").GetProperty("end").GetInt32())
                throw new InvalidDataException("Dragon fire events are missing or out of order.");
            _fireWindows[i] = ((on - firstFrame) * _frameDuration, (off - firstFrame) * _frameDuration);
        }

        var shadow = info.GetProperty("shadow");
        CastsShadow = shadow.GetProperty("castShadow").GetBoolean();
        var footprints = shadow.GetProperty("footprint");
        float shadowScale = scale.GetProperty("uoScreenPxPerUnitAt1x").GetSingle();
        _groundShadowSize = ReadShadowSize(footprints.GetProperty("stand"), shadowScale);
        _airShadowSize = ReadShadowSize(footprints.GetProperty("fly"), shadowScale);

        var picking = info.GetProperty("picking").GetProperty("recommended3d");
        _groundBounds = ReadBounds(picking.GetProperty("ground"));
        _airBounds = ReadBounds(picking.GetProperty("air"));
        // The authored air pick box contains the baked root altitude.
        _airBounds.Min.Y -= .42f;
        _airBounds.Max.Y -= .42f;

        using var rider = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder, "rider.json")));
        _renderer = new LabRenderer(device, shaderFolder);
        try
        {
            _mesh = new DragonGlb(bytes, _renderer, new HashSet<string>(ClipNames, StringComparer.Ordinal),
                info.GetProperty("model").GetProperty("skeleton").GetProperty("rootBone").GetString(),
                rider.RootElement.GetProperty("bone").GetString(),
                DragonGlb.Vector(rider.RootElement.GetProperty("localPosition")));
            GroundShadow = MakeShadow(device);
        }
        catch
        {
            _renderer.Dispose();
            throw;
        }
    }

    internal Matrix Placement(byte direction, bool classic = false) =>
        classic ? _placement[direction & 7] * _classicUniformMetric : _placement[direction & 7];
    internal Point ShadowSize(bool air) => air ? _airShadowSize : _groundShadowSize;

    private static Point ReadShadowSize(JsonElement footprint, float scale)
    {
        var min = footprint.GetProperty("min");
        var max = footprint.GetProperty("max");
        float forward = max[0].GetSingle() - min[0].GetSingle();
        float left = max[1].GetSingle() - min[1].GetSingle();
        float wide = MathF.Max(forward, left) * scale;
        return new Point((int)MathF.Round(wide * .65f), (int)MathF.Round(wide * .28f));
    }

    internal BoundingBox Bounds(bool air) => air ? _airBounds : _groundBounds;
    internal Vector3 ModelVector(Vector3 position) => _forward * position.X + _left * position.Y + Vector3.Up * position.Z;
    internal bool FireActive(DragonFlightPhase phase, DragonGesture gesture, float age, out float start, out float end)
    {
        (start, end) = _fireWindows[phase == DragonFlightPhase.Hovering ? 1 : 0];
        return gesture == DragonGesture.FirePose &&
            (phase is DragonFlightPhase.Ground or DragonFlightPhase.Hovering) && age >= start && age < end;
    }

    internal Vector3 Draw(Matrix projection, Matrix placement, DragonFlightPhase phase, bool walking, float age,
        LightingPreview lighting, DragonGesture gesture = DragonGesture.None, float gestureAge = 0f)
    {
        int clipIndex = phase switch
        {
            DragonFlightPhase.Ground => walking ? 1 : 0,
            DragonFlightPhase.TakingOff => 2,
            DragonFlightPhase.Flying => 4,
            DragonFlightPhase.Landing => 5,
            _ => 3
        };
        int gestureIndex = gesture switch
        {
            DragonGesture.Roar => 6,
            DragonGesture.LookAround => 7,
            DragonGesture.Stretch => 8,
            DragonGesture.WingShake => 9,
            DragonGesture.FirePose => phase == DragonFlightPhase.Hovering ? 11 : 10,
            _ => -1
        };
        if (gestureIndex >= 0 && (phase == DragonFlightPhase.Hovering || (phase == DragonFlightPhase.Ground && !walking)))
        {
            var action = _clips[gestureIndex];
            if (gestureAge <= action.End - action.Start + _frameDuration)
            {
                clipIndex = gestureIndex;
                age = gestureAge;
            }
        }

        var clip = _clips[clipIndex];
        _mesh.Sample(clip.Name, clip.Time(age, _frameDuration));
        _renderer.DrawMobile(projection, placement, _mesh.Parts, lighting);
        FirePosition = Vector3.Transform(_mesh.FirePosition, placement);
        FireDirection = Vector3.Normalize(Vector3.TransformNormal(_mesh.FireDirection, placement));
        return Vector3.Transform(_mesh.RiderPosition, placement);
    }

    private static BoundingBox ReadBounds(JsonElement json) =>
        new(DragonGlb.Vector(json.GetProperty("min")), DragonGlb.Vector(json.GetProperty("max")));

    private static Texture2D MakeShadow(GraphicsDevice device)
    {
        const int size = 32;
        var colors = new Color[size * size];
        for (int y = 0; y < size; y++)
        for (int x = 0; x < size; x++)
        {
            float dx = (x + .5f - size / 2f) / (size / 2f), dy = (y + .5f - size / 2f) / (size / 2f);
            colors[y * size + x] = new Color(0, 0, 0, (int)(80 * MathF.Max(0, 1 - dx * dx - dy * dy)));
        }
        var texture = new Texture2D(device, size, size);
        texture.SetData(colors);
        return texture;
    }

    public void Dispose()
    {
        GroundShadow.Dispose();
        _renderer.Dispose();
    }
}
