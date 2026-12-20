// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

namespace ClassicUO.Game;

// Worker only. Each entry stores the exact padded pixels sent to both atlas
// pages. The hash prefix divides the cache into 16 independently bounded shards.
internal sealed class HdMaterialCache
{
    private readonly string _root;
    private readonly long _shardBytes;

    internal HdMaterialCache(string root = null, long shardBytes = 64L << 20)
    {
        _root = root ?? Environment.GetEnvironmentVariable("TAZUO_HD_CACHE");
        if (_root == null)
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (local.Length != 0) _root = Path.Combine(local, "TazUO", "HdMaterials");
        }
        _shardBytes = shardBytes;
    }

    internal string Key(string directory, string recipe, params string[] files)
    {
        if (string.IsNullOrEmpty(_root)) return null;
        try
        {
            using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
            hash.AppendData("TazUO-HD-v1"u8);
            Span<byte> digest = stackalloc byte[SHA256.HashSizeInBytes];
            SHA256.HashData(Encoding.UTF8.GetBytes(recipe), digest);
            hash.AppendData(digest);
            foreach (string file in files)
            {
                // Keep empty channel positions distinct, even when e.g. AO and
                // roughness use identical PNGs. No reliance on modification dates.
                if (string.IsNullOrEmpty(file))
                {
                    hash.AppendData("-"u8);
                    continue;
                }
                if (Path.GetFileName(file) != file || !file.EndsWith(".png", StringComparison.OrdinalIgnoreCase))
                    return null;
                using var input = File.OpenRead(Path.Combine(directory, file));
                SHA256.HashData(input, digest);
                hash.AppendData("+"u8);
                hash.AppendData(digest);
            }
            return Convert.ToHexString(hash.GetHashAndReset());
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or ArgumentException)
        {
            return null;
        }
    }

    private static bool Valid(string key, int width, int height) =>
        key is { Length: 64 } && key.All(char.IsAsciiHexDigit) &&
        width is > 0 and <= 2000 && height is > 0 and <= 2000;

    private static byte[] Checksum(string key, int width, int height, byte flags, uint[] albedo, uint[] surface)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        hash.AppendData(MemoryMarshal.AsBytes(key.AsSpan()));
        ReadOnlySpan<int> format = [width, height, flags];
        hash.AppendData(MemoryMarshal.AsBytes(format));
        hash.AppendData(MemoryMarshal.AsBytes(albedo.AsSpan()));
        if (surface != null) hash.AppendData(MemoryMarshal.AsBytes(surface.AsSpan()));
        return hash.GetHashAndReset();
    }

    internal bool TryRead(string key, int width, int height, out uint[] albedo, out uint[] surface, out bool far)
    {
        albedo = surface = null;
        far = false;
        if (string.IsNullOrEmpty(_root) || !Valid(key, width, height)) return false;
        try
        {
            string path = Path.Combine(_root, key[..1], key + ".hd");
            if (!File.Exists(path)) return false;
            using var input = File.Open(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete);
            int flags = input.ReadByte();
            if (flags is < 0 or > 3) return false;
            int pixels = (width + 2) * (height + 2);
            int colors = pixels * (1 + (flags & 1));
            int maps = (flags & 2) != 0 ? pixels : 0;
            if (input.Length != 1 + (colors + maps) * sizeof(uint) + SHA256.HashSizeInBytes) return false;

            var colorData = new uint[colors];
            var mapData = maps == 0 ? null : new uint[maps];
            input.ReadExactly(MemoryMarshal.AsBytes(colorData.AsSpan()));
            if (mapData != null) input.ReadExactly(MemoryMarshal.AsBytes(mapData.AsSpan()));
            Span<byte> digest = stackalloc byte[SHA256.HashSizeInBytes];
            input.ReadExactly(digest);
            if (!digest.SequenceEqual(Checksum(key, width, height, (byte)flags, colorData, mapData))) return false;
            albedo = colorData;
            surface = mapData;
            far = (flags & 1) != 0;
            return true;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or ArgumentException)
        {
            return false;
        }
    }

    internal void Store(string key, int width, int height, uint[] albedo, uint[] surface, bool far)
    {
        if (string.IsNullOrEmpty(_root) || !Valid(key, width, height)) return;
        int pixels = (width + 2) * (height + 2);
        if (albedo?.Length != pixels * (far ? 2 : 1) || surface != null && surface.Length != pixels) return;
        int bytes = 1 + (albedo.Length + (surface?.Length ?? 0)) * sizeof(uint) + SHA256.HashSizeInBytes;
        if (bytes > _shardBytes) return;

        try
        {
            var shard = Directory.CreateDirectory(Path.Combine(_root, key[..1]));
            // Another client writing here can keep its turn. The caller already
            // has the prepared pixels and never needs to wait for this cache.
            using var writer = File.Open(Path.Combine(shard.FullName, ".writer"),
                FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);
            string name = key + ".hd";
            string pending = Path.Combine(shard.FullName, ".pending");
            byte flags = (byte)((far ? 1 : 0) | (surface != null ? 2 : 0));
            using (var output = File.Create(pending))
            {
                output.WriteByte(flags);
                output.Write(MemoryMarshal.AsBytes(albedo.AsSpan()));
                if (surface != null) output.Write(MemoryMarshal.AsBytes(surface.AsSpan()));
                output.Write(Checksum(key, width, height, flags, albedo, surface));
            }

            long remaining = _shardBytes - bytes;
            foreach (var file in shard.EnumerateFiles("*.hd").OrderByDescending(f => f.LastWriteTimeUtc))
            {
                if (file.Name == name || file.Name.Length != 67 || !file.Name[..64].All(char.IsAsciiHexDigit))
                    continue;
                remaining -= file.Length;
                if (remaining < 0) file.Delete();
            }
            File.Move(pending, Path.Combine(shard.FullName, name), overwrite: true);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or ArgumentException)
        {
            // Read-only installs, full disks and failed renames are cache misses.
        }
    }
}
