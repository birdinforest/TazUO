// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.IO;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.SkaraHybridLab;

// Only the exhibit geometry and rigid bodies live here. The map, mobile,
// camera, and movement remain owned by the active GameScene.
internal sealed class SkaraHybridExhibit : IDisposable
{
    private readonly World _world;
    private readonly LabLayout _layout;
    private readonly Dictionary<ushort, Texture2D> _hues = new();
    private LabPhysics _physics;
    private LabRenderer _renderer;
    private LabLake _lake;
    private float _pending;
    internal int VisualLift { get; private set; }

    internal SkaraHybridExhibit(World world, LabLayout layout)
    {
        _world = world;
        _layout = layout;
    }

    internal void Load(UltimaBatcher2D batcher, string folder, SkaraHdMaterials materials)
    {
        _physics = new LabPhysics(PlayerFeet());
        _renderer = new LabRenderer(batcher.GraphicsDevice, folder);
        var meshes = LabMesh.Load(folder);
        var surfaces = new Dictionary<string, LabRenderer.Surface>(StringComparer.Ordinal);
        foreach (string material in new[] { "stone", "wood", "grass" })
            surfaces[material] = new LabRenderer.Surface(_renderer.Texture(Path.Combine(folder, material + "-color.png")),
                _renderer.Texture(Path.Combine(folder, material + "-normal.png")),
                _renderer.Texture(Path.Combine(folder, material + "-orm.png")), 3);
        LoadTerrain(surfaces["grass"], surfaces["stone"]);
        foreach (LabObject item in _layout.Objects)
        {
            if (item.Mesh != null && item.Material != null && meshes.TryGetValue(item.Mesh, out LabMesh mesh) &&
                surfaces.TryGetValue(item.Material, out var surface))
            {
                AddModel(item, mesh, surface);
                continue;
            }
            if (item.Graphic == 0)
                throw new InvalidDataException($"Required Skara object '{item.Id}' is missing its mesh or material.");
            AddWall(item, materials);
        }
    }

