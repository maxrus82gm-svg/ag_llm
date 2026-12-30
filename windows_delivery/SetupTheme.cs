// Setup only. build.py supplies the checked ManagerPalette partial class.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;

internal static partial class SetupTheme {
    internal static readonly Color Body = Color.FromArgb(181, 194, 214);
    static readonly Color Selected = Color.FromArgb(25, 30, 50);
    static readonly Color Border = Color.FromArgb(57, 70, 91);
    internal const TextFormatFlags LineText = TextFormatFlags.NoPadding | TextFormatFlags.NoPrefix |
        TextFormatFlags.SingleLine | TextFormatFlags.VerticalCenter;
    internal const TextFormatFlags Wrap = TextFormatFlags.NoPadding | TextFormatFlags.NoPrefix |
        TextFormatFlags.WordBreak | TextFormatFlags.TextBoxControl;

    internal sealed class Metrics : IDisposable {
        public readonly float Scale;
        readonly Dictionary<int, Font> fonts = new Dictionary<int, Font>();
        public Metrics(int dpi) { Scale = dpi / 96f; }
        public int Px(int n) { return (int)Math.Round(n * Scale); }
        public Font Type(int size, bool strong = false) {
            int id = strong ? -size : size;
            if (!fonts.ContainsKey(id)) fonts[id] = new Font(strong ? "Segoe UI Semibold" : "Segoe UI",
                Px(size), FontStyle.Regular, GraphicsUnit.Pixel);
            return fonts[id];
        }
        public void Dispose() { foreach (Font font in fonts.Values) font.Dispose(); }
        public int Width(string s, int size, bool bold) {
            return TextRenderer.MeasureText(s, Type(size, bold), Size.Empty, LineText).Width;
        }
    }

    static GraphicsPath Corners(Rectangle r, int radius) {
        var path = new GraphicsPath();
        int a = Math.Min(radius * 2, Math.Min(r.Width, r.Height));
        path.AddArc(r.Left, r.Top, a, a, 180, 90);
        path.AddArc(r.Right - a, r.Top, a, a, 270, 90);
        path.AddArc(r.Right - a, r.Bottom - a, a, a, 0, 90);
        path.AddArc(r.Left, r.Bottom - a, a, a, 90, 90);
        path.CloseFigure();
        return path;
    }
    internal static void Box(Graphics g, Rectangle rect, int r, Color fill, Color edge, float stroke) {
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using (var shape = Corners(rect, r))
        using (var brush = new SolidBrush(fill))
        using (var pen = new Pen(edge, stroke)) {
            g.FillPath(brush, shape);
            g.DrawPath(pen, shape);
        }
    }
    static void CheckMark(Graphics g, Rectangle rect, Color color, float scale) {
        using (var pen = new Pen(color, 2.2f * scale)) {
            pen.StartCap = pen.EndCap = LineCap.Round;
            g.DrawLines(pen, new[] {
                new PointF(rect.Left + rect.Width*.25f, rect.Top + rect.Height*.51f),
                new PointF(rect.Left + rect.Width*.44f, rect.Top + rect.Height*.70f),
                new PointF(rect.Left + rect.Width*.76f, rect.Top + rect.Height*.32f) });
        }
    }

    internal sealed class Command : Button {
        internal Metrics M;
        internal bool Primary, Link;
        bool hover;
        internal Command(Metrics m, string text) {
            M = m;
            AccessibleName = Text = text;
            FlatStyle = FlatStyle.Flat;
            Cursor = Cursors.Hand;
            SetStyle(ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
        }
        protected override void OnMouseEnter(EventArgs e) { hover = true; base.OnMouseEnter(e); Invalidate(); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; base.OnMouseLeave(e); Invalidate(); }
        protected override void OnPaint(PaintEventArgs e) {
            var g = e.Graphics;
            g.Clear(Parent.BackColor);
            Color bg = Primary && Enabled ? (hover ? Color.FromArgb(189,185,255) : SetupTheme.Focus)
                : Link && !hover ? Parent.BackColor : hover && Enabled ? Border : Panel2;
            Color fg = !Enabled ? Faint : Primary ? Bg : Link ? SetupTheme.Focus : SetupTheme.Text;
            var r = Rectangle.Inflate(ClientRectangle, -M.Px(2), -M.Px(2));
            Box(g, r, M.Px(9), bg, Focused ? SetupTheme.Focus : Link || Primary ? bg : Border,
                Focused ? 2 * M.Scale : M.Scale);
            if (Focused) {
                var outline = Rectangle.Inflate(r, -M.Px(4), -M.Px(4));
                using (var p = new Pen(fg) { DashStyle = DashStyle.Dot })
                using (var path = Corners(outline, M.Px(6))) g.DrawPath(p, path);
            }
            TextRenderer.DrawText(g, Text, M.Type(14,true), r, fg, LineText | TextFormatFlags.HorizontalCenter);
        }
    }

