// SPDX-License-Identifier: BSD-2-Clause

using System;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.Managers;
using ClassicUO.Game.Managers.Hotkeys;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Input;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Gumps;

internal sealed class LegacyHandbookGump : Gump
{
    private const ushort FirstGraphic = 23016;
    private const int PageCount = 98;
    private const int PageWidth = 490;
    private const int PageHeight = 628;
    private const int FooterY = PageHeight + 40;

    private readonly GumpPic _picture;
    private readonly Label _heading;
    private readonly Label _counter;
    private readonly NiceButton _previous, _contents, _next;
    private bool _chinese;
    private int _page = 1;

    internal static string Title => TazLang.IsSimplifiedChinese ? "旧版手册" : "Legacy Handbook";

    internal static bool IsAvailable()
    {
        if (!GumpCaptions.Entries.ContainsKey(FirstGraphic))
            return false;

        // Other shards may use this range for spell icons. Inspect the index only,
        // without decoding or uploading all 98 pages when the top bar opens.
        var file = Client.Game.UO.FileManager.Gumps.File;
        for (int id = FirstGraphic; id < FirstGraphic + PageCount; ++id)
        {
            ref var entry = ref file.GetValidRefEntry(id);
            if (entry.Length <= 0 || entry.Width != PageWidth || entry.Height != PageHeight)
                return false;
        }

        return true;
    }

    internal static void Open(World world)
    {
        var open = UIManager.GetGump<LegacyHandbookGump>();
        if (open == null)
            UIManager.Add(new LegacyHandbookGump(world));
        else
            UIManager.MakeTopMostGump(open);
    }

    private LegacyHandbookGump(World world) : base(world, 0, 0)
    {
        CanMove = true;
        CanCloseWithRightClick = true;
        AcceptMouseInput = true;
        Width = PageWidth + 20;
        Height = FooterY + 36;
        Add(new AlphaBlendControl(1f) { Width = Width, Height = Height, BaseColor = new Color(22, 17, 13) });
        Add(_heading = new Label("", true, 0x0035, PageWidth, align: TEXT_ALIGN_TYPE.TS_CENTER, clientUi: true)
        {
            X = 10, Y = 7
        });
        Add(_picture = new GumpPic(10, 33, FirstGraphic, 0) { AcceptMouseInput = false });
        Add(_counter = new Label("", true, 0x0035, 74, align: TEXT_ALIGN_TYPE.TS_CENTER, clientUi: true)
        {
            X = 266, Y = FooterY + 4
        });
        AddNavigation(10, 60, -10, "-10");
        _previous = AddNavigation(76, 96, -1, "Previous");
        _contents = AddNavigation(178, 82, 0, "Contents");
        _next = AddNavigation(342, 92, 1, "Next");
        AddNavigation(440, 60, 10, "+10");
        RefreshLanguage();
        UpdateCounter();
        CenterXInScreen();
        CenterYInScreen();
    }

    private NiceButton AddNavigation(int x, int width, int step, string text)
    {
        var button = new NiceButton(x, FooterY, width, 26, ButtonAction.Activate, text, clientUi: true)
        {
            ButtonParameter = step,
            IsSelectable = false,
            DisplayBorder = true,
            BackgroundColor = new Color(77, 58, 36)
        };
        Add(button);
        return button;
    }

    private void RefreshLanguage()
    {
        _chinese = TazLang.IsSimplifiedChinese;
        _heading.Text = _chinese ? "旧版手册 · 旧服规则，仅供参考" : "Legacy Handbook · Historical rules, for reference only";
        _previous.SetText(_chinese ? "上一页" : "Previous");
        _contents.SetText(_chinese ? "目录" : "Contents");
        _next.SetText(_chinese ? "下一页" : "Next");
    }

    public override void Update()
    {
        if (!IsDisposed && _chinese != TazLang.IsSimplifiedChinese)
            RefreshLanguage();
        base.Update();
    }

    private void UpdateCounter() => _counter.Text = $"{_page} / {PageCount}";

    public override void OnButtonClick(int buttonID)
    {
        int target = buttonID == 0 ? 3 : Math.Clamp(_page + buttonID, 1, PageCount);
        if (target == _page)
            return;

        _page = target;
        _picture.Graphic = (ushort)(FirstGraphic + _page - 1);
        UpdateCounter();
    }

    public override void OnMouseWheel(MouseEventType delta)
    {
        if (HotKeys.IsPressed(HotKeyRegistrar.GumpOpacityId) && ProfileManager.CurrentProfile?.EnableAlphaScrollingOnGumps == true)
            base.OnMouseWheel(delta);
        else
            OnButtonClick(delta == MouseEventType.WheelScrollUp ? -1 : 1);
    }
}
