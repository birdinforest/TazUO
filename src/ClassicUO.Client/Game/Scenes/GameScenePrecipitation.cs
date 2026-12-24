// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.Map;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.Scenes;

public partial class GameScene
{
    private SiegeClimate _lastSiegeClimate;
    private int _climateGeneration;
    internal bool SiegeIndoors { get; private set; }

    private void UpdateSiegeClimate()
    {
        var profile = Configuration.ProfileManager.CurrentProfile;
        bool active = SiegeState.Active;
        if ((!active && !SiegeState.Settled) || _climateGeneration != SiegeState.Generation)
        {
            if (LightingPreview.Siege.Visible) _previewWeather?.Reset();
            _lastSiegeClimate = default;
            _climateGeneration = SiegeState.Generation;
        }

        var player = _world.Player;
        SiegeIndoors = (active || SiegeState.Settled) && player != null && HasRoofAbove(player.X, player.Y, player.Z);
        if (active)
            _lastSiegeClimate = SiegeClimate.ForWave(SiegeState.Wave, SiegeState.ElapsedSeconds,
                SiegeIndoors || profile?.ReduceSiegeLightning == true);

        LightingPreview.Siege = LightingPreview.Weather != PreviewWeather.Server || profile?.DisableWeather == true
            ? default : active ? _lastSiegeClimate : _lastSiegeClimate.ClearAfter(SiegeState.ElapsedSeconds);
    }
}
