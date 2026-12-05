using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text.Json;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game;

/// <summary>
/// Optional, source-registered 2x/4x animation packs. Frames are uploaded only
/// when first encountered; missing or invalid files leave the MUL path intact.
/// </summary>
internal static class HdAnimationFrames
{
    private readonly record struct FrameMeta(string Path, int CenterX, int CenterY, int Width, int Height);

    private static readonly Dictionary<ulong, FrameMeta> _index = new();
    private static readonly Dictionary<ulong, SpriteInfo> _cache = new();
    private static readonly HashSet<ulong> _failed = new();
    private static readonly HashSet<ushort> _worldGraphics = new();
    private static readonly Dictionary<ushort, int> _preferredDensities = new();
    private static readonly HashSet<Texture2D> _filteredTextures = new();
    private static TextureAtlas _atlas;
    private static bool _initialized;
    private static int _standardFrameCount;
    private static long _lastDrawTime;
    private static long _lastDragonDrawTime;
    private static string _dragonVersion;
    private static string _mountedDragonVersion;
    private static long _lastMountedDraw;
    private static int _lastMountedDensity;
    private static int _reportedMountedDensities;
    private static int _mount4xFrames;
    private static bool _reportedDragonDraw;
    private static ushort _lastDrawGraphic;
    private static byte _lastDrawGroup;

    internal static bool Enabled
    {
        get => Configuration.ProfileManager.CurrentProfile is { } profile && (profile.WorldHdAssets || profile.SkaraCompareMaterials);
        set
        {
            if (Configuration.ProfileManager.CurrentProfile is { } profile)
                profile.WorldHdAssets = value;
        }
    }
    internal const ushort MountedDragon = 0x0249;
    internal static int MountedDensity { get; set; } = 2;
    internal static int ActiveMountedDensity =>
        _lastMountedDraw != 0 && Environment.TickCount64 - _lastMountedDraw < 1000 ? _lastMountedDensity : 0;
    internal static bool HasMounted4x
    {
        get { Initialize(); return _mount4xFrames > 0; }
    }
    internal static string MountedDragonVersion
    {
        get { Initialize(); return _mountedDragonVersion ?? "unversioned"; }
    }
    internal static int LoadedFrameCount => _cache.Count;
    internal static string DragonVersion
    {
        get
        {
            Initialize();
            return _dragonVersion ?? "unversioned";
        }
    }
    internal static string DrawStatus => !Enabled ? "drawing off" :
        Environment.TickCount64 - _lastDrawTime < 2000
            ? $"drawing 0x{_lastDrawGraphic:X4} group {_lastDrawGroup}; dragon " +
              (Environment.TickCount64 - _lastDragonDrawTime < 2000 ? "active" : "not recently drawn")
            : "no recent HD draw";

    internal static void RecordDraw(ushort graphic, byte group, byte direction, byte frame)
    {
        _lastDrawGraphic = graphic;
        _lastDrawGroup = group;
        _lastDrawTime = Environment.TickCount64;
        if (graphic is 0x003D or 0x0249)
            _lastDragonDrawTime = _lastDrawTime;
        if (graphic == 0x003D && !_reportedDragonDraw)
        {
            _reportedDragonDraw = true;
            Log.Info($"HD dragon 0x003D {DragonVersion} drawn: group {group}, direction {direction}, frame {frame}");
        }
    }
    internal static int AvailableFrameCount
    {
        get
        {
            Initialize();
            return _standardFrameCount;
        }
    }

    internal static bool WorldEnabled(ushort graphic)
    {
        Initialize();
        return graphic == 0x003D || _worldGraphics.Contains(graphic);
    }

    internal static int PreferredDensity(ushort graphic)
    {
        Initialize();
        return _preferredDensities.TryGetValue(graphic, out int density) ? density : 2;
    }

    internal static void RecordMountedDraw(int density, byte group, byte direction, byte frame)
    {
        _lastMountedDensity = density;
        _lastMountedDraw = Environment.TickCount64;
        int bit = 1 << density;
        if ((_reportedMountedDensities & bit) != 0)
            return;
        _reportedMountedDensities |= bit;
        Log.Info($"Mounted dragon 0x0249 {MountedDragonVersion} drawn at {density}x: group {group}, direction {direction}, frame {frame}");
    }

