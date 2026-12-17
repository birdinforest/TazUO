using System;
using System.IO;
using ClassicUO.Network;
using Xunit;

namespace ClassicUO.UnitTests.Network;

public class FrostAndEmberReleaseTests
{
    [Theory]
    [InlineData(1, 4)]
    [InlineData(3, 8)]
    [InlineData(2, 0)]
    public void DistinguishesCurrentMapDeclarationsFromPreview(int map, int capability)
        => Assert.Equal(capability, FrostAndEmberRelease.Capability(map));

    [Fact]
    public void MissingOrMismatchedPatchCannotAdvertiseReadiness()
    {
        string path = Path.GetTempFileName();
        try
        {
            File.WriteAllText(path, new string('0', 64) + "\n");
            Assert.False(FrostAndEmberRelease.Matches(1, _ => path));
            File.Delete(path);
            Assert.False(FrostAndEmberRelease.Matches(3, _ => path));
            Assert.False(FrostAndEmberRelease.Matches(0, _ => throw new InvalidOperationException()));
        }
        finally
        {
            File.Delete(path);
        }
    }
}
