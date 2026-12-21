// SPDX-License-Identifier: BSD-2-Clause

using ClassicUO.Renderer.Effects;
using Profiler = ClassicUO.Utility.Profiler;
using FontStashSharp.Interfaces;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

[assembly: InternalsVisibleTo("ClassicUO.UnitTests")]

namespace ClassicUO.Renderer
{
    public sealed unsafe partial class UltimaBatcher2D : IDisposable, IFontStashRenderer
    {
        private static readonly float[] _cornerOffsetX = new float[] { 0.0f, 1.0f, 0.0f, 1.0f };
        private static readonly float[] _cornerOffsetY = new float[] { 0.0f, 0.0f, 1.0f, 1.0f };

        private const int MAX_SPRITES = 0x800;
        private const int MAX_VERTICES = MAX_SPRITES * 4;
        private const int MAX_INDICES = MAX_SPRITES * 6;
        private BlendState _blendState;
        private int _currentBufferPosition;

        private Effect _customEffect;

        private readonly IndexBuffer _indexBuffer;
        private int _numSprites;
        private Matrix _projectionMatrix = new Matrix
        (
            0f, //(float)( 2.0 / (double)viewport.Width ) is the actual value we will use
            0.0f,
            0.0f,
            0.0f,
            0.0f,
            0f, //(float)( -2.0 / (double)viewport.Height ) is the actual value we will use
            0.0f,
            0.0f,
            0.0f,
            0.0f,
            1.0f,
            0.0f,
            -1.0f,
            1.0f,
            0.0f,
            1.0f
        );
        private readonly RasterizerState _rasterizerState;
        private SamplerState _sampler;
        private readonly HashSet<Texture2D> _linearTextures = new();

        /// <summary>
        /// Sampler for <see cref="SpareTextureSlot"/>. Point by default, matching the slots either
        /// side of it, so a caller that never asks for anything else is unaffected.
        /// </summary>
        private SamplerState _spareSampler = SamplerState.PointClamp;

        private bool _started;
        private DepthStencilState _stencil;

        // Near/far planes used to build the orthographic projection. The world sprite depth
        // (Position.Z) is mapped linearly from [near, far] into the depth buffer's [0,1] range.
        // Defaults match the legacy short range; the world pass narrows them so the tile depth
        // values fill the whole 24-bit buffer instead of only a third of it (see SetProjectionDepthRange).
        private float _projectionZNear = short.MinValue;
        private float _projectionZFar = short.MaxValue;
        private Matrix _transformMatrix;
        private readonly DynamicVertexBuffer _vertexBuffer;
        private readonly BasicUOEffect _basicUOEffect;
        private Texture2D _huePalette, _lightPalette;
        private Vector2 _spritePlaneAnchor;
        private float _spriteDepthSlope, _spritePlaneScale = 1f;
        private Texture2D[] _textureInfo;
        private PositionNormalTextureColor4[] _vertexInfo;

        /// <summary>
        /// The slot available to custom effects. Slot 0 is the sprite being drawn and slots
        /// 1 and 2 hold the sprite and light palettes for the built-in effect.
        /// </summary>
        public const int SpareTextureSlot = 3;
        private const int SurfaceTextureSlot = 4;
        private readonly Dictionary<Texture2D, Texture2D> _surfaceMaps = new();

        public UltimaBatcher2D(GraphicsDevice device)
        {
            GraphicsDevice = device;

            _textureInfo = new Texture2D[MAX_SPRITES];
            _vertexInfo = new PositionNormalTextureColor4[MAX_SPRITES];
            _vertexBuffer = new DynamicVertexBuffer(GraphicsDevice, typeof(PositionNormalTextureColor4), MAX_VERTICES, BufferUsage.WriteOnly);
            _indexBuffer = new IndexBuffer(GraphicsDevice, IndexElementSize.SixteenBits, MAX_INDICES, BufferUsage.WriteOnly);
            _indexBuffer.SetData(GenerateIndexArray());

            _blendState = BlendState.AlphaBlend;
            _sampler = SamplerState.PointClamp;
            _rasterizerState = new RasterizerState
            {
                CullMode = CullMode.CullCounterClockwiseFace,
                FillMode = FillMode.Solid,
                DepthBias = 0,
                MultiSampleAntiAlias = true,
                ScissorTestEnable = true,
                SlopeScaleDepthBias = 0,
            };

            _stencil = Stencil;

            _basicUOEffect = new BasicUOEffect(device);
        }


        private Matrix TransformMatrix => _transformMatrix;


        private DepthStencilState Stencil { get; } = new DepthStencilState
        {
            StencilEnable = false,
            DepthBufferEnable = false,
            StencilFunction = CompareFunction.NotEqual,
            ReferenceStencil = -1,
            StencilMask = -1,
            StencilFail = StencilOperation.Keep,
            StencilDepthBufferFail = StencilOperation.Keep,
            StencilPass = StencilOperation.Keep
        };

        public GraphicsDevice GraphicsDevice { get; }

        public int TextureSwitches, FlushesDone;

        public void SetHuePalettes(Texture2D hues, Texture2D lights)
        {
            _huePalette = hues;
            _lightPalette = lights;
        }

        // An upright sprite plane is closer to a pitched camera at its top.
        public void SetSpritePlane(Vector2 anchor, float slope, float scale = 1f)
        {
            _spritePlaneAnchor = anchor;
            _spriteDepthSlope = slope;
            _spritePlaneScale = scale;
        }


        public void Dispose()
        {
            _vertexInfo = null;
            _basicUOEffect?.Dispose();
            foreach (var page in _staticPages) page?.Buffer.Dispose();
            foreach (var page in _residentPages) page?.Buffer.Dispose();
            _vertexBuffer.Dispose();
            _indexBuffer.Dispose();
        }



        public void SetWorldMaterialFrame(Vector4 frame) => _basicUOEffect.Parameters["MaterialFrame"].SetValue(frame);

        public void SetSurfaceSun(Vector4 sun) => _basicUOEffect.Parameters["SurfaceSun"].SetValue(sun);
        public void SetSurfacePreviewSkip(Vector3 skip) => _basicUOEffect.Parameters["SurfacePreviewSkip"].SetValue(skip);

        public void SetSurfacePreviewMaterial(Vector3 strengths, Vector4 horizonReflection)
        {
            _basicUOEffect.Parameters["SurfaceStrengthAdjustment"].SetValue(strengths - Vector3.One);
            _basicUOEffect.Parameters["SurfaceHorizonReflection"].SetValue(horizonReflection);
        }

        public void SetSurfaceMaps(Texture2D albedo, Texture2D maps)
        {
            if (maps == null) _surfaceMaps.Remove(albedo);
            else _surfaceMaps[albedo] = maps;
        }

        public void SetBrightlight(float f) => _basicUOEffect.Brighlight.SetValue(f);

        // For IFontStashRenderer
        public void Draw(Texture2D texture, Vector2 position, Rectangle? sourceRectangle, Color color, float rotation, Vector2 scale, float depth)
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            var hueVector = new Vector3(0, ShaderHueTranslator.SHADER_TEXT_HUE, MathHelper.Clamp(color.A / 255f, 0f, 1f));

            float sourceX, sourceY, sourceW, sourceH;
            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(Math.Abs(sourceRectangle.Value.Width), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(Math.Abs(sourceRectangle.Value.Height), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Height;
                scale.X *= sourceRectangle.Value.Width;
                scale.Y *= sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                scale.X *= texture.Width;
                scale.Y *= texture.Height;
            }

            EnsureSize();

            ref PositionNormalTextureColor4 sprite = ref _vertexInfo[_numSprites];

            float rotationSin = (float)Math.Sin(rotation);
            float rotationCos = (float)Math.Cos(rotation);

            sprite.Position0.X = position.X;
            sprite.Position0.Y = position.Y;
            sprite.Position0.Z = depth;

            sprite.Position1.X = (rotationCos * scale.X) + position.X;
            sprite.Position1.Y = (rotationSin * scale.X) + position.Y;
            sprite.Position1.Z = depth;

            sprite.Position2.X = (-rotationSin * scale.Y) + position.X;
            sprite.Position2.Y = (rotationCos * scale.Y) + position.Y;
            sprite.Position2.Z = depth;

            sprite.Position3.X = ((-rotationSin * scale.Y) + (rotationCos * scale.X) + position.X);
            sprite.Position3.Y = ((rotationCos * scale.Y) + (rotationSin * scale.X) + position.Y);
            sprite.Position3.Z = depth;

            sprite.TextureCoordinate0.X = (_cornerOffsetX[0] * sourceW) + sourceX;
            sprite.TextureCoordinate0.Y = (_cornerOffsetY[0] * sourceH) + sourceY;
            sprite.TextureCoordinate0.Z = 0;

            sprite.TextureCoordinate1.X = (_cornerOffsetX[1] * sourceW) + sourceX;
            sprite.TextureCoordinate1.Y = (_cornerOffsetY[1] * sourceH) + sourceY;
            sprite.TextureCoordinate1.Z = 0;

            sprite.TextureCoordinate2.X = (_cornerOffsetX[2] * sourceW) + sourceX;
            sprite.TextureCoordinate2.Y = (_cornerOffsetY[2] * sourceH) + sourceY;
            sprite.TextureCoordinate2.Z = 0;

            sprite.TextureCoordinate3.X = (_cornerOffsetX[3] * sourceW) + sourceX;
            sprite.TextureCoordinate3.Y = (_cornerOffsetY[3] * sourceH) + sourceY;
            sprite.TextureCoordinate3.Z = 0;

            sprite.Hue0 = hueVector;
            sprite.Hue1 = hueVector;
            sprite.Hue2 = hueVector;
            sprite.Hue3 = hueVector;

            float r = color.R / 255.0f;
            float g = color.G / 255.0f;
            float b = color.B / 255.0f;

            sprite.Normal0.X = r;
            sprite.Normal0.Y = g;
            sprite.Normal0.Z = b;

            sprite.Normal1.X = r;
            sprite.Normal1.Y = g;
            sprite.Normal1.Z = b;

            sprite.Normal2.X = r;
            sprite.Normal2.Y = g;
            sprite.Normal2.Z = b;

            sprite.Normal3.X = r;
            sprite.Normal3.Y = g;
            sprite.Normal3.Z = b;

            SetSurface(ref sprite, default);
            _textureInfo[_numSprites] = texture;
            ++_numSprites;
        }