    private static ulong Key(ushort id, byte action, byte direction, byte frame, int density) =>
        ((ulong)density << 40) | ((ulong)id << 24) | ((ulong)action << 16) | ((ulong)direction << 8) | frame;

    internal static bool TryGet(UltimaBatcher2D batcher, ushort id, byte action, byte direction,
        byte frame, out SpriteInfo sprite, int density = 2)
    {
        sprite = default;
        if (!Enabled || density == 1) return false;
        Initialize();
        ulong key = Key(id, action, direction, frame, density);
        if (!_index.TryGetValue(key, out FrameMeta meta) || _failed.Contains(key)) return false;
        if (_cache.TryGetValue(key, out sprite)) return true;

        try
        {
            using var input = File.OpenRead(meta.Path);
            Texture2D.TextureDataFromStreamEXT(input, out int width, out int height, out byte[] pixels);
            const int atlasSize = 4096;
            if (width != meta.Width || height != meta.Height || width <= 0 || height <= 0 ||
                width > atlasSize - 2 || height > atlasSize - 2 || pixels.Length != width * height * 4)
                throw new InvalidDataException("Unexpected HD frame dimensions");

            // The PNG contains straight RGBA. AlphaBlend and the hue shader
            // both expect premultiplied color when filtering the silhouette.
            int stride = width + 2;
            var packed = new uint[stride * (height + 2)];
            // Duplicate the trimmed image's edge into its atlas gutter so
            // linear samples at the rectangle boundary cannot dim it.
            for (int y = -1; y <= height; y++)
            {
                int row = Math.Clamp(y, 0, height - 1) * width;
                for (int x = -1; x <= width; x++)
                {
                    int source = (row + Math.Clamp(x, 0, width - 1)) * 4;
                    packed[(y + 1) * stride + x + 1] = Color.FromNonPremultiplied(
                        pixels[source], pixels[source + 1], pixels[source + 2], pixels[source + 3]).PackedValue;
                }
            }
            _atlas ??= new TextureAtlas(batcher.GraphicsDevice, atlasSize, atlasSize, SurfaceFormat.Color);
            sprite.Texture = _atlas.AddSprite(packed, stride, height + 2, out Rectangle padded);
            sprite.UV = new Rectangle(padded.X + 1, padded.Y + 1, width, height);
            if (_filteredTextures.Add(sprite.Texture))
                batcher.SetTextureLinearSampling(sprite.Texture, true);
            sprite.Center = new Point(meta.CenterX, meta.CenterY);
            _cache.Add(key, sprite);
            return true;
        }
        catch (Exception ex)
        {
            _failed.Add(key);
            Log.Warn($"HD animation frame {meta.Path}: {ex.Message}");
            return false;
        }
    }

    private static void Initialize()
    {
        if (_initialized) return;
        _initialized = true;
        string directory = Path.Combine(AppContext.BaseDirectory, "Data", "HDAnimations");
        LoadManifest(Path.Combine(directory, "manifest.json"));
        // The GraphID pack is an overlay. Its keys replace older label-based
        // resources without changing the existing character/equipment pack.
        LoadManifest(Path.Combine(directory, "GraphID", "manifest.json"));
        foreach (ulong key in _index.Keys)
        {
            int density = (int)(key >> 40);
            ushort graphic = (ushort)(key >> 24);
            if (density == 2) _standardFrameCount++;
            if (density == 4 && graphic == MountedDragon) _mount4xFrames++;
        }
    }

