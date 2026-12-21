// SPDX-License-Identifier: BSD-2-Clause
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game;

internal sealed partial class SkaraHdMaterials
{
    // A graphic has at most Period² flat appearances outside the sample.
    // The HD atlas owns these references, not the camera or map chunks.
    internal sealed record LandCommand(SpriteInfo Sprite, FlatLandQuad Diamond, Vector3 Hue, bool Retry = false)
    {
        internal readonly StaticQuad OriginalQuad = Diamond == null
            ? new StaticQuad(Sprite.UV, Sprite.Texture.Width, Sprite.Texture.Height) : null;
    }

    internal object ReceiverGeneration => _generation;

    private LandCommand[][] _landCommands;

    internal static int FlatPhase(int x, int y) => y % Period * Period + x % Period;

    internal LandCommand FlatCommand(Land land, WorldMaterials materials, out bool hit)
    {
        hit = false;
        ushort graphic = land.Graphic;
        if (graphic >= 0x4000 || !CanShareCommand(land.X, land.Y)) return null;
        _landCommands ??= new LandCommand[0x4000][];
        var phases = _landCommands[graphic] ??= new LandCommand[Period * Period];
        ref var stored = ref phases[FlatPhase(land.X, land.Y)];
        if (stored != null && !stored.Retry && !stored.Sprite.Texture.IsDisposed)
        {
            hit = true;
            return stored;
        }

        // Dry stone has no dynamic roof or lamp query. Rain and overrides
        // take the ordinary path before this function can be called.
        int mode = materials.Resolve(land, graphic, land.TileData.Name, false, false);
        if (mode == WorldMaterials.Water || mode == WorldMaterials.Stone) return null;
        var hue = new Vector3(mode == 0 ? 0 : materials.Strength(land, graphic, mode), mode, 1);
        var original = Client.Game.UO.Arts.GetLand(graphic);
        if (original.Texture == null || original.UV.Width != 44 || original.UV.Height != 44) return null;
        var art = GetLand(original, land, false);
        if (art.Texture == original.Texture)
        {
            // Registered but not yet available: draw the original on this
            // frame and retry next frame. Do not pin a transient fallback.
            if (stored is { Retry: true } && stored.Sprite.Texture == original.Texture &&
                stored.Sprite.UV == original.UV) return stored;
            return stored = new LandCommand(original, null, hue, _tiles.ContainsKey(("land", graphic)));
        }
        var diamond = new FlatLandQuad(art.UV, art.Texture.Width, art.Texture.Height);
        return stored = new LandCommand(art, diamond, hue);
    }
}