    private void LoadTerrain(LabRenderer.Surface grass, LabRenderer.Surface stone)
    {
        // Read from GameScene's current map and use the same tile-centered diamonds as the native terrain.
        var vertices = new List<Vector3>();
        var grassy = new List<VertexPositionNormalTexture>();
        var rocky = new List<VertexPositionNormalTexture>();
        var textured = new Dictionary<Texture2D, List<VertexPositionNormalTexture>>();
        var wet = new HashSet<Point>();
        const int viewportMargin = 20;
        int[] bounds = { _layout.ExperimentBounds[0] - viewportMargin, _layout.ExperimentBounds[1] - viewportMargin,
            _layout.ExperimentBounds[2] + viewportMargin, _layout.ExperimentBounds[3] + viewportMargin };
        var lakeBounds = _layout.LakeBounds;
        float level = _layout.Local(0, 0, _layout.LakeZ).Y;
        int width = bounds[2] - bounds[0] + 2, height = bounds[3] - bounds[1] + 2;
        var land = new Land[width, height];
        for (int iy = 0; iy < height; iy++)
        for (int ix = 0; ix < width; ix++)
        {
            int x = bounds[0] + ix, z = bounds[1] + iy;
            bool inLake = x >= lakeBounds[0] && x <= lakeBounds[2] && z >= lakeBounds[1] && z <= lakeBounds[3];
            bool isWet = false;
            for (var tile = _world.Map.GetTile(x, z); tile != null; tile = tile.TNext)
            {
                if (tile is Land ground)
                {
                    land[ix, iy] = ground;
                    isWet |= ground.TileData.IsWet;
                }
                else if (inLake && tile is Static water && water.Z == _layout.LakeZ && water.ItemData.IsWet)
                    isWet = true;
                else if (tile is Static house && SkaraHouseModel.Near(_layout.Map, x, z))
                {
                    if (house.Graphic == 0x04AB && (house.Z == 5 || house.Z == 25))
                    {
                        var top = _layout.Local(x, z, house.Z);
                        _physics.AddBox(top - Vector3.Up * .025f, new Vector3(.98f, .05f, .98f),
                            exhibitSurface: true);
                    }
                    else if ((house.Graphic is 0x0752 or 0x0756 or 0x0757) &&
                             house.Z is >= 5 and <= 20)
                    {
                        var top = _layout.Local(x, z, house.Z + 5);
                        _physics.AddBox(top - Vector3.Up * .025f, new Vector3(.98f, .05f, .98f),
                            exhibitSurface: true);
                    }
                }
            }
            if (inLake && isWet)
                wet.Add(new Point(x - _layout.Origin[0], z - _layout.Origin[1]));
        }
        _lake = new LabLake(level, wet);
        _physics.Lake = _lake;

        Vector3 Corner(int ix, int iy)
        {
            var tile = land[ix, iy];
            var point = _layout.Local(bounds[0] + ix, bounds[1] + iy, tile?.Z ?? 0) - new Vector3(.5f, 0, .5f);
            if (tile?.TileData.IsWet == true)
                point.Y = Math.Min(point.Y, level - 1.1f);
            return point;
        }
        for (int iy = 0; iy < height - 1; iy++)
        for (int ix = 0; ix < width - 1; ix++)
        {
            var ground = land[ix, iy];
            if (ground == null)
                continue;
            var a = Corner(ix, iy);
            var b = Corner(ix + 1, iy);
            var c = Corner(ix + 1, iy + 1);
            var d = Corner(ix, iy + 1);
            int worldX = bounds[0] + ix, worldY = bounds[1] + iy;
            if ((_layout.Contains(_layout.Map, worldX, worldY) ||
                 SkaraHouseModel.Near(_layout.Map, worldX, worldY, 2)) &&
                (!ground.TileData.IsImpassable || CoversLakeTile(worldX, worldY)))
            {
                vertices.Add(a); vertices.Add(b); vertices.Add(d);
                vertices.Add(b); vertices.Add(c); vertices.Add(d);
            }

            var tile = ground.TileData;
            if (!tile.IsWet && tile.TexID != 0 && Client.Game.UO.Texmaps.GetTexmap(tile.TexID) is var art && art.Texture != null)
            {
                if (!textured.TryGetValue(art.Texture, out var batch))
                    textured.Add(art.Texture, batch = new List<VertexPositionNormalTexture>());
                var uv = art.UV;
                var topLeft = new Vector2((uv.Left + .5f) / art.Texture.Width, (uv.Top + .5f) / art.Texture.Height);
                var bottomRight = new Vector2((uv.Right - .5f) / art.Texture.Width, (uv.Bottom - .5f) / art.Texture.Height);
                var topRight = new Vector2(bottomRight.X, topLeft.Y);
                var bottomLeft = new Vector2(topLeft.X, bottomRight.Y);
                AddTerrainTriangle(batch, a, b, d, topLeft, topRight, bottomLeft);
                AddTerrainTriangle(batch, b, c, d, topRight, bottomRight, bottomLeft);
                continue;
            }

            var target = Math.Abs(a.Y - c.Y) > .45f || Math.Abs(b.Y - d.Y) > .45f ||
                ground.TileData.Name?.Contains("rock", StringComparison.OrdinalIgnoreCase) == true ? rocky : grassy;
            AddTerrainTriangle(target, a, b, d);
            AddTerrainTriangle(target, b, c, d);
        }
        _physics.AddTerrain(vertices.ToArray(), mapSurface: true);
        AddRotatedTerrain(grassy, grass, wrap: true);
        AddRotatedTerrain(rocky, stone, wrap: true);
        foreach (var (texture, batch) in textured)
            AddRotatedTerrain(batch, new LabRenderer.Surface(texture, Roughness: .82f), wrap: false);

        if (_lake.TileCount > 0)
        {
            _renderer.Opaque.Add(new LabRenderer.DrawPart
            {
                Vertices = _lake.Animate(0), Indices = _lake.Indices,
                Surface = new LabRenderer.Surface(_renderer.CreateWaterTexture(), Roughness: .20f),
                Wrap = true, Water = true
            });
        }
    }

    private static void AddTerrainTriangle(List<VertexPositionNormalTexture> buffer, Vector3 a, Vector3 b, Vector3 c) =>
        AddTerrainTriangle(buffer, a, b, c, new Vector2(a.X, a.Z), new Vector2(b.X, b.Z), new Vector2(c.X, c.Z));

    private static void AddTerrainTriangle(List<VertexPositionNormalTexture> buffer, Vector3 a, Vector3 b, Vector3 c,
        Vector2 uvA, Vector2 uvB, Vector2 uvC)
    {
        var normal = Vector3.Normalize(Vector3.Cross(c - a, b - a));
        buffer.Add(new VertexPositionNormalTexture(a, normal, uvA));
        buffer.Add(new VertexPositionNormalTexture(b, normal, uvB));
        buffer.Add(new VertexPositionNormalTexture(c, normal, uvC));
    }

