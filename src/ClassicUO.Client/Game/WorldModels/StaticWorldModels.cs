// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.WorldModels;

internal sealed class StaticWorldModels : IDisposable
{
    internal const float DefaultAmbientLight = .60f;

    private sealed record Manifest(int Version, Entry[] Models);
    private sealed record Entry(ushort Graphic, float Yaw, float Scale, PartFiles[] Parts);
    private sealed record PartFiles(string Mesh, string Albedo, float Specular = 0f);
    private sealed record Mesh(VertexBuffer Vertices, IndexBuffer Indices) : IDisposable
    {
        public void Dispose()
        {
            Vertices.Dispose();
            Indices.Dispose();
        }
    }

    private sealed record Part(Mesh Geometry, Texture2D Albedo, float Specular);
    private sealed record Model(Part[] Parts, Matrix Pose);

    private const float Horizontal = 22f / 1.16f;
    private const float Vertical = 4f / .126f;
    private static readonly Matrix ItemProjection = new(
        Horizontal, Horizontal, 1f / 1.16f, 0f,
        0f, -Vertical, .7f / .126f, 0f,
        -Horizontal, Horizontal, 1f / 1.16f, 0f,
        0f, 0f, 0f, 1f);

    // View along the isometric line where projected X and Y are constant.
    // Cancel the translation in Projection so it only supplies BasicEffect's eye position.
    private static readonly Vector3 Eye = Vector3.Normalize(new Vector3(1f, 2f * Horizontal / Vertical, 1f)) * 256f;
    private static readonly Matrix ItemView = Matrix.CreateTranslation(-Eye);
    private static readonly Matrix ProjectionFromView = Matrix.CreateTranslation(Eye) * ItemProjection;
    private static readonly Vector3 SpecularTint = new(1f, .78f, .48f);

    private static readonly string Folder = Path.Combine(AppContext.BaseDirectory, "Data", "WorldModels", "Statics");
    private readonly Dictionary<ushort, Entry> _index = new();
    private readonly Dictionary<ushort, Model> _models = new();
    private readonly Dictionary<PartFiles, Part> _parts = new();
    private readonly Dictionary<string, Mesh> _meshes = new(StringComparer.Ordinal);
    private readonly RasterizerState _rasterizer = new() { CullMode = CullMode.None, ScissorTestEnable = true };
    private bool _indexed;
    private GraphicsDevice _device;
    private BasicEffect _effect;
    private float _ambientLight = DefaultAmbientLight;
    internal bool SpecularEnabled { get; set; } = true;

    internal float AmbientLight
    {
        get => _ambientLight;
        set
        {
            _ambientLight = value;
            if (_effect != null)
                _effect.AmbientLightColor = new Vector3(value);
        }
    }

    internal bool Draw(UltimaBatcher2D batcher, ushort graphic, Vector2 anchor, float depth, Matrix world)
    {
        var device = batcher.GraphicsDevice;
        // FNA resets the backbuffer in place. Only a new device requires reloading these resources.
        if (!ReferenceEquals(_device, device))
        {
            if (_device != null)
                ReleaseDeviceResources();
            _device = device;
        }

        if (!_indexed)
            ReadIndex();

        if (!_models.TryGetValue(graphic, out var model))
        {
            if (!_index.Remove(graphic, out var entry))
                return false;
            try
            {
                var parts = Array.ConvertAll(entry.Parts, part => LoadPart(device, part));
                model = new Model(parts, Matrix.CreateScale(entry.Scale) *
                    Matrix.CreateRotationY(MathHelper.ToRadians(entry.Yaw)));
                _effect ??= CreateEffect(device);
                _models.Add(graphic, model);
            }
            catch (Exception error)
            {
                Log.Warn($"World model 0x{graphic:X4} unavailable: {error.Message}");
                return false;
            }
        }

        batcher.FlushBatch();
        var blend = device.BlendState;
        var stencil = device.DepthStencilState;
        var rasterizer = device.RasterizerState;
        var sampler = device.SamplerStates[0];
        try
        {
            device.BlendState = BlendState.Opaque;
            device.RasterizerState = _rasterizer;
            device.SamplerStates[0] = SamplerState.LinearClamp;
            _effect.World = model.Pose;
            _effect.Projection = ProjectionFromView * Matrix.CreateTranslation(anchor.X, anchor.Y, depth) *
                world * Matrix.CreateOrthographicOffCenter(0f, device.Viewport.Width, device.Viewport.Height,
                    0f, -GameObjects.RenderDepth.FarPlane, 0f);

            foreach (var part in model.Parts)
            {
                _effect.Texture = part.Albedo;
                _effect.PreferPerPixelLighting = part.Specular > 0f;
                _effect.DirectionalLight1.Enabled = part.Specular > 0f;
                _effect.DirectionalLight1.SpecularColor = SpecularEnabled ? SpecularTint * part.Specular : Vector3.Zero;
                _effect.CurrentTechnique.Passes[0].Apply();
                // The batcher and other geometry passes bind their own buffers before drawing.
                var mesh = part.Geometry;
                device.SetVertexBuffer(mesh.Vertices);
                device.Indices = mesh.Indices;
                device.DrawIndexedPrimitives(PrimitiveType.TriangleList, 0, 0, mesh.Vertices.VertexCount, 0,
                    mesh.Indices.IndexCount / 3);
            }
        }
        finally
        {
            device.BlendState = blend;
            device.DepthStencilState = stencil;
            device.RasterizerState = rasterizer;
            device.SamplerStates[0] = sampler;
        }

        return true;
    }

