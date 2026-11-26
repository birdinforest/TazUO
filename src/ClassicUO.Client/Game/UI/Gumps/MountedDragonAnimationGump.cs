using ClassicUO.Game.UI.Controls;

namespace ClassicUO.Game.UI.Gumps;

internal sealed class MountedDragonAnimationGump : Gump
{
    private readonly Label _selection;
    private readonly Label _rendering;

    internal MountedDragonAnimationGump(World world) : base(world, 0, 0)
    {
        CanCloseWithRightClick = true;
        CanMove = true;
        WantUpdateSize = false;
        Width = 328;
        Height = 112;
        Add(new AlphaBlendControl(.88f) { Width = Width, Height = Height });
        Add(new Label("Mounted dragon 0x0249", true, 0x0481) { X = 10, Y = 8 });
        Add(new NiceButton(10, 32, 92, 24, ButtonAction.Activate, "Original") { ButtonParameter = 1 });
        Add(new NiceButton(109, 32, 92, 24, ButtonAction.Activate, "2x HD") { ButtonParameter = 2 });
        Add(new NiceButton(208, 32, 92, 24, ButtonAction.Activate, "4x HD")
        {
            ButtonParameter = 4,
            IsEnabled = HdAnimationFrames.HasMounted4x
        });
        Add(_selection = new Label(" ", true, 0x0481) { X = 10, Y = 63 });
        Add(_rendering = new Label(" ", true, 0x0481) { X = 10, Y = 85 });
        Refresh();
    }

    public override bool ShouldBeSaved => false;

    public override void OnButtonClick(int buttonID)
    {
        if (buttonID is not (1 or 2 or 4))
            return;
        HdAnimationFrames.MountedDensity = buttonID;
        if (buttonID > 1)
            HdAnimationFrames.Enabled = true;
        Refresh();
    }

    public override void Update()
    {
        base.Update();
        Refresh();
    }

    private void Refresh()
    {
        string selected = HdAnimationFrames.MountedDensity == 1
            ? "Original" : $"{HdAnimationFrames.MountedDensity}x HD";
        string rendering = HdAnimationFrames.ActiveMountedDensity switch
        {
            0 => "Waiting for player to ride 0x0249",
            1 => "Drawing: original MUL",
            int density => $"Drawing: {density}x HD"
        };
        SetText(_selection, $"Selected: {selected} | {HdAnimationFrames.MountedDragonVersion}");
        SetText(_rendering, rendering);
    }

    private static void SetText(Label label, string text)
    {
        if (label.Text != text)
            label.Text = text;
    }
}