    private void AddRotatedTerrain(List<VertexPositionNormalTexture> vertices, LabRenderer.Surface surface, bool wrap)
    {
        const int batchSize = 30000;
        for (int start = 0; start < vertices.Count; start += batchSize)
        {
            int count = Math.Min(batchSize, vertices.Count - start);
            var indices = new short[count];
            for (int i = 0; i < count; i++)
                indices[i] = (short)i;
            _renderer.RotatedTerrain.Add(new LabRenderer.DrawPart
            {
                Vertices = vertices.GetRange(start, count).ToArray(), Indices = indices, Surface = surface, Wrap = wrap
            });
        }
    }

    internal bool CoversLakeTile(int x, int y) => _lake.ContainsTile(x - _layout.Origin[0], y - _layout.Origin[1]);

    internal bool IsLakeUnderlay(GameObject obj) =>
        (obj is Land land && land.TileData.IsWet ||
            obj is Static water && water.Z == _layout.LakeZ && water.ItemData.IsWet) &&
        CoversLakeTile(obj.X, obj.Y);

    private Vector3 PlayerFeet()
    {
        var player = _world.Player;
        var position = _layout.Local(player.X, player.Y, player.Z);
        float horizontal = player.Offset.X / (2 * LabLayout.PixelsPerTile);
        float vertical = player.Offset.Y / (2 * LabLayout.PixelsPerTile);
        return position + new Vector3(vertical + horizontal, player.Offset.Z / LabLayout.HeightScale / 4f, vertical - horizontal);
    }

    internal void Update(float delta)
    {
        var feet = PlayerFeet();
        var person = _world.Player;
        float lift = person.IsDead || person.IsFlying || person.Graphic == 0x03DB ? 0 : _physics.ExhibitLift(feet);
        VisualLift = (int)MathF.Round(lift * LabLayout.PixelsPerHeight);
        _pending = Math.Min(_pending + delta, 4 * LabPhysics.StepSeconds);
        while (_pending >= LabPhysics.StepSeconds)
        {
            _physics.FollowWorldPlayer(feet + Vector3.Up * lift);
            _pending -= LabPhysics.StepSeconds;
        }
    }

    internal bool BlocksStep(int fromX, int fromY, int fromZ, int toX, int toY, int toZ) =>
        _physics.BlocksWorldStep(_layout.Local(fromX, fromY, fromZ), _layout.Local(toX, toY, toZ));

    internal Vector3? PickWalkableSurface(Vector2 projected, Point offset, float maxHeight = float.PositiveInfinity)
    {
        var gameProjection = _layout.GameProjection(offset);
        var localPixel = projected - new Vector2(gameProjection.M41, gameProjection.M42);
        var flat = LabLayout.OnSpritePlane(Vector3.Zero, localPixel, "horizontal");
        var towardsCamera = new Vector3(1, 2 * LabLayout.PixelsPerTile / LabLayout.PixelsPerHeight, 1);
        return _physics.FindExhibitSurface(flat + towardsCamera * 6, -Vector3.Normalize(towardsCamera),
            12 * towardsCamera.Length(), maxHeight);
    }

    internal void PrepareShadows(LightingPreview lighting, bool shadows, bool showRoof)
    {
        _lake.Animate(_physics.Seconds);
        _renderer.PrepareShadows(_physics, lighting, shadows, showRoof);
    }

    internal void Draw(Point offset, Matrix worldMatrix, bool showRoof) =>
        _renderer.DrawWorld(_physics, _layout, offset, worldMatrix, showRoof);

    internal void DrawRotated(Matrix projection, bool showRoof, bool scissor = false)
    {
        _renderer.UseScissor = scissor;
        _renderer.DrawRotated(_physics, projection, showRoof);
        _renderer.UseScissor = false;
    }

    internal void DrawOrbitReceivers(Matrix projection, bool showRoof, Vector3 position, Texture2D caster,
        Vector3 feet, Vector3 right, Vector2 size, Vector2 anchor, Vector4 uv) =>
        _renderer.DrawOrbitReceivers(_physics, projection, showRoof, position, caster, feet, right, size, anchor, uv);

    internal void DrawOrbitSpriteShadow(Matrix projection, Vector3 position, Texture2D caster,
        Vector3 feet, Vector3 right, Vector2 size, Vector2 anchor, Vector4 uv) =>
        _renderer.DrawOrbitSpriteShadow(projection, position, caster, feet, right, size, anchor, uv);

    internal Vector3 CameraFocus => PlayerFeet() + new Vector3(0, VisualLift / (float)LabLayout.PixelsPerHeight + .65f, 0);
    internal Vector3 SunDirection => _renderer.SunDirection;

