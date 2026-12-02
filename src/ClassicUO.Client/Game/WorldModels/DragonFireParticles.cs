// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.WorldModels;

// Samples a bounded stream of short-lived particles from the synchronized pose age.
// No gameplay damage or server-side entity is created by this visual effect.
internal static class DragonFireParticles
{
    internal const float EmissionInterval = 1f / 45f;
    internal const float Lifetime = .42f;

    internal static void Draw(UltimaBatcher2D batcher, Vector2 muzzle, Vector2 direction,
        float age, float start, float end, float depth)
    {
        if (age < start || age >= end || direction.LengthSquared() < 1f)
            return;

        int last = (int)MathF.Floor((age - start) / EmissionInterval);
        int first = Math.Max(0, (int)MathF.Ceiling((age - start - Lifetime) / EmissionInterval));
        Vector2 axis = Vector2.Normalize(direction);
        Vector2 side = new(-axis.Y, axis.X);
        float length = Math.Clamp(direction.Length() * 2.1f, 25f, 115f);

        for (int i = first; i <= last; i++)
        {
            float born = start + i * EmissionInterval;
            if (born >= end)
                break;
            float life = (age - born) / Lifetime;
            if (life < 0 || life >= 1)
                continue;

            uint hash = unchecked((uint)i * 747796405u + 2891336453u);
            hash = unchecked((hash ^ (hash >> 16)) * 2246822519u);
            float spread = ((hash & 1023) / 511.5f - 1f) * (3f + life * 13f);
            Vector2 center = muzzle + axis * (life * length) + side * spread;
            int diameter = Math.Max(2, (int)MathF.Round((1f - life * .6f) * (8f + (hash >> 12 & 3))));
            Color color = life < .25f ? new Color(255, 244, 152, 235) :
                life < .7f ? new Color(255, 134, 28, 215) : new Color(222, 45, 13, 140);
            var texture = SolidColorTextureCache.GetTexture(color);
            batcher.Draw(texture, new Rectangle((int)(center.X - diameter / 2f),
                (int)(center.Y - diameter / 2f), diameter, diameter), Vector3.UnitZ, depth);
        }
    }
}
