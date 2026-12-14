// SPDX-License-Identifier: BSD-2-Clause
using System;
using ClassicUO.Game.Managers;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.GameObjects;

// Shared by all six relics. The white pixel is also the center of the radial brush.
internal sealed class StillheartBrush : IDisposable
{
    internal readonly Texture2D Pixel, Halo;
    internal StillheartBrush(GraphicsDevice device)
    {
        Pixel = new Texture2D(device, 1, 1);
        Pixel.SetData(new[] { Color.White });
        Halo = new Texture2D(device, 64, 64);
        var pixels = new Color[4096];
        for (int i = 0; i < pixels.Length; i++)
        {
            float r = new Vector2(i % 64 - 31.5f, i / 64 - 31.5f).Length() / 32;
            pixels[i] = Color.White * MathF.Pow(MathF.Max(0, 1 - r), 2.4f);
        }
        Halo.SetData(pixels);
    }
    public void Dispose() { Pixel.Dispose(); Halo.Dispose(); }
}

internal sealed class StillheartEffect : GameEffect
{
    // Wire order mirrors Server.Items.Stillheart.Pulse.
    private enum Pulse { Resonance, Impact, Claim, Link, Mark, Salvage, Burst }
    private readonly StillheartBrush _brush;
    private readonly long _start = Time.Ticks;
    private readonly int _relic, _life;
    private readonly Pulse _pulse;
    private readonly bool _fire;

    internal StillheartEffect(World world, EffectManager manager, StillheartBrush brush, ushort graphic, int signal)
        : base(world, manager, graphic, 0, 0, 0)
    {
        _brush = brush;
        _relic = graphic - 0x7820;
        _pulse = (Pulse)(signal >> 1);
        _fire = (signal & 1) != 0;
        _life = _pulse switch { Pulse.Impact => 330, Pulse.Burst => 650, Pulse.Claim => 1560, _ => 1120 };
        Duration = _start + _life;
    }

    private static Vector2 Polar(float a, float r, float aspect = 1) =>
        new(MathF.Cos(a) * r, MathF.Sin(a) * r * aspect);