    internal Vector3 SpriteFeet(GameObject obj)
    {
        if (obj == _world.Player)
            return PlayerFeet() + Vector3.Up * (VisualLift / (float)LabLayout.PixelsPerHeight);
        float x = obj.Offset.X / (2 * LabLayout.PixelsPerTile);
        float z = obj.Offset.Y / (2 * LabLayout.PixelsPerTile);
        return _layout.Local(obj.X, obj.Y, obj.Z) + new Vector3(z + x, obj.Offset.Z / LabLayout.PixelsPerHeight, z - x);
    }

    internal Point? PickRotatedGround(Vector3 start, Vector3 direction, float length)
    {
        if (FindVisibleGround(start, direction, length) is not Vector3 hit)
            return null;
        return new Point((int)MathF.Round(hit.X) + _layout.Origin[0], (int)MathF.Round(hit.Z) + _layout.Origin[1]);
    }

    internal Vector3? FindVisibleGround(Vector3 start, Vector3 direction, float length,
        float maxHeight = float.PositiveInfinity)
    {
        var surface = _physics.FindViewportGround(start, direction, length, maxHeight);
        if (surface is not Vector3 hit)
            return null;
        float waterDistance = (_lake.Level - start.Y) / direction.Y;
        if (waterDistance > 0 && waterDistance < Vector3.Distance(start, hit))
        {
            var water = start + direction * waterDistance;
            if (_lake.TryHeight(water.X, water.Z, _physics.Seconds, out _))
                return null;
        }
        return hit;
    }

    public void Dispose()
    {
        _renderer?.Dispose();
        _physics?.Dispose();
    }
    private void AddModel(LabObject item, LabMesh mesh, LabRenderer.Surface surface)
    {
        var v = mesh.Build(item.Dimensions);
        float yaw = MathHelper.ToRadians(item.Yaw);
        var part = new LabRenderer.DrawPart
        {
            Vertices = v, Indices = mesh.Indices, Surface = surface,
            Model = Matrix.CreateRotationY(yaw) * Matrix.CreateTranslation(item.Anchor), Body = item.Dynamic ? item.Id : null
        };
        _renderer.Opaque.Add(part);
        _renderer.Casters.Add(part);
        if (item.Dynamic)
            _physics.AddBarrel(item.Id, item.Anchor, item.Dimensions, yaw);
        else if (item.Mesh == "ramp")
            _physics.AddTerrain(mesh.WalkSurfaceTriangles(v, part.Model), exhibitSurface: true);
        else if (item.Mesh == "cylinder")
            _physics.AddCylinder(item.Anchor, item.Dimensions);
        else
            _physics.AddBox(item.Anchor, item.Dimensions, item.Walkable, exhibitSurface: item.Walkable);
    }

