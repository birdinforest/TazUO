using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Buffers.Binary;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using FontStashSharp;
using FontStashSharp.RichText;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Game.UI.Controls.ResizableComponents;
using ClassicUO.Game.UI.MyraWindows.Widgets;
using ClassicUO.Network.PacketHandlers.Helpers;
using ClassicUO.Utility.Logging;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Myra.Graphics2D;
using Myra.Graphics2D.Brushes;
using Myra.Graphics2D.TextureAtlases;
using Myra.Graphics2D.UI;

namespace ClassicUO.Game.UI.MyraWindows;

internal sealed class QuestJournalWindow : MyraControl
{
    private readonly bool _chinese;
    private readonly MyraInputBox _search = new();
    private readonly VerticalStackPanel _rows = new() { Spacing = 10 };
    private readonly MyraButton _currentFilter, _completedFilter;
    private List<QuestJournalEntry> _entries;
    private bool _completed;
    private bool _canManage;
    private Texture2D _footerArt;

    private QuestJournalWindow(List<QuestJournalEntry> entries, bool chinese, bool canManage)
        : base(Local(chinese, "Quest Journal", "冒险日志"))
    {
        _entries = entries;
        _chinese = chinese;
        _canManage = canManage;
        StyleChrome(_rootWindow);
        _footerArt = QuestJournalArt.Load("mountain-header.png");
        if (chinese)
            _search.Font = ChineseFont(0) ?? _search.Font;
        ApplyTitleFont(_rootWindow.TitlePanel, _rootWindow.Title);
        var root = Panel(455);
        root.Widgets.Add(Header(Local(chinese, "Quest Journal", "冒险日志")));
        root.Widgets.Add(Rule(420));
        _search.HintText = Local(chinese, "Search quests or keywords", "搜索任务或关键词");
        _search.TextChanged += (_, _) => Refresh();
        _search.Height = 38;
        _search.Background = new SolidBrush(new Color(17, 25, 32));
        _search.Border = new SolidBrush(new Color(112, 112, 104));
        _search.BorderThickness = new Thickness(1);
        root.Widgets.Add(_search);

        var tabs = new HorizontalStackPanel { Spacing = 6, Width = 420 };
        _currentFilter = Button(Local(chinese, "Current", "进行中"), () => Filter(false));
        _completedFilter = Button(Local(chinese, "Completed", "已完成"), () => Filter(true));
        _currentFilter.Width = _completedFilter.Width = 204;
        _currentFilter.Height = _completedFilter.Height = 48;
        CenterButtonText(_currentFilter);
        CenterButtonText(_completedFilter);
        tabs.Widgets.Add(_currentFilter);
        tabs.Widgets.Add(_completedFilter);
        root.Widgets.Add(tabs);
        root.Widgets.Add(ScrollPage(_rows, 423, 412));
        if (_footerArt != null)
            root.Widgets.Add(new Image { Width = 420, Height = 110, Renderable = new TextureRegion(_footerArt) });
        SetRootContent(root);
        Refresh();
        CenterInViewPort();
    }

    internal static void Open(List<QuestJournalEntry> entries, bool chinese, bool canManage)
    {
        var current = UIManager.GetGump<QuestJournalWindow>();
        if (current != null)
        {
            current._entries = entries;
            current._canManage = canManage;
            current.Refresh();
            current.BringOnTop();
            return;
        }
        var window = new QuestJournalWindow(entries, chinese, canManage);
        UIManager.Add(window);
        window.BringOnTop();
    }

    internal void UpdateStory(QuestJournalEntry story)
    {
        _entries.RemoveAll(row => row.Id == "fe");
        if (story != null)
            _entries.Insert(0, story);
        Refresh();
    }

    private void Filter(bool completed)
    {
        _completed = completed;
        Refresh();
    }

