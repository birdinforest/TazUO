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
        private static readonly Texture2D[] Icons = new Texture2D[6];
        private static readonly bool[] Missing = new bool[6];

        internal static bool Draw(UltimaBatcher2D batcher, ushort graphic, Rectangle bounds, Vector3 hue, Rectangle? crop = null)
        {
            int index = graphic - First;
            if ((uint)index >= Icons.Length || Missing[index])
                return false;

            var texture = Icons[index];
            if (texture == null || texture.IsDisposed)
            {
                string path = Path.Combine(AppContext.BaseDirectory, "Data", "WorldMaterials",
                    "SkaraHD", $"{graphic:X4}-world-albedo.png");
                try
                {
                    using var stream = File.OpenRead(path);
                    texture = Texture2D.FromStream(Client.Game.GraphicsDevice, stream);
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
