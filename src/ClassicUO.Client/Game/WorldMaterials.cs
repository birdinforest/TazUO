using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game;

// The map and material classification use original UO units, independently of camera zoom and atlas size.
internal sealed class WorldMaterials : IDisposable
{
    internal const int Grass = 12, Water = 13, Stone = 14, Foliage = 15, MaskedFoliage = 16, Rift = 17, PartialRift = 18, SlopeOffset = 40;
    private readonly Dictionary<(bool Land, int Graphic), (int Kind, float Strength)> _entries = new();
    // Lights are discovered as objects draw. Resolve receiving surfaces against the previous
    // complete frame, so reflections do not depend on whether a lamp sorts before the floor.
    private Dictionary<(int X, int Y), (int PixelX, int PixelY, int Z, int Distance)> _lamps = new(), _collecting = new();
    private Texture2D _windMask;

    private Texture2D _riftRim;
    internal Texture2D SkaraBrazierLight { get; private set; }
    internal bool HasRiftRim => _riftRim != null;
    internal static bool NearSkaraRift(GameObject obj) =>
        obj.World.MapIndex == 0 && Math.Abs(obj.X - 6925) <= 8 && Math.Abs(obj.Y - 222) <= 8 && Math.Abs((int)obj.Z) <= 12;

    internal void RegisterFlame(GameObject source, int px, int py)
    {
        if (_wetness <= 0) return;
        for (int dx = -3; dx <= 3; dx++)
        for (int dy = -3; dy <= 3; dy++)
        {
            int distance = dx * dx + dy * dy;
            var cell = (source.X + dx, source.Y + dy);
            if (distance <= 9 && (!_collecting.TryGetValue(cell, out var old) || distance < old.Distance))
                _collecting[cell] = (px, py, source.Z, distance);
        }
    }
    private bool _loaded;
    private uint _previousTick;
    private float _wetness;
    private int _map = -1;

    internal void BeginFrame(World world, UltimaBatcher2D batcher, Point offset, bool disableWeather)
    {
        if (!_loaded) Load(batcher.GraphicsDevice);
        uint tick = Time.Ticks;
        float dt = Math.Min(1, unchecked(tick - _previousTick) * .001f);
        _previousTick = tick;
        if (_map != world.MapIndex || disableWeather) _wetness = 0;
        (_lamps, _collecting) = (_collecting, _lamps);
        _collecting.Clear();
        if (_map != world.MapIndex || disableWeather) _lamps.Clear();
        _map = world.MapIndex;
        bool raining = !disableWeather && world.Weather?.CurrentWeather == WeatherType.WT_RAIN;
        _wetness = MathHelper.Clamp(_wetness + dt * (raining ? .22f : -.035f), 0, 1);
        batcher.SetWorldMaterialFrame(new Vector4(offset.X, offset.Y, tick * .001f, _wetness));
        if (_riftRim != null) batcher.GraphicsDevice.Textures[5] = _riftRim;
        if (_windMask != null) batcher.GraphicsDevice.Textures[4] = _windMask;
    }

    internal float Strength(GameObject obj, ushort graphic, int mode)
    {
        float strength = _entries.TryGetValue((obj is Land, graphic), out var entry) ? entry.Strength : 1;
        if (mode != Stone || !_lamps.TryGetValue((obj.X, obj.Y), out var lamp) || Math.Abs(lamp.Z - obj.Z) > 12)
            return strength;
        // Integer packing stays below float's exact-integer limit; wrapped coordinates
        // are unique within the 3-tile collection radius.
        int position = (lamp.PixelX & 511) + ((lamp.PixelY & 511) << 9);
        return 64 + position * 32 + (int)Math.Round(strength * 15);
    }

    internal int Resolve(GameObject obj, ushort graphic, string name, bool wet, bool foliage)
    {
        if (!_entries.TryGetValue((obj is Land, graphic), out var entry))
        {
            if (wet && Contains("water")) return Water;
            if (foliage) return Foliage;
            if (obj is Land && Contains("grass")) return Grass;
            if (!Contains("cobblestone") && !Contains("flagstone")) return 0;
        }
        else if (entry.Strength == 0) return 0;
        else if (entry.Kind != Stone) return entry.Kind;

        if (_wetness <= 0) return 0;
        for (var tile = obj.World.Map.GetTile(obj.X, obj.Y, false); tile != null; tile = tile.TNext)
        {
            if (tile.Z <= obj.Z) continue;
            if (tile is Static s && (s.ItemData.IsRoof || s.ItemData.IsSurface) ||
                tile is Item item && (item.ItemData.IsRoof || item.ItemData.IsSurface) ||
                tile is Multi multi && (multi.ItemData.IsRoof || multi.ItemData.IsSurface)) return 0;
        }
        return Stone;

        bool Contains(string term) => name?.Contains(term, StringComparison.OrdinalIgnoreCase) == true;
    }

    private void Load(GraphicsDevice device)
    {
        _loaded = true;
        string directory = Path.Combine(AppContext.BaseDirectory, "Data", "WorldMaterials");
        Texture2D ReadSceneTexture(string name)
        {
            try
            {
                using var stream = File.OpenRead(Path.Combine(directory, name));
                return Texture2D.FromStream(device, stream);
            }
            catch (Exception ex) { Log.Warn($"World material {name}: {ex.Message}"); return null; }
        }
        _riftRim = ReadSceneTexture("skara-rift-rim.png");
        SkaraBrazierLight = ReadSceneTexture("skara-brazier-light.png");
        string file = Path.Combine(directory, "materials.json");
        if (!File.Exists(file)) return;
        try
        {
            using var manifest = JsonDocument.Parse(File.ReadAllBytes(file));
            var root = manifest.RootElement;
            if (root.GetProperty("version").GetInt32() != 1) throw new InvalidDataException("Unsupported version");
            foreach (var row in root.GetProperty("entries").EnumerateArray())
            {
                try
                {
                    ushort graphic = row.GetProperty("graphic").GetUInt16();
                    string category = row.GetProperty("category").GetString();
                    if (category is not ("land" or "static")) throw new InvalidDataException("Unknown category");
                    int kind = row.GetProperty("material").GetString() switch
                    {
                        "foliage" => Foliage, "stone" => Stone, "water" => Water, "grass" => Grass,
                        _ => throw new InvalidDataException("Unknown material")
                    };
                    float strength = Math.Clamp(row.GetProperty("strength").GetSingle(), 0, 2);
                    if (category == "land" && kind == Foliage) throw new InvalidDataException("Foliage requires a sprite");
                    if (kind == Foliage && row.TryGetProperty("useWindMask", out var useMask) && useMask.GetBoolean())
                    {
                        if (_windMask == null)
                        {
                            using var input = File.OpenRead(Path.Combine(directory, "wind-weight.png"));
                            _windMask = Texture2D.FromStream(device, input);
                        }
                        kind = MaskedFoliage;
                    }
                    _entries[(category == "land", graphic)] = (kind, strength);
                }
                catch (Exception ex) { Log.Warn($"World material {row.GetRawText()}: {ex.Message}"); }
            }
        }
        catch (Exception ex) { Log.Warn($"World materials {file}: {ex.Message}"); }
    }

    public void Dispose()
    {
        _windMask?.Dispose();
        _riftRim?.Dispose();
        SkaraBrazierLight?.Dispose();
    }
}