    private void Refresh()
    {
        StyleTab(_currentFilter, !_completed);
        StyleTab(_completedFilter, _completed);
        _rows.Widgets.Clear();
        string search = _search.Text?.Trim() ?? "";
        foreach (var entry in _entries)
        {
            if ((entry.Id != "stillheart" && entry.Completed != _completed) ||
                (!entry.Title.Contains(search, StringComparison.OrdinalIgnoreCase) &&
                 !entry.Summary.Contains(search, StringComparison.OrdinalIgnoreCase)))
                continue;

            bool fe = entry.Id is "fe" or "stillheart";
            bool pending = entry.Id == "stillheart" && entry.Summary.StartsWith("!", StringComparison.Ordinal);
            var icon = MyraLabel.Symbol(pending ? "!" : IconFor(entry.Id), 52,
                pending ? new Color(255, 198, 95) :
                fe ? new Color(185, 224, 224) : new Color(195, 164, 111));
            icon.Width = 63;
            icon.Height = 58;
            var info = new VerticalStackPanel { Width = 274, Spacing = 3 };
            info.Widgets.Add(Heading(entry.Title));
            if (fe && !string.IsNullOrWhiteSpace(entry.Summary))
                info.Widgets.Add(Label(entry.Id == "stillheart" ? entry.Summary.TrimStart('!', ' ') : StoryChapter(entry.Summary), 274));
            var row = new HorizontalStackPanel { Spacing = 11 };
            row.Widgets.Add(icon);
            row.Widgets.Add(info);
            row.Widgets.Add(MyraLabel.Symbol("›", 28, new Color(203, 169, 117)));
            var card = Button("", () => OpenEntry(entry));
            card.Width = 410;
            card.Height = fe ? 91 : 78;
            card.Content = row;
            card.Padding = new Thickness(13, 9);
            card.Background = fe ? JournalTrim.Selected : JournalTrim.Inset;
            card.OverBackground = JournalTrim.Hover;
            card.PressedBackground = JournalTrim.Selected;
            card.Border = null;
            _rows.Widgets.Add(card);
        }
        if (_rows.Widgets.Count == 0)
            _rows.Widgets.Add(Label(Local(_chinese, "No entries to show.", "没有可显示的记录。")));
    }

    private static string StoryChapter(string summary)
    {
        int end = summary.IndexOf('\n');
        string firstLine = end >= 0 ? summary[..end] : summary;
        int separator = firstLine.IndexOfAny(['—', '·']);
        return (separator >= 0 ? firstLine[(separator + 1)..].TrimStart('—') : firstLine).Trim();
    }

    private static string IconFor(string id) => id switch
    {
        "fe" => "❄",
        "stillheart" => "◆",
        "StandardQuest" => "🛡",
        "FishingQuest" => "🛥",
        "AssassinQuest" => "☠",
        "discoveries" => "🗺",
        "leads" => "⌖",
        _ when id.StartsWith("ml.", StringComparison.Ordinal) => "♜",
        _ => "◆"
    };

    private void OpenEntry(QuestJournalEntry entry)
    {
        if (entry.Id == "stillheart")
        {
            GameActions.Say("[questjournalaction open stillheart", 0);
            Dispose();
            return;
        }
        var detail = UIManager.GetGump<QuestJournalDetail>();
        if (detail == null)
        {
            detail = new QuestJournalDetail(entry, _chinese, _canManage);
            int pairWidth = Width + 8 + detail.Width;
            if (pairWidth <= ScaleHelper.LogicalWindowWidth)
            {
                int left = (ScaleHelper.LogicalWindowWidth - pairWidth) / 2;
                int top = Math.Clamp(Y, 0, Math.Max(0, ScaleHelper.LogicalWindowHeight - Math.Max(Height, detail.Height)));
                SetPosition(left, top);
                detail.SetPosition(left + Width + 8, top);
            }
            UIManager.Add(detail);
        }
        else
        {
            detail.Select(entry, _canManage);
        }

        detail.BringOnTop();
    }

    internal static string Local(bool chinese, string english, string chineseText) => chinese ? chineseText : english;

    internal static VerticalStackPanel Panel(int width) => new()
    {
        Width = width,
        Padding = new Thickness(16),
        Spacing = 13,
        Background = new SolidBrush(new Color(14, 22, 31)),
        Border = new SolidBrush(new Color(83, 69, 52)),
        BorderThickness = new Thickness(1)
    };

