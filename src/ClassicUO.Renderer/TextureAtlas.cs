using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using StbRectPackSharp;
using System;
using System.Collections.Generic;

namespace ClassicUO.Renderer
{
    public class TextureAtlas : IDisposable
    {
        private readonly int _width,
            _height;
        private readonly SurfaceFormat _format;
        private readonly GraphicsDevice _device;
        private readonly List<Texture2D> _textureList;
        private readonly Func<Texture2D> _pageFactory;
        private Packer _packer;

        public TextureAtlas(GraphicsDevice device, int width, int height, SurfaceFormat format)
            : this(device, width, height, format, null)
        {
        }

        public TextureAtlas(GraphicsDevice device, int width, int height, SurfaceFormat format, Func<Texture2D> pageFactory)
        {
            _device = device;
            _width = width;
            _height = height;
            _format = format;
            _pageFactory = pageFactory;

            _textureList = new List<Texture2D>();
        }

        public int TexturesCount => _textureList.Count;

        public void EnsureCapacity(int estimatedWidth, int estimatedHeight)
        {
            // Ensure at least one texture exists before starting uploads
            // This prevents the very first texture creation from happening during
            // the critical upload loop, reducing initial spike
            if (_textureList.Count == 0)
            {
                CreateNewTexture2D();
            }

            // Note: We can't reliably pre-check available space without the packer's
            // internal state, so we just ensure a texture exists for the first upload
        }

        public unsafe Texture2D AddSprite(
            ReadOnlySpan<uint> pixels,
            int width,
            int height,
            out Rectangle pr
        )
        {
            int index = _textureList.Count - 1;

            if (index < 0)
            {
                index = 0;
                CreateNewTexture2D();
            }

            while (!_packer.PackRect(width, height, out pr))
            {
                CreateNewTexture2D();
                index = _textureList.Count - 1;
            }

            Texture2D texture = _textureList[index];

            fixed (uint* src = pixels)
            {
                texture.SetDataPointerEXT(0, pr, (IntPtr)src, sizeof(uint) * width * height);
            }

            return texture;
        }

        private void CreateNewTexture2D()
        {
            var texture = _pageFactory?.Invoke() ?? new Texture2D(_device, _width, _height, false, _format);
            Utility.Logging.Log.Trace($"creating texture: {texture.Width}x{texture.Height} {texture.Format}");
            _textureList.Add(texture);

            _packer?.Dispose();
            _packer = new Packer(texture.Width, texture.Height);
        }

        public void SaveImages(string name)
        {
            for (int i = 0, count = TexturesCount; i < count; ++i)
            {
                Texture2D texture = _textureList[i];

                using (System.IO.FileStream stream = System.IO.File.Create($"atlas/{name}_atlas_{i}.png"))
                {
                    texture.SaveAsPng(stream, texture.Width, texture.Height);
                }
            }
        }

        public void Dispose()
        {
            foreach (Texture2D texture in _textureList)
            {
                if (!texture.IsDisposed)
                {
                    texture.Dispose();
                }
            }

            _packer?.Dispose();
            _textureList.Clear();
        }
    }
}