    public override bool Draw(UltimaBatcher2D batch, int posX, int posY, float depth)
    {
        float t = (Time.Ticks - _start) / (float)_life;
        if (IsDestroyed || t < 0 || t >= 1) return false;
        float ease = 1 - (1 - t) * (1 - t);
        float fade = MathF.Min(1, t * 15) * (1 - t * t);
        bool contact = _pulse == Pulse.Impact, burst = _pulse == Pulse.Burst;
        var foot = new Vector2(posX + 22, posY + 22);
        var pivot = foot - new Vector2(0, contact || burst ? 25 : 12 + ease * 14);
        float radius = contact ? 6 + 8 * ease : burst ? 10 + ease * 21 : 15 + 13 * ease;
        Color tint = _fire ? new Color(255, 106, 32) : new Color(66, 205, 255);
        if (_pulse == Pulse.Claim || _relic == 5) tint = new Color(255, 181, 63);
        if (_pulse == Pulse.Link && !_fire) tint = new Color(80, 245, 185);
        var hot = Color.Lerp(tint, Color.White, .76f);
        float z = depth + 3;
        void Glow(Vector2 p, float r, Color c, float a)
        {
            c.A = (byte)(255 * a * fade);
            batch.Draw(_brush.Halo, p - new Vector2(r), null, c, 0, new Vector2(r / 32), z);
        }
        void Ray(Vector2 a, Vector2 b, float width, Color c)
        {
            Vector2 d = b - a;
            if (d.LengthSquared() < .01f) return;
            var n = Vector2.Normalize(new Vector2(-d.Y, d.X)) * width;
            c.A = (byte)(255 * fade);
            batch.DrawSolidTriangle(_brush.Pixel, a + n, a - n, b, c, z + .5f);
            batch.Draw(_brush.Pixel, a - n * .36f, null, c, MathF.Atan2(d.Y, d.X),
                new Vector2(d.Length(), MathF.Max(1, width * .72f)), z + .6f);
        }
        void Arc(Vector2 center, float r, float aspect, float start, float length, int count)
        {
            var a = center + Polar(start, r, aspect);
            for (int j = 1; j <= count; j++)
            {
                var b = center + Polar(start + length * j / count, r, aspect);
                Ray(a, b + (b - a) * .05f, 1.6f, j % 4 == 0 ? hot : tint);
                a = b;
            }
        }
        Glow(pivot, radius * 1.6f, tint, .72f);
        if (!contact && !burst)
        {
            // Two counter-rotating sections of a projected ground seal.
            for (int i = 0; i < 2; i++)
            {
                float start = i * MathF.PI + (_fire ? -1 : 1) * t * 3;
                Arc(foot, radius + 6, .43f, start, 2.78f, 16);
                Glow(foot + Polar(start, radius + 6, .43f), 9, hot, .94f);
            }
        }
        switch (_relic)
        {
            case 0: // Curved sword trail, sharpened leading edge.
                for (int i = 0; i < 13; i++)
                {
                    float u = i / 13f;
                    float angle = ease * 2.8f - 4.2f + u * 1.95f;
                    Vector2 p = pivot + Polar(angle, radius);
                    Ray(p, pivot + Polar(angle + .33f, radius), 3 * u + .35f, tint);
                    Ray(p, pivot + Polar(angle + .32f, radius), u + .32f, hot);
                }
                Ray(pivot + new Vector2(-radius, radius), pivot + new Vector2(radius, -radius), 1.2f, hot);
                break;
            case 1: // Fletched volley converging on the impact.
                for (int i = -1; i <= 1; i++)
                {
                    var dir = Polar(-1.04f + i * .41f, radius);
                    var tip = pivot + dir * (1.4f - ease * 1.7f);
                    Ray(tip + dir, tip, 1.6f, tint);
                    Ray(tip + dir * .4f, tip - dir * .16f, 2, hot);
                }
                break;
            case 2: // Counter-rotating arcane triangles.
                for (int i = 0; i < 2; i++)
                    Arc(pivot, radius, .82f, i * MathF.PI + t * (i == 0 ? 2 : -2), MathF.Tau, 3);
                Glow(pivot, 12, hot, 1);
                break;
            case 3: // Bell waves with three claw marks.
                for (int i = -1; i <= 1; i++)
                {
                    var a = pivot + new Vector2(i * radius * .35f, 0);
                    Ray(a + new Vector2(4, -radius * .55f), a + new Vector2(-5, radius * .6f), 1.8f, hot);
                }
                Arc(pivot, radius, .7f, .27f, 2.6f, 14);
                Arc(pivot, radius * 1.23f, .7f, .45f, 2.25f, 12);
                break;
            case 4: // Shield and healing cross.
                for (int sign = -1; sign <= 1; sign += 2)
                {
                    var edge = pivot + new Vector2(sign * radius * .63f, -radius * .44f);
                    Ray(pivot - new Vector2(0, radius * .76f), edge, 2, hot);
                    Ray(edge, pivot + new Vector2(0, radius * .89f), 2.7f, tint);
                    Ray(pivot, pivot + new Vector2(sign * radius * .39f, 0), 2, hot);
                    Ray(pivot, pivot + new Vector2(0, sign * radius * .45f), 2, hot);
                }
                break;
            case 5: // Struck maker's die and escaping sparks.
                Arc(pivot, radius * .75f, 1, MathF.PI / 2, MathF.Tau, 4);
                Arc(pivot, radius * .54f, 1, MathF.PI / 2, MathF.Tau, 4);
                Ray(pivot - new Vector2(0, radius * .4f), pivot + new Vector2(0, radius * .42f), 3, hot);
                break;
        }
        int particles = contact ? 4 : _pulse == Pulse.Mark ? 22 : 12;
        for (int i = 0; i < particles; i++)
        {
            float a = i * 2.4f + t * .7f;
            var offset = Polar(a, radius * (.46f + i % 5 * .19f), .68f);
            float rise = _pulse == Pulse.Salvage ? 1 - t : t;
            var p = pivot + offset - new Vector2(0, rise * (contact ? 7 : 14 + i % 4 * 8));
            Glow(p, 5 + i % 4, tint, .9f);
            Ray(p, p + new Vector2(MathF.Cos(a) * 2, _fire ? -6 : 4), 1.1f, hot);
        }
        return true;
    }
}
