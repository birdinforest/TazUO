using Microsoft.Xna.Framework.Graphics;
using System;

namespace ClassicUO.Renderer.Effects
{
    internal class BasicUOEffect : Effect
    {
        public BasicUOEffect(GraphicsDevice graphicsDevice)
            : this(graphicsDevice, SelectPages(graphicsDevice)) { }

        private BasicUOEffect(GraphicsDevice graphicsDevice, int pages) : base(graphicsDevice, pages switch
        {
            4 => Resources.GetUOShader4().ToArray(),
            2 => Resources.GetUOShader2().ToArray(),
            _ => Resources.GetUOShader().ToArray()
        })
        {
            MatrixTransform = Parameters["MatrixTransform"];
            WorldMatrix = Parameters["WorldMatrix"];
            Viewport = Parameters["Viewport"];
            Brighlight = Parameters["Brightlight"];
            TexelSize = Parameters["TexelSize"];

            CurrentTechnique = Techniques["HueTechnique"];
            Pass = CurrentTechnique.Passes[0];
            PageCount = pages;
            if (pages > 1)
            {
                PagePass = CurrentTechnique.Passes[1];
                PageTexelHeight = Parameters["PageTexelHeight"];
            }
        }

        private static int SelectPages(GraphicsDevice device)
        {
            string requested = Environment.GetEnvironmentVariable("TAZUO_WORLD_PAGES");
            if (requested == "1") return 1;
            if (requested != "2" && HasSlot(device, 10)) return 4;
            return HasSlot(device, 6) ? 2 : 1;
        }

        // FNA sizes TextureCollection using FNA3D_GetMaxTextureSlots, but
        // exposes only an indexer. Probe once, without changing any binding.
        private static bool HasSlot(GraphicsDevice device, int slot)
        {
            try { _ = device.Textures[slot]; return true; }
            catch (IndexOutOfRangeException) { return false; }
        }

        public int PageCount { get; }
        public EffectPass PagePass { get; }
        public EffectParameter PageTexelHeight { get; }
        public EffectParameter MatrixTransform { get; }
        public EffectParameter WorldMatrix { get; }
        public EffectParameter Viewport { get; }
        public EffectParameter Brighlight { get; }
        public EffectParameter TexelSize { get; }
        public EffectPass Pass { get; }
    }
}