    private static readonly string[] ChineseFontFamilies =
    [
        EmbeddedFontNames.NOTO_SANS_CJK_SC,
        "Arial Unicode MS", "STHeiti", "PingFang SC", "Microsoft YaHei",
        "Microsoft YaHei UI", "Noto Sans CJK SC", "Noto Sans SC", "Hiragino Sans GB W3"
    ];
    internal static string ChineseFontName => ChineseFontFamily.Value;
    private static readonly Lazy<string> ChineseFontFamily = new(FindChineseFontFamily);

    private static string FindChineseFontFamily()
    {
        var loader = TrueTypeLoader.Instance;
        var names = loader.GetSortedFontNames().Names;
        string[] samples = ["险", "线", "现", "烬"];
        foreach (string family in ChineseFontFamilies)
        {
            if (!names.Contains(family, StringComparer.Ordinal))
                continue;

            // GetFont can fall back to Roboto after a system font fails to load. Missing glyphs use a space.
            var font = loader.GetFont(family, 24);
            if (font == null)
                continue;

            float missingGlyphWidth = font.MeasureString(" ").X;
            if (samples.All(sample => font.MeasureString(sample).X > missingGlyphWidth))
                return family;
        }
        return null;
    }

    internal static SpriteFontBase ChineseFont(int sizeOffset) => ChineseFontFamily.Value is { } family
        ? TrueTypeLoader.Instance.GetFont(family, MyraStyle.UiFontSize + sizeOffset)
        : null;

    internal static string TooltipFont(string text, string preferred) =>
        ContainsHan(text) ? ChineseFontFamily.Value ?? preferred : preferred;

    private static bool ContainsHan(string text) => text.Any(ch => ch is >= '㐀' and <= '鿿');

    internal static void ApplyTitleFont(HorizontalStackPanel panel, string text)
    {
        foreach (var label in panel.Widgets.OfType<Myra.Graphics2D.UI.Label>())
            label.Font = (ContainsHan(text) ? ChineseFont(0) : null) ?? MyraStyle.UiFont;
    }

    internal static MyraButton Button(string text, Action click) =>
        new(text, click, labelFont: ContainsHan(text) ? ChineseFont(1) : MyraStyle.GetUiFont(1))
        {
            Background = new SolidBrush(new Color(42, 49, 47)),
            OverBackground = new SolidBrush(new Color(48, 84, 76)),
            PressedBackground = new SolidBrush(new Color(28, 106, 94)),
            Border = new SolidBrush(new Color(155, 122, 74)),
            BorderThickness = new Thickness(1),
            Padding = new Thickness(10, 6)
        };

    internal static HorizontalStackPanel Header(string text)
    {
        var row = new HorizontalStackPanel { Spacing = 12 };
        row.Widgets.Add(new MyraGumpTexture(0x232D, 45));
        var title = Heading(text);
        title.Font = (ContainsHan(text) ? ChineseFont(17) : MyraStyle.GetUiFont(17)) ?? title.Font;
        row.Widgets.Add(title);
        return row;
    }

    internal static void CenterButtonText(MyraButton button)
    {
        if (button.Content is Myra.Graphics2D.UI.Label label)
        {
            label.TextAlign = TextHorizontalAlignment.Center;
            label.HorizontalAlignment = HorizontalAlignment.Stretch;
        }
    }

    internal static Panel Rule(int width) => new()
    {
        Width = width, Height = 1, Background = new SolidBrush(new Color(119, 99, 72))
    };

    internal static MyraLabel Kicker(string text)
    {
        var label = new MyraLabel(text, MyraLabel.TextStyle.P)
        {
            TextColor = new Color(181, 151, 106),
            Font = ContainsHan(text) ? ChineseFont(-1) ?? MyraStyle.GetUiFont(-1) : MyraStyle.GetUiFont(-1)
        };
        return label;
    }

