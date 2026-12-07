using System.Text.Json;
using ClassicUO.Configuration;
using Xunit;

namespace ClassicUO.UnitTests.Configuration;

public class WorldHdAtlasProfileTests
{
    [Theory]
    [InlineData("{}", 4096)]
    [InlineData("{\"world_hd_atlas_page_size\":2048}", 2048)]
    [InlineData("{\"world_hd_atlas_page_size\":4096}", 4096)]
    public void MissingAtlasSizeUsesLargePagesAndSavedChoicesArePreserved(string json, int expected)
    {
        var profile = JsonSerializer.Deserialize(json, ProfileJsonContext.DefaultToUse.Profile);

        Assert.Equal(expected, profile.WorldHdAtlasPageSize);
    }
}
