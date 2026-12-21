// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Configuration;

namespace ClassicUO.Game;

internal enum HdDistanceQuality { Ultra, Balanced, Performance, Native }

internal static class HdDistance
{
    // A process override keeps route measurements independent of player preferences.
    private static readonly HdDistanceQuality? Override =
        Environment.GetEnvironmentVariable("TAZUO_HD_QUALITY")?.ToLowerInvariant() switch
        {
            "native" => HdDistanceQuality.Native,
            "ultra" => HdDistanceQuality.Ultra,
            "balanced" => HdDistanceQuality.Balanced,
            "performance" => HdDistanceQuality.Performance,
            _ => null
        };

    public static string[] Labels =>
    [
        TazLang.Get("video_hd_ultra", "Original (4x, not recommended)"),
        TazLang.Get("video_hd_balanced", "Balanced (2x, full lighting)"),
        TazLang.Get("video_hd_performance", "Performance (2x, lighter shading)"),
        TazLang.Get("video_hd_native", "Native resolution (4x, full lighting)")
    ];

    public static HdDistanceQuality Selected(Profile profile) => Override ?? (HdDistanceQuality)profile.WorldHdQuality;

    internal static HdDistanceQuality Resolve(HdDistanceQuality selected, float zoom, bool eligible) =>
        eligible && zoom >= 1.5f && selected is HdDistanceQuality.Balanced or HdDistanceQuality.Performance or HdDistanceQuality.Native
            ? selected : HdDistanceQuality.Ultra;

    // The source atlas density and raster target are independent. Native
    // retains full surface shading while avoiding distant supersampling.
    internal static bool HalfStatics(HdDistanceQuality quality) =>
        quality is HdDistanceQuality.Balanced or HdDistanceQuality.Performance;

    internal static float RasterScale(HdDistanceQuality quality, float zoom, bool hd) =>
        quality switch
        {
            HdDistanceQuality.Balanced => (4f / 3f) / zoom,
            HdDistanceQuality.Performance or HdDistanceQuality.Native => 1f / zoom,
            _ => hd ? Math.Max(1f, 1f / zoom) : 1f
        };
}
