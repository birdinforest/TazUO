// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.SkaraHybridLab;

internal enum SkaraHouseView { Inactive, GroundFloor, UpperFloor, Exterior }

// The source model and conversion script live in tools/house-3d.  This class
// only owns its client-side drawing; map movement and stair heights stay native.
internal sealed class SkaraHouseModel : IDisposable
{
    internal const int West = 6906, North = 224, East = 6923, South = 234;
    private readonly LabRenderer _renderer;
    private readonly Dictionary<int, Texture2D> _textures = new();
    private readonly List<VertexBuffer> _buffers = new();
    private readonly Vector4[] _roomLights = new Vector4[6];
    private readonly Vector4[] _activeLights = new Vector4[6];
    private readonly LabLayout _layout;

    private sealed class Manifest
    {
        public Material[] materials { get; set; }
        public Light[] lights { get; set; }
    }

    private sealed class Material
    {
        public int? color { get; set; }
        public int? normal { get; set; }
        public int? orm { get; set; }
        public float[] tint { get; set; }
        public float roughness { get; set; }
    }

    private sealed class Light
    {
        public float x { get; set; }
        public float y { get; set; }
        public float z { get; set; }
    }

    internal SkaraHouseModel(GraphicsDevice device, LabLayout layout, string folder)
    {
        _layout = layout;
        string houseFolder = Path.Combine(folder, "House");
        _renderer = new LabRenderer(device, folder);
        var manifest = JsonSerializer.Deserialize<Manifest>(File.ReadAllText(Path.Combine(houseFolder, "house.json")));
        if (manifest?.materials == null || manifest.lights == null)
            throw new InvalidDataException("Skara house manifest is incomplete.");

        Texture2D Texture(int? index)
        {
            if (index is not int id)
                return null;
            if (!_textures.TryGetValue(id, out var result))
                _textures[id] = result = _renderer.Texture(Path.Combine(houseFolder, "textures", $"{id:000}.png"));
            return result;
        }

        var surfaces = new LabRenderer.Surface[manifest.materials.Length];
        var tints = new Vector3[surfaces.Length];
        for (int i = 0; i < surfaces.Length; i++)
        {
            var material = manifest.materials[i];
            surfaces[i] = new LabRenderer.Surface(Texture(material.color), Texture(material.normal),
                Texture(material.orm), material.normal != null && material.orm != null ? 3 : 0,
                material.roughness);
            var rgb = material.tint;
            tints[i] = rgb?.Length >= 3 ? new Vector3(rgb[0], rgb[1], rgb[2]) : Vector3.One;
        }

        using var mesh = new BinaryReader(File.OpenRead(Path.Combine(houseFolder, "house-mesh.bin")));
        if (new string(mesh.ReadChars(8)) != "SKHOUSE1")
            throw new InvalidDataException("Skara house mesh format is invalid.");
        int count = mesh.ReadInt32();
        if (count is < 1 or > 2000)
            throw new InvalidDataException("Skara house mesh part count is invalid.");
        for (int p = 0; p < count; p++)
        {
            int layer = mesh.ReadByte(), material = mesh.ReadUInt16(), vertexCount = mesh.ReadInt32();
            if (layer > 6 || material >= surfaces.Length || vertexCount is < 3 or > 30000 || vertexCount % 3 != 0)
                throw new InvalidDataException($"Skara house mesh part {p} is invalid.");
            var vertices = new VertexPositionNormalTexture[vertexCount];
            for (int v = 0; v < vertexCount; v++)
                vertices[v] = new VertexPositionNormalTexture(
                    new Vector3(mesh.ReadSingle(), mesh.ReadSingle(), mesh.ReadSingle()),
                    new Vector3(mesh.ReadSingle(), mesh.ReadSingle(), mesh.ReadSingle()),
                    new Vector2(mesh.ReadSingle(), mesh.ReadSingle()));
            var buffer = new VertexBuffer(device, VertexPositionNormalTexture.VertexDeclaration,
                vertexCount, BufferUsage.WriteOnly);
            buffer.SetData(vertices);
            _buffers.Add(buffer);
            _renderer.Opaque.Add(new LabRenderer.DrawPart
            {
                Buffer = buffer, VertexCount = vertexCount,
                Surface = surfaces[material], Layer = layer, Tint = tints[material]
            });
        }
        if (mesh.BaseStream.Position != mesh.BaseStream.Length)
            throw new InvalidDataException("Skara house mesh has trailing data.");
        for (int i = 0; i < Math.Min(_roomLights.Length, manifest.lights.Length); i++)
        {
            var light = manifest.lights[i];
            var local = new Vector3(light.x - _layout.Origin[0],
                (light.z - _layout.Origin[2]) / LabLayout.HeightScale, light.y - _layout.Origin[1]);
            _roomLights[i] = new Vector4(local, 3.1f);
        }
        SetLights(SkaraHouseView.Exterior);
    }

