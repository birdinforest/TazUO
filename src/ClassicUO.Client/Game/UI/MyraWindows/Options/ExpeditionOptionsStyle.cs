#nullable enable

using System;
using ClassicUO.Game.UI.Controls.ResizableComponents;
using ClassicUO.Game.UI.MyraWindows.Widgets;
using Microsoft.Xna.Framework;
using Myra.Graphics2D;
using Myra.Graphics2D.Brushes;
using Myra.Graphics2D.UI;
using Myra.Graphics2D.UI.Styles;

namespace ClassicUO.Game.UI.MyraWindows.Options;

/// <summary>Instance styles for the Expedition settings window and its lazily built pages.</summary>
internal sealed class ExpeditionOptionsStyle
{
    internal static readonly SolidBrush Field = new(ExpeditionPalette.Field);
    internal static readonly SolidBrush Edge = new(ExpeditionPalette.Border);
    private static readonly SolidBrush Panel = new(ExpeditionPalette.Panel);
    private static readonly SolidBrush Highlight = new(ExpeditionPalette.Emphasis);
    private static readonly SolidBrush Selected = new(ExpeditionPalette.Selected);
    private static readonly SolidBrush Hover = new(new Color(54, 44, 32));

    private readonly TabControlStyle _tabs;
    private readonly ComboBoxStyle _combos;

    internal ExpeditionOptionsStyle()
    {
        // Copy the local styles so opening Expedition settings never recolors another Myra window.
        _tabs = new TabControlStyle(Stylesheet.Current.TabControlStyle)
        {
            ButtonSpacing = 2,
            HeaderSpacing = 4
        };
        _tabs.ContentStyle.Background = Panel;
        _tabs.ContentStyle.Border = Edge;
        _tabs.ContentStyle.BorderThickness = new Thickness(1);
        ApplyButtonPalette(_tabs.TabItemStyle);
        _tabs.TabItemStyle.Padding = new Thickness(6, 4);
        _tabs.TabItemStyle.Margin = new Thickness(0);

        _combos = new ComboBoxStyle(Stylesheet.Current.ComboBoxStyle);
        ApplyButtonPalette(_combos);
        _combos.ListBoxStyle.Background = Field;
        _combos.ListBoxStyle.Border = Edge;
        _combos.ListBoxStyle.BorderThickness = new Thickness(1);
        ApplyButtonPalette(_combos.ListBoxStyle.ListItemStyle);
        _combos.ListBoxStyle.ListItemStyle.BorderThickness = new Thickness(0);
    }

    internal void ApplyWindow(ResizableWindow window, MyraInputBox searchField)
    {
        window.Background = Panel;
        window.Border = Edge;
        window.BorderThickness = new Thickness(1);
        window.Padding = new Thickness(7);
        window.TitleTextColor = ExpeditionPalette.Text;
        window.TitleFont = MyraStyle.GetUiFont(4);
        window.TitlePanel.Background = Field;
        window.TitlePanel.Border = Edge;
        window.TitlePanel.BorderThickness = new Thickness(0, 0, 0, 1);
        window.TitlePanel.Padding = new Thickness(4);

        foreach (Widget widget in window.TitlePanel.Widgets)
        {
            if (widget is ButtonBase2 button)
            {
                button.Background = Field;
                button.OverBackground = Hover;
                button.PressedBackground = Selected;
                button.Border = Edge;
                button.OverBorder = Highlight;
                button.BorderThickness = new Thickness(1);

                if (button.Content is Label glyph)
                    glyph.TextColor = ExpeditionPalette.Text;
            }
        }

        StyleField(searchField);
        searchField.Padding = new Thickness(8, 5);
    }

    internal ToggleTextButton ApplyCategoryButton(ToggleTextButton button)
    {
        button.Background = Field;
        button.OverBackground = Hover;
        button.PressedBackground = Selected;
        button.Border = Edge;
        button.FocusedBorder = Highlight;
        button.OverBorder = Highlight;
        button.BorderThickness = new Thickness(0, 0, 0, 1);
        button.Margin = new Thickness(0);
        button.Padding = new Thickness(8, 5);
        button.HorizontalAlignment = HorizontalAlignment.Stretch;
        button.MinWidth = 102;
        button.MinHeight = 32;
        if (button.Content is Label label)
            label.TextColor = ExpeditionPalette.Text;

        return button;
    }

    internal void ApplyContent(Widget widget)
    {
        switch (widget)
        {
            case MyraTabControl tabs:
                tabs.ApplyTabControlStyle(_tabs);
                tabs.SelectedIndexChanged -= OnTabSelected;
                tabs.SelectedIndexChanged += OnTabSelected;
                OnTabSelected(tabs, EventArgs.Empty);
                return;
            case OptionItem item:
                Widget content = item.Content;
                if (content is HorizontalStackPanel row && row.Widgets.Count == 2 &&
                    row.Widgets[0] is MyraLabel label && row.Widgets[1] is ComboView)
                {
                    // Reserve the same label column for neighboring selectors. Longer localized
                    // labels may still grow, and the settings viewport can scroll to wide controls.
                    label.MinWidth ??= 116;
                    row.Spacing = 8;
                }

                ApplyContent(content);
                return;
            case VisualContainer section:
                section.Background = Field;
                section.Border = Edge;
                section.BorderThickness = new Thickness(1);
                section.Padding = new Thickness(7);
                break;
            case ComboView combo:
                combo.ApplyComboViewStyle(_combos);
                foreach (Widget choice in combo.ListView.Widgets)
                    ApplyContent(choice);
                break;
            case TextBox field:
                StyleField(field);
                break;
            case Label text when text.TextColor == Stylesheet.Current.LabelStyle.TextColor:
                text.TextColor = ExpeditionPalette.Text;
                break;
        }

        foreach (Widget child in widget.GetChildren())
            ApplyContent(child);
    }

    private void OnTabSelected(object? sender, EventArgs e)
    {
        if (sender is MyraTabControl { SelectedItem.Content: Widget content })
            ApplyContent(content);
    }

    private static void StyleField(TextBox field)
    {
        field.Background = Field;
        field.FocusedBackground = Panel;
        field.Border = Edge;
        field.FocusedBorder = Highlight;
        field.BorderThickness = new Thickness(1);
        field.TextColor = ExpeditionPalette.MutedText;
        field.FocusedTextColor = ExpeditionPalette.Text;
    }

    private static void ApplyButtonPalette(ButtonStyle style)
    {
        style.Background = Field;
        style.OverBackground = Hover;
        style.PressedBackground = Selected;
        style.Border = Edge;
        style.OverBorder = Highlight;
        style.FocusedBorder = Highlight;
        style.BorderThickness = new Thickness(1);
        style.LabelStyle.TextColor = ExpeditionPalette.Text;
    }
}
