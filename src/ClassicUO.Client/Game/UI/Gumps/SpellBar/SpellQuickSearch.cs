using System;
using System.Linq;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Game.Data;
using ClassicUO.Game.Managers;
using ClassicUO.Game.UI.Controls;
using ClassicUO.Input;
using Microsoft.Xna.Framework;

namespace ClassicUO.Game.UI.Gumps.SpellBar;

public class SpellQuickSearch : NineSliceGump
{
    private TTFTextInputField searchField;
    private SpellDisplay spellDisplay;
    private Action<SpellDefinition>  onClick;
    private bool disposeOnReturn;

    public SpellQuickSearch(World world, int x, int y, Action<SpellDefinition> onClick = null, bool disposeOnReturn = false) : base(world, x, y, 200, 79, ModernUIConstants.ModernUIPanel, ModernUIConstants.ModernUIPanel_BorderSize, false)
    {
        CanMove = true;
        X = x;
        Y = y;
        this.disposeOnReturn = disposeOnReturn;
        this.onClick = onClick;

        Build();
    }

    public override bool AcceptMouseInput { get; set; } = true;

    // Keep the input readable if the player switches to English mid-query.
    private static bool Bilingual => TazLang.DefaultLanguage == TazLang.SimplifiedChinese;
    private static string SearchFont => Bilingual ? EmbeddedFontNames.NOTO_SANS_CJK_SC : TrueTypeLoader.EMBEDDED_FONT;

    internal void RefreshLanguage()
    {
        searchField.SetPlaceholder(null);
        searchField.SetPlaceholder(TazLang.Get("spellbar_search"));
        SearchTextChanged(this, EventArgs.Empty);
    }

    private void Build()
    {
        Add(searchField = new TTFTextInputField(Width - 10, 25, Width - 10, fontName: SearchFont) { Y = 49, X = 5 });
        searchField.SetPlaceholder(TazLang.Get("spellbar_search"));
        searchField.SetFocus();

        searchField.TextChanged += SearchTextChanged;
        searchField.EnterPressed += SearchEnterPressed;

        Add(spellDisplay = new(Width, onClick, disposeOnReturn){Y = 5, X = 5});
    }

    private void SearchEnterPressed(object sender, EventArgs e)
    {
        if (IsDisposed)
            return;

        searchField.OnFocusLost();
        UIManager.KeyboardFocusControl = null;
        spellDisplay.InvokeAction();
        if(disposeOnReturn)
            Dispose();
    }

    private void SearchTextChanged(object sender, EventArgs e)
    {
        if (IsDisposed)
            return;

        if (string.IsNullOrWhiteSpace(searchField.Text))
        {
            spellDisplay.ClearSpell();
            return;
        }

        var spells = SpellDefinition.GetAllSpells().AsEnumerable();
        if (Settings.GlobalSettings.CustomServer == Settings.CustomServers.Eventine)
            spells = spells.Concat(SpellsDruid.GetAllSpells.Values).Concat(SpellsCleric.GetAllSpells.Values);
        var result = SpellUi.Find(searchField.Text, spells, Bilingual, static spell => spell.GetLocalizedName());
        if (result == null)
            spellDisplay.ClearSpell();
        else
            spellDisplay.SetSpell(result);
    }

    private class SpellDisplay : Control
    {
        private GumpPic icon;
        private TextBox text;
        private Action<SpellDefinition> onClick;
        private bool disposeOnReturn;

        public SpellDefinition Spell;
        public SpellDisplay(int width, Action<SpellDefinition> onClick, bool disposeOnReturn)
        {
            Width = width;
            Height = 44;
            CanMove = true;
            this.onClick = onClick;
            this.disposeOnReturn = disposeOnReturn;
        }

        public override bool AcceptMouseInput { get; set; } = true;

        public override void OnMouseUp(int x, int y, MouseButtonType button)
        {
            base.OnMouseUp(x, y, button);

            if (button != MouseButtonType.Left) return;

            InvokeAction();

            if(disposeOnReturn)
                Parent?.Dispose();
        }

        public void InvokeAction()
        {
            if (Spell != null)
                onClick?.Invoke(Spell);
        }

        public void ClearSpell()
        {
            Spell = null;
            icon?.Dispose();
            text?.Dispose();
        }

        public void SetSpell(SpellDefinition spell)
        {
            Spell = spell;
            icon?.Dispose();
            //Intential to only use height, these are square spell icons.
            Add(icon = new GumpPic(0, 0, (ushort)spell.GumpIconSmallID, 0) { AcceptMouseInput = false, Width = Height, Height = Height });
            Color color = Color.White;

            switch (spell.TargetType)
            {
                case TargetType.Harmful: color = Color.OrangeRed; break;

                case TargetType.Beneficial: color = Color.GreenYellow; break;
            }

            text?.Dispose();
            Add(text = TextBox.GetOne(SpellDisplayNames.Name(spell), SearchFont, 18, color, TextBox.RTLOptions.Default(Width - Height)));
            text.X = Height;
            text.Y = (Height - text.Height) >> 1;
        }
    }
}