    // One accessible checkbox owns the entire card, including the painted glyph.
    internal sealed class Choice : CheckBox {
        internal Metrics M;
        readonly int kind;
        bool hover;
        internal Choice(Metrics m, int role, string name, string description) {
            M = m;
            kind = role;
            AccessibleName = Text = name;
            AccessibleDescription = description;
            AccessibleRole = AccessibleRole.CheckButton;
            AutoSize = false;
            Checked = true;
            Cursor = Cursors.Hand;
            SetStyle(ControlStyles.UserPaint | ControlStyles.OptimizedDoubleBuffer, true);
        }
        protected override void OnMouseEnter(EventArgs e) { hover = true; base.OnMouseEnter(e); Invalidate(); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; base.OnMouseLeave(e); Invalidate(); }
        bool Small(int w) { return w < M.Px(525); }
        int LeftInset(int w) { return M.Px(kind < 0 ? 49 : w < M.Px(375) ? 16 : Small(w) ? 63 : 84); }
        int CopyWidth(int w) { return w - LeftInset(w) - M.Px(Small(w) ? 53 : 64); }
        int CopyHeight(int w) {
            return TextRenderer.MeasureText(AccessibleDescription, M.Type(14),
                new Size(Math.Max(1, CopyWidth(w)), 10000), Wrap).Height;
        }
        public int Fit(int width) {
            if (kind < 0) return M.Px(49);
            return Math.Max(M.Px(Small(width) ? 88 : 102), CopyHeight(width) + M.Px(Small(width) ? 56 : 63));
        }
        void Glyph(Graphics g, Rectangle r) {
            Box(g, r, M.Px(11), Checked ? Color.FromArgb(43,46,84) : Border, Color.Transparent, 1);
            var state = g.Save();
            g.TranslateTransform(r.X, r.Y);
            g.ScaleTransform(r.Width / 44f, r.Height / 44f);
            using (var p = new Pen(Checked ? Color.FromArgb(186,183,255) : Body, 1.8f)) {
                p.LineJoin = LineJoin.Round;
                if (kind == 0) {
                    for (int y = 12; y <= 24; y += 12) {
                        using (var path = Corners(new Rectangle(11,y,22,8),2)) g.DrawPath(p,path);
                        g.DrawLine(p,15,y+4,18,y+4);
                    }
                } else if (kind == 1) {
                    g.DrawPolygon(p, new[] {new Point(12,12),new Point(32,12),new Point(32,28),
                        new Point(20,28),new Point(12,33)});
                    g.DrawLine(p,17,18,27,18);
                    g.DrawLine(p,17,22,24,22);
                } else {
                    g.DrawRectangle(p,11,12,22,20);
                    g.DrawLine(p,18,12,18,32);
                    g.DrawLine(p,18,20,33,20);
                }
            }
            g.Restore(state);
        }
        protected override void OnPaint(PaintEventArgs e) {
            Graphics g = e.Graphics;
            g.Clear(Parent.BackColor);
            int w = Width, mid = Height / 2;
            bool small = Small(w);
            var box = Rectangle.Inflate(ClientRectangle, -M.Px(3), -M.Px(3));
            Box(g, box, M.Px(13), Checked ? Selected : hover ? Panel2 : Panel,
                Focused || hover ? SetupTheme.Focus : Checked ? Color.FromArgb(100,98,184) : Border,
                (Focused ? 2.5f : 1f) * M.Scale);
            var tick = new Rectangle(kind < 0 ? M.Px(15) : w - M.Px(small ? 39 : 46),
                mid-M.Px(11), M.Px(22), M.Px(22));
            Box(g, tick, M.Px(6), Checked ? SetupTheme.Focus : Bg, Checked ? SetupTheme.Focus : Muted, 1.5f*M.Scale);
            if (Checked) CheckMark(g, tick, Bg, M.Scale);
            int x = LeftInset(w);
            if (kind < 0) {
                TextRenderer.DrawText(g, Text, M.Type(15,true), new Rectangle(x,0,w-x,Height), SetupTheme.Text, LineText);
                return;
            }
            int icon = M.Px(small ? 36 : 44);
            if (w >= M.Px(375)) Glyph(g, new Rectangle(M.Px(small ? 15 : 23),mid-icon/2,icon,icon));
            int h = CopyHeight(w), y = mid-(h+M.Px(27))/2;
            TextRenderer.DrawText(g, Text, M.Type(17,true), new Rectangle(x,y,CopyWidth(w),M.Px(23)), SetupTheme.Text, LineText);
            if (kind == 2) {
                var badge = new Rectangle(x+M.Px(72), y+M.Px(2), M.Px(88), M.Px(20));
                Box(g,badge,M.Px(5),Color.FromArgb(55,47,38),Color.FromArgb(86,70,49),M.Scale);
                TextRenderer.DrawText(g, "OFFLINE TEST", M.Type(11,true), badge, Amber, LineText | TextFormatFlags.HorizontalCenter);
            }
            TextRenderer.DrawText(g, AccessibleDescription, M.Type(14), new Rectangle(x,y+M.Px(27),CopyWidth(w),h+2), Body, Wrap);
        }
    }