    internal static void StyleChrome(ResizableWindow window)
    {
        window.Background = JournalTrim.Frame;
        window.Border = null;
        window.BorderThickness = new Thickness(0);
        window.TitlePanel.Background = null;
        window.TitlePanel.Border = null;
        window.TitlePanel.Padding = new Thickness(8, 3);
        window.TitleTextColor = new Color(224, 205, 167);
        window.Props.ShowResizeResetButton = false;
        window.CloseButton.Content = new Image
        {
            Renderable = JournalTrim.CloseMark,
            Width = 15,
            Height = 15,
            HorizontalAlignment = HorizontalAlignment.Center,
            VerticalAlignment = VerticalAlignment.Center
        };
        StyleTitleButton(window.CloseButton);

        if (window.MinimizeButton is { } minimize)
        {
            StyleTitleButton(minimize);
            // Re-measure the glyph once the title button has the same bounds as the close button.
            window.MinimizeGlyphSize = 52;
            if (minimize.Content is Myra.Graphics2D.UI.Label glyph)
                glyph.TextColor = new Color(248, 220, 172);
        }
    }

    private static void StyleTitleButton(Myra.Graphics2D.UI.Button button)
    {
        button.Width = button.Height = 31;
        button.Padding = new Thickness(0);
        button.Margin = new Thickness(2, 0);
        button.Border = null;
        button.Background = JournalTrim.Inset;
        button.OverBackground = JournalTrim.Hover;
        button.PressedBackground = JournalTrim.Selected;
    }

    internal static void StyleTab(MyraButton button, bool selected)
    {
        button.Background = selected ? JournalTrim.ActiveTab : JournalTrim.Inset;
        button.OverBackground = selected ? JournalTrim.ActiveTab : JournalTrim.Hover;
        button.PressedBackground = JournalTrim.ActiveTab;
        button.Border = null;
        if (button.Content is Myra.Graphics2D.UI.Label label)
            label.TextColor = selected ? new Color(218, 255, 244) : new Color(224, 211, 188);
    }

    internal static ScrollViewer ScrollPage(Widget content, int width, int height) => new()
    {
        Width = width,
        Height = height,
        Content = content,
        VerticalScrollBackground = JournalTrim.Track,
        VerticalScrollKnob = JournalTrim.Thumb
    };

    internal static MyraLabel Heading(string text)
    {
        var label = new MyraLabel(text, MyraLabel.TextStyle.H2) { TextColor = new Color(243, 223, 183) };
        if (ContainsHan(text))
            label.Font = ChineseFont(7) ?? label.Font;
        return label;
    }

    internal static MyraLabel Label(string text, int? width = null)
    {
        var label = new MyraLabel(text, MyraLabel.TextStyle.P)
        {
            Wrap = true,
            Width = width,
            TextColor = new Color(239, 230, 209),
            Font = ContainsHan(text) ? ChineseFont(2) ?? MyraStyle.GetUiFont(2) : MyraStyle.GetUiFont(2)
        };
        return label;
    }

    public override void Dispose()
    {
        _footerArt?.Dispose();
        _footerArt = null;
        base.Dispose();
    }

}

internal sealed class QuestJournalDetail : MyraControl
{
    private readonly bool _chinese;
    private bool _canManage;
    private QuestJournalEntry _entry;
    private int _tab, _selectedClue;
    private readonly Dictionary<string, Texture2D> _art = new();

    internal QuestJournalDetail(QuestJournalEntry entry, bool chinese, bool canManage) : base(entry.Title)
    {
        _entry = entry;
        _chinese = chinese;
        _canManage = canManage;
        QuestJournalWindow.StyleChrome(_rootWindow);
        Refresh();
        CenterInViewPort();
    }

    internal void Select(QuestJournalEntry entry, bool canManage)
    {
        _entry = entry;
        _canManage = canManage;
        _tab = _selectedClue = 0;
        Refresh();
    }

    internal void UpdateStory(QuestJournalEntry story)
    {
        if (_entry.Id != "fe")
            return;
        if (story == null)
        {
            Dispose();
            return;
        }

        ReplaceEntry(story);
    }

    internal void UpdateEntry(IReadOnlyList<QuestJournalEntry> entries)
    {
        var current = entries.FirstOrDefault(row => row.Id == _entry.Id);
        if (current == null)
        {
            Dispose();
            return;
        }
        ReplaceEntry(current);
    }

    private void ReplaceEntry(QuestJournalEntry entry)
    {
        string clueId = _entry.Clues.Count > _selectedClue ? _entry.Clues[_selectedClue].Id : null;
        _entry = entry;
        _selectedClue = 0;
        for (int i = 0; i < entry.Clues.Count; ++i)
        {
            if (entry.Clues[i].Id != clueId)
                continue;
            _selectedClue = i;
            break;
        }
        Refresh();
    }

