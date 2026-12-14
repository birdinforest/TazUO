using System;
using System.Linq;
using ClassicUO.Assets;
using ClassicUO.Common;
using ClassicUO.Game.Managers;
using Microsoft.Xna.Framework;
using Myra.Graphics2D;
using FeGumpText = ClassicUO.Game.UI.Controls.FeGumpText;
using ClassicUO.Configuration;
using ClassicUO.Game.UI.Gumps;
using ClassicUO.Game.UI.MyraWindows.Widgets;
using Myra.Graphics2D.UI;
using Myra.Graphics2D.UI.WrapPanel;

namespace ClassicUO.Game.UI.MyraWindows.Options.Tabs;

/// <summary>Options tab source for font configuration, including per-usage font selectors</summary>
public static class FontsTab
{
    /// <summary>Returns the option fragment for font selectors and wiki link</summary>
    internal static IOptionSource GetContent()
    {
        Profile profile = ProfileManager.CurrentProfile;

        return FontSections(
            Option.Custom(() => GumpFonts(profile), new SearchMetadata(
                TazLang.IsSimplifiedChinese ? "游戏窗口字体" : "Gump fonts",
                Keywords: ["Gump", "Chinese", "English", "font", "size", "中文", "英文", "字体", "字号", "抗锯齿", "自动适配"])),
            Option.Spacer(),
            Option.Custom(
                () => new LinkLabel(TazLang.Get("mog_chattab_fonttab_fontswikilabel"), "https://tazuo.org/wiki/tazuottf-fonts/")
                {
                    HorizontalAlignment = HorizontalAlignment.Stretch
                },
                new SearchMetadata(TazLang.Get("mog_chattab_fonttab_fontswikilabel"), Keywords: [TazLang.Get("mog_kw_wiki"), TazLang.Get("mog_kw_help")])
            ),
            UniformHorizontal(
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_infobarfont"),
                    new Accessor<string>(() => profile.InfoBarFont),
                    new Accessor<int>(() => profile.InfoBarFontSize),
                    InfoBarGump.UpdateAllOptions
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_systemchatfont"),
                    new Accessor<string>(() => profile.GameWindowSideChatFont),
                    new Accessor<int>(() => profile.GameWindowSideChatFontSize)
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_tooltipfont"),
                    new Accessor<string>(() => profile.SelectedToolTipFont),
                    new Accessor<int>(() => profile.SelectedToolTipFontSize)
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_overheadfont"),
                    new Accessor<string>(() => profile.OverheadChatFont),
                    new Accessor<int>(() => profile.OverheadChatFontSize)
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_journalfont"),
                    new Accessor<string>(() => profile.SelectedTTFJournalFont),
                    new Accessor<int>(() => profile.SelectedJournalFontSize),
                    ResizableJournal.UpdateJournalOptions
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_nameplatefont"),
                    new Accessor<string>(() => profile.NamePlateFont),
                    new Accessor<int>(() => profile.NamePlateFontSize)
                ),
                CreateFontSelectorFragment(
                    TazLang.Get("mog_chattab_fonttab_optionsfont"),
                    new Accessor<string>(() => profile.OptionsFont),
                    new Accessor<int>(() => profile.OptionsFontSize),
                    useChineseUiFont: TazLang.IsSimplifiedChinese
                )
            )
        ).WithSearch(new SearchMetadata(TazLang.Get("mog_chattab_fonttab_fontslabel"), Keywords: [TazLang.Get("mog_kw_font"), TazLang.Get("mog_kw_text"), TazLang.Get("mog_kw_style")], Tags: [TazLang.Get("mog_kw_font"), TazLang.Get("mog_kw_style")]));
    }

    // Keep the Gump controls above the other selectors even in a 1024px window.
    private static OptionFragment FontSections(params OptionContent[] children) =>
        new(() =>
        {
            var stack = new VerticalStackPanel { Spacing = 4 };
            foreach (var child in children)
                if (child.Render() is { } widget)
                    stack.Widgets.Add(widget);
            return stack;
        }, children);

    private static readonly string[] Modes = ["Classic", "Auto", "Modern", "Custom"];

    private static Widget GumpFonts(Profile profile)
    {
        bool zh = TazLang.IsSimplifiedChinese;
        var mixed = new FontSample("先锋团护符 +50 · 24:00");
        var latin = new FontSample("Vanguard Oath +50");
        var hint = new MyraLabel("", MyraLabel.TextStyle.H5) { MaxWidth = 345 };

        void Preview()
        {
            bool classic = profile.GumpFontMode == "Classic";
            bool custom = profile.GumpFontMode == "Custom";
            bool fallback = mixed.UpdateFont(profile, classic, custom ? profile.GumpChineseFont : EmbeddedFontNames.NOTO_SANS_CJK_SC);
            fallback |= latin.UpdateFont(profile, classic || profile.GumpFontMode == "Auto",
                custom ? profile.GumpEnglishFont : EmbeddedFontNames.ROBOTO);

            hint.Text = fallback
                ? (zh ? "所选字体缺字，预览已使用备用字体。" : "Missing glyphs. Showing a fallback font.")
                : profile.GumpFontMode switch
                {
                    "Classic" => zh ? "使用原版点阵字体和字号。" : "Original bitmap fonts and sizes.",
                    "Auto" => zh ? "中文和混排使用高清字体，纯英文保留点阵。" : "HD for Chinese and mixed text. Bitmap for English.",
                    "Modern" => zh ? "中英文均使用默认高清字体。" : "Default HD fonts for both languages.",
                    _ => zh ? "混排文字统一使用所选中文字体。" : "Mixed text uses the Chinese font."
                };
        }

        void Apply(bool rebuild = false)
        {
            FeGumpText.Refresh();
            Preview();
            profile.Save();
            if (rebuild)
                MainThreadQueue.EnqueueAction(() => UIManager.GetGump<OptionsWindow>()?.RefreshCurrentContent());
        }

        void ChooseFont(string value, bool chinese)
        {
            if (string.IsNullOrWhiteSpace(value))
                return;
            if (chinese)
                profile.GumpChineseFont = value;
            else
                profile.GumpEnglishFont = value;
            bool switchMode = profile.GumpFontMode != "Custom";
            profile.GumpFontMode = "Custom";
            Apply(switchMode);
        }

        Preview();
        return OptionsUi.VisualContainer(
            new VisualContainerProps { Spacing = VisualContainerSpacing.Dense, LabelText = zh ? "游戏窗口字体 · Gump" : "Gump fonts" },
            Option.ComboBox(zh ? "渲染模式" : "Mode", Array.IndexOf(Modes, profile.GumpFontMode),
                zh ? ["经典", "自动", "高清", "自定义"] : Modes,
                index => { profile.GumpFontMode = Modes[index]; Apply(); }),
            Option.FontSelector(zh ? "中文字体" : "Chinese", new Accessor<string>(() => profile.GumpChineseFont, s => ChooseFont(s, true))),
            Option.FontSelector(zh ? "英文字体" : "English", new Accessor<string>(() => profile.GumpEnglishFont, s => ChooseFont(s, false))),
            Option.Slider(zh ? "基础字号" : "Base size", 12, 20, new Accessor<int>(() => profile.GumpFontSize, size =>
            {
                if (profile.GumpFontSize == size)
                    return;
                profile.GumpFontSize = size;
                Apply();
            }), labelOnLeft: true),
            OptionsUi.Horizontal(
                Option.Checkbox(zh ? "抗锯齿 (2×)" : "Smooth (2×)", profile.GumpFontAntialias,
                    value => { profile.GumpFontAntialias = value; Apply(); }),
                Option.Checkbox(zh ? "自动适配" : "Auto fit", profile.GumpFontAutoFit,
                    value => { profile.GumpFontAutoFit = value; Apply(); })),
            mixed, latin, hint,
            Option.Button(zh ? "恢复窗口字体默认值" : "Reset Gump fonts", () => { profile.ResetGumpFonts(); Apply(true); })
        ).Render();
    }

    private sealed class FontSample : Widget
    {
        private readonly string _text;
        private RenderedText _bitmap;
        private FeGumpText _layout;

        public FontSample(string text)
        {
            _text = text;
            Width = 300;
            Height = 28;
        }

        public bool UpdateFont(Profile profile, bool classic, string selected)
        {
            string family = classic ? null : FeGumpText.ResolveFamily(_text, selected);
            _layout = family == null ? null : new FeGumpText("plain", _text, Color.White, Width.Value,
                pixels => TrueTypeLoader.Instance.GetFont(family, pixels), profile.GumpFontSize, profile.GumpFontAntialias);
            return !classic && family != selected;
        }

        public override void InternalRender(RenderContext context)
        {
            if (_layout != null)
            {
                var (font, scale, center) = _layout.PreviewMetrics;
                context.DrawString(font, _text, new Vector2(4, MathF.Round(Height.Value / 2f - center)), Color.White, new Vector2(scale));
            }
            else
            {
                _bitmap ??= RenderedText.Create(_text, 0xFFFF, 1);
                if (_bitmap.Texture != null)
                    context.Draw(_bitmap.Texture, new Vector2(4, (Height.Value - _bitmap.Height) / 2), Color.White);
            }
        }

        protected override void OnPlacedChanged()
        {
            base.OnPlacedChanged();
            if (Desktop == null)
            {
                _bitmap?.Destroy();
                _bitmap = null;
            }
        }
    }

    private static OptionFragment UniformHorizontal(params OptionContent[] children) =>
        new(
            () =>
            {
                Widget[] widgets = children.Select(c => c.Render()).ToArray();
                WrapPanel panel = OptionTabCommons.StyledHorizontalWrapPanel(widgets);
                panel.UniformSizing = true;
                panel.VerticalAlignment = VerticalAlignment.Center;
                panel.MaxWidth = 540;
                return panel;
            },
            children
        );

    private static OptionFragment CreateFontSelectorFragment(
        string label,
        Accessor<string> fontProp,
        Accessor<int> fontSizeProp,
        Action onAfterUpdate = null,
        bool useChineseUiFont = false
    )
    {
        Accessor<string> fontPropToUse;
        Accessor<int> fontSizePropToUse;
        if (onAfterUpdate != null)
        {
            fontPropToUse = new Accessor<string>(
                fontProp.Get,
                value =>
                {
                    fontProp.Set(value);
                    onAfterUpdate();
                }
            );

            fontSizePropToUse = new Accessor<int>(
                fontSizeProp.Get,
                value =>
                {
                    fontSizeProp.Set(value);
                    onAfterUpdate();
                }
            );
        }
        else
        {
            fontPropToUse = fontProp;
            fontSizePropToUse = fontSizeProp;
        }

        return OptionsUi.VisualContainer(
            new VisualContainerProps { LabelText = label },
            useChineseUiFont
                ? Option.Custom(() => new MyraLabel(TazLang.Get("optionsfont_chinese_ui"), MyraLabel.TextStyle.P))
                : Option.FontSelector(TazLang.Get("mog_chattab_fonttab_fontlabel"), fontPropToUse, search: new SearchMetadata(label, Keywords: [TazLang.Get("mog_kw_font")])),
            Option.Slider(
                TazLang.Get("mog_chattab_fonttab_size"),
                5,
                50,
                new Accessor<float>(() => fontSizePropToUse.Get(), f => fontSizePropToUse.Set((int)f)),
                search: new SearchMetadata(label, Keywords: [TazLang.Get("mog_kw_size")]),
                labelOnLeft: true
            )
        );
    }
}