        public void DrawSolidTriangle(Texture2D whitePixel, Vector2 a, Vector2 b, Vector2 c, Color color, float depth)
        {
            if (whitePixel == null || whitePixel.IsDisposed)
                return;

            // The quad index buffer uses triangles (0, 1, 2) and (2, 1, 3).
            // Make the second triangle degenerate and retain the batcher's winding.
            Vector2 ab = b - a;
            Vector2 ac = c - a;
            if (ab.X * ac.Y - ab.Y * ac.X < 0)
                (b, c) = (c, b);

            Draw(whitePixel, a, null, color, 0, Vector2.One, depth);
            ref var sprite = ref _vertexInfo[_numSprites - 1];
            sprite.Position1 = new Vector3(b, depth);
            sprite.Position2 = new Vector3(c, depth);
            sprite.Position3 = sprite.Position2;
        }

        public void DrawString(SpriteFont spriteFont, ReadOnlySpan<char> text, int x, int y, Vector3 color)
            => DrawString(spriteFont, text, new Vector2(x, y), color);

        public void DrawString(SpriteFont spriteFont, ReadOnlySpan<char> text, Vector2 position, Vector3 color)
        {
            if (text.IsEmpty)
            {
                return;
            }

            EnsureSize();

            Texture2D textureValue = spriteFont.Texture;

            // Skip if the font texture is null or disposed
            if (textureValue == null || textureValue.IsDisposed)
            {
                return;
            }
            List<Rectangle> glyphData = spriteFont.GlyphData;
            List<Rectangle> croppingData = spriteFont.CroppingData;
            List<Vector3> kerning = spriteFont.Kerning;
            List<char> characterMap = spriteFont.CharacterMap;

            Vector2 curOffset = Vector2.Zero;
            bool firstInLine = true;

            Vector2 baseOffset = Vector2.Zero;
            float axisDirX = 1;
            float axisDirY = 1;

            foreach (char c in text)
            {
                // Special characters
                if (c == '\r')
                {
                    continue;
                }

                if (c == '\n')
                {
                    curOffset.X = 0.0f;
                    curOffset.Y += spriteFont.LineSpacing;
                    firstInLine = true;

                    continue;
                }

                /* Get the List index from the character map, defaulting to the
				 * DefaultCharacter if it's set.
				 */
                int index = characterMap.IndexOf(c);

                if (index == -1)
                {
                    if (!spriteFont.DefaultCharacter.HasValue)
                    {
                        index = characterMap.IndexOf('?');
                        //throw new ArgumentException(
                        //                            "Text contains characters that cannot be" +
                        //                            " resolved by this SpriteFont.",
                        //                            "text"
                        //                           );
                    }
                    else
                    {
                        index = characterMap.IndexOf(spriteFont.DefaultCharacter.Value);
                    }
                }

                /* For the first character in a line, always push the width
				 * rightward, even if the kerning pushes the character to the
				 * left.
				 */
                Vector3 cKern = kerning[index];

                if (firstInLine)
                {
                    curOffset.X += Math.Abs(cKern.X);
                    firstInLine = false;
                }
                else
                {
                    curOffset.X += spriteFont.Spacing + cKern.X;
                }

                // Calculate the character origin
                Rectangle cCrop = croppingData[index];
                Rectangle cGlyph = glyphData[index];

                float offsetX = baseOffset.X + (curOffset.X + cCrop.X) * axisDirX;
                float offsetY = baseOffset.Y + (curOffset.Y + cCrop.Y) * axisDirY;

                var pos = new Vector2(offsetX, offsetY);
                Draw
                (
                    textureValue,
                    position + pos,
                    cGlyph,
                    color
                );

                curOffset.X += cKern.Y + cKern.Z;
            }
        }

        // ==========================
        // === UO drawing methods ===
        // ==========================
        public struct YOffsets
        {
            public int Top;
            public int Right;
            public int Left;
            public int Bottom;
        }

        private static void SetVertexDepths(ref PositionNormalTextureColor4 sprite, Vector4 depths)
        {
            sprite.Position0.Z = depths.X;
            sprite.Position1.Z = depths.Y;
            sprite.Position2.Z = depths.Z;
            sprite.Position3.Z = depths.W;
        }

        private static void SetFarVariant(ref PositionNormalTextureColor4 sprite, int height, float blend)
        {
            // Integer part: atlas texel offset. Half the fractional range stores the weight.
            float variant = blend > 0f ? height + 2 + blend * .5f : 0f;
            sprite.TextureCoordinate0.Z = sprite.TextureCoordinate1.Z =
                sprite.TextureCoordinate2.Z = sprite.TextureCoordinate3.Z = variant;
        }

        private static void SetSurface(ref PositionNormalTextureColor4 sprite, SurfaceLighting surface)
        {
            if (surface.Roughness <= 0f)
            {
                sprite.Surface0 = sprite.Surface1 = sprite.Surface2 = sprite.Surface3 = Vector4.Zero;
                sprite.PointLight0 = sprite.PointLight1 = sprite.PointLight2 = sprite.PointLight3 = Vector4.Zero;
                return;
            }

            float kind = surface.Terrain ? 1f : 2f;
            var material = new Vector4(surface.HasMaps ? -kind : kind, surface.Roughness, surface.Detail, surface.Height);
            sprite.Surface0 = sprite.Surface1 = sprite.Surface2 = sprite.Surface3 = material;
            sprite.PointLight0 = sprite.PointLight1 = sprite.PointLight2 = sprite.PointLight3 = surface.LocalLight;
            if (float.IsFinite(surface.GroundY))
            {
                sprite.Surface0.W += Math.Max(0f, surface.GroundY - sprite.Position0.Y);
                sprite.Surface1.W += Math.Max(0f, surface.GroundY - sprite.Position1.Y);
                sprite.Surface2.W += Math.Max(0f, surface.GroundY - sprite.Position2.Y);
                sprite.Surface3.W += Math.Max(0f, surface.GroundY - sprite.Position3.Y);
            }
            if (surface.Normal != Vector3.Zero)
                sprite.Normal0 = sprite.Normal1 = sprite.Normal2 = sprite.Normal3 = surface.Normal;
        }

        public void DrawStretchedLand
        (
            Texture2D texture,
            Vector2 position,
            Rectangle sourceRect,
            ref YOffsets yOffsets,
            ref Vector3 normalTop,
            ref Vector3 normalRight,
            ref Vector3 normalLeft,
            ref Vector3 normalBottom,
            Vector3 hue,
            float depth,
            float farBlend = 0f,
            SurfaceLighting surface = default,
            Vector2? flatArtScale = null
        ) => DrawStretchedLand(texture, position, sourceRect, ref yOffsets, ref normalTop, ref normalRight, ref normalLeft,
            ref normalBottom, hue, depth, farBlend, surface, flatArtScale, null);

        public void DrawStretchedLand
        (
            Texture2D texture,
            Vector2 position,
            Rectangle sourceRect,
            ref YOffsets yOffsets,
            ref Vector3 normalTop,
            ref Vector3 normalRight,
            ref Vector3 normalLeft,
            ref Vector3 normalBottom,
            Vector3 hue,
            float depth,
            float farBlend,
            SurfaceLighting surface,
            Vector2? flatArtScale,
            Vector4? vertexDepths
        ) => DrawStretchedLand(texture, position, sourceRect, ref yOffsets, ref normalTop, ref normalRight, ref normalLeft,
            ref normalBottom, hue, depth, farBlend, surface, flatArtScale, vertexDepths, false);