    internal sealed class RouteBar : Control {
        internal Metrics M;
        internal string[] Route;
        internal int Current;
        internal RouteBar() { DoubleBuffered = true; BackColor = Sidebar; TabStop = false; }
        protected override void OnPaint(PaintEventArgs e) {
            var g = e.Graphics;
            g.Clear(Sidebar);
            int mid = Height/2;
            int x = M.Px(Width < M.Px(940) ? 20 : 32);
            var mark = new Rectangle(x, mid-M.Px(20), M.Px(40), M.Px(40));
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var brush = new LinearGradientBrush(mark,Color.FromArgb(119,117,255),Color.FromArgb(179,123,234),45f))
            using (var path = Corners(mark,M.Px(12))) g.FillPath(brush,path);
            TextRenderer.DrawText(g,"N",M.Type(24,true),mark,Color.White,LineText | TextFormatFlags.HorizontalCenter);
            TextRenderer.DrawText(g,"НЕЙРОПОЛИС",M.Type(15,true),
                new Rectangle(mark.Right+M.Px(11),mid-M.Px(19),M.Px(123),M.Px(21)),SetupTheme.Text,LineText);
            TextRenderer.DrawText(g,"У С Т А Н О В К А",M.Type(10),
                new Rectangle(mark.Right+M.Px(12),mid+M.Px(3),M.Px(123),M.Px(15)),Body,LineText);
            int edge = Width - x;
            bool compact = Width < M.Px(955), tiny = Width < M.Px(620);
            for (int i = Route.Length - 1; i >= 0; --i) {
                if (tiny && i != Current) continue;
                bool active = i == Current;
                if (active || !compact) {
                    string caption = (tiny ? (i + 1) + " / " + Route.Length + "   " : "") +
                        (Width < M.Px(362) ? "" : Route[i]);
                    int w = M.Width(caption,13,active)+M.Px(3);
                    edge -= w;
                    TextRenderer.DrawText(g,caption,M.Type(13,active),new Rectangle(edge,0,w,Height),
                        active ? SetupTheme.Text : Body, LineText);
                    edge -= M.Px(7);
                }
                if (tiny) break;
                int size = M.Px(25);
                edge -= size;
                Rectangle node = new Rectangle(edge,mid-size/2,size,size);
                Box(g,node,size/2,active ? SetupTheme.Focus : Sidebar,
                    active ? Accent : i < Current ? Green : Border, M.Scale);
                if (i < Current) CheckMark(g,node,Green,M.Scale);
                else TextRenderer.DrawText(g,(i+1).ToString(),M.Type(13,true),node,active ? Bg : Body,LineText | TextFormatFlags.HorizontalCenter);
                if (i > 0) {
                    using (var pen = new Pen(Border)) g.DrawLine(pen,edge-M.Px(18),mid,edge-M.Px(6),mid);
                    edge -= M.Px(24);
                }
            }
            using (var p = new Pen(Line)) g.DrawLine(p,0,Height-1,Width,Height-1);
        }
    }
}
