// SPDX-License-Identifier: BSD-2-Clause
using System;

namespace ClassicUO.Game;

// A presentation layer only. World.Weather keeps receiving natural weather,
// including wind used by sailing, for the entire duration of the event.
internal readonly record struct SiegeClimate(float Cloud, float Rain, float Lightning)
{
    internal bool Visible => Cloud > 0;
    internal byte Density => (byte)MathF.Round(Rain * 70f);

    internal static SiegeClimate ForWave(int wave, double seconds, bool reduceFlash)
    {
        float t = (float)seconds;
        if (wave == 2)
        {
            float fade = Math.Clamp(t / 12, 0, 1);
            return new(.65f * fade, .15f * fade, 0);
        }

        if (wave != 3) return default;
        // One cool, low-contrast light pulse. No full-screen white overlay.
        float flash = reduceFlash ? 0 : Math.Max(0, 1 - Math.Abs(t - 4.10f) / .15f);
        return new(.65f + .30f * Math.Clamp((t - 2) / 2, 0, 1),
            .15f + .65f * Math.Clamp((t - 6) / 4, 0, 1), flash);
    }

    internal SiegeClimate ClearAfter(double seconds)
    {
        float fade = Math.Clamp(1 - (float)seconds / 60, 0, 1);
        return new(Cloud * fade, Rain * fade, 0);
    }
}