        public void DrawStretchedLand
        (
            Texture2D texture,
            Vector2 position,
            Rectangle sourceRect,
            ref YOffsets yOffsets,
            ref Vector3 normalTop,
            ref Vector3 normalRight,
            ref Vector3 normalLeft,
            ref Vector3 normalBottom,
            Vector3 hue,
            float depth,
            float farBlend,
            SurfaceLighting surface,
            Vector2? flatArtScale,
            Vector4? vertexDepths,
            bool projectedSlope
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            EnsureSize();

            ref PositionNormalTextureColor4 vertex = ref _vertexInfo[_numSprites];

            // Projected art uses diamond UVs, independently of corner heights.
            bool usesDiamondUV = flatArtScale.HasValue || projectedSlope;
            float inset = usesDiamondUV ? 0f : .5f;
            float sourceX = (sourceRect.X + inset) / texture.Width;
            float sourceY = (sourceRect.Y + inset) / texture.Height;
            float sourceW = (sourceRect.Width - 2f * inset) / texture.Width;
            float sourceH = (sourceRect.Height - 2f * inset) / texture.Height;

            vertex.TextureCoordinate0.X = (_cornerOffsetX[0] * sourceW) + sourceX;
            vertex.TextureCoordinate0.Y = (_cornerOffsetY[0] * sourceH) + sourceY;
            vertex.TextureCoordinate1.X = (_cornerOffsetX[1] * sourceW) + sourceX;
            vertex.TextureCoordinate1.Y = (_cornerOffsetY[1] * sourceH) + sourceY;
            vertex.TextureCoordinate2.X = (_cornerOffsetX[2] * sourceW) + sourceX;
            vertex.TextureCoordinate2.Y = (_cornerOffsetY[2] * sourceH) + sourceY;
            vertex.TextureCoordinate3.X = (_cornerOffsetX[3] * sourceW) + sourceX;
            vertex.TextureCoordinate3.Y = (_cornerOffsetY[3] * sourceH) + sourceY;
            if (usesDiamondUV)
            {
                vertex.TextureCoordinate0.X = vertex.TextureCoordinate3.X = sourceX + sourceW * .5f;
                vertex.TextureCoordinate1.Y = vertex.TextureCoordinate2.Y = sourceY + sourceH * .5f;
            }
            SetFarVariant(ref vertex, sourceRect.Height, farBlend);

            vertex.Normal0 = normalTop;
            vertex.Normal1 = normalRight;
            vertex.Normal2 = normalLeft;
            vertex.Normal3 = normalBottom;

            var scale = flatArtScale ?? Vector2.One;
            vertex.Position0.X = position.X + 22 * scale.X;
            vertex.Position0.Y = position.Y - yOffsets.Top;
            vertex.Position1.X = position.X + 44 * scale.X;
            vertex.Position1.Y = position.Y + 22 * scale.Y - yOffsets.Right;
            vertex.Position2.X = position.X;
            vertex.Position2.Y = position.Y + 22 * scale.Y - yOffsets.Left;
            vertex.Position3.X = position.X + 22 * scale.X;
            vertex.Position3.Y = position.Y + 44 * scale.Y - yOffsets.Bottom;


            SetVertexDepths(ref vertex, vertexDepths ?? new Vector4(depth));

            vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = hue;

            SetSurface(ref vertex, surface);
            if (surface.Roughness > 0 && !flatArtScale.HasValue)
            {
                vertex.Surface0.W = yOffsets.Top;
                vertex.Surface1.W = yOffsets.Right;
                vertex.Surface2.W = yOffsets.Left;
                vertex.Surface3.W = yOffsets.Bottom;
            }
            PushSprite(texture, surfaceSet: true);
        }

        public void DrawShadow(Texture2D texture, Vector2 position, Rectangle sourceRect, bool flip, float depth,
            Vector2? projectedTop = null, float opacity = .4f, float scale = 1f, float? groundY = null, Vector2? projectedRight = null)
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            float width = sourceRect.Width;
            EnsureSize();

            ref PositionNormalTextureColor4 vertex = ref _vertexInfo[_numSprites];

            if (projectedTop is Vector2 top)
            {
                // Use a screen-space ground quad with its bottom edge at the caster's feet.
                float bottom = groundY ?? position.Y + sourceRect.Height * scale;
                var origin = new Vector2(position.X, bottom);
                var right = projectedRight ?? new Vector2(width * scale, 0);
                vertex.Position0 = new Vector3(origin + top, depth);
                vertex.Position1 = new Vector3(origin + top + right, depth);
                vertex.Position2 = new Vector3(origin, depth);
                vertex.Position3 = new Vector3(origin + right, depth);
            }
            else
            {
                float height = sourceRect.Height * 0.5f;
                float translatedY = position.Y + height - 10;
                float ratio = height / width;

                vertex.Position0.X = position.X + width * ratio;
                vertex.Position0.Y = translatedY;

                vertex.Position1.X = position.X + width * (ratio + 1f);
                vertex.Position1.Y = translatedY;

                vertex.Position2.X = position.X;
                vertex.Position2.Y = translatedY + height;

                vertex.Position3.X = position.X + width;
                vertex.Position3.Y = translatedY + height;

                vertex.Position0.Z = depth;
                vertex.Position1.Z = depth;
                vertex.Position2.Z = depth;
                vertex.Position3.Z = depth;
            }

            float sourceX = ((sourceRect.X + 0.5f) / (float)texture.Width);
            float sourceY = ((sourceRect.Y + 0.5f) / (float)texture.Height);
            float sourceW = ((sourceRect.Width - 1f) / (float)texture.Width);
            float sourceH = ((sourceRect.Height - 1f) / (float)texture.Height);

            byte effects = (byte)((flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) & (SpriteEffects)0x03);

            vertex.TextureCoordinate0.X = (_cornerOffsetX[0 ^ effects] * sourceW) + sourceX;
            vertex.TextureCoordinate0.Y = (_cornerOffsetY[0 ^ effects] * sourceH) + sourceY;
            vertex.TextureCoordinate1.X = (_cornerOffsetX[1 ^ effects] * sourceW) + sourceX;
            vertex.TextureCoordinate1.Y = (_cornerOffsetY[1 ^ effects] * sourceH) + sourceY;
            vertex.TextureCoordinate2.X = (_cornerOffsetX[2 ^ effects] * sourceW) + sourceX;
            vertex.TextureCoordinate2.Y = (_cornerOffsetY[2 ^ effects] * sourceH) + sourceY;
            vertex.TextureCoordinate3.X = (_cornerOffsetX[3 ^ effects] * sourceW) + sourceX;
            vertex.TextureCoordinate3.Y = (_cornerOffsetY[3 ^ effects] * sourceH) + sourceY;
            vertex.TextureCoordinate0.Z = 0;
            vertex.TextureCoordinate1.Z = 0;
            vertex.TextureCoordinate2.Z = 0;
            vertex.TextureCoordinate3.Z = 0;

            vertex.Normal0.X = 0;
            vertex.Normal0.Y = 0;
            vertex.Normal0.Z = 1;

            vertex.Normal1.X = 0;
            vertex.Normal1.Y = 0;
            vertex.Normal1.Z = 1;

            vertex.Normal2.X = 0;
            vertex.Normal2.Y = 0;
            vertex.Normal2.Z = 1;

            vertex.Normal3.X = 0;
            vertex.Normal3.Y = 0;
            vertex.Normal3.Z = 1;

            if (projectedTop.HasValue)
            {
                Vector3 right = vertex.Position3 - vertex.Position2;
                Vector3 topEdge = vertex.Position0 - vertex.Position2;
                if (right.X * topEdge.Y - right.Y * topEdge.X > 0)
                {
                    (vertex.Position0, vertex.Position2) = (vertex.Position2, vertex.Position0);
                    (vertex.Position1, vertex.Position3) = (vertex.Position3, vertex.Position1);
                    (vertex.TextureCoordinate0, vertex.TextureCoordinate2) = (vertex.TextureCoordinate2, vertex.TextureCoordinate0);
                    (vertex.TextureCoordinate1, vertex.TextureCoordinate3) = (vertex.TextureCoordinate3, vertex.TextureCoordinate1);
                }

                var tint = new Vector3(0, ShaderHueTranslator.SHADER_PROJECTED_SHADOW, opacity);
                vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = tint;
            }
            else
            {
                vertex.Hue0.Z = vertex.Hue1.Z = vertex.Hue2.Z = vertex.Hue3.Z = vertex.Hue0.X = vertex.Hue1.X = vertex.Hue2.X = vertex.Hue3.X = 0;
                vertex.Hue0.Y = vertex.Hue1.Y = vertex.Hue2.Y = vertex.Hue3.Y = ShaderHueTranslator.SHADER_SHADOW;
            }

            PushSprite(texture);
        }

