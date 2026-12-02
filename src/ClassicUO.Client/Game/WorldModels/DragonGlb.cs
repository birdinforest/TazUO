// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using ClassicUO.Game.SkaraHybridLab;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.WorldModels;

// Reader for the embedded, single-skinned-mesh GLB used by the world dragon.
internal sealed class DragonGlb
{
    private readonly byte[] _bytes;
    private readonly int _binary;
    private readonly JsonElement _accessors, _views;
    private readonly Pose[] _bindPose, _pose;
    private readonly int[] _parents, _joints;
    private readonly Matrix[] _inverseBind, _world, _palette;
    private readonly SkinPart[] _parts;
    private readonly int _motion, _riderBone, _fireSocket;
    private readonly Vector3 _riderOffset;
    private readonly Dictionary<string, Channel[]> _clips = new(StringComparer.Ordinal);
    private string _lastClip;
    private float _lastTime;

    internal LabRenderer.DrawPart[] Parts { get; }
    internal Vector3 RiderPosition => Vector3.Transform(_riderOffset, _world[_riderBone]);
    internal Vector3 FirePosition => _world[_fireSocket].Translation;
    internal Vector3 FireDirection => Vector3.Normalize(Vector3.TransformNormal(Vector3.Up, _world[_fireSocket]));

    private record struct Pose(Vector3 Position, Quaternion Rotation, Vector3 Scale)
    {
        internal Matrix Matrix => Matrix.CreateScale(Scale) * Matrix.CreateFromQuaternion(Rotation) *
            Matrix.CreateTranslation(Position);
    }

    private sealed record SkinPart(Vector3[] Positions, Vector3[] Normals, byte[] Joints, float[] Weights,
        LabRenderer.DrawPart Mesh);

    private sealed record Channel(int Node, string Property, float[] Times, float[] Values, bool Step)
    {
        internal void Apply(ref Pose pose, float time)
        {
            int lower = Array.BinarySearch(Times, time);
            if (lower < 0)
                lower = Math.Clamp(~lower - 1, 0, Times.Length - 1);
            int upper = Math.Min(lower + 1, Times.Length - 1);
            float fraction = Step || lower == upper ? 0 :
                Math.Clamp((time - Times[lower]) / (Times[upper] - Times[lower]), 0, 1);
            if (Property == "rotation")
            {
                pose.Rotation = Quaternion.Normalize(Quaternion.Slerp(
                    QuaternionAt(Values, lower * 4), QuaternionAt(Values, upper * 4), fraction));
            }
            else
            {
                var vector = Vector3.Lerp(VectorAt(Values, lower * 3), VectorAt(Values, upper * 3), fraction);
                if (Property == "translation")
                    pose.Position = vector;
                else
                    pose.Scale = vector;
            }
        }
    }

