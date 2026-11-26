using ClassicUO.Game.Scenes;
using ClassicUO.Game.UI.Controls;

namespace ClassicUO.Game.UI.Gumps;

internal sealed class LightingPreviewGump : Gump
{
    private const int PanelWidth = 426;
    private const int WeatherPanelOffset = 104;
    private const int TimePreset = 10;
    private const int WeatherPreset = 20;

    private readonly GameScene _scene;
    private readonly LightingPreview _preview;
    private readonly AlphaBlendControl _background;
    private readonly HSliderBar _time;
    private readonly HSliderBar _precipitation;
    private readonly HSliderBar _wetness;
    private readonly Label _timeLabel;
    private readonly Label _shadowLabel;
    private readonly Label _weatherLabel;
    private readonly Label _precipitationLabel;
    private readonly Label _wetnessLabel;
    private readonly Control[] _weatherControls;
    private bool _showWeather;

    internal LightingPreviewGump(World world, GameScene scene) : base(world, 0, 0)
    {
        _scene = scene;
        _preview = scene.LightingPreview;
        CanCloseWithRightClick = true;
        WantUpdateSize = false;
        Width = PanelWidth;
        _background = new AlphaBlendControl(.85f) { Width = PanelWidth };
        Add(_background);
        _timeLabel = MakeLabel(10, 8);
        _time = MakeSlider(138, 9, 276, 1439, _preview.Minute);
        _time.ValueChanged += (_, _) =>
        {
            _preview.Minute = _time.Value;
            _preview.OverrideTime = true;
            RefreshLabels();
        };
        MakeButton(10, 34, 111, 1, "Server lighting");
        MakeButton(125, 34, 53, TimePreset, "Dawn");
        MakeButton(182, 34, 53, TimePreset + 1, "Noon");
        MakeButton(239, 34, 53, TimePreset + 2, "Dusk");
        MakeButton(296, 34, 53, TimePreset + 3, "Night");
        MakeButton(353, 34, 63, 2, "Weather");

        _shadowLabel = MakeLabel(10, 64);
        var shadowDensity = MakeSlider(154, 65, 258, 200, (int)(_preview.ShadowDensity * 100));
        shadowDensity.ValueChanged += (_, _) =>
        {
            _preview.ShadowDensity = shadowDensity.Value / 100f;
            RefreshLabels();
        };

        AddMaterialSlider("Specular", 90, _preview.SpecularStrength, v => _preview.SpecularStrength = v);
        AddMaterialSlider("AO", 116, _preview.AoStrength, v => _preview.AoStrength = v);
        AddMaterialSlider("Roughness", 142, _preview.RoughnessStrength, v => _preview.RoughnessStrength = v);

        _weatherLabel = MakeLabel(10, 67 + WeatherPanelOffset);
        _precipitationLabel = MakeLabel(10, 120 + WeatherPanelOffset);
        _wetnessLabel = MakeLabel(10, 148 + WeatherPanelOffset);
        _precipitation = MakeSlider(154, 121 + WeatherPanelOffset, 258, 70, _preview.Precipitation);
        _wetness = MakeSlider(154, 149 + WeatherPanelOffset, 183, 100, 0);
        _precipitation.ValueChanged += (_, _) =>
        {
            _preview.Precipitation = _precipitation.Value;
            RefreshLabels();
        };
        _wetness.ValueChanged += (_, _) =>
        {
            _preview.Wetness = _wetness.Value / 100f;
            RefreshLabels();
        };

        _weatherControls = new Control[]
        {
            _weatherLabel, _precipitationLabel, _wetnessLabel, _precipitation, _wetness,
            MakeButton(10, 91 + WeatherPanelOffset, 98, WeatherPreset, "Server weather"),
            MakeButton(112, 91 + WeatherPanelOffset, 70, WeatherPreset + 1, "Clear"),
            MakeButton(186, 91 + WeatherPanelOffset, 73, WeatherPreset + 2, "Cloudy"),
            MakeButton(263, 91 + WeatherPanelOffset, 71, WeatherPreset + 3, "Rain"),
            MakeButton(338, 91 + WeatherPanelOffset, 78, WeatherPreset + 4, "Snow"),
            MakeButton(345, 144 + WeatherPanelOffset, 71, 3, "Auto")
        };
        RefreshLabels();
        SetWeatherVisible();
    }

