using System;
using System.Collections.Generic;
using ClassicUO.Assets;
using Microsoft.Xna.Framework.Graphics;

namespace ClassicUO.Renderer.Gumps
{
    public sealed class Gump
    {
        private readonly TextureAtlas _atlas;
        private readonly SpriteInfo[] _spriteInfos;
        private readonly PixelPicker _picker = new PixelPicker(true);
        private readonly GumpsLoader _gumpsLoader;

        public GumpsLoader GetGumpsLoader => _gumpsLoader;

        public delegate bool CaptionRenderer(uint id, GumpInfo image);
        private readonly Func<uint, bool> _useCaptions;
        private readonly CaptionRenderer _caption;
        private sealed class Variant { public SpriteInfo Sprite; }
        private readonly Dictionary<uint, Variant> _variants = new();

        public Gump(GumpsLoader gumpsLoader, GraphicsDevice device,
            Func<uint, bool> useCaptions = null, CaptionRenderer caption = null)
        {
            _useCaptions = useCaptions;
            _caption = caption;
            _gumpsLoader = gumpsLoader;
            _atlas = new TextureAtlas(device, 4096, 4096, SurfaceFormat.Color);
            _spriteInfos = new SpriteInfo[gumpsLoader.File.Entries.Length];
        }

        public ref readonly SpriteInfo GetGump(uint idx)
        {
            if (idx >= _spriteInfos.Length)
                return ref SpriteInfo.Empty;

            ref SpriteInfo spriteInfo = ref _spriteInfos[idx];

            if (spriteInfo.Texture == null)
            {
                GumpInfo gumpInfo = ExternalImageLoader.Instance.LoadGumpTexture(idx);
                bool loadedFromPNG = !gumpInfo.Pixels.IsEmpty;

                if (gumpInfo.Pixels.IsEmpty)
                {
                    gumpInfo = _gumpsLoader.GetGump(idx);
                }
                if (!gumpInfo.Pixels.IsEmpty)
                {
                    spriteInfo.Texture = _atlas.AddSprite(
                        gumpInfo.Pixels,
                        gumpInfo.Width,
                        gumpInfo.Height,
                        out spriteInfo.UV
                    );

                    _picker.Set(idx, gumpInfo.Width, gumpInfo.Height, gumpInfo.Pixels);

                    // Clear the pixel cache from PNG Loader since it's now in the atlas
                    if (loadedFromPNG)
                    {
                        _variants[idx] = null; // Never overwrite an external skin.
                        ExternalImageLoader.Instance.ClearGumpPixelCache(idx);
                    }
                }
            }

            // Retain the original atlas entry and pixel hit mask across language changes.
            if (spriteInfo.Texture != null && _caption != null && _useCaptions?.Invoke(idx) == true)
            {
                if (!_variants.TryGetValue(idx, out var variant))
                {
                    GumpInfo copy = _gumpsLoader.GetGump(idx);
                    if (_caption(idx, copy))
                    {
                        variant = new Variant();
                        variant.Sprite.Texture = _atlas.AddSprite(copy.Pixels, copy.Width, copy.Height, out variant.Sprite.UV);
                    }
                    _variants.Add(idx, variant);
                }

                if (variant != null)
                    return ref variant.Sprite;
            }

            return ref spriteInfo;
        }

        public bool PixelCheck(uint idx, int x, int y, double scale = 1f) => _picker.Get(idx, x, y, scale: scale);
    }
}
