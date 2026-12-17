// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using ClassicUO.Utility.Logging;

namespace ClassicUO.Network;

internal static class FrostAndEmberRelease
{
    // v1 (1/2) only guaranteed that the block counts matched. v2 also checks the
    // west-41 layout and Stillheart tiledata, independently for each loaded map.
    internal static ushort Capability(int map) => map switch { 1 => 4, 3 => 8, _ => 0 };

    private static readonly Dictionary<string, string> Hashes = LoadHashes();

    private static Dictionary<string, string> LoadHashes()
    {
        using var stream = typeof(FrostAndEmberRelease).Assembly.GetManifestResourceStream("fe-patch-sha256.json");
        return JsonSerializer.Deserialize<Dictionary<string, string>>(stream);
    }

    internal static bool Matches(int map, Func<string, string> resolve)
    {
        if (Capability(map) == 0) return false;
        string[] names = [
            "fe-tiledata-base.sha256", "fe-verdata.mul", $"fe-mapdifl{map}.mul",
            $"fe-mapdif{map}.mul", $"fe-stadifl{map}.mul", $"fe-stadifi{map}.mul", $"fe-stadif{map}.mul"
        ];
        foreach (string name in names)
        {
            try
            {
                using var file = File.OpenRead(resolve(name));
                if (Hashes.TryGetValue(name, out string expected) &&
                    Convert.ToHexString(SHA256.HashData(file)).Equals(expected, StringComparison.OrdinalIgnoreCase))
                    continue;
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            {
                Log.Warn($"Cannot read {name}: {ex.Message}");
            }
            Log.Warn($"FE map {map} not advertised. Repair {name} using the Launcher.");
            return false;
        }
        return true;
    }
}
