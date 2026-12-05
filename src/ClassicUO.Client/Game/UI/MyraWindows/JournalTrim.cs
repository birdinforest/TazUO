using System;
using Microsoft.Xna.Framework;
using Myra.Graphics2D;
using Myra.Graphics2D.Brushes;

namespace ClassicUO.Game.UI.MyraWindows;

/// <summary>Draws the journal's copper trim and scroll controls at their current Myra bounds.</summary>
internal sealed class JournalTrim(Color fill, Color edge, int corner, bool isFrame = false, bool tabOrnament = false) : IImage
{
    internal static readonly JournalTrim Frame = new(new(13, 20, 27), new(159, 130, 94), 10, isFrame: true);
    internal static readonly JournalTrim Inset = new(new(19, 28, 34), new(103, 85, 64), 6);
    internal static readonly JournalTrim Hover = new(new(32, 58, 57), new(142, 158, 132), 6);
    internal static readonly JournalTrim Selected = new(new(25, 53, 55), new(93, 199, 185), 6);
    internal static readonly JournalTrim ActiveTab = new(new(24, 49, 49), new(108, 150, 133), 6, tabOrnament: true);
    internal static readonly IImage CloseMark = new CrossImage();
    internal static readonly JournalTrim Track = new(new(15, 22, 27), new(100, 82, 60), 4);
    internal static readonly JournalTrim Thumb = new(new(127, 105, 79), new(202, 172, 129), 4);

    private readonly SolidBrush _fill = new(fill);
    private readonly SolidBrush _edge = new(edge);
    private readonly SolidBrush _inner = new(new Color(88, 74, 59));
    private readonly SolidBrush _accent = new(new Color(213, 183, 137));
    private static readonly SolidBrush Filigree = new(new Color(154, 127, 91));
    private static readonly SolidBrush RuneLight = new(new Color(156, 231, 210));

    public Point Size => new(12, 12);

    public void Draw(RenderContext context, Rectangle dest, Color color)
    {
        int cut = Math.Min(corner, Math.Min(dest.Width, dest.Height) / 2);
        if (cut < 1)
            return;

        _fill.Draw(context, new Rectangle(dest.X, dest.Y + cut, dest.Width, dest.Height - 2 * cut), color);
        for (int i = 0; i < cut; i++)
        {
            int inset = cut - i - 1;
            int width = dest.Width - 2 * inset;
            _fill.Draw(context, new Rectangle(dest.X + inset, dest.Y + i, width, 1), color);
            _fill.Draw(context, new Rectangle(dest.X + inset, dest.Bottom - i - 1, width, 1), color);
        }

        Outline(context, dest, cut, _edge, color);
        if (tabOrnament && dest.Width >= 48 && dest.Height >= 30)
            DrawTabOrnament(context, dest, color);

        if (!isFrame || dest.Width < 44 || dest.Height < 44)
            return;

        dest.Inflate(-3, -3);
        Outline(context, dest, cut - 2, _inner, color);
        foreach (int x in new[] { dest.Left + 16, dest.Right - 17 })
        foreach (int y in new[] { dest.Top + 1, dest.Bottom - 2 })
        {
            _accent.Draw(context, new Rectangle(x - 2, y, 5, 1), color);
            _accent.Draw(context, new Rectangle(x, y - 2, 1, 5), color);
        }
    }

    private static void DrawTabOrnament(RenderContext context, Rectangle rect, Color color)
    {
        int x = rect.Center.X;
        int y = rect.Bottom - 6;
        Filigree.Draw(context, new Rectangle(rect.Left + 11, y, x - rect.Left - 20, 1), color);
        Filigree.Draw(context, new Rectangle(x + 9, y, rect.Right - x - 20, 1), color);

        // A sea-glass diamond set between two smaller gold inlays.
        for (int row = -3; row <= 3; row++)
        {
            int halfWidth = 3 - Math.Abs(row);
            RuneLight.Draw(context, new Rectangle(x - halfWidth, y + row, 2 * halfWidth + 1, 1), color);
        }
        Filigree.Draw(context, new Rectangle(x - 8, y - 1, 2, 3), color);
        Filigree.Draw(context, new Rectangle(x + 7, y - 1, 2, 3), color);
    }

    private sealed class CrossImage : IImage
    {
        private static readonly SolidBrush Ink = new(new Color(248, 220, 172));

        public Point Size => new(15, 15);

        public void Draw(RenderContext context, Rectangle destination, Color color)
        {
            Point center = destination.Center;
            for (int offset = -5; offset <= 5; offset++)
            {
                Ink.Draw(context, new Rectangle(center.X + offset, center.Y + offset, 2, 2), color);
                Ink.Draw(context, new Rectangle(center.X - offset, center.Y + offset, 2, 2), color);
            }
        }
    }

    private static void Outline(RenderContext context, Rectangle rect, int cut, SolidBrush brush, Color tint)
    {
        void Line(int x, int y, int width, int height) =>
            brush.Draw(context, new Rectangle(x, y, width, height), tint);

        Line(rect.X + cut, rect.Y, rect.Width - 2 * cut, 1);
        Line(rect.X + cut, rect.Bottom - 1, rect.Width - 2 * cut, 1);
        Line(rect.X, rect.Y + cut, 1, rect.Height - 2 * cut);
        Line(rect.Right - 1, rect.Y + cut, 1, rect.Height - 2 * cut);
        for (int i = 0; i < cut; i++)
        {
            int x = cut - i - 1;
            Line(rect.X + x, rect.Y + i, 1, 1);
            Line(rect.Right - x - 1, rect.Y + i, 1, 1);
            Line(rect.X + x, rect.Bottom - i - 1, 1, 1);
            Line(rect.Right - x - 1, rect.Bottom - i - 1, 1, 1);
        }
    }
}
