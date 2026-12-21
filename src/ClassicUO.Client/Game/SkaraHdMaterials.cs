using System;
using Profiler = ClassicUO.Utility.Profiler;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.Json;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using SDL3;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials : IDisposable
{
    private const int Scale = 4;
    internal const int DefaultAtlasPageSize = 4096;
    private const int SmallAtlasPageSize = 2048;
    private const int LandTilePixels = 44 * Scale;
    private const int Period = 4;
    private const string Folder = "Data/WorldMaterials/SkaraHD";
    private readonly Dictionary<(string, ushort), Tile> _tiles = new();
    private readonly Dictionary<string, Swatch> _materials = new();
    private readonly Dictionary<(string Name, int Pixels, bool Far), Color[]> _landSwatches = new();
    private readonly Dictionary<(string Name, int Width, int Height), Color[]> _pixels = new();
    private readonly Dictionary<SpriteKey, SpriteInfo> _sprites = new();
    private readonly Dictionary<SpriteKey, SpriteInfo> _tintedSprites = new();
    private readonly Dictionary<(ushort Graphic, Point Position), int> _grassBlendCorners = new();
    private readonly HashSet<Texture2D> _tintedTextures = new();
    private TextureAtlas _tintedAtlas;
    private string _tintMaterial;
    private Vector3 _liveTint = Vector3.One;
    private int _roadRelief;
    private long _nextTintUpdate;

    internal static readonly string[] TintMaterials =
        ["road", "grass", "dirt", "stone", "plaster", "wood", "roof", "slate", "thatch", "water", "foliage"];
    internal bool Enabled => _enabled;
    internal bool DrawOriginal { get; set; }
    private readonly HashSet<Texture2D> _textures = new();
    private TextureAtlas _atlas;
    private int _atlasPageSize;
    private UltimaBatcher2D _batcher;
    private Rectangle _bounds;
    private string _directory;
    private string _groundVariant;
    private float _farBlend;

    internal float FarBlend(SpriteInfo sprite) => sprite.HasFarVariant ? _farBlend : 0f;

    internal static float FarBlendAtZoom(float zoom)
    {
        // Zoom is inverse camera scale. Fade by projected tile width,
        // using the same source resolution for near and far textures.
        float progress = Math.Clamp((44f - 44f / zoom) / 20f, 0f, 1f);
        return progress * progress * (3f - 2f * progress);
    }

    internal static readonly string[] AtlasPageSizeLabels = ["2048 × 2048", "4096 × 4096"];

    internal static int AtlasPageSizeIndex(int size) => size == DefaultAtlasPageSize ? 1 : 0;

    internal static int AtlasPageSizeForIndex(int index) => index == 1 ? DefaultAtlasPageSize : SmallAtlasPageSize;

    private bool _halfStatics;

    internal void SetLandZoom(float zoom, bool halfStatics = false)
    {
        _farBlend = FarBlendAtZoom(zoom);
        if (_halfStatics == halfStatics) return;
        _halfStatics = halfStatics;
        CancelStaticRequests();
    }

    private bool _loaded;
    private bool _enabled;
    private bool _global;
    private int _map;

    internal void BeginFrame(World world, Profile profile, UltimaBatcher2D batcher, bool enabled)
        => BeginFrame(world.MapIndex, profile, batcher, enabled);

    internal void BeginFrame(int map, Profile profile, UltimaBatcher2D batcher, bool enabled)
    {
        _frameStart = System.Diagnostics.Stopwatch.GetTimestamp();
        if (enabled && !_loaded) Load();
        _batcher = batcher;
        if (_atlasPageSize == 0)
        {
            // The rotated Skara exhibit also retains page textures and their UVs.
            // Keep the selected size for this world scene so those references stay valid.
            _atlasPageSize = SmallAtlasPageSize;
            if (profile.WorldHdAtlasPageSize == DefaultAtlasPageSize)
            {
                if (SupportsLargeAtlas())
                    _atlasPageSize = DefaultAtlasPageSize;
                else
                    Log.Warn("HD world atlas: 4096 pages are unsupported on this device. Using 2048 pages.");
            }
        }
        bool global = profile.WorldHdAssets || profile.SkaraCompareMaterials;
        if (map != _map || !enabled || global != _global) ResetPrefetch();
        _global = global;
        _map = map;
        _enabled = enabled && _tiles.Count > 0 && (_global || map == 0 && _bounds != Rectangle.Empty);
        if (!_enabled || Environment.TickCount64 < _nextTintUpdate) return;

        var tint = new Vector3(
            Math.Clamp(profile.SkaraTintRed, 0, 150),
            Math.Clamp(profile.SkaraTintGreen, 0, 150),
            Math.Clamp(profile.SkaraTintBlue, 0, 150)) / 100f;
        string material = tint == Vector3.One ? null :
            TintMaterials[Math.Clamp(profile.SkaraTintMaterial, 0, TintMaterials.Length - 1)];
        int relief = Math.Clamp(profile.SkaraRoadRelief, 0, 200);
        if (_tintMaterial == material && _liveTint == tint && _roadRelief == relief) return;

        ResetPrefetch();
        _roadRelief = relief;

        _tintMaterial = material;
        _liveTint = tint;
        _nextTintUpdate = Environment.TickCount64 + 80;
        _landSwatches.Clear();
        _landSurfaceSwatches.Clear();
        ClearTintedAtlas();
    }

    internal SpriteInfo GetLand(SpriteInfo original, Land land, bool slope)
        => GetLand(original, land.Graphic, new Point(land.X, land.Y), land.TileData.TexID, slope);

    internal SpriteInfo GetLand(SpriteInfo original, ushort graphic, Point position, ushort texId, bool slope)
    {
        using var lookup = Profiler.Detailed ? Profiler.Measure("HdLandGet") : default;
        if (Profiler.Detailed) Profiler.Count("HdLandQueries");
        if (original.Texture == null || !TryTile("land", graphic, position, out var tile))
            return original;
        if (tile.Width != 44 || tile.Height != 44 ||
            (slope ? texId != tile.TexId || tile.TexId == 0
                : original.UV.Width != tile.Width || original.UV.Height != tile.Height))
            return original;

        int corners = InSample(position) ? _grassBlendCorners.GetValueOrDefault((graphic, position)) : 0;
        int px = position.X % Period, py = position.Y % Period;
        // Non-transition land repeats every Period tiles. Keep the shared atlas
        // as owner, bypass the filename checks and tuple lookup on warm hits.
        if (corners == 0 && px >= 0 && py >= 0)
        {
            tile.LandPhases ??= new SpriteInfo[2 * Period * Period];
            ref var phase = ref tile.LandPhases[((slope ? Period : 0) + py) * Period + px];
            if (phase.Texture != null)
            {
                if (Profiler.Detailed) Profiler.Count("HdLandHit");
                return phase;
            }
            phase = BuildLand(original, tile, px, py, slope, corners);
            return phase.Texture == null ? original : phase;
        }
        SpriteInfo replacement = BuildLand(original, tile, px, py, slope, corners);
        return replacement.Texture == null ? original : replacement;
    }

    private SpriteInfo BuildLand(SpriteInfo original, Tile tile, int px, int py, bool slope, int corners)
    {
        var key = LandKey(tile, slope, px, py, corners);
        var sprites = key.Tinted ? _tintedSprites : _sprites;
        if (sprites.TryGetValue(key, out var cached))
        {
            if (Profiler.Detailed) Profiler.Count("HdLandHit");
            cached.Center = original.Center;
            return cached;
        }
        Profiler.Count("HdLandMiss");
        return Resolve(original, tile, key);
    }

    private SpriteKey LandKey(Tile tile, bool slope, int px, int py, int corners)
    {
        if (tile.Albedo != null)
            return new(tile.Material, tile.Graphic, slope, corners == 0 ? -1 : px, corners == 0 ? -1 : py,
                LandTilePixels, corners, tile.Material == _tintMaterial || (corners != 0 && _tintMaterial == "grass"));

        bool tinted = _tintMaterial != null && (tile.Material == _tintMaterial ||
            tile.Secondary == _tintMaterial || tile.TransitionSoil == _tintMaterial);
        tinted |= _roadRelief > 0 && (tile.Material == "road" || tile.Secondary == "road");
        return new(tile.Material, tile.Secondary == null ? -1 : tile.Graphic, slope, px, py, LandTilePixels, 0, tinted);
    }

    private Prepared PrepareLand(Tile tile, int px, int py, bool slope, int tilePixels, int corners)
    {
        if (tile.Albedo != null)
            return PrepareAuthoredLand(tile, slope, tilePixels, px, py, corners);

        string maskName = slope ? tile.SlopeTransition : tile.Transition;
        var first = ReadLandSwatch(tile.Material, tilePixels);
        Color[] second = null;
        Color[] mask = null;
        Color[] soil = null;
        if (tile.Secondary != null)
        {
            second = ReadLandSwatch(tile.Secondary, tilePixels);
            mask = Read(maskName, tilePixels, tilePixels);
            if (tile.TransitionSoil != null)
                soil = ReadLandSwatch(tile.TransitionSoil, tilePixels);
        }
        if (first == null || (tile.Secondary != null &&
            (second == null || mask == null || (tile.TransitionSoil != null && soil == null)))) return default;

        var firstFar = ReadLandSwatch(tile.Material, tilePixels, far: true);
        var secondFar = second == null ? null : ReadLandSwatch(tile.Secondary, tilePixels, far: true);
        bool hasFar = firstFar != null || secondFar != null;
        firstFar ??= first;
        secondFar ??= second;

        var pixels = new Color[tilePixels * tilePixels];
        var maps = new Color[pixels.Length];
        var far = hasFar ? new Color[pixels.Length] : null;
        var firstMaps = ReadLandSurfaceSwatch(tile.Material, tilePixels);
        var secondMaps = second == null ? null : ReadLandSurfaceSwatch(tile.Secondary, tilePixels);
        var soilMaps = soil == null ? null : ReadLandSurfaceSwatch(tile.TransitionSoil, tilePixels);
        int swatchSize = tilePixels * Period;
        for (int y = 0; y < tilePixels; y++)
        for (int x = 0; x < tilePixels; x++)
        {
            int u = slope ? x : x + y + 1 - tilePixels / 2;
            int v = slope ? y : y - x + tilePixels / 2;
            if ((uint)u >= tilePixels || (uint)v >= tilePixels) continue;
            int index = (py * tilePixels + v) * swatchSize + px * tilePixels + u;
            int target = y * tilePixels + x;
            pixels[target] = BlendLandPixel(first, second, mask, soil, index, target);
            maps[target] = BlendLandPixel(firstMaps, secondMaps, mask, soilMaps, index, target);
            if (far != null)
                far[target] = BlendLandPixel(firstFar, secondFar, mask, soil, index, target);
        }

        return Pack(pixels, tilePixels, tilePixels, far, maps, flatLand: !slope);
    }

    private Prepared PrepareAuthoredLand(Tile tile, bool slope, int pixels, int px, int py, int corners)
    {
        bool tintBase = tile.Material == _tintMaterial;
        string filename = slope ? tile.SlopeAlbedo : tile.Albedo;
        var near = Read(filename, pixels, pixels);
        if (near == null) return default;
        string farFilename = slope ? tile.FarSlopeAlbedo : tile.FarAlbedo;
        var far = Read(farFilename, pixels, pixels);
        var maps = DeriveLandSurface(near, pixels, slope, MaterialRoughness(tile.Material));
        if (tintBase)
        {
            near = ApplyTint(near, _liveTint, null);
            if (far != null)
                far = ApplyTint(far, _liveTint, null);
        }

        if (corners != 0 && _materials.ContainsKey("grass"))
        {
            string form = slope ? "slope" : "flat";
            string maskPrefix = tile.Material == "dirt" ? "grass-bank-edge" : "grass-edge";
            var mask = Read($"{maskPrefix}-{corners:X}-{form}.png", pixels, pixels);
            var grass = ReadLandSwatch("grass", pixels);
            if (mask != null && grass != null)
            {
                var farGrass = ReadLandSwatch("grass", pixels, far: true);
                if (far != null || farGrass != null)
                    far = BlendAuthoredGrass(far ?? near, farGrass ?? grass, mask, px, py, slope, pixels);
                near = BlendAuthoredGrass(near, grass, mask, px, py, slope, pixels);
                maps = BlendAuthoredGrass(maps, ReadLandSurfaceSwatch("grass", pixels), mask, px, py, slope, pixels,
                    surfaceMaps: true);
            }
        }

        return Pack(near, pixels, pixels, far, maps, flatLand: !slope);
    }

    private static Color[] BlendAuthoredGrass(Color[] albedo, Color[] grass, Color[] mask, int px, int py, bool slope,
        int pixels, bool surfaceMaps = false)
    {
        var result = (Color[])albedo.Clone();
        int swatchSize = pixels * Period;
        for (int y = 0; y < pixels; y++)
        for (int x = 0; x < pixels; x++)
        {
            int target = y * pixels + x;
            if (result[target].A == 0 || mask[target].R == 0) continue;
            int u = slope ? x : x + y + 1 - pixels / 2;
            int v = slope ? y : y - x + pixels / 2;
            if ((uint)u >= pixels || (uint)v >= pixels) continue;
            int source = (py * pixels + v) * swatchSize + px * pixels + u;
            byte alpha = result[target].A;
            result[target] = Color.Lerp(result[target], grass[source], mask[target].R / 255f);
            if (!surfaceMaps) result[target].A = alpha;
        }
        return result;
    }

    private static Color BlendLandPixel(Color[] first, Color[] second, Color[] mask, Color[] soil, int index, int target)
    {
        Color pixel = mask == null ? first[index] : Color.Lerp(first[index], second[index], mask[target].R / 255f);
        return soil == null ? pixel : Color.Lerp(pixel, soil[index], mask[target].G / 255f);
    }

    internal SpriteInfo GetStatic(SpriteInfo original, ushort graphic, Point position, int z = int.MinValue)
    {
        using var lookup = Profiler.Detailed ? Profiler.Measure("HdStaticGet") : default;
        if (Profiler.Detailed) Profiler.Count("HdStaticQueries");
        if (original.Texture == null || !TryTile("static", graphic, position, out var tile) ||
            tile.Width != original.UV.Width || tile.Height != original.UV.Height)
            return original;

        var key = StaticKey(tile, position, z);
        var sprites = key.Tinted ? _tintedSprites : _sprites;
        if (sprites.TryGetValue(key, out var cached))
        {
            if (Profiler.Detailed) Profiler.Count("HdStaticHit");
            cached.Center = original.Center;
            return cached;
        }
        // Keep a resident lower level visible while workers restore native detail.
        if (PrefetchEnabled && !key.Half && sprites.TryGetValue(key with { Half = true }, out cached) &&
            Scenes.GameScene.Instance?.SkaraCameraRotated == false)
        {
            QueueUpgrade(tile, key);
            cached.Center = original.Center;
            return cached;
        }
        Profiler.Count("HdStaticMiss");
        var sprite = Resolve(original, tile, key);
        return sprite.Texture == null ? original : sprite;
    }

    private SpriteKey StaticKey(Tile tile, Point position, int z)
    {
        int variant = InSample(position) ? FindSurfacePlacement(tile, position, z) : -1;
        var key = new SpriteKey(tile.Material, tile.Graphic, false, -1, -1, 0, variant + 1, tile.Material == _tintMaterial);
        // No extra atlas allocation for a graphic already resident at full resolution.
        return _halfStatics && !(key.Tinted ? _tintedSprites : _sprites).ContainsKey(key)
            ? key with { Half = true } : key;
    }

    private Prepared PrepareStatic(Tile tile, int faceVariant, bool tinted, int density)
    {
        int width = tile.Width * Scale, height = tile.Height * Scale;
        var pixels = Read(tile.Albedo, width, height);
        if (pixels == null) return null;
        var far = height <= 1022 && SafeFileName(tile.FarAlbedo) ? Read(tile.FarAlbedo, width, height) : null;
        if (tinted)
        {
            pixels = ApplyTint(pixels, _liveTint, null);
            if (far != null)
                far = ApplyTint(far, _liveTint, null);
        }
        var maps = ReadStaticSurface(tile, faceVariant, width, height);
        _pixels.Remove((tile.Albedo, width, height));
        if (far != null) _pixels.Remove((tile.FarAlbedo, width, height));
        if (density != Scale)
        {
            // Filter the registered source images before constructing their separate gutters.
            if (maps != null) maps = DownsampleStatic(maps, width, height, pixels, far);
            pixels = DownsampleStatic(pixels, width, height);
            if (far != null) far = DownsampleStatic(far, width, height);
            width /= 2;
            height /= 2;
        }
        var image = Pack(pixels, width, height, far, maps);
        if (CacheGeometry && CropGeometry) image.Ink = InkBounds(image.Albedo, width, height, image.Far, density);
        return image;
    }

    private bool TryTile(string kind, ushort graphic, Point point, out Tile tile)
    {
        tile = null;
        return _enabled && !DrawOriginal && (_global || InSample(point)) && _tiles.TryGetValue((kind, graphic), out tile);
    }

    private bool InSample(Point point) => _map == 0 && _bounds.Contains(point);

    internal bool TryGetSurfaceNormal(ushort graphic, Point point, int z, out Vector3 normal)
    {
        normal = Vector3.Zero;
        if (!TryTile("static", graphic, point, out var tile))
            return false;

        float[][] faces = tile.FaceNormals;
        if (InSample(point) && tile.InstanceFaceOverrides != null)
            foreach (var placement in tile.InstanceFaceOverrides)
                if (placement != null && placement.X == point.X && placement.Y == point.Y && placement.Z == z)
                {
                    faces = placement.FaceNormals;
                    break;
                }

        if (faces == null) return false;
        foreach (float[] face in faces)
            if (face is [var x, var y, var height] && float.IsFinite(x) && float.IsFinite(y) && float.IsFinite(height))
                normal += new Vector3(x, y, height);
        if (normal.LengthSquared() < .001f) return false;
        normal.Normalize();
        return true;
    }

    private static Prepared Pack(Color[] pixels, int width, int height, Color[] far, Color[] maps, bool flatLand = false)
    {
        // Pack the two registered images together with independent borders.
        // Their atlas-space vertical offset is exactly height + 2 texels.
        int stride = width + 2;
        int paddedHeight = (height + 2) * (far == null ? 1 : 2);
        var padded = new uint[stride * paddedHeight];
        var edgeSamples = flatLand ? FlatLandEdgeSamples(pixels, width, height) : null;
        for (int row = 0; row < paddedHeight; row++)
        {
            var source = row <= height + 1 ? pixels : far;
            int y = Math.Clamp(row % (height + 2) - 1, 0, height - 1);
            for (int x = -1; x <= width; x++)
            {
                int index = y * width + Math.Clamp(x, 0, width - 1);
                var color = source[edgeSamples == null ? index : edgeSamples[index]];
                padded[row * stride + x + 1] = HdPixels.Premultiply(color);
            }
        }

        return new(width, height, padded, maps == null ? null : PackSurface(width, height, maps, edgeSamples), far != null);
    }

    private SpriteInfo Upload(Prepared image, bool tinted)
    {
        var (width, height, padded, maps, far) = image;
        int stride = width + 2;
        int paddedHeight = padded.Length / stride;
        ref TextureAtlas atlas = ref (tinted ? ref _tintedAtlas : ref _atlas);
        Texture2D texture;
        Rectangle rect;
        using (Profiler.Measure("HdAtlas"))
        {
            atlas ??= new TextureAtlas(_batcher.GraphicsDevice, _atlasPageSize, _atlasPageSize, SurfaceFormat.Color,
                _atlasPageSize == DefaultAtlasPageSize ? CreateAtlasPage : null);
            texture = atlas.AddSprite(padded, stride, paddedHeight, out rect);
        }
        Profiler.Count("HdUploads");
        if ((tinted ? _tintedTextures : _textures).Add(texture)) _batcher.SetTextureLinearSampling(texture, true);
        if (maps != null) UploadSurface(texture, rect, width, height, maps);
        return new SpriteInfo
        {
            Texture = texture,
            UV = new Rectangle(rect.X + 1, rect.Y + 1, width, height),
            HasFarVariant = far,
            HasSurfaceMaps = maps != null
        };
    }

    private static bool SupportsLargeAtlas()
    {
        // FNA does not expose the OpenGL limit through GraphicsAdapter.
        // Other backends report allocation failure when a page is created.
        if (SDL.SDL_GL_GetCurrentContext() == IntPtr.Zero)
            return true;

        const uint maxTextureSize = 0x0D33;
        IntPtr getInteger = SDL.SDL_GL_GetProcAddress("glGetIntegerv");
        if (getInteger == IntPtr.Zero)
            return false;

        Marshal.GetDelegateForFunctionPointer<GetGlInteger>(getInteger)(maxTextureSize, out int size);
        return size >= DefaultAtlasPageSize;
    }

    [UnmanagedFunctionPointer(CallingConvention.Winapi)]
    private delegate void GetGlInteger(uint name, out int value);

    private Texture2D CreateAtlasPage()
    {
        if (_atlasPageSize != DefaultAtlasPageSize)
            return new Texture2D(_batcher.GraphicsDevice, SmallAtlasPageSize, SmallAtlasPageSize);

        Texture2D albedo = null;
        Texture2D surface = null;
        string allocationError = null;
        int renderThread = Environment.CurrentManagedThreadId;
        // Some FNA backends report failed native allocations through the logger
        // and still return a managed Texture2D wrapper.
        FNALoggerEXT.LogError += OnAllocationError;
        try
        {
            albedo = new Texture2D(_batcher.GraphicsDevice, DefaultAtlasPageSize, DefaultAtlasPageSize);
            if (allocationError == null)
                surface = new Texture2D(_batcher.GraphicsDevice, DefaultAtlasPageSize, DefaultAtlasPageSize);
        }
        catch (Exception error) when (error is ArgumentException or InvalidOperationException or
            NotSupportedException or OutOfMemoryException)
        {
            allocationError = error.Message;
        }
        finally
        {
            FNALoggerEXT.LogError -= OnAllocationError;
        }

        if (allocationError == null)
        {
            _reservedSurfacePages.Add(albedo, surface);
            return albedo;
        }

        surface?.Dispose();
        albedo?.Dispose();
        _atlasPageSize = SmallAtlasPageSize;
        Log.Warn($"HD world atlas: unable to allocate 4096 colour and material pages. New pages will be 2048. {allocationError}");
        return new Texture2D(_batcher.GraphicsDevice, SmallAtlasPageSize, SmallAtlasPageSize);

        void OnAllocationError(string message)
        {
            if (Environment.CurrentManagedThreadId == renderThread)
                allocationError = message;
        }
    }

    private static int[] FlatLandEdgeSamples(Color[] pixels, int width, int height)
    {
        // The mesh clips the diamond. Extend edge colors beyond it so linear
        // filtering at a shared vertex never blends with transparent padding.
        var rows = new (int Left, int Right)[height];
        int first = height, last = -1;
        for (int y = 0; y < height; y++)
        {
            int left = 0, right = width - 1;
            while (left < width && pixels[y * width + left].A != 255) left++;
            if (left == width) continue;
            while (pixels[y * width + right].A != 255) right--;
            rows[y] = (left, right);
            first = Math.Min(first, y);
            last = y;
        }
        if (last < 0) return null;

        var samples = new int[pixels.Length];
        for (int y = 0; y < height; y++)
        {
            int row = Math.Clamp(y, first, last);
            var (left, right) = rows[row];
            for (int x = 0; x < width; x++)
                samples[y * width + x] = row * width + Math.Clamp(x, left, right);
        }
        return samples;
    }

    private Color[] ReadLandSwatch(string name, int tilePixels, bool far = false)
    {
        var swatch = _materials[name];
        var key = (name, tilePixels, far);
        if (_landSwatches.TryGetValue(key, out var cached)) return cached;

        int size = tilePixels * Period;
        var albedo = Read(far ? swatch.FarAlbedo : swatch.Albedo, size, size);
        if (albedo == null) return null;

        Vector3 tint = name == _tintMaterial ? _liveTint : Vector3.One;
        if (_groundVariant != null && swatch.Variants != null &&
            swatch.Variants.TryGetValue(_groundVariant, out var variant))
        {
            if (variant?.Length == 3 && Array.TrueForAll(variant, value => float.IsFinite(value) && value is >= 0 and <= 4))
                tint *= new Vector3(variant[0], variant[1], variant[2]);
            else
                Log.Warn($"Skara HD: invalid ground tint for {name}");
        }

        var mask = tint == Vector3.One ? null : Read(swatch.TintMask, size, size);
        var pixels = tint == Vector3.One || (swatch.TintMask != null && mask == null)
            ? albedo : ApplyTint(albedo, tint, mask);
        _landSwatches.Add(key, pixels);
        return pixels;
    }

    private static Color[] ApplyTint(Color[] albedo, Vector3 tint, Color[] mask)
    {
        var tinted = new Color[albedo.Length];
        Span<byte> red = stackalloc byte[256];
        Span<byte> green = stackalloc byte[256];
        Span<byte> blue = stackalloc byte[256];
        for (int i = 0; i < 256; i++)
        {
            red[i] = TintChannel((byte)i, tint.X, 1);
            green[i] = TintChannel((byte)i, tint.Y, 1);
            blue[i] = TintChannel((byte)i, tint.Z, 1);
        }

        for (int i = 0; i < tinted.Length; i++)
        {
            Color pixel = albedo[i];
            byte weight = mask == null ? byte.MaxValue : mask[i].R;
            if (weight == byte.MaxValue)
                tinted[i] = new Color(red[pixel.R], green[pixel.G], blue[pixel.B], pixel.A);
            else if (weight == 0 || pixel.A == 0)
                tinted[i] = pixel;
            else
                tinted[i] = new Color(TintChannel(pixel.R, tint.X, weight / 255f),
                    TintChannel(pixel.G, tint.Y, weight / 255f),
                    TintChannel(pixel.B, tint.Z, weight / 255f), pixel.A);
        }

        return tinted;
    }

    private static byte TintChannel(byte channel, float tint, float weight)
    {
        float srgb = channel / 255f;
        float linear = srgb <= .04045f ? srgb / 12.92f : MathF.Pow((srgb + .055f) / 1.055f, 2.4f);
        linear = Math.Clamp(linear * MathHelper.Lerp(1, tint, weight), 0, 1);
        srgb = linear <= .0031308f ? 12.92f * linear : 1.055f * MathF.Pow(linear, 1f / 2.4f) - .055f;
        return (byte)MathF.Round(srgb * 255f);
    }

    private Color[] Read(string fileName, int width, int height)
    {
        if (_activeRequest is { Cancelled: true }) throw new OperationCanceledException();
        if (!SafeFileName(fileName)) return null;
        var key = (fileName, width, height);
        if (_pixels.TryGetValue(key, out var pixels))
        {
            if (pixels == null) _readFailed = true;
            return pixels;
        }
        string path = Path.Combine(_directory, fileName);
        try
        {
            Profiler.Count("HdDecodes");
            // Same FNA decoder as Texture2D.FromStream. Keep RGBA on the CPU
            // until the padded atlas upload instead of forcing a GPU readback.
            using var decode = Profiler.Measure("HdPng");
            using var input = File.OpenRead(path);
            Texture2D.TextureDataFromStreamEXT(input, out int w, out int h, out byte[] rgba);
            if (w != width || h != height || rgba.Length != checked(width * height * 4))
                throw new InvalidDataException($"Expected {width}x{height} RGBA");
            pixels = MemoryMarshal.Cast<byte, Color>(rgba).ToArray();
        }
        catch (Exception ex)
        {
            _readFailed = true;
            pixels = null;
            Log.Warn($"Skara HD texture {path}: {ex.Message}");
        }
        _pixels.Add(key, pixels);
        return pixels;
    }

    private static bool SafeFileName(string name) =>
        !string.IsNullOrEmpty(name) && Path.GetFileName(name) == name && name.EndsWith(".png", StringComparison.OrdinalIgnoreCase);

    private void Load()
    {
        _loaded = true;
        _directory = Path.Combine(AppContext.BaseDirectory, Folder);
#if DEBUG
        string root = CUOEnviroment.ExecutablePath;
        string source = Path.Combine(root, Folder);
        if (File.Exists(Path.Combine(root, "ClassicUO.Client.csproj")) &&
            File.Exists(Path.Combine(source, "manifest.json")))
            _directory = source;
#endif
        string path = Path.Combine(_directory, "manifest.json");
        try
        {
            using var input = File.OpenRead(path);
            var manifest = JsonSerializer.Deserialize<Manifest>(input, new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
            if (manifest?.Version != 1 || manifest.Map != 0 || manifest.Period != Period ||
                manifest.Bounds?.Length != 4 || manifest.Materials == null || manifest.Tiles == null)
                throw new InvalidDataException("Unsupported Skara HD manifest");

            _groundVariant = manifest.GroundVariant;
            foreach (var (key, material) in manifest.Materials)
                if (material != null && SafeFileName(material.Albedo)) _materials.Add(key, material);
            foreach (var tile in manifest.Tiles)
            {
                bool valid = tile != null && tile.Scale == Scale && tile.Width is > 0 and <= 500 &&
                    tile.Height is > 0 and <= 500 && tile.Anchor?.Length == 2 && tile.Material != null &&
                    _materials.ContainsKey(tile.Material);
                if (valid)
                    valid = tile.Kind switch
                    {
                        "land" => tile.Width == 44 && tile.Height == 44 && tile.Anchor[0] == 0 &&
                            tile.Anchor[1] == 0 && (tile.Albedo == null || SafeFileName(tile.Albedo)) &&
                            (tile.SlopeAlbedo == null || SafeFileName(tile.SlopeAlbedo)) && (tile.Secondary == null ||
                                _materials.ContainsKey(tile.Secondary) && SafeFileName(tile.Transition) &&
                                (tile.TransitionSoil == null || _materials.ContainsKey(tile.TransitionSoil))),
                        "static" => SafeFileName(tile.Albedo) && tile.Anchor[0] == 22 - tile.Width / 2 &&
                            tile.Anchor[1] == 44 - tile.Height,
                        _ => false
                    };
                if (!valid || !_tiles.TryAdd((tile.Kind, tile.Graphic), tile))
                {
                    Log.Warn($"Skara HD manifest: invalid or duplicate tile {tile?.Graphic}");
                    continue;
                }

                if (tile.Kind == "land" && tile.Albedo != null && tile.GrassBlendAt != null)
                    foreach (var placement in tile.GrassBlendAt)
                        if (placement != null && placement.Corners is > 0 and <= 15)
                            _grassBlendCorners.TryAdd((tile.Graphic, new Point(placement.X, placement.Y)), placement.Corners);
            }

            var b = manifest.Bounds;
            if (b[0] < 0 || b[1] < 0 || b[2] > ushort.MaxValue || b[3] > ushort.MaxValue ||
                b[0] > b[2] || b[1] > b[3])
                throw new InvalidDataException("Invalid demo bounds");
            _bounds = new Rectangle(b[0], b[1], b[2] - b[0] + 1, b[3] - b[1] + 1);
            Log.Trace($"Skara HD loaded {_tiles.Count} tile definitions from {path}");
        }
        catch (Exception ex)
        {
            Log.Warn($"Skara HD manifest {path}: {ex.Message}");
            _bounds = Rectangle.Empty;
        }

        LoadWorldStatics();
    }

    private void LoadWorldStatics()
    {
        var path = Path.Combine(_directory, "world-statics.json");
        if (!File.Exists(path))
            return;
        try
        {
            var manifest = JsonSerializer.Deserialize<Manifest>(File.ReadAllBytes(path),
                new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
            if (manifest?.Version != 1 || manifest.Tiles == null)
                throw new InvalidDataException("Unsupported world statics manifest.");

            foreach (var tile in manifest.Tiles)
            {
                if (tile is not { Kind: "static", Scale: Scale, Width: > 0 and <= 500, Height: > 0 and <= 500 } ||
                    tile.Anchor is not [var x, var y] || x != 22 - tile.Width / 2 || y != 44 - tile.Height ||
                    string.IsNullOrWhiteSpace(tile.Material) || !SafeFileName(tile.Albedo))
                    continue;

                _tiles[("static", tile.Graphic)] = tile;
            }
        }
        catch (Exception error)
        {
            Log.Warn($"HD world statics unavailable: {error.Message}");
        }
    }

    private void ClearTintedAtlas()
    {
        foreach (var texture in _tintedTextures) ReleaseAtlasPage(texture);
        _tintedTextures.Clear();
        _tintedAtlas?.Dispose();
        _tintedAtlas = null;
        InvalidateTintedGeometry();
        _landCommands = null;
        _tintedSprites.Clear();
        foreach (var tile in _tiles.Values)
            tile.LandPhases = null;
    }

    public void Dispose()
    {
        ResetPrefetch();
        ClearTintedAtlas();
        foreach (var texture in _textures) ReleaseAtlasPage(texture);
        _textures.Clear();
        _atlas?.Dispose();
        _geometry.Clear();
        _sprites.Clear();
        _pixels.Clear();
        _landSwatches.Clear();
        _landSurfaceSwatches.Clear();
    }

    private sealed class Manifest
    {
        public int Version { get; set; }
        public int Map { get; set; }
        public int Period { get; set; }
        public string GroundVariant { get; set; }
        public int[] Bounds { get; set; }
        public Dictionary<string, Swatch> Materials { get; set; }
        public Tile[] Tiles { get; set; }
    }

    private sealed class Swatch
    {
        public string Albedo { get; set; }
        public string FarAlbedo { get; set; }
        public string Normal { get; set; }
        public string Roughness { get; set; }
        public string Occlusion { get; set; }
        public string TintMask { get; set; }
        public Dictionary<string, float[]> Variants { get; set; }
    }

    private sealed class Tile
    {
        internal SpriteInfo[] LandPhases;
        public string Kind { get; set; }
        public ushort Graphic { get; set; }
        public string Material { get; set; }
        public string Secondary { get; set; }
        public string TransitionSoil { get; set; }
        public ushort? TexId { get; set; }
        public int Width { get; set; }
        public int Height { get; set; }
        public int Scale { get; set; }
        public int[] Anchor { get; set; }
        public string Albedo { get; set; }
        public string FarAlbedo { get; set; }
        public string SlopeAlbedo { get; set; }
        public string FarSlopeAlbedo { get; set; }
        public string Transition { get; set; }
        public string SlopeTransition { get; set; }
        public GrassBlendPlacement[] GrassBlendAt { get; set; }
        public float[][] FaceNormals { get; set; }
        public string Faces { get; set; }
        public string Normal { get; set; }
        public string Roughness { get; set; }
        public string Occlusion { get; set; }
        public SurfacePlacement[] InstanceFaceOverrides { get; set; }
    }

    private sealed class GrassBlendPlacement
    {
        public int X { get; set; }
        public int Y { get; set; }
        public int Corners { get; set; }
    }

    private sealed class SurfacePlacement
    {
        public int X { get; set; }
        public int Y { get; set; }
        public int Z { get; set; }
        public float[][] FaceNormals { get; set; }
    }
}
