// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.IO;
using ClassicUO.Renderer;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Game.UI.Controls
{
    internal static class StillheartArt
    {
        private const int First = 0x7820;
        private static readonly Texture2D[] Icons = new Texture2D[12];
        private static readonly bool[] Missing = new bool[12];

        internal static bool Draw(UltimaBatcher2D batcher, ushort graphic, Rectangle bounds, Vector3 hue, Rectangle? crop = null)
        {
            int index = graphic - First;
            if ((uint)index >= 6) return false;
            bool native = !crop.HasValue && bounds.Width == bounds.Height &&
                bounds.Width == (index switch { 0 => 48, 1 => 38, 2 => 30, 4 => 26, _ => 24 });
            if (native) index += 6;
            if (Missing[index])
                return false;

            var texture = Icons[index];
            if (texture == null || texture.IsDisposed)
            {
                string path = Path.Combine(AppContext.BaseDirectory, "Data", "WorldMaterials",
                    "SkaraHD", $"{graphic:X4}-world-{(native ? "icon" : "albedo")}.png");
                try
                {
                    using var stream = File.OpenRead(path);
                    texture = Texture2D.FromStream(Client.Game.GraphicsDevice, stream);
                    // PNG stores straight alpha, but the UI batch expects premultiplied edges.
                    var pixels = new Color[texture.Width * texture.Height];
                    texture.GetData(pixels);
                    for (int i = 0; i < pixels.Length; i++)
                    {
                        Color c = pixels[i];
                        pixels[i] = Color.FromNonPremultiplied(c.R, c.G, c.B, c.A);
                    }
                    texture.SetData(pixels);
                    Icons[index] = texture;
                    Client.Game.GraphicsDevice.Disposing += (_, _) => texture.Dispose();
                }
                catch (Exception e)
                {
                    ClassicUO.Utility.Logging.Log.Warn($"Stillheart {graphic:X4}: {e.Message}");
                    Missing[index] = true;
                    return false;
                }
            }

            var source = crop is Rectangle r
                ? new Rectangle(4 * r.X, 4 * r.Y, 4 * r.Width, 4 * r.Height)
                : texture.Bounds;
            if (!texture.Bounds.Contains(source))
                return false;
            batcher.Draw(texture, bounds, source, hue);
            return true;
        }
    }
}
