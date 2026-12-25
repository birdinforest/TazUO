using ClassicUO.Game.Managers;
using Xunit;

namespace ClassicUO.UnitTests.Game.Managers;

public class DurabilityManagerTests
{
    [Theory]
    [InlineData("Durability 45 / 255", 45, 255)]
    [InlineData("durability 45 / 50", 45, 50)]
    [InlineData("<BASEFONT COLOR=#808080>durability 45 / 50</BASEFONT>", 45, 50)]
    [InlineData("<BASEFONT COLOR=#808080>耐久度 45 / 50</BASEFONT>", 45, 50)]
    [InlineData("耐用度 12 / 60", 12, 60)]
    [InlineData("耐久度：30/40", 30, 40)]
    [InlineData("<BASEFONT COLOR=#808080>durability 50%</BASEFONT>\n<BASEFONT COLOR=#808080>durability 45 / 50</BASEFONT>", 45, 50)]
    [InlineData("<BASEFONT COLOR=#808080>耐久度 50%</BASEFONT>\n<BASEFONT COLOR=#808080>耐久度 18 / 45</BASEFONT>", 18, 45)]
    public void ParseDurability_RecognizesLocalizedAndColoredOplFormats(string data, int expectedCurrent, int expectedMax)
    {
        const int serial = 0x40001234;

        DurabiltyProp result = DurabilityManager.ParseDurability(serial, data);

        Assert.Equal(serial, result.Serial);
        Assert.Equal(expectedCurrent, result.Durabilty);
        Assert.Equal(expectedMax, result.MaxDurabilty);
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("<BASEFONT COLOR=#808080>durability 50%</BASEFONT>")]
    [InlineData("<BASEFONT COLOR=#808080>耐久度 50%</BASEFONT>")]
    [InlineData("Indurability 10 / 20")]
    [InlineData("Physical Resist 12%")]
    public void ParseDurability_NonMatchingOpl_ReturnsEmpty(string data)
    {
        DurabiltyProp result = DurabilityManager.ParseDurability(0x40001234, data);

        Assert.Equal(0, result.Serial);
        Assert.Equal(0, result.Durabilty);
        Assert.Equal(0, result.MaxDurabilty);
    }
}