    private static void LoadManifest(string manifest)
    {
        if (!File.Exists(manifest)) return;
        try
        {
            string directory = Path.GetDirectoryName(manifest);
            var entries = new Dictionary<ulong, FrameMeta>();
            var worldGraphics = new HashSet<ushort>();
            var preferredDensities = new Dictionary<ushort, int>();
            string dragonVersion = null;
            string mountedVersion = null;
            using var json = JsonDocument.Parse(File.ReadAllText(manifest));
            foreach (JsonElement target in json.RootElement.GetProperty("targets").EnumerateArray())
            {
                if (!TryGetRuntimeGraphic(target, out ushort id)) continue;
                int preferredDensity = target.TryGetProperty("preferredDensity", out var preferred)
                    ? preferred.GetInt32() : 2;
                if (preferredDensity is not (2 or 4))
                    throw new InvalidDataException($"Invalid preferred density for 0x{id:X4}");
                preferredDensities[id] = preferredDensity;
                if (target.TryGetProperty("worldEnabled", out var world) &&
                    world.ValueKind == JsonValueKind.True)
                    worldGraphics.Add(id);
                if (target.TryGetProperty("assetVersion", out var version) &&
                    version.ValueKind == JsonValueKind.String)
                {
                    if (id == 0x003D) dragonVersion = version.GetString();
                    if (id == MountedDragon) mountedVersion = version.GetString();
                }
                JsonElement frames = target.GetProperty("frames");
                if (target.TryGetProperty("frameCount", out var count) &&
                    count.GetInt32() != frames.GetArrayLength())
                    throw new InvalidDataException($"Frame count mismatch for 0x{id:X4}");
                foreach (JsonElement frame in frames.EnumerateArray())
                {
                    byte action = frame.GetProperty("group").GetByte();
                    byte direction = frame.GetProperty("direction").GetByte();
                    byte number = frame.GetProperty("frame").GetByte();
                    if (!TryReadFrame(frame, directory, out FrameMeta standard))
                        throw new InvalidDataException($"Invalid 2x frame for 0x{id:X4}");
                    if (!entries.TryAdd(Key(id, action, direction, number, 2), standard))
                        throw new InvalidDataException($"Duplicate frame for 0x{id:X4}");
                    if (frame.TryGetProperty("4x", out var variant))
                    {
                        if (!TryReadFrame(variant, directory, out FrameMeta high))
                            throw new InvalidDataException($"Invalid 4x frame for 0x{id:X4}");
                        if (!entries.TryAdd(Key(id, action, direction, number, 4), high))
                            throw new InvalidDataException($"Duplicate 4x frame for 0x{id:X4}");
                    }
                }
            }
            foreach (var entry in entries) _index[entry.Key] = entry.Value;
            _worldGraphics.UnionWith(worldGraphics);
            foreach (var entry in preferredDensities) _preferredDensities[entry.Key] = entry.Value;
            if (dragonVersion != null) _dragonVersion = dragonVersion;
            if (mountedVersion != null) _mountedDragonVersion = mountedVersion;
        }
        catch (Exception ex)
        {
            Log.Warn($"HD animation manifest {manifest}: {ex.Message}");
        }
    }

    private static bool TryGetRuntimeGraphic(JsonElement target, out ushort graphic)
    {
        graphic = 0;
        if (target.TryGetProperty("runtimeGraphic", out var runtime))
            return TryParseGraphic(runtime.GetString(), out graphic);
        if (target.TryGetProperty("label", out var label))
        {
            // Compatibility with existing packs whose equipment Graphic is
            // the item ID rather than the animation ID passed by MobileView.
            graphic = label.GetString() switch
            {
                "dragon-unmounted" => 0x003D,
                "dragon-mounted" => 0x0249,
                "player-male" => 0x0190,
                "dragon-robe" => 0x01A5,
                "leather-cap" => 0x0230,
                "katana" => 0x0273,
                "scaled-gorget" => 0x0636,
                _ => 0
            };
            if (graphic != 0) return true;
        }
        return target.TryGetProperty("graphic", out var value) &&
               TryParseGraphic(value.GetString(), out graphic);
    }

    private static bool TryParseGraphic(string text, out ushort graphic)
    {
        graphic = 0;
        return text != null && text.StartsWith("0x", StringComparison.OrdinalIgnoreCase) &&
               ushort.TryParse(text.AsSpan(2), NumberStyles.HexNumber,
                   CultureInfo.InvariantCulture, out graphic);
    }

    private static bool TryReadFrame(JsonElement frame, string directory, out FrameMeta meta)
    {
        meta = default;
        string path = frame.GetProperty("file").GetString();
        if (string.IsNullOrEmpty(path) || Path.IsPathRooted(path) ||
            Array.IndexOf(path.Replace('\\', '/').Split('/'), "..") >= 0)
            return false;
        string fullPath = Path.GetFullPath(Path.Combine(directory, path));
        if (!fullPath.StartsWith(Path.GetFullPath(directory) + Path.DirectorySeparatorChar,
                StringComparison.Ordinal)) return false;
        int width = frame.GetProperty("width").GetInt32();
        int height = frame.GetProperty("height").GetInt32();
        if (width <= 0 || height <= 0) return false;
        meta = new FrameMeta(fullPath, frame.GetProperty("centerX").GetInt32(),
            frame.GetProperty("centerY").GetInt32(), width, height);
        return true;
    }
}