    private BasicEffect CreateEffect(GraphicsDevice device)
    {
        var effect = new BasicEffect(device)
        {
            LightingEnabled = true,
            TextureEnabled = true,
            AmbientLightColor = new Vector3(AmbientLight),
            View = ItemView,
            SpecularColor = Vector3.One,
            SpecularPower = 20f
        };
        effect.DirectionalLight0.Enabled = true;
        effect.DirectionalLight0.Direction = Vector3.Normalize(new Vector3(.4f, -1f, .5f));
        effect.DirectionalLight0.DiffuseColor = new Vector3(.55f);
        effect.DirectionalLight0.SpecularColor = Vector3.Zero;
        // A shallow side light catches the bevel while keeping the original diffuse lighting.
        effect.DirectionalLight1.Direction = Vector3.Normalize(new Vector3(.16f, -.73f, -.66f));
        effect.DirectionalLight1.DiffuseColor = Vector3.Zero;
        return effect;
    }

    private void ReadIndex()
    {
        _indexed = true;
        string filename = Path.Combine(Folder, "manifest.json");
        if (!File.Exists(filename))
            return;
        try
        {
            var manifest = JsonSerializer.Deserialize<Manifest>(File.ReadAllBytes(filename),
                new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
            if (manifest?.Version != 1 || manifest.Models == null)
                throw new InvalidDataException("Unknown static world model manifest.");
            foreach (var entry in manifest.Models)
                if (entry != null && entry.Scale is > 0 and <= 16 && float.IsFinite(entry.Yaw) &&
                    entry.Parts is { Length: > 0 and <= 32 } && Array.TrueForAll(entry.Parts, part =>
                        part != null && part.Specular is >= 0f and <= 1f &&
                        SafeName(part.Mesh, ".bin") && SafeName(part.Albedo, ".png")))
                    _index.TryAdd(entry.Graphic, entry);
        }
        catch (Exception error)
        {
            Log.Warn($"Static world models unavailable: {error.Message}");
        }
    }

    private static bool SafeName(string name, string extension) =>
        !string.IsNullOrEmpty(name) && name == Path.GetFileName(name) &&
        name.EndsWith(extension, StringComparison.OrdinalIgnoreCase);

    private Part LoadPart(GraphicsDevice device, PartFiles files)
    {
        if (_parts.TryGetValue(files, out var cached))
            return cached ?? throw new InvalidDataException($"Model part {files.Mesh} / {files.Albedo} unavailable.");

        // Keep failures cached too, since several graphics may reference the same part.
        _parts.Add(files, null);
        var mesh = LoadMesh(device, files.Mesh);
        using var albedo = File.OpenRead(Path.Combine(Folder, files.Albedo));
        var part = new Part(mesh, Texture2D.FromStream(device, albedo), files.Specular);
        _parts[files] = part;
        return part;
    }

    private Mesh LoadMesh(GraphicsDevice device, string filename)
    {
        if (_meshes.TryGetValue(filename, out var cached))
            return cached ?? throw new InvalidDataException($"Model mesh {filename} unavailable.");

        _meshes.Add(filename, null);
        using var mesh = new BinaryReader(File.OpenRead(Path.Combine(Folder, filename)));
        if (mesh.ReadUInt32() != 0x31545357) // WST1
            throw new InvalidDataException("Unknown static world mesh format.");
        int vertexCount = mesh.ReadInt32(), indexCount = mesh.ReadInt32();
        if (vertexCount is < 3 or > short.MaxValue || indexCount is < 3 or > 196605 || indexCount % 3 != 0 ||
            mesh.BaseStream.Length != 12L + vertexCount * 32L + indexCount * 2L)
            throw new InvalidDataException("Invalid static world mesh size.");

        var vertices = new VertexPositionNormalTexture[vertexCount];
        for (int i = 0; i < vertices.Length; i++)
        {
            var position = new Vector3(mesh.ReadSingle(), mesh.ReadSingle(), mesh.ReadSingle());
            var normal = new Vector3(mesh.ReadSingle(), mesh.ReadSingle(), mesh.ReadSingle());
            var uv = new Vector2(mesh.ReadSingle(), mesh.ReadSingle());
            if (!float.IsFinite(position.LengthSquared() + normal.LengthSquared() + uv.LengthSquared()))
                throw new InvalidDataException("Invalid static world mesh vertex.");
            vertices[i] = new VertexPositionNormalTexture(position, normal, uv);
        }

        var indices = new short[indexCount];
        for (int i = 0; i < indices.Length; i++)
        {
            short index = mesh.ReadInt16();
            if (index < 0 || index >= vertexCount)
                throw new InvalidDataException("Invalid static world mesh index.");
            indices[i] = index;
        }

        var vertexBuffer = new VertexBuffer(device, VertexPositionNormalTexture.VertexDeclaration,
            vertexCount, BufferUsage.WriteOnly);
        IndexBuffer indexBuffer = null;
        try
        {
            indexBuffer = new IndexBuffer(device, IndexElementSize.SixteenBits, indexCount, BufferUsage.WriteOnly);
            vertexBuffer.SetData(vertices);
            indexBuffer.SetData(indices);
            var geometry = new Mesh(vertexBuffer, indexBuffer);
            _meshes[filename] = geometry;
            return geometry;
        }
        catch
        {
            indexBuffer?.Dispose();
            vertexBuffer.Dispose();
            throw;
        }
    }

    private void ReleaseDeviceResources()
    {
        foreach (var part in _parts.Values)
            part?.Albedo.Dispose();
        foreach (var mesh in _meshes.Values)
            mesh?.Dispose();

        _effect?.Dispose();
        _effect = null;
        _parts.Clear();
        _meshes.Clear();
        _models.Clear();
        _index.Clear();
        _indexed = false;
    }

    public void Dispose()
    {
        ReleaseDeviceResources();
        _device = null;
        _rasterizer.Dispose();
    }
}
