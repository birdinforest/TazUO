// SPDX-License-Identifier: BSD-2-Clause
using System;
using System.IO;
using System.Linq;
using ClassicUO.Assets;
using ClassicUO.Configuration;
using ClassicUO.Utility;
using Microsoft.Xna.Framework;
using Xunit;

namespace ClassicUO.UnitTests.Game.UI;

public class GumpCaptionTests
{
    [Fact]
    public void CaptionsFitOriginalBoundsAndRejectUnknownArtwork()
    {
        Assert.False(GumpCaptions.Apply(0, default));
        if (typeof(TazLang).Assembly.GetManifestResourceInfo("ClassicUO.Configuration.language.ZH.ini") == null)
        {
            Assert.Empty(GumpCaptions.Entries);
            return;
        }
        Assert.Contains(2006u, GumpCaptions.Entries.Keys);
        for (uint page = 1; page <= 98; page++)
        {
            uint id = 23015 + page;
            if (page == 73) // Full-page shop screenshot, no prose.
            {
                Assert.False(GumpCaptions.Entries.ContainsKey(id));
                continue;
            }
            var entry = Assert.Single(GumpCaptions.Entries[id]);
            Assert.Equal("Manual", entry.Style);
            Assert.True(entry.Box.Bottom <= 566);
            Assert.All(entry.Illustrations, rect => Assert.True(entry.Box.Contains(rect)));
        }
        foreach (var (id, labels) in GumpCaptions.Entries)
        {
            var first = labels.First();
            var frame = new Rectangle(0, 0, first.Width, first.Height);
            foreach (var label in labels)
            {
                Assert.Equal(first.Prefix, label.Prefix);
                Assert.Equal(frame.Width, label.Width);
                Assert.Equal(frame.Height, label.Height);
                Assert.True(frame.Contains(label.Box), id.ToString());
                Assert.True(label.Box.Width > 0 && label.Box.Height > 0);
                Assert.NotEmpty(label.Text);
            }
            var pixels = new uint[first.Width * first.Height];
            Assert.False(GumpCaptions.Apply(id, new GumpInfo { Width = first.Width, Height = first.Height, Pixels = pixels }));
            Assert.True(pixels.AsSpan().IndexOfAnyExcept(0u) < 0);
        }
    }

    [Fact]
    public void InstalledGumpsChangeOnlyInsideDeclaredRegions()
    {
        var path = Environment.GetEnvironmentVariable("GUMP_DATA");
        if (string.IsNullOrEmpty(path))
            return;
        Assert.NotEmpty(GumpCaptions.Entries);
        using var files = new UOFileManager(ClientVersion.CV_7000, path);
        files.Gumps.Load();
        foreach (var (id, labels) in GumpCaptions.Entries)
        {
            var image = files.Gumps.GetGump(id);
            var original = image.Pixels.ToArray();
            Assert.True(GumpCaptions.Apply(id, image), $"Unexpected asset or missing glyph at {id}");
            foreach (var label in labels)
            {
                var box = label.Box;
                foreach (var art in label.Illustrations)
                for (int row = art.Top; row < art.Bottom; row++)
                {
                    int start = row * image.Width + art.Left;
                    Assert.True(image.Pixels.Slice(start, art.Width).SequenceEqual(original.AsSpan(start, art.Width)),
                        $"Handbook illustration changed at {id}, row {row}");
                }
                int changed = 0;
                for (int y = box.Top; y < box.Bottom; y++)
                for (int x = box.Left; x < box.Right; x++)
                {
                    int p = y * image.Width + x;
                    if (original[p] != image.Pixels[p])
                        changed++;
                    original[p] = image.Pixels[p];
                }
                Assert.True(changed > 10, $"{id} {label.Text}");
            }
            Assert.True(image.Pixels.SequenceEqual(original), $"Outside caption at {id}");
        }
    }
}
