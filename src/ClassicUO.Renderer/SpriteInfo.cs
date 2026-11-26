using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer
{
    public struct SpriteInfo
    {
        public Texture2D Texture;
        public Rectangle UV;
        public Point Center;
        public bool HasFarVariant;
        public bool HasSurfaceMaps;

        public static readonly SpriteInfo Empty = new SpriteInfo { Texture = null };
    }
}
