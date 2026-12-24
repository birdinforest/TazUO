using System;
using System.Collections.Generic;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private readonly record struct SurfaceEmitter(Vector3 WorldProjection, float Strength, int Distance);
    // FNA Point hashes by X + Y, collapsing a whole isometric row.
    internal readonly record struct LightCell(int X, int Y)
    {
        public override int GetHashCode() => unchecked(X * 65537 + Y);
    }

    private Dictionary<LightCell, SurfaceEmitter> _surfaceEmitters = new(), _nextSurfaceEmitters = new();
    private int _surfaceMap = -1;
    private bool _surfaceLighting;
    private bool _simpleDistantSurfaces;

    // Use the shader's geometric normal only outside the player's immediate area.
    // Preserve relief around local lights and on water, actors and interactive items.
    private bool UseMaps(GameObject obj, Vector4 local, bool wet, bool hasMaps) =>
        hasMaps && (!_simpleDistantSurfaces || wet || local.W != 0 || _surfacePreviewSun.HasValue ||
            Math.Abs(obj.X - _world.Player.X) <= 12 && Math.Abs(obj.Y - _world.Player.Y) <= 12);
    private Vector4? _surfacePreviewSun;
    private Vector3 _surfacePreviewSkip;

    internal string SetSurfacePreview(string option)
    {
        switch (option)
        {
            case "left":
            case "right":
                var direction = Vector3.Normalize(option == "left"
                    ? new Vector3(.08f, .8f, .59f) : new Vector3(.8f, .08f, .59f));
                _surfacePreviewSun = new Vector4(direction, 1f);
                break;
            case "normal": _surfacePreviewSkip.X = 1 - _surfacePreviewSkip.X; break;
            case "ao": _surfacePreviewSkip.Y = 1 - _surfacePreviewSkip.Y; break;
            case "roughness": _surfacePreviewSkip.Z = 1 - _surfacePreviewSkip.Z; break;
            case "reset":
                _surfacePreviewSun = null;
                _surfacePreviewSkip = Vector3.Zero;
                break;
            default:
                return "Usage: -surfacepreview left|right|normal|ao|roughness|reset";
        }
        return $"Surface preview: {option}. Maps: normal {On(_surfacePreviewSkip.X)}, AO {On(_surfacePreviewSkip.Y)}, roughness {On(_surfacePreviewSkip.Z)}.";

        static string On(float skipped) => skipped == 0 ? "on" : "off";
    }

    private void BeginSurfaceLighting(UltimaBatcher2D batcher)
    {
        _surfaceLighting = (_surfacePreviewSun.HasValue || LightingPreview.OverrideTime || ProfileManager.CurrentProfile.EnhancedWorldRendering ||
            SkaraSample.Hd.Enabled) && !_world.Player.IsDead;
        (_surfaceEmitters, _nextSurfaceEmitters) = (_nextSurfaceEmitters, _surfaceEmitters);
        _nextSurfaceEmitters.Clear();
        if (_surfaceMap != _world.MapIndex || !_surfaceLighting) _surfaceEmitters.Clear();
        _surfaceMap = _world.MapIndex;
        var sun = LightingPreview.OverrideTime
            ? new Vector4(LightingPreview.SunDirection, LightingPreview.TerrainLightStrength)
            : new Vector4(.18f, .60f, .78f, Math.Clamp(_world.Light.IsometricLevel, 0f, 1f) * .58f);
        batcher.SetSurfaceSun(_surfacePreviewSun ?? sun);
        batcher.SetSurfacePreviewSkip(_surfacePreviewSkip);
        var preview = LightingPreview;
        batcher.SetSurfacePreviewMaterial(new Vector3(preview.SpecularStrength, preview.AoStrength, preview.RoughnessStrength),
            preview.OverrideTime && !_surfacePreviewSun.HasValue ? preview.HorizonReflection : Vector4.Zero);
    }

    private void RecordSurfaceEmitter(GameObject obj, GameObject source, int drawX, int drawY, bool brazier)
    {
        if (!_surfaceLighting) return;
        float lift = obj is Mobile ? 36f : source switch
        {
            Static s => Math.Clamp(s.ItemData.Height * 3f, 12f, 46f),
            Multi m => Math.Clamp(m.ItemData.Height * 3f, 12f, 46f),
            Item i => Math.Clamp(i.ItemData.Height * 3f, 12f, 46f),
            _ => 20f
        };
        if (brazier)
        {
            drawX -= 13;
            drawY -= 6;
            lift = 24f;
        }
        else
            drawY -= (int)lift;
        float strength = LightingPreview.OverrideTime ? LightingPreview.LocalLightStrength : 1f;
        var world = new Vector3(drawX + _offset.X, drawY + _offset.Y, obj.Z * 4f + lift);
        for (int dy = -5; dy <= 5; dy++)
        for (int dx = -5; dx <= 5; dx++)
        {
            int distance = dx * dx + dy * dy;
            if (distance > 25) continue;
            var cell = new LightCell(obj.X + dx, obj.Y + dy);
            ref var old = ref System.Runtime.InteropServices.CollectionsMarshal.GetValueRefOrAddDefault(
                _nextSurfaceEmitters, cell, out bool found);
            if (!found || old.Distance > distance ||
                old.Distance == distance && (world.X < old.WorldProjection.X ||
                    world.X == old.WorldProjection.X && world.Y < old.WorldProjection.Y))
                old = new SurfaceEmitter(world, strength, distance);
        }
    }

    private Vector4 SurfaceLocalLight(GameObject obj)
    {
        if (HasSkaraSpriteLight(obj))
            return SkaraSpriteLight(obj);

        if (!_surfaceEmitters.TryGetValue(new LightCell(obj.X, obj.Y), out var light) ||
            Math.Abs(light.WorldProjection.Z - obj.Z * 4) > 100f)
            return Vector4.Zero;
        return new Vector4(light.WorldProjection.X - _offset.X, light.WorldProjection.Y - _offset.Y,
            light.WorldProjection.Z, light.Strength);
    }

    internal SurfaceLighting LandLighting(Land land, SpriteInfo art, bool slope)
    {
        if (!_surfaceLighting && !HasSkaraSpriteLight(land)) return default;
        var local = SurfaceLocalLight(land);
        return new SurfaceLighting(slope ? Vector3.Zero : Vector3.UnitZ, land.TileData.IsWet ? .18f : .82f,
            land.Z * 4f, local, UseMaps(land, local, land.TileData.IsWet, art.HasSurfaceMaps), Terrain: true);
    }

    internal SurfaceLighting SpriteLighting(GameObject obj, ushort graphic, in StaticTiles data, SpriteInfo art, float groundY)
    {
        if (data.IsInternal || !_surfaceLighting && !HasSkaraSpriteLight(obj)) return default;
        var normal = SpriteNormal(obj, graphic, data);

        // Lamps still emit through the legacy colored lightmap; an emitting
        // sprite does not receive the specular boost from its own light.
        var local = data.IsLight && !HasSkaraSpriteLight(obj) ? Vector4.Zero : SurfaceLocalLight(obj);
        bool maps = obj is Static && !data.IsLight && !data.IsDoor
            ? UseMaps(obj, local, data.IsWet, art.HasSurfaceMaps) : art.HasSurfaceMaps;
        return new SurfaceLighting(normal, DefaultRoughness(data), obj.Z * 4f, local, maps,
            GroundY: data.IsWet || data.IsSurface && !data.IsRoof ? float.NaN : groundY);
    }

    private Vector3 SpriteNormal(GameObject obj, ushort graphic, in StaticTiles data)
    {
        var point = new Point(obj.X, obj.Y);
        if (!SkaraSample.Hd.TryGetSurfaceNormal(graphic, point, obj.Z, out var normal))
            normal = data.IsWall ? new(.707107f, .707107f, 0)
                : data.IsRoof || !data.IsSurface && data.Height >= 4 ? new(.36f, .36f, .86f) : Vector3.UnitZ;
        return normal;
    }

    internal static float DefaultRoughness(in StaticTiles data)
    {
        if (data.IsWet) return .18f;
        if (data.IsFoliage) return .90f;
        var name = data.Name;
        if (name != null && (name.Contains("metal", StringComparison.OrdinalIgnoreCase) ||
            name.Contains("plate", StringComparison.OrdinalIgnoreCase) ||
            name.Contains("sword", StringComparison.OrdinalIgnoreCase)))
            return .47f;
        return .78f;
    }

    internal SurfaceLighting ActorLighting(GameObject obj, float groundY, float roughness = .72f)
    {
        if (!_surfaceLighting && !HasSkaraSpriteLight(obj)) return default;
        return new SurfaceLighting(new Vector3(.46f, .46f, .76f), roughness, obj.Z * 4f,
            SurfaceLocalLight(obj), GroundY: groundY);
    }

    internal bool HasRoofAbove(int worldX, int worldY, int worldZ)
    {
        var map = _world?.Map;
        if (map == null) return false;
        for (var tile = map.GetTile(worldX, worldY, false); tile != null; tile = tile.TNext)
        {
            if (tile.Z <= worldZ) continue;
            if (tile is Static s && (s.ItemData.IsRoof || (s.ItemData.IsSurface && tile.Z >= worldZ + 8)) ||
                tile is Item item && (item.ItemData.IsRoof || (item.ItemData.IsSurface && tile.Z >= worldZ + 8)) ||
                tile is Multi multi && (multi.ItemData.IsRoof || (multi.ItemData.IsSurface && tile.Z >= worldZ + 8)))
                return true;
        }
        return false;
    }
}
