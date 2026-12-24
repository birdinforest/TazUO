// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.IO;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Game.GameObjects;
using ClassicUO.Game.Managers;
using ClassicUO.Game.Scenes;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game;

public class NavalSmoothSailingAndWakeTests
{
    [Fact]
    public void ProfileDefaultsToContextualBroadsideArc1AAndAllowsMinimal1BToggle()
    {
        var profile = new Profile();
        Assert.False(profile.MinimalNavalGuidance);
        profile.MinimalNavalGuidance = true;
        Assert.True(profile.MinimalNavalGuidance);
    }

    [Fact]
    public void NavalArtillerySpriteAtlasesHaveValidDimensionsAndRichPixels()
    {
        Color[] exp = NavalArtillerySprites.BuildExplosionAtlas(8, 96);
        Color[] muz = NavalArtillerySprites.BuildMuzzleAtlas(6, 96, 64);
        Color[] sw = NavalArtillerySprites.BuildShockwaveTexture(96);
        Color[] tr = NavalArtillerySprites.BuildTracerTexture(64, 24);
        Color[] sm = NavalArtillerySprites.BuildSmokeAtlas(4, 64);
        Color[] gey = NavalArtillerySprites.BuildGeyserAtlas(6, 64, 112);

        Assert.Equal(8 * 96 * 96, exp.Length);
        Assert.Equal(6 * 96 * 64, muz.Length);
        Assert.Equal(96 * 96, sw.Length);
        Assert.Equal(64 * 24, tr.Length);
        Assert.Equal(4 * 64 * 64, sm.Length);
        Assert.Equal(6 * 64 * 112, gey.Length);

        static int CountVisible(Color[] buf, byte minA)
        {
            int n = 0;
            for (int i = 0; i < buf.Length; i++)
                if (buf[i].A >= minA) n++;
            return n;
        }

        // Optional offline contact-sheet RGBA dump for visual inspection when NAVAL_VFX_PREVIEW_DIR is set.
        string dumpDir = Environment.GetEnvironmentVariable("NAVAL_VFX_PREVIEW_DIR");
        if (!string.IsNullOrEmpty(dumpDir))
        {
            Directory.CreateDirectory(dumpDir);
            static void DumpRaw(string path, int w, int h, Color[] pixels)
            {
                var bytes = new byte[8 + pixels.Length * 4];
                BitConverter.TryWriteBytes(bytes.AsSpan(0, 4), w);
                BitConverter.TryWriteBytes(bytes.AsSpan(4, 4), h);
                for (int i = 0; i < pixels.Length; i++)
                {
                    int o = 8 + i * 4;
                    bytes[o] = pixels[i].R;
                    bytes[o + 1] = pixels[i].G;
                    bytes[o + 2] = pixels[i].B;
                    bytes[o + 3] = pixels[i].A;
                }
                File.WriteAllBytes(path, bytes);
            }
            DumpRaw(Path.Combine(dumpDir, "explosion.rgba"), 8 * 96, 96, exp);
            DumpRaw(Path.Combine(dumpDir, "muzzle.rgba"), 6 * 96, 64, muz);
            DumpRaw(Path.Combine(dumpDir, "shockwave.rgba"), 96, 96, sw);
            DumpRaw(Path.Combine(dumpDir, "tracer.rgba"), 64, 24, tr);
            DumpRaw(Path.Combine(dumpDir, "smoke.rgba"), 4 * 64, 64, sm);
            DumpRaw(Path.Combine(dumpDir, "geyser.rgba"), 6 * 64, 112, gey);
        }

        Assert.True(CountVisible(exp, 120) > 8000, $"Explosion atlas should have blazing multi-frame fireballs (got {CountVisible(exp, 120)})");
        Assert.True(CountVisible(muz, 100) > 3000, $"Muzzle atlas should have directional cannon flame cones (got {CountVisible(muz, 100)})");
        Assert.True(CountVisible(sw, 80) > 600, $"Shockwave should have crisp blast ring (got {CountVisible(sw, 80)})");
        Assert.True(CountVisible(tr, 80) > 250, $"Tracer should have bright artillery streak (got {CountVisible(tr, 80)})");
        Assert.True(CountVisible(sm, 100) > 2000, $"Smoke atlas should have dense billowing gunsmoke (got {CountVisible(sm, 100)})");
        Assert.True(CountVisible(gey, 90) > 4000, $"Water geyser atlas should have towering spray columns (got {CountVisible(gey, 90)})");
    }