    internal DragonGlb(byte[] bytes, LabRenderer renderer, HashSet<string> clips,
        string motionBone, string riderBone, Vector3 riderOffset)
    {
        _bytes = bytes;
        if (bytes.Length < 28 || UInt(0) != 0x46546C67 || UInt(4) != 2 || UInt(8) != bytes.Length ||
            UInt(16) != 0x4E4F534A)
            throw new InvalidDataException("Invalid dragon GLB header.");

        int jsonSize = checked((int)UInt(12));
        _binary = checked(28 + jsonSize);
        if (UInt(_binary - 4) != 0x004E4942 || UInt(_binary - 8) != bytes.Length - _binary)
            throw new InvalidDataException("Invalid dragon GLB binary chunk.");

        using var document = JsonDocument.Parse(bytes.AsMemory(20, jsonSize));
        var gltf = document.RootElement;
        _accessors = gltf.GetProperty("accessors");
        _views = gltf.GetProperty("bufferViews");
        var nodes = gltf.GetProperty("nodes");
        _bindPose = new Pose[nodes.GetArrayLength()];
        _pose = new Pose[_bindPose.Length];
        _world = new Matrix[_bindPose.Length];
        _parents = Enumerable.Repeat(-1, _bindPose.Length).ToArray();
        _motion = FindNode(nodes, motionBone);
        _riderBone = FindNode(nodes, riderBone);
        _fireSocket = FindNode(nodes, "FireSocket");
        _riderOffset = riderOffset;

        for (int i = 0; i < _bindPose.Length; i++)
        {
            var node = nodes[i];
            _bindPose[i] = new Pose(
                node.TryGetProperty("translation", out var position) ? Vector(position) : Vector3.Zero,
                node.TryGetProperty("rotation", out var rotation) ? QuaternionAt(Floats(rotation), 0) : Quaternion.Identity,
                node.TryGetProperty("scale", out var scale) ? Vector(scale) : Vector3.One);
            if (node.TryGetProperty("children", out var children))
                foreach (var child in children.EnumerateArray())
                {
                    int childIndex = child.GetInt32();
                    if (childIndex >= i || _parents[childIndex] != -1)
                        throw new InvalidDataException("Unexpected dragon skeleton order.");
                    _parents[childIndex] = i;
                }
        }

        var skin = gltf.GetProperty("skins")[0];
        _joints = skin.GetProperty("joints").EnumerateArray().Select(value => value.GetInt32()).ToArray();
        float[] bind = ReadFloats(Index(skin, "inverseBindMatrices"), 16);
        _inverseBind = new Matrix[_joints.Length];
        _palette = new Matrix[_joints.Length];
        for (int i = 0; i < _joints.Length; i++)
        {
            int p = i * 16;
            _inverseBind[i] = new Matrix(bind[p], bind[p+1], bind[p+2], bind[p+3],
                bind[p+4], bind[p+5], bind[p+6], bind[p+7], bind[p+8], bind[p+9], bind[p+10], bind[p+11],
                bind[p+12], bind[p+13], bind[p+14], bind[p+15]);
        }

        foreach (var animation in gltf.GetProperty("animations").EnumerateArray())
        {
            string name = animation.GetProperty("name").GetString();
            if (!clips.Contains(name))
                continue;
            var samplers = animation.GetProperty("samplers");
            _clips.Add(name, animation.GetProperty("channels").EnumerateArray().Select(channel =>
            {
                var sampler = samplers[Index(channel, "sampler")];
                var target = channel.GetProperty("target");
                string property = target.GetProperty("path").GetString();
                string mode = sampler.TryGetProperty("interpolation", out var interpolation)
                    ? interpolation.GetString() : "LINEAR";
                if (mode is not ("LINEAR" or "STEP") || property is not ("rotation" or "translation" or "scale"))
                    throw new InvalidDataException($"Unsupported dragon animation channel: {property}/{mode}.");
                return new Channel(Index(target, "node"), property, ReadFloats(Index(sampler, "input"), 1),
                    ReadFloats(Index(sampler, "output"), property == "rotation" ? 4 : 3), mode == "STEP");
            }).ToArray());
        }

        if (_clips.Count != clips.Count)
            throw new InvalidDataException("The GLB is missing a dragon animation from the runtime manifest.");

        var materials = gltf.GetProperty("materials");
        var textures = new Dictionary<int, Texture2D>();
        Texture2D Texture(JsonElement material, string property)
        {
            if (!material.TryGetProperty(property, out var texture))
                return null;
            int id = Index(texture, "index");
            if (textures.TryGetValue(id, out var value))
                return value;
            var definition = gltf.GetProperty("textures")[id];
            var source = gltf.GetProperty("images")[Index(definition, "source")];
            var view = _views[Index(source, "bufferView")];
            using var stream = new MemoryStream(_bytes, _binary + Offset(view), Index(view, "byteLength"), writable: false);
            textures.Add(id, value = renderer.Texture(stream));
            return value;
        }

        _parts = gltf.GetProperty("meshes")[0].GetProperty("primitives").EnumerateArray().Select(primitive =>
        {
            var attributes = primitive.GetProperty("attributes");
            var positions = ReadVectors(Index(attributes, "POSITION"));
            var normals = ReadVectors(Index(attributes, "NORMAL"));
            var joints = ElementBytes(Index(attributes, "JOINTS_0"), 5121, 4, out _).ToArray();
            float[] weights = ReadFloats(Index(attributes, "WEIGHTS_0"), 4);
            float[] uv = ReadFloats(Index(attributes, "TEXCOORD_0"), 2);
            var triangles = ElementBytes(Index(primitive, "indices"), 5123, 2, out int count);
            var material = materials[Index(primitive, "material")];
            var surface = material.GetProperty("pbrMetallicRoughness");
            var albedo = Texture(surface, "baseColorTexture");
            var normal = Texture(material, "normalTexture");
            var orm = Texture(surface, "metallicRoughnessTexture");
            var mesh = new LabRenderer.DrawPart
            {
                Vertices = new VertexPositionNormalTexture[positions.Length],
                Indices = new short[count],
                Surface = new LabRenderer.Surface(albedo, normal, orm, normal != null && orm != null ? 3 : 0,
                    surface.TryGetProperty("roughnessFactor", out var roughness) ? roughness.GetSingle() : 1f),
                Tint = surface.TryGetProperty("baseColorFactor", out var tint) ? Vector(tint) : Vector3.One,
                Wrap = true
            };
            for (int i = 0; i < count; i++)
                mesh.Indices[i] = BinaryPrimitives.ReadInt16LittleEndian(triangles.Slice(i * 2, 2));
            for (int i = 0; i < positions.Length; i++)
                mesh.Vertices[i].TextureCoordinate = new Vector2(uv[i * 2], uv[i * 2 + 1]);
            return new SkinPart(positions, normals, joints, weights, mesh);
        }).ToArray();
        Parts = _parts.Select(part => part.Mesh).ToArray();
        // Parsed tracks, meshes, and textures own their data. Release the source GLB and JSON.
        _bytes = null;
        _accessors = _views = default;
    }

