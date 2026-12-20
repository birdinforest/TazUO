using System;
using Profiler = ClassicUO.Utility.Profiler;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text.Json;
using System.Runtime.InteropServices;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game;

/// <summary>
/// Optional, source-registered 4x animation frames. Each PNG is uploaded on first use.
/// Missing or invalid files leave the original animation path intact.
/// </summary>
internal static class HdAnimationFrames
{
    private readonly record struct FrameMeta(string Path, int CenterX, int CenterY, int Width, int Height);
    private readonly record struct AtlasRegion(Texture2D Texture, Rectangle UV);

    private const int AtlasSize = 4096;
    private static readonly Dictionary<ulong, FrameMeta> _index = new();
    private static readonly Dictionary<string, AtlasRegion> _images = new(StringComparer.Ordinal);
    private static readonly HashSet<string> _failedImages = new(StringComparer.Ordinal);
    private static readonly HashSet<ulong> _invalidFrames = new();
    private static readonly HashSet<ushort> _worldGraphics = new();
    private static readonly HashSet<Texture2D> _filteredTextures = new();
    private static TextureAtlas _atlas;
    private static bool _initialized;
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
    internal const int Density = 4;
    internal static bool DrawOriginalMounted { get; set; }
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
    internal static int PngDecodeCount { get; private set; }
    internal static int AtlasUploadCount { get; private set; }
    internal static int AtlasPageCount => _atlas?.TexturesCount ?? 0;
    internal static long AtlasUploadedPixels { get; private set; }
    internal static double AtlasOccupancy => AtlasPageCount == 0 ? 0 :
        (double)AtlasUploadedPixels / ((long)AtlasPageCount * AtlasSize * AtlasSize);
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
            return _index.Count;
        }
    }

    internal static bool WorldEnabled(ushort graphic)
    {
        Initialize();
        return graphic == 0x003D || _worldGraphics.Contains(graphic);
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

    private static ulong Key(ushort id, byte action, byte direction, byte frame) =>
        ((ulong)id << 24) | ((ulong)action << 16) | ((ulong)direction << 8) | frame;

    internal static bool TryGet(UltimaBatcher2D batcher, ushort id, byte action, byte direction,
        byte frame, out SpriteInfo sprite)
    {
        sprite = default;
        if (!Enabled) return false;
        using var lookup = Profiler.Measure("AnimGet");
        Initialize();
        ulong key = Key(id, action, direction, frame);
        if (!_index.TryGetValue(key, out FrameMeta meta) || _invalidFrames.Contains(key))
        {
            Profiler.Count("AnimAbsent");
            return false;
        }

        if (_images.TryGetValue(meta.Path, out AtlasRegion region))
            Profiler.Count("AnimHit");
        else
        {
            Profiler.Count("AnimMiss");
            if (_failedImages.Contains(meta.Path) || !TryUploadImage(batcher, key, meta, out region))
                return false;
        }
        if (region.UV.Width != meta.Width || region.UV.Height != meta.Height)
            return RejectFrameDimensions(key, meta);

        sprite = new SpriteInfo
        {
            Texture = region.Texture,
            UV = region.UV,
            Center = new Point(meta.CenterX, meta.CenterY)
        };
        return true;
    }

    private static bool TryUploadImage(UltimaBatcher2D batcher, ulong key, FrameMeta meta, out AtlasRegion region)
    {
        region = default;
        try
        {
            int width, height;
            byte[] pixels;
            using (Profiler.Measure("AnimPng"))
            using (var input = File.OpenRead(meta.Path))
            {
                ++PngDecodeCount;
                Profiler.Count("AnimDecodes");
                Texture2D.TextureDataFromStreamEXT(input, out width, out height, out pixels);
            }
            if (width <= 0 || height <= 0 || width > AtlasSize - 2 || height > AtlasSize - 2 ||
                pixels.Length != width * height * 4)
                throw new InvalidDataException("Invalid HD animation PNG dimensions");
            if (width != meta.Width || height != meta.Height)
                return RejectFrameDimensions(key, meta);

            // The PNG contains straight RGBA. AlphaBlend and the hue shader
            // both expect premultiplied color when filtering the silhouette.
            int stride = width + 2;
            uint[] packed;
            using (Profiler.Measure("AnimPack"))
                packed = HdPixels.PackFrame(MemoryMarshal.Cast<byte, Color>(pixels), width, height);
            Texture2D texture;
            Rectangle padded;
            using (Profiler.Measure("AnimAtlas"))
            {
                _atlas ??= new TextureAtlas(batcher.GraphicsDevice, AtlasSize, AtlasSize, SurfaceFormat.Color);
                texture = _atlas.AddSprite(packed, stride, height + 2, out padded);
            }
            Profiler.Count("AnimUploads");
            ++AtlasUploadCount;
            AtlasUploadedPixels += packed.Length;
            if (_filteredTextures.Add(texture))
                batcher.SetTextureLinearSampling(texture, true);

            region = new AtlasRegion(texture, new Rectangle(padded.X + 1, padded.Y + 1, width, height));
            _images.Add(meta.Path, region);
            return true;
        }
        catch (Exception ex)
        {
            _failedImages.Add(meta.Path);
            Log.Warn($"HD animation frame {meta.Path}: {ex.Message}");
            return false;
        }
    }

    private static bool RejectFrameDimensions(ulong key, FrameMeta meta)
    {
        _invalidFrames.Add(key);
        Log.Warn($"HD animation frame {meta.Path}: expected {meta.Width}x{meta.Height} for frame {key:X}");
        return false;
    }

    private static void Initialize()
    {
        if (_initialized) return;
        _initialized = true;
        string directory = Path.Combine(AppContext.BaseDirectory, "Data", "HDAnimations");
        LoadManifest(Path.Combine(directory, "GraphID", "manifest.json"));
    }

    private static void LoadManifest(string manifest)
    {
        if (!File.Exists(manifest)) return;
        try
        {
            string directory = Path.GetDirectoryName(manifest);
            var entries = new Dictionary<ulong, FrameMeta>();
            var worldGraphics = new HashSet<ushort>();
            string dragonVersion = null;
            string mountedVersion = null;
            using var json = JsonDocument.Parse(File.ReadAllText(manifest));
            foreach (JsonElement target in json.RootElement.GetProperty("targets").EnumerateArray())
            {
                if (!TryGetRuntimeGraphic(target, out ushort id)) continue;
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
                    if (!frame.TryGetProperty("4x", out var variant) ||
                        !TryReadFrame(variant, directory, out FrameMeta high))
                        continue;
                    if (!entries.TryAdd(Key(id, action, direction, number), high))
                        throw new InvalidDataException($"Duplicate 4x frame for 0x{id:X4}");
                }
            }
            foreach (var entry in entries) _index[entry.Key] = entry.Value;
            _worldGraphics.UnionWith(worldGraphics);
            foreach (ulong key in entries.Keys)
                if ((ushort)(key >> 24) == MountedDragon) _mount4xFrames++;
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
        if (frame.ValueKind != JsonValueKind.Object ||
            !frame.TryGetProperty("file", out var file) || file.ValueKind != JsonValueKind.String ||
            !TryReadInt(frame, "width", out int width) ||
            !TryReadInt(frame, "height", out int height) ||
            !TryReadInt(frame, "centerX", out int centerX) ||
            !TryReadInt(frame, "centerY", out int centerY))
            return false;
        string path = file.GetString();
        if (string.IsNullOrEmpty(path) || Path.IsPathRooted(path) ||
            Array.IndexOf(path.Replace('\\', '/').Split('/'), "..") >= 0)
            return false;
        string fullPath = Path.GetFullPath(Path.Combine(directory, path));
        if (!fullPath.StartsWith(Path.GetFullPath(directory) + Path.DirectorySeparatorChar,
                StringComparison.Ordinal)) return false;
        if (width <= 0 || height <= 0) return false;
        meta = new FrameMeta(fullPath, centerX, centerY, width, height);
        return true;
    }

    private static bool TryReadInt(JsonElement frame, string property, out int value)
    {
        value = 0;
        return frame.TryGetProperty(property, out var element) &&
               element.ValueKind == JsonValueKind.Number && element.TryGetInt32(out value);
    }
}