    private void AddWall(LabObject item, SkaraHdMaterials materials)
    {
        var art = Client.Game.UO.Arts.GetArt(item.Graphic);
        if (art.Texture == null)
            throw new InvalidDataException($"Required Skara art 0x{item.Graphic:X4} ({item.Id}) is unavailable.");
        var anchor = item.Anchor;
        float width = art.UV.Width, height = art.UV.Height;
        var hd = item.Hue == 0 ? materials.GetStatic(art, item.Graphic,
            new Point(_layout.Origin[0] + (int)anchor.X, _layout.Origin[1] + (int)anchor.Z),
            _layout.Origin[2] + (int)(anchor.Y * LabLayout.HeightScale)) : art;
        var normals = materials.GetSurfacePage(hd.Texture);
        var tile = Client.Game.UO.FileManager.TileData.StaticData[item.Graphic];
        var surface = new LabRenderer.Surface(hd.Texture, normals, Mode: normals == null ? 0 : 1,
            Hue: Hue(item.Hue), PartialHue: tile.IsPartialHue);

        var v = new VertexPositionNormalTexture[4];
        if (item.Roof)
        {
            var left = anchor - new Vector3(.5f, 0, .5f);
            LabRenderer.QuadVertices(v, left, left + Vector3.UnitX, left + Vector3.UnitX + Vector3.UnitZ,
                left + Vector3.UnitZ, Vector3.Up, hd, diamond: true);
            AddProxy(anchor - Vector3.Up * .035f, item.Dimensions, true);
        }
        else
        {
            var normal = item.Axis == "z" ? Vector3.UnitX : Vector3.UnitZ;
            if (item.Axis == "corner")
            {
                // Each side of the corner retains its source pixels and gets
                // depth from the plane of the wall it belongs to.
                var left = hd;
                left.UV.Width /= 2;
                var right = hd;
                right.UV.X += left.UV.Width;
                right.UV.Width -= left.UV.Width;
                float split = width * left.UV.Width / hd.UV.Width;
                PlaceSprite(v, anchor, left, -width / 2, -height, split, height, "x", Vector3.UnitZ, false);
                var other = new VertexPositionNormalTexture[4];
                PlaceSprite(other, anchor, right, split - width / 2, -height, width - split,
                    height, "z", Vector3.UnitX, false);
                _renderer.Opaque.Add(new LabRenderer.DrawPart { Vertices = other, Indices = LabRenderer.Quad, Surface = surface });
            }
            else
                PlaceSprite(v, anchor, hd, -width / 2, -height, width, height, item.Axis, normal, false);
            var size = item.Dimensions;
            bool alongZ = item.Axis == "z";
            var direction = alongZ ? Vector3.UnitZ : Vector3.UnitX;
            var section = anchor - direction * .5f;
            if (item.Arched)
            {
                // Approximate the carved opening with narrow segments. Keep the
                // shadow and collision geometry together across both arch halves.
                for (int i = 0; i < 8; i++)
                {
                    float x = anchor.X - 1 + (i + .5f) / 8;
                    float radial = Math.Clamp(x / .76f, -1, 1);
                    float bottom = Math.Abs(radial) >= 1 ? 0 : 1.35f + .75f * MathF.Sqrt(1 - radial * radial);
                    AddProxy(new Vector3(x, anchor.Y + (bottom + size.Y) / 2, anchor.Z),
                        new Vector3(1f / 8, size.Y - bottom, size.Z), false);
                }
            }
            else
            {
                AddProxy(section + Vector3.Up * (size.Y / 2),
                    alongZ ? new Vector3(size.Z, size.Y, size.X) : size, false);
                if (item.Axis == "corner")
                    AddProxy(anchor - Vector3.UnitZ * .5f + Vector3.Up * (size.Y / 2),
                        new Vector3(size.Z, size.Y, size.X), false);
            }
        }
        _renderer.Opaque.Add(new LabRenderer.DrawPart { Vertices = v, Indices = LabRenderer.Quad, Surface = surface, Roof = item.Roof });
    }

    private void AddProxy(Vector3 center, Vector3 size, bool roof)
    {
        _physics.AddBox(center, size, walkable: false);
        var lo = center - size / 2;
        var hi = center + size / 2;
        var points = new[] { new Vector3(lo.X,lo.Y,lo.Z), new Vector3(hi.X,lo.Y,lo.Z), new Vector3(hi.X,hi.Y,lo.Z),
            new Vector3(lo.X,hi.Y,lo.Z), new Vector3(lo.X,lo.Y,hi.Z), new Vector3(hi.X,lo.Y,hi.Z),
            new Vector3(hi.X,hi.Y,hi.Z), new Vector3(lo.X,hi.Y,hi.Z) };
        var vertices = Array.ConvertAll(points, p => new VertexPositionNormalTexture(p, Vector3.Up, Vector2.Zero));
        _renderer.Casters.Add(new LabRenderer.DrawPart { Vertices = vertices, Roof = roof,
            Indices = new short[] { 0,1,2,0,2,3, 4,5,6,4,6,7, 0,4,7,0,7,3, 1,5,6,1,6,2, 3,2,6,3,6,7, 0,1,5,0,5,4 } });
    }

    private Texture2D Hue(ushort id)
    {
        id = (ushort)(id & 0x3FFF);
        if (id == 0)
            return null;
        if (!_hues.TryGetValue(id, out var palette))
        {
            palette = _renderer.Palette(index => Client.Game.UO.FileManager.Hues.GetPolygoneColor(index, id));
            _hues.Add(id, palette);
        }
        return palette;
    }

    private static void PlaceSprite(VertexPositionNormalTexture[] vertices, Vector3 anchor, SpriteInfo sprite,
        float x, float y, float width, float height, string axis, Vector3 normal, bool mirror)
    {
        LabRenderer.QuadVertices(vertices, LabLayout.OnSpritePlane(anchor, new Vector2(x,y), axis),
            LabLayout.OnSpritePlane(anchor, new Vector2(x+width,y), axis),
            LabLayout.OnSpritePlane(anchor, new Vector2(x+width,y+height), axis),
            LabLayout.OnSpritePlane(anchor, new Vector2(x,y+height), axis), normal, sprite, mirror);
    }
}