    internal void Sample(string clip, float time)
    {
        if (clip == _lastClip && time == _lastTime)
            return;
        _lastClip = clip;
        _lastTime = time;
        Array.Copy(_bindPose, _pose, _pose.Length);
        foreach (var channel in _clips[clip])
            channel.Apply(ref _pose[channel.Node], time);

        _pose[_motion].Position = _bindPose[_motion].Position;
        for (int i = _world.Length - 1; i >= 0; i--)
        {
            Matrix local = _pose[i].Matrix;
            _world[i] = _parents[i] < 0 ? local : local * _world[_parents[i]];
        }
        for (int i = 0; i < _palette.Length; i++)
            _palette[i] = _inverseBind[i] * _world[_joints[i]];

        foreach (var part in _parts)
        for (int i = 0; i < part.Positions.Length; i++)
        {
            Vector3 position = Vector3.Zero;
            Vector3 normal = Vector3.Zero;
            int firstInfluence = i * 4;
            for (int influence = firstInfluence; influence < firstInfluence + 4; influence++)
            {
                float weight = part.Weights[influence];
                if (weight == 0)
                    continue;
                Matrix joint = _palette[part.Joints[influence]];
                position += Vector3.Transform(part.Positions[i], joint) * weight;
                normal += Vector3.TransformNormal(part.Normals[i], joint) * weight;
            }
            part.Mesh.Vertices[i].Position = position;
            part.Mesh.Vertices[i].Normal = normal.LengthSquared() > 0 ? Vector3.Normalize(normal) : Vector3.Up;
        }
    }

    private uint UInt(int offset) => BinaryPrimitives.ReadUInt32LittleEndian(_bytes.AsSpan(offset, 4));
    private static int Index(JsonElement json, string property) => json.GetProperty(property).GetInt32();
    private static int Offset(JsonElement json) => json.TryGetProperty("byteOffset", out var offset) ? offset.GetInt32() : 0;
    private static float[] Floats(JsonElement array) => array.EnumerateArray().Select(value => value.GetSingle()).ToArray();
    internal static Vector3 Vector(JsonElement array) => new(array[0].GetSingle(), array[1].GetSingle(), array[2].GetSingle());
    private static Vector3 VectorAt(float[] buffer, int p) => new(buffer[p], buffer[p + 1], buffer[p + 2]);
    private static Quaternion QuaternionAt(float[] buffer, int p) => new(buffer[p], buffer[p + 1], buffer[p + 2], buffer[p + 3]);

    private static int FindNode(JsonElement nodes, string name)
    {
        int index = 0;
        foreach (var node in nodes.EnumerateArray())
        {
            if (node.TryGetProperty("name", out var label) && label.GetString() == name)
                return index;
            index++;
        }
        throw new InvalidDataException($"Dragon skeleton node missing: {name}.");
    }

    private ReadOnlySpan<byte> ElementBytes(int index, int type, int elementSize, out int count)
    {
        var accessor = _accessors[index];
        var view = _views[Index(accessor, "bufferView")];
        if (Index(accessor, "componentType") != type ||
            (view.TryGetProperty("byteStride", out var stride) && stride.GetInt32() != elementSize))
            throw new InvalidDataException("Unsupported dragon GLB accessor encoding.");
        count = Index(accessor, "count");
        return _bytes.AsSpan(_binary + Offset(view) + Offset(accessor), checked(count * elementSize));
    }

    private float[] ReadFloats(int index, int dimensions)
    {
        var data = ElementBytes(index, 5126, dimensions * sizeof(float), out int count);
        var output = new float[count * dimensions];
        for (int i = 0; i < output.Length; i++)
            output[i] = BinaryPrimitives.ReadSingleLittleEndian(data.Slice(i * sizeof(float), sizeof(float)));
        return output;
    }

    private Vector3[] ReadVectors(int index)
    {
        float[] flat = ReadFloats(index, 3);
        var vectors = new Vector3[flat.Length / 3];
        for (int i = 0; i < vectors.Length; i++)
            vectors[i] = VectorAt(flat, i * 3);
        return vectors;
    }
}
