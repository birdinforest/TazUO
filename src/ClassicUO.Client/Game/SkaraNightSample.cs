using System;
using ClassicUO.Configuration;
using ClassicUO.Game.GameObjects;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game;

// Owns the scene-local HD pack and optional legacy sample brazier lighting.
internal sealed class SkaraNightSample : IDisposable
{
    private const int BrazierX = 6923, BrazierY = 226;
    private const ushort BrazierGraphic = 0x0E31;

    internal SkaraHdMaterials Hd { get; } = new();
    private bool _light;
    private Texture2D _brazierLight;
#if DEBUG
    private static readonly bool DevEnableMaterials =
        Environment.GetEnvironmentVariable("TAZUO_SKARA_HD") == "1";
#endif

    internal bool UsesBrazierLight(GameObject obj) =>
        _light && obj is Static && obj.Graphic == BrazierGraphic &&
        obj.X == BrazierX && obj.Y == BrazierY && obj.Z == 0;

    internal void BeginFrame(World world, Profile profile, UltimaBatcher2D batcher)
    {
        bool materialsEnabled = profile.SkaraNightMaterials;
#if DEBUG
        materialsEnabled |= DevEnableMaterials;
#endif
        bool enabled = materialsEnabled && world.MapIndex == 0 &&
            !world.Player.IsDead && Math.Abs(world.Player.X - BrazierX) <= 55 &&
            Math.Abs(world.Player.Y - BrazierY) <= 55;
        Hd.BeginFrame(world, profile, batcher, enabled || profile.WorldHdAssets || profile.SkaraCompareMaterials);
        _light = enabled && profile.SkaraNightLighting;
    }

    internal Texture2D GetBrazierLight(GraphicsDevice device)
    {
        if (_brazierLight != null) return _brazierLight;

        const int width = 160, height = 112;
        var pixels = new Color[width * height];
        for (int y = 0; y < height; y++)
        for (int x = 0; x < width; x++)
        {
            float u = (x + .5f - width / 2f) / (width / 2f - 2);
            float v = (y + .5f - height / 2f) / (height / 2f - 2);
            // Smooth compact falloff. Leave headroom for ambient and the other lamp contributions.
            float power = MathHelper.Clamp(1f - u * u - v * v, 0f, 1f);
            power *= power;
            pixels[y * width + x] = new Color(.51f * power, .29f * power, .11f * power, 1f);
        }

        _brazierLight = new Texture2D(device, width, height);
        _brazierLight.SetData(pixels);
        return _brazierLight;
    }

    public void Dispose()
    {
        _brazierLight?.Dispose();
        Hd.Dispose();
    }
}