    public override bool ShouldBeSaved => false;

    internal void SetMinute(int minute)
    {
        _preview.Minute = _time.Value = minute;
        _preview.OverrideTime = true;
        RefreshLabels();
    }

    public override void Update()
    {
        var bounds = _scene.Camera.Bounds;
        X = bounds.X + (bounds.Width - PanelWidth) / 2;
        Y = bounds.Y + 32;
        base.Update();
    }

    public override void OnButtonClick(int buttonID)
    {
        switch (buttonID)
        {
            case 1:
                _preview.OverrideTime = false;
                break;
            case 2:
                _showWeather = !_showWeather;
                SetWeatherVisible();
                break;
            case 3:
                _preview.Wetness = null;
                break;
            case >= TimePreset and <= TimePreset + 3:
                _time.Value = buttonID switch
                {
                    TimePreset => (LightingPreview.DawnStartMinute + LightingPreview.DawnEndMinute) / 2,
                    TimePreset + 1 => LightingPreview.NoonMinute,
                    TimePreset + 2 => (LightingPreview.DuskStartMinute + LightingPreview.DuskEndMinute) / 2,
                    _ => 1320
                };
                _preview.OverrideTime = true;
                break;
            case >= WeatherPreset and <= WeatherPreset + 4:
                _preview.Weather = (PreviewWeather)(buttonID - WeatherPreset);
                break;
        }

        RefreshLabels();
    }

    public override void Dispose()
    {
        _preview.OverrideTime = false;
        _preview.Weather = PreviewWeather.Server;
        _preview.Wetness = null;
        _preview.SpecularStrength = _preview.AoStrength = _preview.RoughnessStrength = 1f;
        base.Dispose();
    }

    private void RefreshLabels()
    {
        _timeLabel.Text = _preview.OverrideTime ? $"Time  {_time.Value / 60:00}:{_time.Value % 60:00}" : "Server lighting";
        _shadowLabel.Text = $"Shadow density  {_preview.ShadowDensity:P0}";
        _weatherLabel.Text = $"Weather  {_preview.Weather}";
        _precipitationLabel.Text = $"Particles  {_preview.Precipitation}";
        _wetnessLabel.Text = _preview.Wetness is float wetness ? $"Wetness  {wetness:P0}" : "Wetness  Auto";
    }

    private void SetWeatherVisible()
    {
        Height = _background.Height = (_showWeather ? 174 : 62) + WeatherPanelOffset;
        foreach (Control control in _weatherControls)
            control.IsVisible = _showWeather;
    }

    private Label MakeLabel(int x, int y)
    {
        var label = new Label(" ", true, 0x0481) { X = x, Y = y };
        Add(label);
        return label;
    }

    private HSliderBar MakeSlider(int x, int y, int width, int max, int value)
    {
        var slider = new HSliderBar(x, y, width, 0, max, value, HSliderBarStyle.MetalWidgetRecessedBar);
        Add(slider);
        return slider;
    }

    private void AddMaterialSlider(string name, int y, float strength, System.Action<float> setValue)
    {
        var label = MakeLabel(10, y);
        var slider = MakeSlider(154, y + 1, 258, 300, (int)(strength * 100));
        label.Text = $"{name}  {slider.Value} %";
        slider.ValueChanged += (_, _) =>
        {
            setValue(slider.Value / 100f);
            label.Text = $"{name}  {slider.Value} %";
        };
    }

    private NiceButton MakeButton(int x, int y, int width, int id, string text)
    {
        var button = new NiceButton(x, y, width, 21, ButtonAction.Activate, text) { ButtonParameter = id };
        Add(button);
        return button;
    }
}