    [Fact]
    public void NavalHelmMath_ClassifySector_MatchesShipCoordinates()
    {
        // Facing North (0): Bow=(0,-10), Stern=(0,+10), Starboard=(+10,0), Port=(-10,0)
        Assert.Equal(NavalFireSector.Bow, NavalHelmMath.ClassifySector(0, 0f, -10f));
        Assert.Equal(NavalFireSector.Stern, NavalHelmMath.ClassifySector(0, 0f, 10f));
        Assert.Equal(NavalFireSector.Starboard, NavalHelmMath.ClassifySector(0, 10f, 0f));
        Assert.Equal(NavalFireSector.Port, NavalHelmMath.ClassifySector(0, -10f, 0f));

        // Facing NE (1): Bow=(+10,-10), Starboard=(+10,+10), Port=(-10,-10), Stern=(-10,+10)
        Assert.Equal(NavalFireSector.Bow, NavalHelmMath.ClassifySector(1, 10f, -10f));
        Assert.Equal(NavalFireSector.Starboard, NavalHelmMath.ClassifySector(1, 10f, 10f));
        Assert.Equal(NavalFireSector.Port, NavalHelmMath.ClassifySector(1, -10f, -10f));
        Assert.Equal(NavalFireSector.Stern, NavalHelmMath.ClassifySector(1, -10f, 10f));
    }

    [Fact]
    public void NavalHelmMath_ActiveReloadSweetSpotScalesWithShipQuality()
    {
        Assert.Equal(NavalActiveReloadResult.Perfect, NavalHelmMath.EvaluateActiveReload(0.64f, 1));
        Assert.Equal(NavalActiveReloadResult.Good, NavalHelmMath.EvaluateActiveReload(0.57f, 1));
        Assert.Equal(NavalActiveReloadResult.MissJam, NavalHelmMath.EvaluateActiveReload(0.15f, 1));
        Assert.Equal(NavalActiveReloadResult.MissJam, NavalHelmMath.EvaluateActiveReload(0.95f, 1));

        NavalHelmMath.GetActiveReloadZones(1, out float g0T1, out float g1T1, out float p0T1, out float p1T1);
        NavalHelmMath.GetActiveReloadZones(4, out float g0T4, out float g1T4, out float p0T4, out float p1T4);
        Assert.True((g1T4 - g0T4) > (g1T1 - g0T1));
        Assert.True((p1T4 - p0T4) > (p1T1 - p0T1));
    }

    [Fact]
    public void NavalHelmMath_HoldConvergenceAndWindModifierBehaveAsExpected()
    {
        Assert.Equal(0f, NavalHelmMath.ComputeHoldConvergence01(0.12f), 4);
        Assert.Equal(1f, NavalHelmMath.ComputeHoldConvergence01(1.0f), 4);
        Assert.Equal(1.0f, NavalHelmMath.ComputeAimScatter(3.0f, 1.0f, 1.0f), 4);
        Assert.Equal(3.0f, NavalHelmMath.ComputeAimScatter(3.0f, 1.0f, 0.0f), 4);

        // Tailwind (+18%) vs dead headwind (-15%)
        Assert.Equal(18f, NavalHelmMath.ComputeWindBonusPct(2, 2), 4);
        Assert.Equal(-15f, NavalHelmMath.ComputeWindBonusPct(2, 6), 4);
    }
}