    internal static bool Near(int map, int x, int y, int margin = 0) => map == 0 &&
        x >= West - margin && x <= East + margin && y >= North - margin && y <= South + margin;

    // The boards and stair run occupy the tiles inside the one-tile wall perimeter.
    internal static SkaraHouseView ViewForPlayer(int map, int x, int y, int z) =>
        !Near(map, x, y, -1) || z < 5 || z >= 45 ? SkaraHouseView.Exterior
        : z < 25 ? SkaraHouseView.GroundFloor : SkaraHouseView.UpperFloor;

    internal static bool ShowsSpriteAtZ(SkaraHouseView mode, int z) => mode switch
    {
        SkaraHouseView.GroundFloor => z < 25,
        SkaraHouseView.UpperFloor => z < 45,
        _ => true
    };

    // Server decorations can arrive as Items with the movable flag set. Within
    // this experimental house the 3D model replaces the fixed interior set.
    internal static bool Replaces(GameObject obj) =>
        (obj is Static or Multi || obj is Item { IsCorpse: false } item &&
            !item.ItemData.IsContainer && !item.ItemData.IsDoor) &&
        Near(0, obj.X, obj.Y) && obj.Z >= -5 && obj.Z <= 65;

    internal void DrawOrbitReceivers(Matrix projection, SkaraHouseView mode, Vector3 lamp, Texture2D caster,
        Vector3 feet, Vector3 right, Vector2 size, Vector2 anchor, Vector4 uv, bool scissor)
    {
        _renderer.VisibleMask = Mask(mode);
        _renderer.UseScissor = scissor;
        _renderer.DrawOrbitReceivers(null, projection, mode == SkaraHouseView.Exterior, lamp, caster, feet, right, size, anchor, uv);
        _renderer.UseScissor = false;
    }

    internal void PrepareShadows(LightingPreview lighting, bool shadows, SkaraHouseView mode)
    {
        _renderer.VisibleMask = Mask(mode);
        _renderer.PrepareShadows(null, lighting, shadows, mode == SkaraHouseView.Exterior);
    }

    internal void Draw(Point offset, Matrix worldMatrix, SkaraHouseView mode, bool scissor = false)
    {
        _renderer.VisibleMask = Mask(mode);
        _renderer.UseScissor = scissor;
        SetLights(mode);
        _renderer.DrawWorld(null, _layout, offset, worldMatrix, mode == SkaraHouseView.Exterior);
        _renderer.UseScissor = false;
    }

    internal void DrawRotated(Matrix projection, SkaraHouseView mode, bool scissor = false)
    {
        _renderer.VisibleMask = Mask(mode);
        _renderer.UseScissor = scissor;
        SetLights(mode);
        _renderer.DrawRotated(null, projection, mode == SkaraHouseView.Exterior);
        _renderer.UseScissor = false;
    }

    private void SetLights(SkaraHouseView mode)
    {
        int first = mode == SkaraHouseView.UpperFloor ? 3 : 0;
        int count = mode == SkaraHouseView.Exterior ? 6 : 3;
        for (int i = 0; i < count; i++)
            _activeLights[i] = _roomLights[first + i];
        _renderer.SetRoomLights(_activeLights, count);
    }

    private static int Mask(SkaraHouseView mode) => mode switch
    {
        SkaraHouseView.GroundFloor => (1 << 0) | (1 << 4) | (1 << 6),
        SkaraHouseView.UpperFloor => (1 << 0) | (1 << 1) | (1 << 5) | (1 << 6),
        SkaraHouseView.Exterior => 0x7f,
        _ => 0
    };

    public void Dispose()
    {
        foreach (var buffer in _buffers)
            buffer.Dispose();
        _renderer.Dispose();
    }
}