    private string Local(string english, string chinese) => QuestJournalWindow.Local(_chinese, english, chinese);
    private static MyraButton Button(string text, Action click) => QuestJournalWindow.Button(text, click);

    private void Refresh()
    {
        QuestJournalWindow.ApplyTitleFont(_rootWindow.TitlePanel, _entry.Title);
        _rootWindow.Title = _entry.Title;
        var root = QuestJournalWindow.Panel(930);
        root.Widgets.Add(BuildHero());
        var tabs = new HorizontalStackPanel { Spacing = 0, Width = 890 };
        tabs.Widgets.Add(Tab(Local("Progress", "进度"), 0));
        if (_entry.Id == "fe")
            tabs.Widgets.Add(Tab(Local("Clues", "线索"), 1));
        else if (_canManage && (_entry.Id.StartsWith("ml.", StringComparison.Ordinal) || _entry.AbandonCost > 0))
            tabs.Widgets.Add(Tab(Local("Manage", "管理"), 2));
        root.Widgets.Add(tabs);
        root.Widgets.Add(QuestJournalWindow.Rule(890));

        if (_tab == 1)
        {
            var columns = new HorizontalStackPanel { Spacing = 8 };
            var clueList = new VerticalStackPanel
            {
                Width = 285, Padding = new Thickness(10), Spacing = 10,
                Background = new SolidBrush(new Color(15, 24, 32)),
                Border = new SolidBrush(new Color(92, 78, 60)), BorderThickness = new Thickness(1)
            };
            clueList.Widgets.Add(QuestJournalWindow.Kicker(Local("CLUES  /  CHRONOLOGY", "线索（按时间顺序）")));
            for (int i = 0; i < _entry.Clues.Count; i++)
            {
                int index = i;
                var clueEntry = _entry.Clues[i];
                var clueButton = Button(clueEntry.Title, () =>
                {
                    _selectedClue = index;
                    Refresh();
                });
                clueButton.Width = 250;
                clueButton.Height = 56;
                QuestJournalWindow.StyleTab(clueButton, i == _selectedClue);
                if (clueEntry.Id == "fe.orders" && ArtImage("route-orders.png", 40, 34) is { } thumbnail)
                {
                    var row = new HorizontalStackPanel { Spacing = 7 };
                    row.Widgets.Add(thumbnail);
                    row.Widgets.Add(QuestJournalWindow.Label(clueEntry.Title, 175));
                    clueButton.Content = row;
                }
                clueList.Widgets.Add(clueButton);
            }

            var clueBody = new VerticalStackPanel
            {
                Width = 575, Padding = new Thickness(12), Spacing = 9,
                Background = new SolidBrush(new Color(19, 28, 36)),
                Border = new SolidBrush(new Color(92, 78, 60)), BorderThickness = new Thickness(1)
            };
            if (_entry.Clues.Count > 0)
            {
                var clue = _entry.Clues[Math.Clamp(_selectedClue, 0, _entry.Clues.Count - 1)];
                clueBody.Widgets.Add(QuestJournalWindow.Heading(clue.Title));
                clueBody.Widgets.Add(QuestJournalWindow.Rule(540));
                var top = new HorizontalStackPanel { Spacing = 14 };
                var illustration = ArtImage("route-orders.png", 235, 175);
                bool showIllustration = clue.Id == "fe.orders" && illustration != null;
                if (showIllustration)
                    top.Widgets.Add(illustration);
                var text = new VerticalStackPanel { Width = showIllustration ? 290 : 535, Spacing = 10 };
                text.Widgets.Add(QuestJournalWindow.Label(clue.Body, text.Width));
                top.Widgets.Add(text);
                clueBody.Widgets.Add(top);
                clueBody.Widgets.Add(QuestJournalWindow.Rule(540));
                clueBody.Widgets.Add(QuestJournalWindow.Kicker(Local("DISCOVERED AT  ·  ", "发现地点  ·  ") + clue.Summary));
                var gate = clue.Id == "fe.orders" ? ArtImage("moongate-ruins.png", 540, 150) : null;
                if (gate != null)
                    clueBody.Widgets.Add(gate);
            }
            columns.Widgets.Add(QuestJournalWindow.ScrollPage(clueList, 292, 525));
            columns.Widgets.Add(QuestJournalWindow.ScrollPage(clueBody, 590, 525));
            root.Widgets.Add(columns);
        }
        else
        {
            var content = new VerticalStackPanel
            {
                Width = 885, Padding = new Thickness(22), Spacing = 15,
                Background = new SolidBrush(new Color(19, 28, 36)),
                Border = new SolidBrush(new Color(92, 78, 60)), BorderThickness = new Thickness(1)
            };
            if (_tab == 2)
                AddManagement(content);
            else
            {
                content.Widgets.Add(QuestJournalWindow.Kicker(Local("CURRENT OBJECTIVE", "当前目标")));
                if (!string.IsNullOrWhiteSpace(_entry.Summary))
                    content.Widgets.Add(QuestJournalWindow.Label(_entry.Summary, 820));
                if (!string.IsNullOrWhiteSpace(_entry.Body) && _entry.Body != _entry.Summary)
                    content.Widgets.Add(QuestJournalWindow.Label(_entry.Body, 820));
                if (_entry.Clues.Count != 0)
                {
                    content.Widgets.Add(QuestJournalWindow.Rule(810));
                    content.Widgets.Add(QuestJournalWindow.Heading(Local("Discoveries", "已发现的线索")));
                    for (int i = 0; i < _entry.Clues.Count; i++)
                    {
                        int index = i;
                        content.Widgets.Add(Button(_entry.Clues[i].Title, () =>
                        {
                            _selectedClue = index;
                            Show(1);
                        }));
                    }
                }
            }
            root.Widgets.Add(QuestJournalWindow.ScrollPage(content, 890, 525));
        }
        SetRootContent(root);
    }

