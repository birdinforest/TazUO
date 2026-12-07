using System;
using System.Collections.Generic;
using System.IO;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials
{
    // Reserve large pages as a pair so a failed material allocation can fall
    // back before the albedo page enters the atlas. Bind only when maps are used.
    private readonly Dictionary<Texture2D, Texture2D> _reservedSurfacePages = new();
    private readonly Dictionary<Texture2D, Texture2D> _surfacePages = new();
    internal Texture2D GetSurfacePage(Texture2D albedo) => _surfacePages.GetValueOrDefault(albedo);
    private readonly Dictionary<(string, int), Color[]> _landSurfaceSwatches = new();

    internal static float MaterialRoughness(string name) => name switch
    {
        "water" => .16f,
        "metal" => .45f,
        "road" or "slate" => .68f,
        "detail" => .74f,
        "grass" or "forest" or "furrows" or "dirt" or "thatch" => .90f,
        _ => .82f
    };

    private void UploadSurface(Texture2D albedo, Rectangle rect, int width, int height, Color[] maps, int[] edgeSamples)
    {
        if (!_surfacePages.TryGetValue(albedo, out var page))
        {
            if (!_reservedSurfacePages.Remove(albedo, out page))
                page = new Texture2D(_batcher.GraphicsDevice, albedo.Width, albedo.Height, false, SurfaceFormat.Color);
            _surfacePages.Add(albedo, page);
            _batcher.SetSurfaceMaps(albedo, page);
        }

        // Match the albedo UVs and gutters. The fourth byte is AO data and
        // must not premultiply the normal or roughness channels.
        int stride = width + 2;
        var padded = new uint[stride * (height + 2)];
        for (int y = 0; y < height + 2; y++)
        for (int x = 0; x < stride; x++)
        {
            int index = Math.Clamp(y - 1, 0, height - 1) * width + Math.Clamp(x - 1, 0, width - 1);
            padded[y * stride + x] = maps[edgeSamples == null ? index : edgeSamples[index]].PackedValue;
        }
        page.SetData(0, new Rectangle(rect.X, rect.Y, stride, height + 2), padded, 0, padded.Length);
    }

    private void ReleaseAtlasPage(Texture2D texture)
    {
        _batcher.SetTextureLinearSampling(texture, false);
        if (_reservedSurfacePages.Remove(texture, out var reserved))
            reserved.Dispose();

        if (_surfacePages.Remove(texture, out var maps))
        {
            _batcher.SetSurfaceMaps(texture, null);
            maps.Dispose();
        }
    }

    private Color[] ReadLandSurfaceSwatch(string name, int pixels)
    {
        if (_landSurfaceSwatches.TryGetValue((name, pixels), out var cached)) return cached;
        var swatch = _materials[name];
        int width = pixels * Period;
        var normal = ReadChannel(swatch.Normal);
        var roughness = ReadChannel(swatch.Roughness);
        var ao = ReadChannel(swatch.Occlusion);
        float strength = name == "road" ? _roadRelief / 100f : 1f;
        byte roughDefault = Encode(MaterialRoughness(name));
        var packed = new Color[width * width];
        for (int i = 0; i < packed.Length; i++)
        {
            float x = normal == null ? 0 : (normal[i].R / 127.5f - 1) * strength;
            float y = normal == null ? 0 : (normal[i].G / 127.5f - 1) * strength;
            packed[i] = new Color(Encode(.5f + x * .5f), Encode(.5f + y * .5f),
                roughness == null ? roughDefault : roughness[i].R, ao == null ? (byte)255 : ao[i].R);
        }
        _landSurfaceSwatches.Add((name, pixels), packed);
        return packed;

        Color[] ReadChannel(string file)
        {
            if (!SafeFileName(file)) return null;
            string level = LevelFile(file, pixels);
            if (File.Exists(Path.Combine(_directory, level)))
                return Read(level, width, width);

            int originalWidth = DefaultTilePixels * Period;
            var original = Read(file, originalWidth, originalWidth);
            if (original == null || width == originalWidth) return original;
            var result = new Color[width * width];
            for (int y = 0; y < width; y++)
            for (int x = 0; x < width; x++)
            {
                float sx = (x + .5f) * originalWidth / width - .5f;
                float sy = (y + .5f) * originalWidth / width - .5f;
                int ix = (int)MathF.Floor(sx), iy = (int)MathF.Floor(sy);
                int left = (ix + originalWidth) % originalWidth, right = (left + 1) % originalWidth;
                int top = (iy + originalWidth) % originalWidth, bottom = (top + 1) % originalWidth;
                result[y * width + x] = Color.Lerp(
                    Color.Lerp(original[top * originalWidth + left], original[top * originalWidth + right], sx - ix),
                    Color.Lerp(original[bottom * originalWidth + left], original[bottom * originalWidth + right], sx - ix), sy - iy);
            }
            return result;
        }
    }

    private static Color[] DeriveLandSurface(Color[] albedo, int width, bool slope, float roughness)
    {
        // Individually painted land has no shared height texture. A weak,
        // alpha-safe gradient adds relief without displacing the terrain mesh.
        var maps = new Color[albedo.Length];
        int step = Math.Max(1, width / 88);
        for (int y = 0; y < width; y++)
        for (int x = 0; x < width; x++)
        {
            int i = y * width + x;
            float center = Luma(albedo[i]);
            float left = LumaOrCenter(x - step, y), right = LumaOrCenter(x + step, y);
            float top = LumaOrCenter(x, y - step), bottom = LumaOrCenter(x, y + step);
            float dx = (left - right) * .42f, dy = (top - bottom) * .42f;
            float u = slope ? dx : (dx + dy) * .7071f;
            float v = slope ? dy : (dy - dx) * .7071f;
            float cavity = Math.Max(0, (left + right + top + bottom) * .25f - center);
            maps[i] = new Color(Encode(.5f + u), Encode(.5f + v), Encode(roughness), Encode(1 - cavity * .45f));

            float LumaOrCenter(int sx, int sy)
            {
                if ((uint)sx >= width || (uint)sy >= width) return center;
                Color sample = albedo[sy * width + sx];
                return sample.A == 0 ? center : Luma(sample);
            }
        }
        return maps;
    }

    private static int FindSurfacePlacement(Tile tile, Point point, int z) =>
        tile.InstanceFaceOverrides == null ? -1 : Array.FindIndex(tile.InstanceFaceOverrides,
            face => face != null && face.X == point.X && face.Y == point.Y && face.Z == z);

    private Color[] ReadStaticSurface(Tile tile, int variant, int width, int height)
    {
        var normal = Read(tile.Normal, width, height);
        var roughness = Read(tile.Roughness, width, height);
        var ao = Read(tile.Occlusion, width, height);
        var faces = Read(tile.Faces, width, height);
        var basis = variant < 0 ? tile.FaceNormals : tile.InstanceFaceOverrides[variant].FaceNormals;
        if (normal == null && roughness == null && ao == null && basis == null) return null;

        var axes = new (Vector3 Normal, Vector3 Tangent, Vector3 Bitangent)[Math.Max(1, basis?.Length ?? 0)];
        for (int face = 0; face < axes.Length; face++)
        {
            Vector3 n = basis?[face] is [var x, var y, var z] ? new Vector3(x, y, z) : Vector3.UnitZ;
            if (!float.IsFinite(n.LengthSquared()) || n.LengthSquared() < .001f) n = Vector3.UnitZ;
            n.Normalize();
            var right = new Vector3(.707107f, -.707107f, 0);
            var tangent = right - n * Vector3.Dot(right, n);
            if (tangent.LengthSquared() < .001f) tangent = Vector3.Cross(n, Vector3.UnitZ);
            tangent.Normalize();
            axes[face] = (n, tangent, Vector3.Cross(n, tangent));
        }

        var packed = new Color[width * height];
        byte fallback = Encode(MaterialRoughness(tile.Material));
        for (int i = 0; i < packed.Length; i++)
        {
            int face = faces == null ? 0 : Math.Clamp((faces[i].R + 42) / 85 - 1, 0, axes.Length - 1);
            var (n, t, b) = axes[face];
            if (normal != null)
                n = n * Math.Max(.05f, normal[i].B / 127.5f - 1f) +
                    t * (normal[i].R / 127.5f - 1f) + b * (normal[i].G / 127.5f - 1f);
            var oct = EncodeNormal(n);
            packed[i] = new Color(Encode(oct.X), Encode(oct.Y),
                roughness == null ? fallback : roughness[i].R, ao == null ? (byte)255 : ao[i].R);
        }

        // The texture page owns these pixels after upload.
        foreach (string file in new[] { tile.Normal, tile.Roughness, tile.Occlusion, tile.Faces })
            if (file != null) _pixels.Remove((file, width, height));
        return packed;
    }

    private static Vector2 EncodeNormal(Vector3 n)
    {
        n /= Math.Abs(n.X) + Math.Abs(n.Y) + Math.Abs(n.Z);
        var p = new Vector2(n.X, n.Y);
        if (n.Z < 0)
            p = new Vector2((1 - Math.Abs(n.Y)) * MathF.CopySign(1, n.X),
                (1 - Math.Abs(n.X)) * MathF.CopySign(1, n.Y));
        return p * .5f + new Vector2(.5f);
    }

    private static float Luma(Color color) => (color.R * .2126f + color.G * .7152f + color.B * .0722f) / 255f;
    private static byte Encode(float value) => (byte)Math.Clamp((int)MathF.Round(value * 255), 0, 255);
}