        public void DrawCharacterSitted
        (
            Texture2D texture,
            Vector2 position,
            Rectangle sourceRect,
            Vector3 mod,
            Vector3 hue,
            bool flip,
            float depth,
            SurfaceLighting surface = default
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            EnsureSize();

            float h03 = sourceRect.Height * mod.X;
            float h06 = sourceRect.Height * mod.Y;
            float h09 = sourceRect.Height * mod.Z;

            float sittingOffset = flip ? -8.0f : 8.0f;

            float width = sourceRect.Width;
            float widthOffset = sourceRect.Width + sittingOffset;

            if (mod.X != 0.0f)
            {
                EnsureSize();

                ref PositionNormalTextureColor4 vertex = ref _vertexInfo[_numSprites];

                vertex.Position0.X = position.X + sittingOffset;
                vertex.Position0.Y = position.Y;

                vertex.Position1.X = position.X + widthOffset;
                vertex.Position1.Y = position.Y;

                vertex.Position2.X = position.X + sittingOffset;
                vertex.Position2.Y = position.Y + h03;

                vertex.Position3.X = position.X + widthOffset;
                vertex.Position3.Y = position.Y + h03;

                vertex.Position0.Z = depth;
                vertex.Position1.Z = depth;
                vertex.Position2.Z = depth;
                vertex.Position3.Z = depth;

                float sourceX = ((sourceRect.X + 0.5f) / (float)texture.Width);
                float sourceY = ((sourceRect.Y + 0.5f) / (float)texture.Height);
                float sourceW = ((sourceRect.Width - 1f) / (float)texture.Width);
                float sourceH = ((sourceRect.Height - 1f) / (float)texture.Height);

                byte effects = (byte)((flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) & (SpriteEffects)0x03);

                vertex.TextureCoordinate0.X = (_cornerOffsetX[0 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate0.Y = (_cornerOffsetY[0 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate1.X = (_cornerOffsetX[1 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate1.Y = (_cornerOffsetY[1 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate2.X = (_cornerOffsetX[2 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate2.Y = (_cornerOffsetY[2 ^ effects] * sourceH * mod.X) + sourceY;
                vertex.TextureCoordinate3.X = (_cornerOffsetX[3 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate3.Y = (_cornerOffsetY[3 ^ effects] * sourceH * mod.X) + sourceY;
                vertex.TextureCoordinate0.Z = 0;
                vertex.TextureCoordinate1.Z = 0;
                vertex.TextureCoordinate2.Z = 0;
                vertex.TextureCoordinate3.Z = 0;

                vertex.Normal0.X = 0;
                vertex.Normal0.Y = 0;
                vertex.Normal0.Z = 1;

                vertex.Normal1.X = 0;
                vertex.Normal1.Y = 0;
                vertex.Normal1.Z = 1;

                vertex.Normal2.X = 0;
                vertex.Normal2.Y = 0;
                vertex.Normal2.Z = 1;

                vertex.Normal3.X = 0;
                vertex.Normal3.Y = 0;
                vertex.Normal3.Z = 1;

                vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = hue;

                SetSurface(ref vertex, surface);
                PushSprite(texture, surfaceSet: true);
            }

            if (mod.Y != 0.0f)
            {
                EnsureSize();

                ref PositionNormalTextureColor4 vertex = ref _vertexInfo[_numSprites];

                vertex.Position0.X = position.X + sittingOffset;
                vertex.Position0.Y = position.Y + h03;

                vertex.Position1.X = position.X + widthOffset;
                vertex.Position1.Y = position.Y + h03;

                vertex.Position2.X = position.X;
                vertex.Position2.Y = position.Y + h06;

                vertex.Position3.X = position.X + width;
                vertex.Position3.Y = position.Y + h06;

                vertex.Position0.Z = depth;
                vertex.Position1.Z = depth;
                vertex.Position2.Z = depth;
                vertex.Position3.Z = depth;

                float sourceX = ((sourceRect.X + 0.5f) / (float)texture.Width);
                float sourceY = ((sourceRect.Y + 0.5f + h03) / (float)texture.Height);
                float sourceW = ((sourceRect.Width - 1f) / (float)texture.Width);
                float sourceH = ((sourceRect.Height - 1f - h03) / (float)texture.Height);

                byte effects = (byte)((flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) & (SpriteEffects)0x03);

                vertex.TextureCoordinate0.X = (_cornerOffsetX[0 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate0.Y = (_cornerOffsetY[0 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate1.X = (_cornerOffsetX[1 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate1.Y = (_cornerOffsetY[1 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate2.X = (_cornerOffsetX[2 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate2.Y = (_cornerOffsetY[2 ^ effects] * sourceH * mod.Y) + sourceY;
                vertex.TextureCoordinate3.X = (_cornerOffsetX[3 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate3.Y = (_cornerOffsetY[3 ^ effects] * sourceH * mod.Y) + sourceY;
                vertex.TextureCoordinate0.Z = 0;
                vertex.TextureCoordinate1.Z = 0;
                vertex.TextureCoordinate2.Z = 0;
                vertex.TextureCoordinate3.Z = 0;

                vertex.Normal0.X = 0;
                vertex.Normal0.Y = 0;
                vertex.Normal0.Z = 1;

                vertex.Normal1.X = 0;
                vertex.Normal1.Y = 0;
                vertex.Normal1.Z = 1;

                vertex.Normal2.X = 0;
                vertex.Normal2.Y = 0;
                vertex.Normal2.Z = 1;

                vertex.Normal3.X = 0;
                vertex.Normal3.Y = 0;
                vertex.Normal3.Z = 1;

                vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = hue;

                SetSurface(ref vertex, surface);
                PushSprite(texture, surfaceSet: true);
            }

            if (mod.Z != 0.0f)
            {
                EnsureSize();

                ref PositionNormalTextureColor4 vertex = ref _vertexInfo[_numSprites];

                vertex.Position0.X = position.X;
                vertex.Position0.Y = position.Y + h06;

                vertex.Position1.X = position.X + width;
                vertex.Position1.Y = position.Y + h06;

                vertex.Position2.X = position.X;
                vertex.Position2.Y = position.Y + h09;

                vertex.Position3.X = position.X + width;
                vertex.Position3.Y = position.Y + h09;

                vertex.Position0.Z = depth;
                vertex.Position1.Z = depth;
                vertex.Position2.Z = depth;
                vertex.Position3.Z = depth;

                float sourceX = ((sourceRect.X + 0.5f) / (float)texture.Width);
                float sourceY = ((sourceRect.Y + 0.5f + h06) / (float)texture.Height);
                float sourceW = ((sourceRect.Width - 1f) / (float)texture.Width);
                float sourceH = ((sourceRect.Height - 1f - h06) / (float)texture.Height);

                byte effects = (byte)((flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) & (SpriteEffects)0x03);

                vertex.TextureCoordinate0.X = (_cornerOffsetX[0 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate0.Y = (_cornerOffsetY[0 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate1.X = (_cornerOffsetX[1 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate1.Y = (_cornerOffsetY[1 ^ effects] * sourceH) + sourceY;
                vertex.TextureCoordinate2.X = (_cornerOffsetX[2 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate2.Y = (_cornerOffsetY[2 ^ effects] * sourceH * mod.Z) + sourceY;
                vertex.TextureCoordinate3.X = (_cornerOffsetX[3 ^ effects] * sourceW) + sourceX;
                vertex.TextureCoordinate3.Y = (_cornerOffsetY[3 ^ effects] * sourceH * mod.Z) + sourceY;
                vertex.TextureCoordinate0.Z = 0;
                vertex.TextureCoordinate1.Z = 0;
                vertex.TextureCoordinate2.Z = 0;
                vertex.TextureCoordinate3.Z = 0;

                vertex.Normal0.X = 0;
                vertex.Normal0.Y = 0;
                vertex.Normal0.Z = 1;

                vertex.Normal1.X = 0;
                vertex.Normal1.Y = 0;
                vertex.Normal1.Z = 1;

                vertex.Normal2.X = 0;
                vertex.Normal2.Y = 0;
                vertex.Normal2.Z = 1;

                vertex.Normal3.X = 0;
                vertex.Normal3.Y = 0;
                vertex.Normal3.Z = 1;

                vertex.Hue0 = vertex.Hue1 = vertex.Hue2 = vertex.Hue3 = hue;

                SetSurface(ref vertex, surface);
                PushSprite(texture, surfaceSet: true);
            }
        }

        public void DrawTiled
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Rectangle sourceRectangle,
            Vector3 hue
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            int h = destinationRectangle.Height;

            Rectangle rect = sourceRectangle;
            var pos = new Vector2(destinationRectangle.X, destinationRectangle.Y);

            while (h > 0)
            {
                pos.X = destinationRectangle.X;
                int w = destinationRectangle.Width;

                rect.Height = Math.Min(h, sourceRectangle.Height);

                while (w > 0)
                {
                    rect.Width = Math.Min(w, sourceRectangle.Width);

                    Draw
                    (
                        texture,
                        pos,
                        rect,
                        hue
                    );

                    w -= sourceRectangle.Width;
                    pos.X += sourceRectangle.Width;
                }

                h -= sourceRectangle.Height;
                pos.Y += sourceRectangle.Height;
            }
        }

        /// <summary>
        /// Tiled draw where the tile itself is scaled by <paramref name="scale"/>. The default
        /// <see cref="DrawTiled(Texture2D, Rectangle, Rectangle, Vector3)"/> always steps by the native
        /// texture size, which repeats the texture (and any edges baked into it) across a scaled area.
        /// This variant steps by the scaled tile size so a scaled control renders one scaled tile, with
        /// edges landing on the scaled bounds instead of the native ones.
        /// </summary>
        public void DrawTiled
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Rectangle sourceRectangle,
            Vector3 hue,
            float scale
        )
        {
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            if (scale <= 0f || Math.Abs(scale - 1f) < 0.0001f)
            {
                DrawTiled(texture, destinationRectangle, sourceRectangle, hue);
                return;
            }

            int tileW = Math.Max(1, (int)(sourceRectangle.Width * scale));
            int tileH = Math.Max(1, (int)(sourceRectangle.Height * scale));

            var scaleVec = new Vector2(scale, scale);
            var pos = new Vector2(destinationRectangle.X, destinationRectangle.Y);

            int h = destinationRectangle.Height;
            Rectangle rect = sourceRectangle;

            while (h > 0)
            {
                // Source height for this row, scaled down from the remaining destination height so the
                // final (partial) tile only draws the part of the texture that fits.
                rect.Height = h >= tileH ? sourceRectangle.Height : Math.Clamp((int)(h / scale), 1, sourceRectangle.Height);

                pos.X = destinationRectangle.X;
                int w = destinationRectangle.Width;

                while (w > 0)
                {
                    rect.Width = w >= tileW ? sourceRectangle.Width : Math.Clamp((int)(w / scale), 1, sourceRectangle.Width);

                    Draw
                    (
                        texture,
                        pos,
                        rect,
                        hue,
                        0f,
                        Vector2.Zero,
                        scaleVec,
                        SpriteEffects.None,
                        0f
                    );

                    w -= tileW;
                    pos.X += tileW;
                }

                h -= tileH;
                pos.Y += tileH;
            }
        }

        public bool DrawRectangle
        (
            Texture2D texture,
            int x,
            int y,
            int width,
            int height,
            Vector3 hue,
            float depth = 0f
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return false;
            }

            var rect = new Rectangle(x, y, width, 1);
            Draw(texture, rect, null, hue, 0f, Vector2.Zero, SpriteEffects.None, depth);

            rect.X += width;
            rect.Width = 1;
            rect.Height += height;
            Draw(texture, rect, null, hue, 0f, Vector2.Zero, SpriteEffects.None, depth);

            rect.X = x;
            rect.Y = y + height;
            rect.Width = width;
            rect.Height = 1;
            Draw(texture, rect, null, hue, 0f, Vector2.Zero, SpriteEffects.None, depth);

            rect.X = x;
            rect.Y = y;
            rect.Width = 1;
            rect.Height = height;
            Draw(texture, rect, null, hue, 0f, Vector2.Zero, SpriteEffects.None, depth);

            return true;
        }

        public void DrawLine
        (
            Texture2D texture,
            Vector2 start,
            Vector2 end,
            Vector3 color,
            float stroke,
            float depth
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            float radians = ClassicUO.Utility.MathHelper.AngleBetweenVectors(start, end);
            Vector2.Distance(ref start, ref end, out float length);

            Draw
            (
                texture,
                start,
                texture.Bounds,
                color,
                radians,
                Vector2.Zero,
                new Vector2(length, stroke),
                SpriteEffects.None,
                depth
            );
        }

        public void Draw
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Vector3 color,
            float layerDepth
        ) =>
            AddSprite(
                texture,
                0.0f,
                0.0f,
                1.0f,
                1.0f,
                destinationRectangle.X,
                destinationRectangle.Y,
                destinationRectangle.Width,
                destinationRectangle.Height,
                color,
                0.0f,
                0.0f,
                0.0f,
                1.0f,
                layerDepth,
                0
            );

        public void Draw
        (
            Texture2D texture,
            Vector2 position,
            Vector3 color
        ) => AddSprite(texture, 0f, 0f, 1f, 1f, position.X, position.Y, texture.Width, texture.Height, color, 0f, 0f, 0f, 1f, 0f, 0);

        public void Draw
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 color
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            float destW, destH;

            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = sourceRectangle.Value.Width / (float)texture.Width;
                sourceH = sourceRectangle.Value.Height / (float)texture.Height;
                destW = sourceRectangle.Value.Width;
                destH = sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                destW = texture.Width;
                destH = texture.Height;
            }

            AddSprite(texture, sourceX, sourceY, sourceW, sourceH, position.X, position.Y, destW, destH, color, 0.0f, 0.0f, 0.0f, 1.0f, 0.0f, 0);
        }

        public void Draw
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 color,
            float rotation,
            Vector2 origin,
            float scale,
            SpriteEffects effects,
            float layerDepth,
            SurfaceLighting surface = default
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            float destW = scale;
            float destH = scale;

            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(Math.Abs(sourceRectangle.Value.Width), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(Math.Abs(sourceRectangle.Value.Height), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Height;
                destW *= sourceRectangle.Value.Width;
                destH *= sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                destW *= texture.Width;
                destH *= texture.Height;
            }

            int vertexIndex = _numSprites;
            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                position.X,
                position.Y,
                destW,
                destH,
                color,
                origin.X / sourceW / (float)texture.Width,
                origin.Y / sourceH / (float)texture.Height,
                (float)Math.Sin(rotation),
                (float)Math.Cos(rotation),
                layerDepth,
                (byte)(effects & (SpriteEffects)0x03)
            );
            if (_numSprites != vertexIndex)
                SetSurface(ref _vertexInfo[vertexIndex], surface);
        }

        public void Draw
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 color,
            float rotation,
            Vector2 origin,
            Vector2 scale,
            SpriteEffects effects,
            float layerDepth,
            float farBlend = 0f,
            SurfaceLighting surface = default
        ) => Draw(texture, position, sourceRectangle, color, rotation, origin, scale, effects, layerDepth, farBlend, surface, null);

        public void Draw
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 color,
            float rotation,
            Vector2 origin,
            Vector2 scale,
            SpriteEffects effects,
            float layerDepth,
            float farBlend,
            SurfaceLighting surface,
            Vector4? vertexDepths
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(Math.Abs(sourceRectangle.Value.Width), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(Math.Abs(sourceRectangle.Value.Height), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Height;
                scale.X *= sourceRectangle.Value.Width;
                scale.Y *= sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                scale.X *= texture.Width;
                scale.Y *= texture.Height;
            }

            int vertexIndex = _numSprites;
            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                position.X,
                position.Y,
                scale.X,
                scale.Y,
                color,
                origin.X / sourceW / (float)texture.Width,
                origin.Y / sourceH / (float)texture.Height,
                (float)Math.Sin(rotation),
                (float)Math.Cos(rotation),
                layerDepth,
                (byte)(effects & (SpriteEffects)0x03)
            );
            if (_numSprites != vertexIndex)
            {
                SetSurface(ref _vertexInfo[vertexIndex], surface);
                if (farBlend > 0f && sourceRectangle.HasValue)
                    SetFarVariant(ref _vertexInfo[vertexIndex], sourceRectangle.Value.Height, farBlend);
                if (vertexDepths.HasValue)
                    SetVertexDepths(ref _vertexInfo[vertexIndex], vertexDepths.Value);
            }
        }

        public void Draw
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Vector3 color
        ) => AddSprite(
                texture,
                0.0f,
                0.0f,
                1.0f,
                1.0f,
                destinationRectangle.X,
                destinationRectangle.Y,
                destinationRectangle.Width,
                destinationRectangle.Height,
                color,
                0.0f,
                0.0f,
                0.0f,
                1.0f,
                0.0f,
                0
            );

        public void Draw
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Rectangle? sourceRectangle,
            Vector3 color
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = sourceRectangle.Value.Width / (float)texture.Width;
                sourceH = sourceRectangle.Value.Height / (float)texture.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
            }

            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                destinationRectangle.X,
                destinationRectangle.Y,
                destinationRectangle.Width,
                destinationRectangle.Height,
                color,
                0.0f,
                0.0f,
                0.0f,
                1.0f,
                0.0f,
                0
            );
        }

        public void Draw
        (
            Texture2D texture,
            Rectangle destinationRectangle,
            Rectangle? sourceRectangle,
            Vector3 color,
            float rotation,
            Vector2 origin,
            SpriteEffects effects,
            float layerDepth
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(
                    Math.Abs(sourceRectangle.Value.Width),
                    Utility.MathHelper.MachineEpsilonFloat
                ) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(
                    Math.Abs(sourceRectangle.Value.Height),
                    Utility.MathHelper.MachineEpsilonFloat
                ) / (float)texture.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
            }

            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                destinationRectangle.X,
                destinationRectangle.Y,
                destinationRectangle.Width,
                destinationRectangle.Height,
                color,
                origin.X / sourceW / (float)texture.Width,
                origin.Y / sourceH / (float)texture.Height,
                (float)Math.Sin(rotation),
                (float)Math.Cos(rotation),
                layerDepth,
                (byte)(effects & (SpriteEffects)0x03)
            );
        }

        public void DrawOutlined
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 hue,
            Vector3 outlineColor,
            float rotation,
            Vector2 origin,
            Vector2 scale,
            SpriteEffects effects,
            float layerDepth
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(Math.Abs(sourceRectangle.Value.Width), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(Math.Abs(sourceRectangle.Value.Height), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Height;
                scale.X *= sourceRectangle.Value.Width;
                scale.Y *= sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                scale.X *= texture.Width;
                scale.Y *= texture.Height;
            }

            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                position.X,
                position.Y,
                scale.X,
                scale.Y,
                hue,
                origin.X / sourceW / (float)texture.Width,
                origin.Y / sourceH / (float)texture.Height,
                (float)Math.Sin(rotation),
                (float)Math.Cos(rotation),
                layerDepth,
                (byte)(effects & (SpriteEffects)0x03),
                outlineColor
            );
        }

        public void DrawOutlined
        (
            Texture2D texture,
            Vector2 position,
            Rectangle? sourceRectangle,
            Vector3 hue,
            Vector3 outlineColor,
            float rotation,
            Vector2 origin,
            float scale,
            SpriteEffects effects,
            float layerDepth
        )
        {
            float sourceX, sourceY, sourceW, sourceH;
            float destW = scale;
            float destH = scale;

            if (sourceRectangle.HasValue)
            {
                sourceX = sourceRectangle.Value.X / (float)texture.Width;
                sourceY = sourceRectangle.Value.Y / (float)texture.Height;
                sourceW = Math.Sign(sourceRectangle.Value.Width) * Math.Max(Math.Abs(sourceRectangle.Value.Width), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Width;
                sourceH = Math.Sign(sourceRectangle.Value.Height) * Math.Max(Math.Abs(sourceRectangle.Value.Height), Utility.MathHelper.MachineEpsilonFloat) / (float)texture.Height;
                destW *= sourceRectangle.Value.Width;
                destH *= sourceRectangle.Value.Height;
            }
            else
            {
                sourceX = 0.0f;
                sourceY = 0.0f;
                sourceW = 1.0f;
                sourceH = 1.0f;
                destW *= texture.Width;
                destH *= texture.Height;
            }

            AddSprite
            (
                texture,
                sourceX,
                sourceY,
                sourceW,
                sourceH,
                position.X,
                position.Y,
                destW,
                destH,
                hue,
                origin.X / sourceW / (float)texture.Width,
                origin.Y / sourceH / (float)texture.Height,
                (float)Math.Sin(rotation),
                (float)Math.Cos(rotation),
                layerDepth,
                (byte)(effects & (SpriteEffects)0x03),
                outlineColor
            );
        }

        private void AddSprite
        (
            Texture2D texture,
            float sourceX,
            float sourceY,
            float sourceW,
            float sourceH,
            float destinationX,
            float destinationY,
            float destinationW,
            float destinationH,
            Vector3 color,
            float originX,
            float originY,
            float rotationSin,
            float rotationCos,
            float depth,
            byte effects
        ) =>
            AddSprite(texture, sourceX, sourceY, sourceW, sourceH, destinationX, destinationY, destinationW, destinationH, color, originX, originY, rotationSin, rotationCos, depth, effects, null);

        private void AddSprite
        (
            Texture2D texture,
            float sourceX,
            float sourceY,
            float sourceW,
            float sourceH,
            float destinationX,
            float destinationY,
            float destinationW,
            float destinationH,
            Vector3 color,
            float originX,
            float originY,
            float rotationSin,
            float rotationCos,
            float depth,
            byte effects,
            Vector3? normal
        )
        {
            // Skip if texture is null or disposed
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            EnsureSize();

            SetVertex
            (
                ref _vertexInfo[_numSprites],
                sourceX, sourceY, sourceW, sourceH,
                destinationX, destinationY, destinationW, destinationH,
                color,
                originX, originY,
                rotationSin, rotationCos,
                depth, effects,
                normal
            );

            PushSprite(texture);
        }


        public void Begin() => Begin(null, Matrix.Identity);

        public void Begin(Effect effect) => Begin(effect, Matrix.Identity);

        public void Begin(Effect customEffect, Matrix transform_matrix)
        {
            EnsureNotStarted();
            _started = true;
            TextureSwitches = 0;
            FlushesDone = 0;

            _customEffect = customEffect;
            _transformMatrix = transform_matrix;
        }

        public void End()
        {
            EnsureStarted();
            Flush();
            _started = false;
            _customEffect = null;
        }

        // Called after transparent objects have contributed their lights and shadows.
        // Only the pending batch shares all render state and has not yet been uploaded.
        public void CompactTransparentBatch()
        {
            if (_customEffect != null || _numSprites == 0) return;
            var viewport = GraphicsDevice.Viewport;
            int before = _numSprites;
            _numSprites = CompactTransparent(_textureInfo, _vertexInfo, before, _transformMatrix,
                viewport.Width, viewport.Height, out int merged);
            Profiler.Count("TransparentCulled", before - _numSprites);
            Profiler.Count("TransparentMerged", merged);
        }

        internal static int CompactTransparent<T>(T[] textures, PositionNormalTextureColor4[] vertices,
            int count, in Matrix m, int width, int height, out int merged) where T : class
        {
            merged = 0;
            // IsometricWorld uses an orthographic projection. Require an axis-aligned
            // positive scale and translation, without depth-dependent XY or perspective.
            if (count > MAX_SPRITES || width <= 0 || height <= 0 ||
                !(m.M11 > 0 && m.M22 > 0) || m.M12 != 0 || m.M21 != 0 ||
                m.M31 != 0 || m.M32 != 0 || m.M14 != 0 || m.M24 != 0 || m.M34 != 0 || m.M44 != 1)
                return count;

            Span<Vector4> bounds = stackalloc Vector4[count];
            int visible = 0;
            for (int i = 0; i < count; i++)
            {
                ref readonly var v = ref vertices[i];
                var a = Vector3.Min(Vector3.Min(v.Position0, v.Position1), Vector3.Min(v.Position2, v.Position3));
                var b = Vector3.Max(Vector3.Max(v.Position0, v.Position1), Vector3.Max(v.Position2, v.Position3));
                // Cover shader pixel offsets, subpixel snapping and rounding on both sides.
                var box = new Vector4(a.X * m.M11 + m.M41 - 2, a.Y * m.M22 + m.M42 - 2,
                    b.X * m.M11 + m.M41 + 2, b.Y * m.M22 + m.M42 + 2);
                if (box.Z < 0 || box.W < 0 || box.X > width || box.Y > height) continue;
                bounds[visible] = box;
                if (visible != i)
                {
                    vertices[visible] = v;
                    textures[visible] = textures[i];
                }
                visible++;
            }

            // Move a singleton next to the nearest earlier matching texture only
            // when every quad it crosses is disjoint. Never split an existing run.
            for (int i = 2; i < visible; i++)
            {
                T texture = textures[i];
                if (textures[i - 1] == texture || (i + 1 < visible && textures[i + 1] == texture)) continue;
                Vector4 box = bounds[i];
                int limit = Math.Max(0, i - 24);
                for (int j = i - 1; j > limit; j--)
                {
                    Vector4 other = bounds[j];
                    if (!(box.Z < other.X || box.W < other.Y || box.X > other.Z || box.Y > other.W)) break;
                    if (textures[j - 1] != texture) continue;

                    var sprite = vertices[i];
                    vertices.AsSpan(j, i - j).CopyTo(vertices.AsSpan(j + 1));
                    textures.AsSpan(j, i - j).CopyTo(textures.AsSpan(j + 1));
                    bounds[j..i].CopyTo(bounds[(j + 1)..]);
                    vertices[j] = sprite;
                    textures[j] = texture;
                    bounds[j] = box;
                    merged++;
                    break;
                }
            }
            return visible;
        }

        /// <summary>
        /// Flushes pending draw calls to the GPU without ending the batch.
        /// Use this before rendering with an external pipeline (e.g. Myra) so that
        /// previously queued sprites are committed before the external render runs.
        /// </summary>
        public void FlushBatch() => Flush();

        private void SetVertex
        (
            ref PositionNormalTextureColor4 sprite,
            float sourceX,
            float sourceY,
            float sourceW,
            float sourceH,
            float destinationX,
            float destinationY,
            float destinationW,
            float destinationH,
            Vector3 color,
            float originX,
            float originY,
            float rotationSin,
            float rotationCos,
            float depth,
            byte effects,
            Vector3? normal = null
        )
        {
            float cornerX = -originX * destinationW;
            float cornerY = -originY * destinationH;
            sprite.Position0.X = ((-rotationSin * cornerY) + (rotationCos * cornerX) + destinationX);
            sprite.Position0.Y = ((rotationCos * cornerY) + (rotationSin * cornerX) + destinationY);

            cornerX = (1.0f - originX) * destinationW;
            cornerY = -originY * destinationH;
            sprite.Position1.X = ((-rotationSin * cornerY) + (rotationCos * cornerX) + destinationX);
            sprite.Position1.Y = ((rotationCos * cornerY) + (rotationSin * cornerX) + destinationY);

            cornerX = -originX * destinationW;
            cornerY = (1.0f - originY) * destinationH;
            sprite.Position2.X = ((-rotationSin * cornerY) + (rotationCos * cornerX) + destinationX);
            sprite.Position2.Y = ((rotationCos * cornerY) + (rotationSin * cornerX) + destinationY);

            cornerX = (1.0f - originX) * destinationW;
            cornerY = (1.0f - originY) * destinationH;
            sprite.Position3.X = ((-rotationSin * cornerY) + (rotationCos * cornerX) + destinationX);
            sprite.Position3.Y = ((rotationCos * cornerY) + (rotationSin * cornerX) + destinationY);


            sprite.TextureCoordinate0.X = (_cornerOffsetX[0 ^ effects] * sourceW) + sourceX;
            sprite.TextureCoordinate0.Y = (_cornerOffsetY[0 ^ effects] * sourceH) + sourceY;
            sprite.TextureCoordinate1.X = (_cornerOffsetX[1 ^ effects] * sourceW) + sourceX;
            sprite.TextureCoordinate1.Y = (_cornerOffsetY[1 ^ effects] * sourceH) + sourceY;
            sprite.TextureCoordinate2.X = (_cornerOffsetX[2 ^ effects] * sourceW) + sourceX;
            sprite.TextureCoordinate2.Y = (_cornerOffsetY[2 ^ effects] * sourceH) + sourceY;
            sprite.TextureCoordinate3.X = (_cornerOffsetX[3 ^ effects] * sourceW) + sourceX;
            sprite.TextureCoordinate3.Y = (_cornerOffsetY[3 ^ effects] * sourceH) + sourceY;

            sprite.TextureCoordinate0.Z = 0;
            sprite.TextureCoordinate1.Z = 0;
            sprite.TextureCoordinate2.Z = 0;
            sprite.TextureCoordinate3.Z = 0;


            sprite.Position0.Z = depth;
            sprite.Position1.Z = depth;
            sprite.Position2.Z = depth;
            sprite.Position3.Z = depth;


            sprite.Hue0 = color;
            sprite.Hue1 = color;
            sprite.Hue2 = color;
            sprite.Hue3 = color;

            Vector3 n = normal ?? new Vector3(0, 0, 1);

            sprite.Normal0 = n;
            sprite.Normal1 = n;
            sprite.Normal2 = n;
            sprite.Normal3 = n;
        }


        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private void EnsureSize()
        {
            EnsureStarted();

            //if (_numSprites >= MAX_SPRITES)
            //{
            //    Flush();
            //}

            if (_numSprites >= _vertexInfo.Length)
            {
                //Flush();

                int newMax = _vertexInfo.Length + MAX_SPRITES;
                Array.Resize(ref _vertexInfo, newMax);
                Array.Resize(ref _textureInfo, newMax);
            }
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private bool PushSprite(Texture2D texture, bool surfaceSet = false)
        {
            if (texture == null || texture.IsDisposed)
            {
                return false;
            }

            EnsureSize();
            if (!surfaceSet) SetSurface(ref _vertexInfo[_numSprites], default);
            if (_spriteDepthSlope != 0 || _spritePlaneScale != 1f)
            {
                ref var sprite = ref _vertexInfo[_numSprites];
                ConfigureSpriteVertex(ref sprite.Position0);
                ConfigureSpriteVertex(ref sprite.Position1);
                ConfigureSpriteVertex(ref sprite.Position2);
                ConfigureSpriteVertex(ref sprite.Position3);
            }
            _textureInfo[_numSprites++] = texture;

            return true;
        }

        private void ConfigureSpriteVertex(ref Vector3 position)
        {
            if (_spritePlaneScale != 1f)
            {
                position.X = _spritePlaneAnchor.X + (position.X - _spritePlaneAnchor.X) * _spritePlaneScale;
                position.Y = _spritePlaneAnchor.Y + (position.Y - _spritePlaneAnchor.Y) * _spritePlaneScale;
            }
            position.Z += (position.Y - _spritePlaneAnchor.Y) * _spriteDepthSlope;
        }

        private void ApplyStates()
        {
            GraphicsDevice.BlendState = _blendState;
            GraphicsDevice.DepthStencilState = _stencil;
            GraphicsDevice.RasterizerState = _rasterizerState;
            GraphicsDevice.SamplerStates[0] = _sampler;
            GraphicsDevice.SamplerStates[1] = SamplerState.PointClamp;
            GraphicsDevice.SamplerStates[2] = SamplerState.PointClamp;
            GraphicsDevice.SamplerStates[SpareTextureSlot] = _spareSampler;

            // Other effects can reuse these units between sprite batches.
            if (_huePalette != null && GraphicsDevice.Textures[1] != _huePalette)
                GraphicsDevice.Textures[1] = _huePalette;
            if (_lightPalette != null && GraphicsDevice.Textures[2] != _lightPalette)
                GraphicsDevice.Textures[2] = _lightPalette;

            GraphicsDevice.Indices = _indexBuffer;
            GraphicsDevice.SetVertexBuffer(_vertexBuffer);



            _projectionMatrix.M11 = (float)(2.0 / GraphicsDevice.Viewport.Width);
            _projectionMatrix.M22 = (float)(-2.0 / GraphicsDevice.Viewport.Height);

            Matrix matrix = _projectionMatrix;
            Matrix.CreateOrthographicOffCenter
            (
                0f,
                GraphicsDevice.Viewport.Width,
                GraphicsDevice.Viewport.Height,
                0,
                _projectionZNear,
                _projectionZFar,
                out matrix
            );
            Matrix.Multiply(ref _transformMatrix, ref matrix, out matrix);


            //Matrix halfPixelOffset = Matrix.CreateTranslation(-0.5f, -0.5f, 0);
            //Matrix.Multiply(ref halfPixelOffset, ref matrix, out matrix);

            _basicUOEffect.WorldMatrix.SetValue(Matrix.Identity);
            _basicUOEffect.Viewport.SetValue(new Vector2(GraphicsDevice.Viewport.Width, GraphicsDevice.Viewport.Height));
            _basicUOEffect.MatrixTransform.SetValue(matrix);
            _basicUOEffect.Pass.Apply();
        }

        private void Flush()
        {
            if (_residentStart < 0 || _pending == null)
            {
                FlushCore();
                return;
            }
            try
            {
                FlushCore();
            }
            catch
            {
                Array.Clear(_pending);
                throw;
            }
            finally
            {
                _residentStart = -1;
            }
        }

        private void FlushCore()
        {
            if (_numSprites == 0)
            {
                return;
            }

            // CPU time at the point of submission, including any driver stalls.
            // A flush can submit sprites queued by an earlier profiler context.
            using var flush = Profiler.Measure("BatchFlush");
            int previousSwitches = TextureSwitches;
            int binds = 0, calls = 0, surfaces = 0;
            Profiler.Count("Flushes");
            Profiler.Count("Sprites", _numSprites);
            using (Profiler.Measure("BatchStates"))
                ApplyStates();

            int arrayOffset = 0;
        nextbatch:
            ++FlushesDone;

            int batchSize = Math.Min(_numSprites, MAX_SPRITES);
            int groups, baseOff;
            using (Profiler.Measure("VertexUpload"))
            {
                if (_residentStart >= 0 && _pending != null && arrayOffset + batchSize <= _pending.Length)
                {
                    groups = BindResident(arrayOffset, batchSize);
                    baseOff = 0;
                }
                else
                {
                    if (_residentStart >= 0) GraphicsDevice.SetVertexBuffer(_vertexBuffer);
                    groups = PreparePages(arrayOffset, batchSize);
                    baseOff = BindVertexPage(arrayOffset, batchSize);
                }
            }
            if (groups != 0)
            {
                DrawPages(groups, arrayOffset, baseOff, ref binds, ref calls, ref surfaces);
                goto chunkDone;
            }

            int offset = 0;

            Texture2D curTexture = _textureInfo[arrayOffset];

            for (int i = 1; i < batchSize; ++i)
            {
                Texture2D tex = _textureInfo[arrayOffset + i];

                if (tex != curTexture)
                {
                    ++TextureSwitches;
                    // Only draw if we have a valid texture
                    if (curTexture != null && !curTexture.IsDisposed)
                    {
                        InternalDraw(curTexture, baseOff + offset, i - offset, ref binds, ref calls, ref surfaces);
                    }
                    curTexture = tex;
                    offset = i;
                }
            }

            // Only draw the final batch if we have a valid texture
            if (curTexture != null && !curTexture.IsDisposed)
            {
                InternalDraw(curTexture, baseOff + offset, batchSize - offset, ref binds, ref calls, ref surfaces);
            }

        chunkDone:
            if (_numSprites > MAX_SPRITES)
            {
                _numSprites -= MAX_SPRITES;
                arrayOffset += MAX_SPRITES;
                goto nextbatch;
            }

            // Matches TextureSwitches semantics: changes within a vertex chunk only.
            Profiler.Count("TextureBinds", binds);
            Profiler.Count("DrawCalls", calls);
            if (surfaces != 0) Profiler.Count("SurfaceBinds", surfaces);
            Profiler.Count("TextureSwitches", TextureSwitches - previousSwitches);
            _numSprites = 0;
        }

        [MethodImpl(MethodImplOptions.AggressiveInlining)]
        private void InternalDraw(Texture texture, int baseSprite, int batchSize, ref int binds, ref int calls, ref int surfaces)
        {
            if (texture == null || texture.IsDisposed)
            {
                return;
            }

            if (texture is Texture2D tex2d)
            {
                _basicUOEffect.TexelSize.SetValue(new Vector2(1f / tex2d.Width, 1f / tex2d.Height));
                _basicUOEffect.Pass.Apply();
            }

            ++binds;
            GraphicsDevice.Textures[0] = texture;
            GraphicsDevice.SamplerStates[0] = texture is Texture2D sprite && _linearTextures.Contains(sprite)
                ? SamplerState.LinearClamp : _sampler;
            if (_customEffect == null)
            {
                GraphicsDevice.Textures[SurfaceTextureSlot] = texture is Texture2D color &&
                    _surfaceMaps.TryGetValue(color, out var maps) ? maps : null;
                if (Profiler.Enabled && GraphicsDevice.Textures[SurfaceTextureSlot] != null)
                    ++surfaces;
                GraphicsDevice.SamplerStates[SurfaceTextureSlot] = GraphicsDevice.SamplerStates[0];
            }

            if (_customEffect != null)
            {
                foreach (EffectPass pass in _customEffect.CurrentTechnique.Passes)
                {
                    pass.Apply();
                    ++calls;
                    GraphicsDevice.DrawIndexedPrimitives
                    (
                        PrimitiveType.TriangleList,
                        baseSprite << 2,
                        0,
                        batchSize << 2,
                        0,
                        batchSize << 1
                    );
                }
            }
            else
            {
                ++calls;
                GraphicsDevice.DrawIndexedPrimitives
                (
                    PrimitiveType.TriangleList,
                    baseSprite << 2,
                    0,
                    batchSize << 2,
                    0,
                    batchSize << 1
                );
            }
        }

        public bool ClipBegin(int x, int y, int width, int height)
        {
            if (width <= 0 || height <= 0)
            {
                return false;
            }

            Rectangle scissor = ScissorStack.CalculateScissors
            (
                TransformMatrix,
                x,
                y,
                width,
                height
            );

            return ClipBeginViewport(scissor);
        }

        public bool ClipBeginViewport(Rectangle scissor)
        {
            if (scissor.Width <= 0 || scissor.Height <= 0)
                return false;

            Flush();

            if (ScissorStack.PushScissors(GraphicsDevice, scissor))
            {
                EnableScissorTest(true);

                return true;
            }

            return false;
        }

        public void ClipEnd()
        {
            EnableScissorTest(false);
            ScissorStack.PopScissors(GraphicsDevice);

            Flush();
        }

        public void EnableScissorTest(bool enable)
        {
            bool rasterize = GraphicsDevice.RasterizerState.ScissorTestEnable;

            if (ScissorStack.HasScissors)
            {
                enable = true;
            }

            if (enable == rasterize)
            {
                return;
            }

            Flush();

            GraphicsDevice.RasterizerState.ScissorTestEnable = enable;
        }

        public void SetBlendState(BlendState blend)
        {
            Flush();

            _blendState = blend ?? BlendState.AlphaBlend;
        }

        public void SetStencil(DepthStencilState stencil)
        {
            Flush();

            _stencil = stencil ?? Stencil;
        }

        /// <summary>
        /// Overrides the near/far planes of the orthographic projection so that sprite depth
        /// (Position.Z) values in [near, far] fill the entire depth buffer. Narrowing the range to
        /// the world's actual depth span reclaims Z-buffer precision and reduces z-fighting.
        /// Call <see cref="ResetProjectionDepthRange"/> to restore the default range.
        /// </summary>
        public void SetProjectionDepthRange(float near, float far)
        {
            if (_projectionZNear == near && _projectionZFar == far)
            {
                return;
            }

            Flush();

            _projectionZNear = near;
            _projectionZFar = far;
        }

        /// <summary>
        /// Restores the default (legacy short-range) projection depth planes.
        /// </summary>
        public void ResetProjectionDepthRange() => SetProjectionDepthRange(short.MinValue, short.MaxValue);

        public void SetTextureLinearSampling(Texture2D texture, bool enabled)
        {
            if (enabled) _linearTextures.Add(texture);
            else _linearTextures.Remove(texture);
        }

        public SamplerState CurrentSampler => _sampler;

        public void SetSampler(SamplerState sampler)
        {
            Flush();

            _sampler = sampler ?? SamplerState.PointClamp;
        }

        /// <summary>
        /// Sets the sampler for <see cref="SpareTextureSlot"/>, the one slot no built-in shader
        /// binds. The other three carry the draw texture and the two hue lookup tables, which are
        /// index lookups and must stay point-sampled.
        /// </summary>
        /// <param name="sampler">The sampler to use, or null to restore point sampling.</param>
        public void SetSpareSampler(SamplerState sampler)
        {
            Flush();

            _spareSampler = sampler ?? SamplerState.PointClamp;
        }

        private unsafe int UpdateVertexBuffer(int start, int count)
        {
            int offset;
            SetDataOptions hint;

            if (_currentBufferPosition + count > MAX_SPRITES)
            {
                offset = 0;
                hint = SetDataOptions.Discard;
            }
            else
            {
                offset = _currentBufferPosition;
                hint = SetDataOptions.NoOverwrite;
            }

            fixed (PositionNormalTextureColor4* p = &_vertexInfo[start])
            {
                _vertexBuffer.SetDataPointerEXT
                (
                    offset * PositionNormalTextureColor4.SIZE_IN_BYTES,
                    (IntPtr)p,
                    count * PositionNormalTextureColor4.SIZE_IN_BYTES,
                    hint
                );
            }

            _currentBufferPosition = offset + count;

            return offset;
        }

        private static short[] GenerateIndexArray()
        {
            short[] result = new short[MAX_INDICES];

            for (int i = 0, j = 0; i < MAX_INDICES; i += 6, j += 4)
            {
                result[i] = (short)j;
                result[i + 1] = (short)(j + 1);
                result[i + 2] = (short)(j + 2);
                result[i + 3] = (short)(j + 1);
                result[i + 4] = (short)(j + 3);
                result[i + 5] = (short)(j + 2);
            }

            return result;
        }

        [Conditional("DEBUG")]
        private void EnsureStarted()
        {
            if (!_started)
            {
                throw new InvalidOperationException();
            }
        }

        [Conditional("DEBUG")]
        private void EnsureNotStarted()
        {
            if (_started)
            {
                throw new InvalidOperationException();
            }
        }


        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        internal struct PositionNormalTextureColor4 : IVertexType
        {
            public Vector3 Position0;
            public Vector3 Normal0;
            public Vector3 TextureCoordinate0;
            public Vector3 Hue0;
            public Vector4 Surface0;
            public Vector4 PointLight0;
            public float Page0;

            public Vector3 Position1;
            public Vector3 Normal1;
            public Vector3 TextureCoordinate1;
            public Vector3 Hue1;
            public Vector4 Surface1;
            public Vector4 PointLight1;
            public float Page1;

            public Vector3 Position2;
            public Vector3 Normal2;
            public Vector3 TextureCoordinate2;
            public Vector3 Hue2;
            public Vector4 Surface2;
            public Vector4 PointLight2;
            public float Page2;

            public Vector3 Position3;
            public Vector3 Normal3;
            public Vector3 TextureCoordinate3;
            public Vector3 Hue3;
            public Vector4 Surface3;
            public Vector4 PointLight3;
            public float Page3;

            VertexDeclaration IVertexType.VertexDeclaration => VertexDeclaration;

            private static readonly VertexDeclaration VertexDeclaration = new VertexDeclaration
            (
                new VertexElement(0, VertexElementFormat.Vector3, VertexElementUsage.Position, 0),                          // position
                new VertexElement(sizeof(float) * 3, VertexElementFormat.Vector3, VertexElementUsage.Normal, 0),            // normal
                new VertexElement(sizeof(float) * 6, VertexElementFormat.Vector3, VertexElementUsage.TextureCoordinate, 0), // tex coord
                new VertexElement(sizeof(float) * 9, VertexElementFormat.Vector3, VertexElementUsage.TextureCoordinate, 1), // hue
                new VertexElement(sizeof(float) * 12, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 2),
                new VertexElement(sizeof(float) * 16, VertexElementFormat.Vector4, VertexElementUsage.TextureCoordinate, 3),
                new VertexElement(sizeof(float) * 20, VertexElementFormat.Single, VertexElementUsage.TextureCoordinate, 4)
            );

            public const int SIZE_IN_BYTES = sizeof(float) * 21 * 4;
        }
    }


    public partial class Resources
    {
        [FileEmbed.FileEmbed("shaders/IsometricWorld2.fxc")]
        public static partial ReadOnlySpan<byte> GetUOShader2();

        [FileEmbed.FileEmbed("shaders/IsometricWorld4.fxc")]
        public static partial ReadOnlySpan<byte> GetUOShader4();

        [FileEmbed.FileEmbed("shaders/IsometricWorld.fxc")]
        public static partial ReadOnlySpan<byte> GetUOShader();

        [FileEmbed.FileEmbed("shaders/xBR.fxc")]
        public static partial ReadOnlySpan<byte> GetXBRShader();

        [FileEmbed.FileEmbed("shaders/FSR.fxc")]
        public static partial ReadOnlySpan<byte> GetFSRShader();

        [FileEmbed.FileEmbed("shaders/ScreenOverlay.fxc")]
        public static partial ReadOnlySpan<byte> GetScreenOverlayShader();
    }
}