    private Panel BuildHero()
    {
        var hero = new Panel { Width = 890, Height = 112, Background = new SolidBrush(new Color(15, 24, 33)) };
        var mountain = ArtImage("mountain-header.png", 890, 112);
        if (mountain != null)
            hero.Widgets.Add(mountain);
        var title = new VerticalStackPanel { Left = 24, Top = 13, Spacing = 8 };
        title.Widgets.Add(QuestJournalWindow.Kicker(_entry.Id == "fe"
            ? Local("⌂   ›   STORYLINE", "⌂   ›   故事线")
            : Local("⌂   ›   QUEST RECORD", "⌂   ›   任务记录")));
        var storyTitle = QuestJournalWindow.Heading(_entry.Title);
        storyTitle.Font = QuestJournalWindow.ChineseFont(16) ?? storyTitle.Font;
        title.Widgets.Add(storyTitle);
        hero.Widgets.Add(title);
        return hero;
    }

    private Image ArtImage(string file, int width, int height)
    {
        if (!_art.TryGetValue(file, out var texture))
        {
            texture = QuestJournalArt.Load(file);
            if (texture == null)
                return null;
            _art[file] = texture;
        }
        return new Image { Renderable = new TextureRegion(texture), Width = width, Height = height };
    }

    private MyraButton Tab(string text, int index)
    {
        var button = Button(text, () => Show(index));
        button.Width = 435;
        button.Height = 47;
        QuestJournalWindow.CenterButtonText(button);
        QuestJournalWindow.StyleTab(button, _tab == index);
        return button;
    }

