// SPDX-License-Identifier: BSD-2-Clause

using System;
using System.Collections.Generic;
using System.Diagnostics;
using ClassicUO.Input;
using ClassicUO.Assets;
using ClassicUO.Renderer;
using ClassicUO.Utility;
using ClassicUO.Utility.Logging;
using ClassicUO.Utility.Platforms;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Controls
{
    public class HtmlControl : Control
    {
        private RenderedText _gameText;
        private ScrollBarBase _scrollBar;
        private FeGumpText _panel;
        private string _source;
        private int _revision;
        private int _logicalWidth, _logicalHeight;
        private int PanelPadding => HasBackground ? (int)Math.Round(5 * InternalScale) : 0;
        private int ScrollRange => _panel == null
            ? (int)(_gameText.Height * InternalScale) - Height + (HasBackground ? 8 : 0)
            : (int)Math.Ceiling(_panel.Height * InternalScale) - Height + 2 * PanelPadding;

        public HtmlControl(List<string> parts, string[] lines) : this()
        {
            if (parts.Count < 8)
            {
                Log.Error("Invalid HTML Control data. Expected 8 parts, got " + parts.Count + " parts.");
                Log.Error(string.Join(", ", parts));
                return;
            }

            X = int.Parse(parts[1]);
            Y = int.Parse(parts[2]);
            Width = int.Parse(parts[3]);
            Height = int.Parse(parts[4]);
            int textIndex = int.Parse(parts[5]);
            HasBackground = parts[6] == "1";
            HasScrollbar = parts[7] != "0";
            UseFlagScrollbar = HasScrollbar && parts[7] == "2";
            _gameText.IsHTML = true;
            _gameText.MaxWidth = Width - (HasScrollbar ? 16 : 0) - (HasBackground ? 8 : 0);
            IsFromServer = true;

            if(parts.Count > 8 && parts[8] == "1")
                _gameText.FontStyle = FontStyle.BlackBorder;

            if (textIndex >= 0 && textIndex < lines.Length)
            {
                InternalBuild(lines[textIndex], 0);
            }
        }

        public HtmlControl
        (
            int x,
            int y,
            int w,
            int h,
            bool hasbackground,
            bool hasscrollbar,
            bool useflagscrollbar = false,
            string text = "",
            int hue = 0,
            bool ishtml = false,
            byte font = 1,
            bool isunicode = true,
            FontStyle style = FontStyle.None,
            TEXT_ALIGN_TYPE align = TEXT_ALIGN_TYPE.TS_LEFT
        ) : this()
        {
            X = x;
            Y = y;
            Width = w;
            Height = h;
            HasBackground = hasbackground;
            HasScrollbar = hasscrollbar;
            UseFlagScrollbar = useflagscrollbar; //hasscrollbar != 0 && hasscrollbar == 2;

            if (!string.IsNullOrEmpty(text))
            {
                _gameText.IsHTML = ishtml;
                _gameText.FontStyle = style;
                _gameText.Align = align;
                _gameText.Font = font;
                _gameText.IsUnicode = isunicode;
                _gameText.MaxWidth = w - (HasScrollbar ? 16 : 0) - (HasBackground ? 8 : 0);
            }

            InternalBuild(text, hue);
        }

        public HtmlControl()
        {
            _gameText = RenderedText.Create(string.Empty, isunicode: true, font: 1);

            CanMove = true;
        }

        public bool HasScrollbar { get; }

        public bool HasBackground { get; }

        public bool UseFlagScrollbar { get; }

        public int ScrollX { get; set; }

        public int ScrollY { get; set; }

        public string Text
        {
            get => _source ?? _gameText.Text;
            set
            {
                _source = value;
                Reflow();
            }
        }

        private void Reflow()
        {
            _revision = FeGumpText.Revision;
            int width = _logicalWidth - (HasScrollbar ? 16 : 0) - (HasBackground ? 16 : 0);
            int height = _logicalHeight - (HasBackground ? 10 : 0);
            Color color = _gameText.IsHTML
                ? new Color { PackedValue = (_gameText.HTMLColor >> 8) | 0xff000000 }
                : TextBox.ConvertHueToColor(_gameText.Hue);

            _panel = FeGumpText.Create(_source, width, height, color, _gameText.IsHTML,
                HasScrollbar, _gameText.Align, shadow: (_gameText.FontStyle & FontStyle.BlackBorder) != 0);
            string fallback = _source;
            if (fallback?.StartsWith("<FEUI ", StringComparison.Ordinal) == true)
                fallback = fallback.Substring(fallback.IndexOf('>') + 1);
            _gameText.Text = _panel == null ? fallback : string.Empty;
            if (_scrollBar != null)
            {
                _scrollBar.MaxValue = ScrollRange;
                ScrollY = _scrollBar.Value;
            }
        }

        private void InternalBuild(string text, int hue)
        {
            _logicalWidth = Width;
            _logicalHeight = Height;
            _revision = FeGumpText.Revision;
            if (!string.IsNullOrEmpty(text))
            {
                if (_gameText.IsHTML)
                {
                    uint htmlColor = 0xFFFFFFFF;
                    ushort color = 0;

                    if (hue > 0)
                    {
                        if (hue == 0x00FFFFFF || hue == 0xFFFF || hue == 0xFF)
                        {
                            htmlColor = 0xFFFFFFFE;
                        }
                        else
                        {
                            htmlColor = (HuesHelper.Color16To32((ushort)hue) << 8) | 0xFF;
                        }
                    }
                    else if (!HasBackground)
                    {
                        color = 0xFFFF;

                        if (!HasScrollbar)
                        {
                            htmlColor = 0x010101FF;
                        }
                    }
                    else
                    {
                        _gameText.MaxWidth -= 9;
                        htmlColor = 0x010101FF;
                    }

                    _gameText.HTMLColor = htmlColor;
                    _gameText.Hue = color;
                }
                else
                {
                    _gameText.Hue = (ushort)hue;
                }

                _gameText.HasBackgroundColor = !HasBackground;
                _source = text;
                Reflow();
            }

            if (HasBackground)
            {
                Add
                (
                    new ResizePic(0x2486)
                    {
                        Width = Width - (HasScrollbar ? 16 : 0),
                        Height = Height,
                        AcceptMouseInput = false
                    }
                );
            }

            if (UseFlagScrollbar)
            {
                _scrollBar = new ScrollFlag
                {
                    Location = new Point(Width - 14, 0),
                };
            }
            else
            {
                _scrollBar = new ScrollBar(Width - 14, 0, Height);
            }

            _scrollBar.IsVisible = HasScrollbar;
            _scrollBar.Height = Height;
            _scrollBar.MinValue = 0;

            _scrollBar.MaxValue = ScrollRange;

            ScrollY = _scrollBar.Value;

            Add(_scrollBar);

            //if (Width != _gameText.Width)
            //    Width = _gameText.Width;
        }

        public override IGui ApplyScale(double scale, bool scalePosition = true, bool scaleSize = true, bool force = false)
        {
            base.ApplyScale(scale, scalePosition, scaleSize, force);

            // The text texture is rendered at its native size and scaled at draw time, but the
            // background and scrollbar are real children that need to follow the scaled box.
            foreach (IGui child in Children)
            {
                if (child is ResizePic background)
                {
                    background.Width = Width - (HasScrollbar ? 16 : 0);
                    background.Height = Height;
                }
            }

            if (_scrollBar != null)
            {
                _scrollBar.X = Width - 14;
                _scrollBar.Height = Height;
            }

            // Force the scroll range to be recalculated using the scaled content height.
            WantUpdateSize = true;

            return this;
        }

        public override void OnMouseWheel(MouseEventType delta)
        {
            switch (delta)
            {
                case MouseEventType.WheelScrollUp:
                    _scrollBar.Value -= _scrollBar.ScrollStep;

                    break;

                case MouseEventType.WheelScrollDown:
                    _scrollBar.Value += _scrollBar.ScrollStep;

                    break;
            }
        }

        public override void Update()
        {
            if (WantUpdateSize)
            {
                if(_scrollBar != null && _gameText != null)
                {
                    _scrollBar.Height = Height;
                    _scrollBar.MinValue = 0;

                    _scrollBar.MaxValue = ScrollRange;
                }

                //_scrollBar.IsVisible = _scrollBar.MaxValue > _scrollBar.MinValue;
                WantUpdateSize = false;
            }

            if (_scrollBar != null)
            {
                ScrollY = _scrollBar.Value;
            }

            base.Update();
        }

        public override bool Draw(UltimaBatcher2D batcher, int x, int y)
        {
            if (IsDisposed)
            {
                return false;
            }

            if (_revision != FeGumpText.Revision && _source != null)
                Reflow();

            if (batcher.ClipBegin(x, y, Width, Height))
            {
                base.Draw(batcher, x, y);

                int offset = HasBackground ? 4 : 0;

                if (_panel != null)
                {
                    int inset = HasBackground ? (int)Math.Round(8 * InternalScale) : 0;
                    int innerHeight = Height - 2 * PanelPadding;
                    if (batcher.ClipBegin(x + inset, y + PanelPadding, Width - 2 * inset - (HasScrollbar ? 16 : 0), innerHeight))
                    {
                        _panel.Draw(batcher, x + inset - ScrollX, y + PanelPadding, innerHeight, InternalScale, Alpha, HasScrollbar, ScrollY);
                        batcher.ClipEnd();
                    }
                }
                else if (InternalScale == 1.0)
                {
                    _gameText?.Draw
                    (
                        batcher,
                        x + offset,
                        y + offset,
                        ScrollX,
                        ScrollY,
                        Width + ScrollX,
                        Height + ScrollY
                    );
                }
                else
                {
                    // ScrollX/ScrollY are already in scaled display space; the clip region above
                    // keeps the scaled text inside the control bounds.
                    _gameText?.Draw(batcher, x + offset - ScrollX, y + offset - ScrollY, InternalScale, Alpha);
                }

                batcher.ClipEnd();
            }


            return true;
        }

        public override void OnMouseUp(int x, int y, MouseButtonType button)
        {
            if (button == MouseButtonType.Left)
            {
                if (_gameText != null)
                {
                    for (int i = 0; i < _gameText.Links.Count; i++)
                    {
                        WebLinkRect link = _gameText.Links[i];

                        double linkScale = InternalScale;
                        bool inbounds = link.Bounds.Contains(
                            (int)(x / linkScale),
                            (int)(((_scrollBar == null ? 0 : _scrollBar.Value) + y) / linkScale));

                        if (inbounds && Client.Game.UO.FileManager.Fonts.GetWebLink(link.LinkID, out WebLink result))
                        {
                            Log.Info("LINK CLICKED: " + result.Link);

                            PlatformHelper.LaunchBrowser(result.Link);

                            _gameText.CreateTexture();

                            break;
                        }
                    }
                }
            }

            base.OnMouseUp(x, y, button);
        }

        public override void Dispose()
        {
            _gameText?.Destroy();
            _gameText = null;
            base.Dispose();
        }
    }
}