    private void AddManagement(VerticalStackPanel content)
    {
        content.Widgets.Add(QuestJournalWindow.Heading(Local("Manage quest", "管理任务")));
        content.Widgets.Add(QuestJournalWindow.Label(_entry.Title, 485));
        if (_entry.Id.StartsWith("ml.", StringComparison.Ordinal))
        {
            if (_entry.CanToggleQuestItems)
                content.Widgets.Add(Button(Local("Toggle quest-item marking", "切换任务物品标记"),
                    () => SendAction("toggle")));
            if (_entry.CanCancelSingle)
                content.Widgets.Add(Button(Local("Abandon this quest", "放弃此任务"),
                    () => ConfirmAction("cancel", Local("Abandon this quest? Progress and rewards may be lost.",
                        "确定放弃此任务？进度和奖励可能丢失。"))));
            if (_entry.CanCancelChain)
                content.Widgets.Add(Button(Local("Abandon the entire quest chain", "放弃整条任务线"),
                    () => ConfirmAction("cancelchain", Local("Abandon the entire quest chain? Progress and rewards may be lost.",
                        "确定放弃整条任务线？进度和奖励可能丢失。"))));
        }
        else if (_entry.AbandonCost > 0)
        {
            content.Widgets.Add(QuestJournalWindow.Label(Local(
                $"Abandoning this contract costs {_entry.AbandonCost:N0} gold, taken from bank first, then backpack.",
                $"放弃此委托需支付 {_entry.AbandonCost:N0} 金币，先从银行扣除，再从背包扣除。"), 485));
            content.Widgets.Add(Button(Local("Pay and abandon contract", "支付并放弃委托"),
                () => ConfirmAction("abandon", Local("Pay the stated fee and abandon this contract?",
                    "确定支付上述费用并放弃此委托？"))));
        }
    }

    private void ConfirmAction(string action, string question)
    {
        var confirm = new QuestJournalConfirm(_chinese, question, () => SendAction(action));
        UIManager.Add(confirm);
        confirm.BringOnTop();
    }

    private void SendAction(string action) => GameActions.Say($"[questjournalaction {action} {_entry.Id}",
        0, ClassicUO.Game.Data.MessageType.Regular, 3);

    private void Show(int tab)
    {
        if (_tab == tab)
            return;
        _tab = tab;
        Refresh();
    }

    public override void Dispose()
    {
        foreach (var texture in _art.Values)
            texture.Dispose();
        _art.Clear();
        base.Dispose();
    }
}

internal static class QuestJournalArt
{
    internal static Texture2D Load(string file)
    {
        string path = Path.Combine(CUOEnviroment.ExecutablePath, "Data", "QuestJournal", file);
        if (!File.Exists(path))
            return null;
        try
        {
            using var stream = File.OpenRead(path);
            if (stream.Length is < 24 or > 24 * 1024 * 1024)
                throw new InvalidDataException("Unsupported journal art size.");
            Span<byte> header = stackalloc byte[24];
            stream.ReadExactly(header);
            uint width = BinaryPrimitives.ReadUInt32BigEndian(header[16..]);
            uint height = BinaryPrimitives.ReadUInt32BigEndian(header[20..]);
            if (BinaryPrimitives.ReadUInt64BigEndian(header) != 0x89504E470D0A1A0A ||
                width is 0 or > 8192 || height is 0 or > 8192 || (ulong)width * height > 24000000)
                throw new InvalidDataException("Unsupported journal art dimensions.");
            stream.Position = 0;
            return Texture2D.FromStream(Client.Game.GraphicsDevice, stream);
        }
        catch (Exception ex) when (ex is IOException or ArgumentException or InvalidOperationException or UnauthorizedAccessException)
        {
            Log.Warn($"Could not load quest journal art {file}: {ex.Message}");
            return null;
        }
    }
}

internal sealed class QuestJournalConfirm : MyraControl
{
    internal QuestJournalConfirm(bool chinese, string question, Action confirm)
        : base(QuestJournalWindow.Local(chinese, "Confirm quest action", "确认任务操作"))
    {
        QuestJournalWindow.StyleChrome(_rootWindow);
        QuestJournalWindow.ApplyTitleFont(_rootWindow.TitlePanel, _rootWindow.Title);
        var root = QuestJournalWindow.Panel(405);
        root.Widgets.Add(QuestJournalWindow.Header(_rootWindow.Title));
        root.Widgets.Add(QuestJournalWindow.Label(question, 365));
        var actions = new HorizontalStackPanel { Spacing = 10 };
        actions.Widgets.Add(QuestJournalWindow.Button(
            QuestJournalWindow.Local(chinese, "Keep quest", "保留任务"), Dispose));
        actions.Widgets.Add(QuestJournalWindow.Button(
            QuestJournalWindow.Local(chinese, "Confirm", "确认"), () =>
            {
                Dispose();
                confirm();
            }));
        root.Widgets.Add(actions);
        SetRootContent(root);
        CenterInViewPort();
    }
}
