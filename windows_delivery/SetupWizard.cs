using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Diagnostics;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using T = SetupTheme;

internal static partial class Wrapper {
    const string Marker = "neuropolis-components.json";

    // Read-only preflight. Walk from the volume down so no existing junction
    // or symbolic link is traversed while inspecting the destination.
    static bool RegularPath(string path, bool directory) {
        try {
            var attr = File.GetAttributes(path);
            if ((attr & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Путь содержит ссылку. Выберите папку без ссылок.");
            if (((attr & FileAttributes.Directory) != 0) != directory)
                throw new IOException("Здесь уже есть другой объект. Выберите другую папку.");
            return true;
        } catch (FileNotFoundException) { return false; }
          catch (DirectoryNotFoundException) { return false; }
    }

    static string LocalFolder(string value, bool required) {
        string path = value.Trim().TrimEnd('\\');
        if (!Regex.IsMatch(path, @"^[A-Za-z]:\\[^/:*?""<>|]+$"))
            throw new IOException("Введите полный путь к локальной папке или нажмите «Обзор».");
        string part = path.Substring(0,3);
        if (!Directory.Exists(part) || new DriveInfo(part).DriveType == DriveType.Network)
            throw new IOException("Выберите доступный локальный диск.");
        bool exists = true;
        foreach (string name in path.Substring(3).Split('\\')) {
            if (name.Length == 0 || name.EndsWith(".") || name.EndsWith(" ") ||
                Regex.IsMatch(name, @"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)", RegexOptions.IgnoreCase))
                throw new IOException("Исправьте имя папки. Уберите лишние точки и разделители.");
            part = Path.Combine(part,name);
            if (exists) exists = RegularPath(part,true);
        }
        if (required && !exists) throw new IOException("Папка не найдена. Укажите существующую папку.");
        return Path.GetFullPath(path);
    }

    static string CheckDestination(string value, string roles) {
        string root = LocalFolder(value,false);
        if (!Directory.Exists(root)) return root;
        string marker = Path.Combine(root, Marker);
        if (!RegularPath(marker,false)) {
            if (Directory.EnumerateFileSystemEntries(root).Any())
                throw new IOException("Папка занята другими файлами. Выберите новую или пустую папку.");
            return root;
        }
        object product;
        if (new FileInfo(marker).Length > Json.MaxJsonLength ||
            !Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(marker)).TryGetValue("product",out product)
            || !Object.Equals(product, "Neuropolis"))
            throw new IOException("Папка не распознана. Выберите пустую папку.");
        foreach (string role in roles.Split(',')) {
            string dir = Path.Combine(root,role);
            if (!RegularPath(dir,true)) continue;
            foreach (string child in new[] {"Data","Program","support","cache","Temp","releases","control"})
                RegularPath(Path.Combine(dir,child),true);
            if (role == "Manager") {
                RegularPath(Path.Combine(dir,"state.json"),false);
                RegularPath(Path.Combine(dir,"NeuropolisDelivery.exe"),false);
            }
        }
        return root;
    }

    // Rows are measured with the same renderer as the actual controls.
    // Allocate a gutter only when needed. AutoScroll never needs a horizontal bar.
    sealed class Copy : Control {
        public Copy(string text, Color color) {
            DoubleBuffered = true;
            AccessibleRole = AccessibleRole.StaticText;
            ForeColor = color;
            TabStop = false;
            Text = text;
        }
        protected override void OnPaint(PaintEventArgs e) {
            TextRenderer.DrawText(e.Graphics,Text,Font,ClientRectangle,ForeColor,T.Wrap);
        }
    }

    sealed class Column : Panel {
        readonly Panel sheet = new Panel();
        readonly List<Func<int,int,int,int>> rows = new List<Func<int,int,int,int>>();
        readonly HashSet<Control> keep = new HashSet<Control>();
        public T.Metrics M;
        readonly bool help;
        public Column(bool info) {
            help = info;
            BackColor = sheet.BackColor = info ? T.Sidebar : T.Bg;
            AutoScroll = true;
            TabStop = false;
            AccessibleName = info ? "Справка по шагу" : "Параметры установки";
            Controls.Add(sheet);
        }
        public void ClearRows() {
            sheet.SuspendLayout();
            foreach (Control c in sheet.Controls.Cast<Control>().ToArray()) {
                sheet.Controls.Remove(c);
                if (!keep.Contains(c)) c.Dispose();
            }
            keep.Clear();
            rows.Clear();
            sheet.ResumeLayout(false);
            AutoScrollPosition = Point.Empty;
        }
        public void Add(Control control, bool persistent = false) {
            if (persistent) keep.Add(control);
            control.TabIndex = sheet.Controls.Count;
            sheet.Controls.Add(control);
        }
        public void Row(Func<int,int,int,int> row) { rows.Add(row); }
        public void Gap(int height) { Row((x,y,w) => M.Px(height)); }
        public void Rule() {
            var rule = new Panel { BackColor=T.Line };
            Add(rule);
            Row((x,y,w) => { rule.SetBounds(x,y+M.Px(help ? 4 : 7),w,1); return M.Px(help ? 9 : 16); });
        }
        public Copy Paragraph(string text, int size, Color color, bool bold=false, int gap=10, int indent=0) {
            var line = new Copy(text,color);
            Add(line);
            Row((x,y,w) => {
                if (line.Text.Length == 0) { line.Visible = false; return 0; }
                line.Visible = true;
                int offset = M.Px(indent);
                int font = size > 22 && w < M.Px(550) ? 23 : size;
                line.Font = M.Type(font,bold);
                int height = TextRenderer.MeasureText(line.Text,line.Font,new Size(w-offset,100000),T.Wrap).Height+2;
                line.SetBounds(x+offset,y,w-offset,height);
                return height+M.Px(gap);
            });
            return line;
        }
        public void Choice(T.Choice item) {
            Add(item,true);
            Row((x,y,w) => {
                item.M = M;
                int h = item.Fit(w);
                item.SetBounds(x,y,w,h);
                return h+M.Px(6);
            });
        }
        public void Action(T.Command b, int width=0) {
            Add(b);
            Row((x,y,w) => {
                b.M = M;
                b.SetBounds(x,y,width==0 ? w : Math.Min(w,M.Px(width)),M.Px(40));
                return M.Px(46);
            });
        }
        int Measure(int w) {
            int pad = M.Px(help ? (w < M.Px(300) ? 15 : 25) : (w < M.Px(565) ? 18 : 32));
            int y = M.Px(w < M.Px(500) ? 19 : 26);
            foreach (var layout in rows) y += layout(pad,y,w-2*pad);
            return y+M.Px(18);
        }
        public void Fit(bool reset=false) {
            if (Width < 10 || Height < 10 || M == null) return;
            int scroll = reset ? 0 : -AutoScrollPosition.Y;
            SuspendLayout();
            sheet.SuspendLayout();
            AutoScrollPosition = Point.Empty;
            int w = Width;
            int h = Measure(w);
            if (h > Height) {
                w -= Math.Max(SystemInformation.VerticalScrollBarWidth, M.Px(18));
                h = Measure(w);
            }
            sheet.SetBounds(0,0,w,h);
            sheet.ResumeLayout(false);
            ResumeLayout(true);
            // After a short page grows, WinForms can leave WS_HSCROLL on the
            // borderless panel although the sheet fits and HScroll is false.
            if (IsHandleCreated && !HScroll && ClientSize.Height < Height)
                UpdateStyles();
            AutoScrollPosition = new Point(0,scroll);
            sheet.Invalidate(true);
        }
    }

    sealed class SetupWizard : Form {
        enum Page { Programs, Folder, Manager, Review, Install, Result }
        static readonly string[] Names = { "Менеджер", "Клиент", "Студия" };
        static readonly string[] Roles = { "Manager","Client","Studio" };
        static readonly string[] Titles = { "Программы","Папка","Настройка","Проверка","Установка","Итог" };
        static readonly string[] Advice = {
            "Отметьте хотя бы одну программу. Позже можно вернуться и добавить остальные.",
            "Здесь будут выполняться запросы. Для чата установите Клиент на этом или другом компьютере и разрешите ему доступ.",
            "Для чатов не нужны Студия и местный Менеджер. Для ответа подключите Клиент к разрешённому Менеджеру с готовой моделью на этом или другом ПК.",
            "Для чата настройте местный Менеджер, запустите модель и разрешите подключение Клиента. Студия для чатов не нужна.",
            "Студия откроется автономно в режиме OFFLINE TEST. Для связи с Менеджером нужен совместимый Клиент.",
            "Менеджер и Студия будут работать отдельно. Для связи Студии с Менеджером нужен совместимый Клиент.",
            "Чаты доступны в Клиенте. Для ответов нужен разрешённый Менеджер с готовой моделью. Студия работает в режиме OFFLINE TEST.",
            "Все три программы будут на одном компьютере. Для первого ответа в чате настройте Менеджер, запустите модель и разрешите подключение Клиента."
        };

        // WinForms retains equal Font objects even when another equivalent
        // instance is assigned. All controls, including hidden fields, must
        // release their references before we dispose any DPI's fonts.
        readonly Dictionary<int,T.Metrics> metrics=new Dictionary<int,T.Metrics>();
        T.Metrics m;
        T.Metrics AtDpi(int dpi) {
            if (!metrics.ContainsKey(dpi)) metrics.Add(dpi,new T.Metrics(dpi));
            return metrics[dpi];
        }
        readonly T.RouteBar header = new T.RouteBar();
        readonly Column main = new Column(false), guide = new Column(true);
        readonly Panel footer = new Panel { BackColor=T.Sidebar };
        readonly T.Choice[] options;
        readonly T.Choice defer;
        readonly TextBox destination = Field("Папка установки");
        readonly TextBox engine = Field("Папка ядра Colibri"), models = Field("Папка моделей");
        readonly TextBox port = Field("Порт HTTPS"), slots = Field("Слоты моделей");
        readonly T.Command next, back, cancel, info;
        readonly Label footnote = new Label { ForeColor=T.Muted, TextAlign=ContentAlignment.MiddleLeft };
        readonly Dictionary<TextBox,Copy> errors = new Dictionary<TextBox,Copy>();
        readonly HashSet<string> confirmed = new HashSet<string>();
        readonly HashSet<string> expanded = new HashSet<string>();
        Copy note, selection, operation, status;
        Page page;
        bool busy, overlay, arranging, started, configFailed;
        Control helpOrigin;
        string settings = "Настройка ядра отложена.", failure;
        public int Result { get; private set; }

        static TextBox Field(string title) {
            return new TextBox { AccessibleName=title, BackColor=T.Sidebar, ForeColor=T.Text,
                BorderStyle=BorderStyle.None, ShortcutsEnabled=true };
        }
        T.Command Button(string text, Action action) {
            var b = new T.Command(m,text);
            b.Click += (s,e) => action();
            return b;
        }

        public SetupWizard() {
            Text = "Установка Нейрополиса x64";
            Result = 2;
            StartPosition = FormStartPosition.CenterScreen;
            AutoScaleMode = AutoScaleMode.None;
            BackColor = T.Bg;
            DoubleBuffered = true;
            using (var g = Graphics.FromHwnd(IntPtr.Zero)) m = AtDpi((int)g.DpiX);
            options = new[] {
                new T.Choice(m,0,Names[0],"Запускает модели на этом компьютере и обрабатывает запросы Клиентов."),
                new T.Choice(m,1,Names[1],"Открывает чаты. Для ответа нужен доступ к местному или удалённому Менеджеру с готовой моделью."),
                new T.Choice(m,2,Names[2],"Отдельное пространство для чатов и материалов. Для связи с Менеджером нужен совместимый Клиент.")
            };
            foreach (var option in options) option.CheckedChanged += (s,e) => SelectionChanged();
            defer = new T.Choice(m,-1,"Настроить ядро позже","Не менять конфигурацию ядра при установке.");
            defer.CheckedChanged += (s,e) => ShowPage(Page.Manager);
            destination.Text = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData,
                Environment.SpecialFolderOption.DoNotVerify),"Neuropolis");
            port.Text = "0";
            slots.Multiline = slots.AcceptsReturn = true;
            slots.ScrollBars = ScrollBars.Vertical;
            slots.Text = "slot1 8001";
            back = Button("Назад", () => { if (!busy && !started) ShowPage(Route()[Index()-1]); });
            next = Button("Далее", Advance);
            next.Primary = true;
            cancel = Button("Отмена", () => { if (!busy) Close(); });
            cancel.Link = true;
            info = Button("Справка", () => ToggleHelp(!overlay));
            footer.Controls.AddRange(new Control[]{back,cancel,next,footnote});
            footer.Paint += (s,e) => { using (var p=new Pen(T.Line)) e.Graphics.DrawLine(p,0,0,footer.Width,0); };
            Controls.AddRange(new Control[]{main,guide,info,header,footer});
            main.TabIndex=0; guide.TabIndex=1; info.TabIndex=2; footer.TabIndex=3;
            header.TabStop = footnote.TabStop = false;
            back.TabIndex=0; next.TabIndex=1; cancel.TabIndex=2;
            AcceptButton = next;
            FormClosing += (s,e) => { if (busy) e.Cancel=true; };
            SizeForDisplay(Screen.FromPoint(Cursor.Position).WorkingArea);
            Resize += (s,e) => Arrange();
            ShowPage(Page.Programs);
            Shown += (s,e) => { Arrange(); options[0].Select(); };
        }

        void SizeForDisplay(Rectangle area) {
            MinimumSize = new Size(Math.Min(m.Px(440),area.Width),Math.Min(m.Px(370),area.Height));
            Size = new Size(Math.Min(m.Px(1080),area.Width),Math.Min(m.Px(704),area.Height));
        }
        protected override void WndProc(ref Message msg) {
            if (msg.Msg == 0x02E0 && m != null && next != null) {
                var rect = (NativeRect)System.Runtime.InteropServices.Marshal.PtrToStructure(msg.LParam,typeof(NativeRect));
                SetDpi((int)msg.WParam & 0xffff, Rectangle.FromLTRB(rect.X,rect.Y,rect.R,rect.B));
                return;
            }
            base.WndProc(ref msg);
        }
        [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential)]
        struct NativeRect { public int X,Y,R,B; }
        void SetDpi(int dpi, Rectangle suggested) {
            m = AtDpi(dpi);
            var area = Screen.FromRectangle(suggested).WorkingArea;
            SizeForDisplay(area);
            int w = Math.Min(area.Width,suggested.Width), h = Math.Min(area.Height,suggested.Height);
            SetBounds(Math.Max(area.X,Math.Min(area.Right-w,suggested.X)),
                      Math.Max(area.Y,Math.Min(area.Bottom-h,suggested.Y)),w,h);
            Arrange();
        }
        protected override void Dispose(bool disposing) {
            base.Dispose(disposing);
            if (disposing && m != null) {
                foreach (var c in new Control[] {defer,destination,engine,models,port,slots}.Concat(options))
                    if (!c.IsDisposed) c.Dispose();
                foreach (var item in metrics.Values) item.Dispose();
                metrics.Clear();
                m=null;
            }
        }

        int Mask() {
            int mask = 0;
            for (int i=0; i<options.Length; ++i) if (options[i].Checked) mask |= 1<<i;
            return mask;
        }
        string Chosen() { return String.Join(",", Roles.Where((v,i)=>options[i].Checked)); }
        string Selected() {
            return String.Join(", ",Names.Where((v,i)=>options[i].Checked)) + (options[2].Checked ? " (OFFLINE TEST)" : "");
        }
        bool Configure { get { return options[0].Checked && !defer.Checked; } }
        Page[] Route() {
            return Enum.GetValues(typeof(Page)).Cast<Page>().Where(p=>p!=Page.Manager || options[0].Checked).ToArray();
        }
        int Index() { return Array.IndexOf(Route(),page); }
        void Steps() {
            header.Route = Route().Select(p=>Titles[(int)p]).ToArray();
            header.Current = Index();
            header.AccessibleName = String.Join(" → ",header.Route) + ". Сейчас " + Titles[(int)page];
            header.Invalidate();
        }

        void Arrange() {
            if (arranging || WindowState==FormWindowState.Minimized || ClientSize.Width<1) return;
            arranging=true;
            try {
                int w=ClientSize.Width, h=ClientSize.Height;
                bool narrow=w<m.Px(750);
                int top=m.Px(w<m.Px(900) ? 64 : 77), bottom=m.Px(69);
                bool leavingHelp = !narrow && overlay;
                if (leavingHelp) overlay=false;
                header.M=main.M=guide.M=m;
                back.M=next.M=cancel.M=info.M=m;
                header.SetBounds(0,0,w-(narrow ? m.Px(110) : 0),top);
                info.Visible=narrow;
                info.Text=info.AccessibleName=overlay ? "Закрыть" : "Справка";
                info.SetBounds(w-m.Px(104),(top-m.Px(40))/2,m.Px(96),m.Px(40));
                footer.SetBounds(0,h-bottom,w,bottom);
                int right=narrow ? w : (int)(w*.325);
                int area=h-top-bottom;
                main.SetBounds(0,top,narrow ? w : w-right,area);
                guide.SetBounds(w-right,top,right,area);
                main.Visible=footer.Enabled=!overlay;
                guide.Visible=!narrow || overlay;
                int pad=m.Px(w<m.Px(630) ? 10 : 24), y=m.Px(13), height=m.Px(43);
                next.SetBounds(w-pad-m.Px(139),y,m.Px(139),height);
                cancel.SetBounds(next.Left-m.Px(99),y,m.Px(91),height);
                back.SetBounds(pad,y,m.Px(95),height);
                footnote.Font=m.Type(13);
                footnote.SetBounds(pad,y,Math.Max(0,next.Left-pad-m.Px(110)),height);
                footnote.Visible=!back.Visible && (w>=m.Px(650) || page==Page.Programs && Mask()==0);
                main.Fit(); guide.Fit();
                if (leavingHelp) ReturnFromHelp();
                Invalidate(true);
            } finally { arranging=false; }
        }
        void ToggleHelp(bool value) {
            // F1 can be pressed from an editor, not just from the help button.
            if (value && !overlay) helpOrigin=ActiveControl;
            overlay=value;
            Arrange();
            if (value) info.Select();
            else ReturnFromHelp();
        }
        void ReturnFromHelp() {
            var origin=helpOrigin;
            helpOrigin=null;
            if (origin!=null && !origin.IsDisposed && origin.FindForm()==this && origin.CanSelect) {
                origin.Select();
                // Select scrolls only the editor into view. Keep the validation
                // message immediately below it visible as on the original error.
                var box=origin as TextBox;
                Copy error;
                if (box!=null && errors.TryGetValue(box,out error) && error.Visible && error.Text.Length>0)
                    main.ScrollControlIntoView(error);
            }
            else if (info.CanSelect) info.Select();
            else if (next.CanSelect) next.Select();
        }
        protected override bool ProcessDialogKey(Keys key) {
            if (key==Keys.Escape) {
                if (overlay) ToggleHelp(false);
                else if (!busy) Close();
                return true;
            }
            if (overlay && key==Keys.Enter && !guide.ContainsFocus) { ToggleHelp(false); return true; }
            return base.ProcessDialogKey(key);
        }
        protected override bool ProcessCmdKey(ref Message msg, Keys key) {
            if (key == Keys.Enter && (msg.LParam.ToInt64() & 0x40000000) != 0) return true;
            if (key==Keys.F1 && info.Visible) { ToggleHelp(!overlay); return true; }
            if ((key==Keys.PageDown || key==Keys.PageUp) && !slots.Focused) {
                var view = overlay || guide.ContainsFocus ? guide : main;
                view.AutoScrollPosition = new Point(0,Math.Max(0,-view.AutoScrollPosition.Y+
                    (key==Keys.PageDown ? 1 : -1)*view.Height*3/4));
                return true;
            }
            return base.ProcessCmdKey(ref msg,key);
        }

        void ShowPage(Page target) {
            page=target;
            overlay=false;
            helpOrigin=null;
            expanded.Clear();
            foreach (var box in errors.Keys) {
                box.Parent=null;
                box.AccessibleDescription=null;
            }
            main.ClearRows();
            errors.Clear();
            status=null;
            back.Visible=page!=Page.Programs && !started;
            next.Enabled=!busy;
            next.Text=next.AccessibleName=page==Page.Review ? "Установить" :
                busy ? "Установка…" : page==Page.Result ? "Готово" : "Далее";
            cancel.Visible=!started;
            AcceptButton=busy ? null : next;
            footnote.Text=busy ? "Подождите, идёт запись файлов" : "Windows x64   ·   Для текущего пользователя";
            Steps();
            HelpPage();
            switch (page) {
                case Page.Programs:
                    Heading("Что установить на этот компьютер?", "Выберите одну или несколько программ.");
                    foreach (var option in options) main.Choice(option);
                    main.Gap(6);
                    note=main.Paragraph("",14,T.Green);
                    SelectionChanged();
                    break;
                case Page.Folder:
                    Heading("Куда установить Нейрополис?", "Укажите общую папку для выбранных программ.");
                    Input(destination,true);
                    main.Paragraph("Подойдёт новая, пустая или ранее созданная Нейрополисом папка.",14,T.Body);
                    main.Rule(); main.Gap(10);
                    main.Paragraph("Выбрано для установки",16,T.Text,true);
                    main.Paragraph(Selected(),15,T.Body);
                    break;
                case Page.Manager:
                    Heading("Настройка Менеджера","Ядро и модели можно подключить сейчас или после установки.");
                    main.Choice(defer);
                    if (Configure) {
                        Input(engine,true); Input(models,true);
                        Input(port,false);
                        main.Paragraph("0 — выбрать автоматически. Вручную — от 1024 до 65535.",13,T.Body);
                        Input(slots,false);
                        main.Paragraph("По одному слоту на строку. Пример защищённого слота — slot1 8001 *",13,T.Body);
                        main.Action(Button("Проверить папки и порты",()=>ValidateSettings()),232);
                        status=main.Paragraph("",14,T.Green);
                    } else {
                        main.Gap(12);
                        main.Paragraph("Конфигурация ядра не изменится. Позже откройте настройки Менеджера и укажите папки с движком и моделями.",15,T.Body);
                    }
                    break;
                case Page.Review:
                    Heading("Проверьте свой выбор","Запись начнётся после нажатия «Установить».");
                    Summary("Программы",Selected(),Page.Programs);
                    Summary("Папка установки",destination.Text,Page.Folder);
                    if (options[0].Checked) Summary("Менеджер",Configure ?
                        "Ядро — "+engine.Text+"\nМодели — "+models.Text+
                        "\nПорт HTTPS — "+(Int32.Parse(port.Text)==0 ? "автоматически" : port.Text)+
                        "\nСлоты — "+String.Join(", ",slots.Lines.Where(s=>!String.IsNullOrWhiteSpace(s)))
                        : "Настроить ядро позже",Page.Manager);
                    main.Paragraph("Установка не открывает доступ из сети.",14,T.Green);
                    break;
                case Page.Install:
                    Heading("Установка программ",Selected());
                    operation=main.Paragraph("Подготовка файлов…",16,T.Text,true);
                    var progress=new ProgressBar { Style=ProgressBarStyle.Marquee, AccessibleName="Идёт установка" };
                    main.Add(progress);
                    main.Row((x,y,w)=>{ progress.SetBounds(x,y,w,m.Px(8));return m.Px(28); });
                    main.Paragraph("Дождитесь окончания записи. Пока она идёт, закрыть мастер или повторить установку нельзя.",15,T.Body);
                    break;
                case Page.Result:
                    Heading(failure!=null ? "Установка не завершена" : configFailed ?
                        "Настройку нужно завершить" : "Установка завершена",destination.Text);
                    for (int i=0;i<Roles.Length;++i) {
                        if (!options[i].Checked) continue;
                        string role=Roles[i];
                        bool ok=confirmed.Contains(role);
                        string name=Names[i]+(i==2 ? "  ·  OFFLINE TEST" : "");
                        LineAction(name,ok ? Button("Открыть "+(i==2 ? "Студию" : Names[i]),()=>Open(role)) : null);
                        main.Paragraph(ok ? "✓  Установка подтверждена" :
                            "Установка не подтверждена. Проверьте папку и повторите установку этой программы.",
                            14,ok ? T.Green : T.Amber);
                        if (i==0) main.Paragraph(ok ? settings : "Настройки не применялись.",14,configFailed ? T.Amber : T.Body);
                        main.Rule();
                    }
                    if (failure!=null) main.Paragraph(failure,14,T.Amber);
                    if ((Mask()&3)!=0) main.Paragraph("Готовность модели и доступ к ней ещё не проверены.",14,T.Body);
                    break;
            }
            Arrange();
            main.Fit(true);
            if (page==Page.Programs) options[0].Select();
            else if (page==Page.Folder) destination.Select();
            else if (page==Page.Manager) defer.Select();
            else if (!busy) next.Select();
        }

        void Heading(string title, string lead) {
            main.Paragraph(title,28,T.Text,true,7);
            main.Paragraph(lead,15,T.Body,false,19);
        }
        void SelectionChanged() {
            int mask=Mask();
            next.Enabled=mask!=0;
            note.Text=mask==0 ? "Выберите хотя бы одну программу, чтобы продолжить." :
                "Установка не открывает доступ из сети.";
            note.ForeColor=mask==0 ? T.Amber : T.Green;
            footnote.Text=mask==0 ? "Выберите программу" : "Windows x64   ·   Для текущего пользователя";
            footnote.Visible=mask==0 || ClientSize.Width>=m.Px(650);
            selection.Text=Advice[mask];
            Steps();
            main.Fit(); guide.Fit();
        }

        void HelpPage() {
            guide.ClearRows();
            switch (page) {
                case Page.Programs:
                    HelpText("Что такое Нейрополис?", "Программы для работы с языковыми моделями. Можно вести чаты и запускать модели на одном компьютере или распределить работу между несколькими.");
                    guide.Paragraph("Ваш выбор",16,T.Focus,true,6);
                    selection=guide.Paragraph(Advice[Mask()],14,T.Body,false,18);
                    Fold("На одном компьютере","Для чата с местной моделью выберите Менеджер и Клиент. Ядро и модели указываются отдельно. Студия нужна только для рабочего пространства.");
                    Fold("На разных компьютерах","На машине с моделями установите Менеджер, на рабочем месте — Клиент. Разрешите подключение Клиента и проверьте готовность модели.");
                    Fold("Зачем нужна Студия?","В этой поставке Студия работает в режиме OFFLINE TEST. Для связи с Менеджером ей нужен совместимый Клиент.");
                    Fold("Как изменить выбор?","Откройте мастер ещё раз и укажите ту же папку. Снятие флажка не удаляет ранее установленную программу.");
                    break;
                case Page.Folder:
                    HelpText("Куда ставить программы?","Выберите локальную папку, куда вам разрешено записывать файлы. У каждой программы будет отдельный каталог.");
                    HelpText("Повторная установка","Выберите прежнюю папку Нейрополиса, чтобы сохранить профили и данные. Мастер проверит её до записи.");
                    Fold("Где хранить модели?","Модели могут оставаться в отдельной папке. Переносить их в папку установки не нужно.");
                    break;
                case Page.Manager:
                    HelpText("Когда настраивать ядро?","Если движок Colibri и модели уже на компьютере, снимите флажок и выберите обе папки. Иначе вернитесь к настройке в Менеджере.");
                    HelpText("Локальное подключение","Нулевой порт означает автоматический выбор. После сохранения мастер покажет фактический номер. Внешний доступ настраивается отдельно.");
                    Fold("Что такое слот?","Слот задаёт идентификатор и порт процесса модели. Пример — slot1 8001. Звёздочка после пробела отмечает защищённый слот.");
                    Fold("Что проверит мастер?","Пути, формат и доступность портов. При сохранении Менеджер дополнительно проверит движок. Модель не запускается.");
                    break;
                case Page.Review:
                    HelpText("Перед установкой","Нажмите «Изменить» рядом с нужным пунктом. При переходе назад введённые параметры сохранятся.");
                    HelpText("Что произойдёт","Программы будут установлены или восстановлены по отдельности. Мастер не устанавливает модели и не запускает программы автоматически.");
                    break;
                case Page.Install:
                    HelpText("Идёт установка","Мастер проверяет пакеты и ждёт подтверждения от каждой программы. Время зависит от диска и выбранного состава.");
                    break;
                case Page.Result:
                    HelpText("Что дальше?","Выберите, какую программу открыть. «Готово» закроет мастер без запуска программ.");
                    if (options[0].Checked) guide.Paragraph("В Менеджере проверьте настройки ядра и запустите модель.",14,T.Body);
                    if (options[1].Checked) guide.Paragraph("Подключите Клиент к разрешённому Менеджеру. Когда модель будет готова, отправьте пробный запрос.",14,T.Body);
                    if (options[2].Checked) guide.Paragraph("Откройте Студию для автономной проверки рабочего пространства.",14,T.Body);
                    break;
            }
        }
        void HelpText(string title, string text) {
            guide.Paragraph(title,17,T.Text,true,9);
            guide.Paragraph(text,14,T.Body,false,15);
        }
        void Fold(string title, string text) {
            guide.Rule();
            T.Command b=null;
            b=Button((expanded.Contains(title) ? "−  " : "+  ")+title,()=>{
                if (!expanded.Remove(title)) expanded.Add(title);
                int y=-guide.AutoScrollPosition.Y;
                HelpPage();
                guide.Fit();
                guide.AutoScrollPosition=new Point(0,y);
                var target=guide.Controls[0].Controls.Cast<Control>().First(c=>c.AccessibleName==title);
                target.Select();
            });
            b.Link=true;
            b.AccessibleName=title;
            b.AccessibleDescription=expanded.Contains(title) ? "Развёрнуто" : "Свёрнуто";
            guide.Action(b);
            if (expanded.Contains(title)) guide.Paragraph(text,14,T.Body);
        }

        void LineAction(string title, T.Command button) {
            var label=new Copy(title,T.Text);
            main.Add(label);
            if (button!=null) main.Add(button);
            main.Row((x,y,w)=>{
                label.Font=m.Type(16,true);
                int width=button==null ? 0 : m.Width(button.Text,14,true)+m.Px(34);
                bool stack=w-width<m.Width(title,16,true)+m.Px(12);
                label.SetBounds(x,y,stack ? w : w-width,m.Px(24));
                if (button!=null) {
                    button.M=m;
                    button.SetBounds(stack ? x : x+w-width,stack ? y+m.Px(25) : y-m.Px(7),width,m.Px(37));
                }
                return m.Px(stack ? 68 : 34);
            });
        }
        void Summary(string title,string text,Page target) {
            var edit=Button("Изменить",()=>ShowPage(target));
            edit.Link=true;
            edit.AccessibleName="Изменить — "+title;
            LineAction(title,edit);
            main.Paragraph(text,15,T.Body,false,5);
            main.Rule(); main.Gap(6);
        }

        void Input(TextBox box, bool browse) {
            main.Paragraph(box.AccessibleName,14,T.Text,true,4);
            var border=new Panel { BackColor=T.Sidebar };
            main.Add(border);
            border.Controls.Add(box);
            box.TabIndex=0;
            box.TextChanged-=OnEdit;
            box.TextChanged+=OnEdit;
            box.Enter-=FieldFocus;
            box.Leave-=FieldFocus;
            box.Enter+=FieldFocus;
            box.Leave+=FieldFocus;
            border.Paint+=(s,e)=>{
                Color color=errors.ContainsKey(box) && errors[box].Text.Length>0 ? T.Amber : box.Focused ? T.Focus : T.Line;
                T.Box(e.Graphics,Rectangle.Inflate(border.ClientRectangle,-2,-2),m.Px(7),T.Sidebar,color,(box.Focused ? 2 : 1)*m.Scale);
            };
            T.Command pick=null;
            if (browse) {
                pick=Button("Обзор…",()=>{
                    using (var dialog=new FolderBrowserDialog { Description=box.AccessibleName,ShowNewFolderButton=false }) {
                        if (Regex.IsMatch(box.Text,@"^[A-Za-z]:\\") && Directory.Exists(box.Text))
                            dialog.SelectedPath=box.Text;
                        if (dialog.ShowDialog(this)==DialogResult.OK) box.Text=dialog.SelectedPath;
                        box.Focus();
                    }
                });
                pick.AccessibleName="Обзор — "+box.AccessibleName;
                main.Add(pick);
            }
            main.Row((x,y,w)=>{
                int h=m.Px(box.Multiline ? 72 : 42);
                int width=w-(browse ? m.Px(108) : 0);
                border.SetBounds(x,y,width,h);
                box.Font=m.Type(15);
                box.SetBounds(m.Px(11),box.Multiline ? m.Px(8) : (h-box.PreferredHeight)/2,
                    width-m.Px(22),h-m.Px(16));
                if (browse) {
                    pick.M=m;
                    pick.SetBounds(x+w-m.Px(100),y,m.Px(100),h);
                }
                return h+m.Px(6);
            });
            errors[box]=main.Paragraph("",14,T.Amber,true,10);
            errors[box].AccessibleRole=AccessibleRole.Alert;
        }
        void FieldFocus(object sender,EventArgs e) {
            var parent=((Control)sender).Parent;
            if (parent!=null) parent.Invalidate();
        }
        void OnEdit(object sender,EventArgs e) {
            var box=(TextBox)sender;
            if (status!=null) status.Text="";
            if (!errors.ContainsKey(box)) return;
            errors[box].Text="";
            box.AccessibleDescription=null;
            if (box.Parent!=null) box.Parent.Invalidate();
            main.Fit();
        }
        bool Invalid(TextBox box,string message) {
            errors[box].Text=box.AccessibleDescription=message;
            if (status!=null) status.Text="";
            main.Fit();
            box.Focus();
            main.ScrollControlIntoView(errors[box]);
            return false;
        }

        bool CheckFolder(TextBox box) {
            try {
                box.Text=box==destination ? CheckDestination(box.Text,Chosen()) : LocalFolder(box.Text,true);
                return true;
            } catch (PathTooLongException) {
                return Invalid(box,"Путь слишком длинный. Выберите папку ближе к корню диска.");
            } catch (IOException ex) {
                return Invalid(box,ex.Message);
            } catch (UnauthorizedAccessException) {
                return Invalid(box,"Нет доступа. Укажите доступную локальную папку.");
            } catch (Exception) {
                return Invalid(box,"Не удалось проверить папку. Выберите другую папку.");
            }
        }
        static bool Available(int number) {
            try {
                using (var socket=new Socket(AddressFamily.InterNetwork,SocketType.Stream,ProtocolType.Tcp)) {
                    socket.ExclusiveAddressUse=true;
                    socket.Bind(new IPEndPoint(IPAddress.Loopback,number));
                    return true;
                }
            } catch (SocketException) { return false; }
        }
        bool ValidateSettings() {
            if (!Configure) return true;
            foreach (var message in errors.Values) message.Text="";
            if (!CheckFolder(engine) || !CheckFolder(models)) return false;
            int https;
            if (!Int32.TryParse(port.Text,System.Globalization.NumberStyles.None,
                System.Globalization.CultureInfo.InvariantCulture,out https) ||
                https!=0 && (https<1024 || https>65535))
                return Invalid(port,"Введите 0 или порт от 1024 до 65535.");
            if (!Available(https))
                return Invalid(port,"Порт занят или недоступен. Выберите другой или введите 0.");
            var ids=new HashSet<string>();
            var ports=new HashSet<int> { https };
            int index=0;
            foreach (string row in slots.Lines) {
                ++index;
                if (String.IsNullOrWhiteSpace(row)) continue;
                var match=Regex.Match(row.Trim(),@"^([a-zA-Z0-9][a-zA-Z0-9_.-]{0,63})\s+([0-9]+)(?:\s+\*)?$");
                int n;
                string prefix="Строка "+index+". ";
                if (!match.Success || !Int32.TryParse(match.Groups[2].Value,out n) || n<1024 || n>65535)
                    return Invalid(slots,prefix+"Укажите ID латиницей и порт 1024–65535. Пример — slot1 8001 *");
                if (!ids.Add(match.Groups[1].Value) || !ports.Add(n))
                    return Invalid(slots,prefix+"Используйте разные ID и порты для каждого слота и HTTPS.");
                if (!Available(n)) return Invalid(slots,prefix+"Порт занят или недоступен. Выберите другой.");
            }
            if (ids.Count==0) return Invalid(slots,"Добавьте слот, например slot1 8001.");
            if (status!=null) {
                status.Text="Папки найдены, формат верный, порты доступны. Модель не запускалась.";
                main.Fit();
                main.ScrollControlIntoView(status);
            }
            return true;
        }

        void Advance() {
            if (busy || overlay) return;
            if (page==Page.Result) { Close(); return; }
            if (started || Mask()==0) return;
            if (page==Page.Folder && !CheckFolder(destination)) return;
            if (page==Page.Manager && !ValidateSettings()) return;
            if (page==Page.Review) { StartInstall(); return; }
            ShowPage(Route()[Index()+1]);
        }
        void ReportProgress(string text) {
            BeginInvoke(new Action(()=>{ if (busy) { operation.Text=text; main.Fit(); } }));
        }
        static string Launcher(string dir, string role) {
            return role=="Manager" ? Path.Combine(dir,role,"NeuropolisDelivery.exe") :
                Path.Combine(dir,role,"Program","Open.cmd");
        }
        async void StartInstall() {
            // Snapshot the selected inputs on the UI thread. Hidden fields do not
            // participate in parsing, port reservation, summary or worker calls.
            string dir=destination.Text, chosen=Chosen();
            bool save=Configure;
            string er=save ? engine.Text : null, mo=save ? models.Text : null, sl=save ? slots.Text : null;
            int po=save ? Int32.Parse(port.Text) : 0;
            busy=started=true;
            ShowPage(Page.Install);
            try {
                await Task.Run(()=>{
                    int code;
                    InstallRoles(dir,chosen,out code,(role,done)=>{
                        if (!done) ReportProgress("Установка программы «"+Names[Array.IndexOf(Roles,role)]+"»…");
                        else if (RegularPath(Launcher(dir,role),false)) confirmed.Add(role);
                    });
                    if (code!=0 || confirmed.Count!=chosen.Split(',').Length)
                        throw new IOException("Установка не подтверждена.");
                });
                Result=0;
            } catch (Exception) {
                Result=1;
                failure="Проверьте свободное место и доступ к папке. Закройте запущенные программы Нейрополиса и повторите установку.";
                if (save) settings="Конфигурация не применялась. Завершите настройку в Менеджере.";
            }
            if (save && failure==null) {
                operation.Text="Сохранение настроек Менеджера…";
                main.Fit();
                try {
                    var applied=await Task.Run(()=>ApplyManager(Path.Combine(dir,"Manager"),er,mo,po,sl));
                    var fields=(Dictionary<string,object>)applied["fields"];
                    settings="Настройки сохранены. Порт HTTPS — "+fields["listen_port"]+". "+
                        ((bool)applied["pending"] ? "Применение ожидает перезапуска." :
                        "Конфигурация принята. Запуск ядра не проверялся.");
                } catch (Exception) {
                    configFailed=true;
                    settings="Сохранение настроек не подтверждено. Откройте Менеджер, проверьте пути к Colibri и моделям, порты и слоты.";
                }
            }
            busy=false;
            ShowPage(Page.Result);
        }
        void Open(string role) {
            if (!confirmed.Contains(role)) return;
            try {
                string file=Launcher(destination.Text,role);
                if (!RegularPath(file,false)) throw new FileNotFoundException();
                Process.Start(new ProcessStartInfo(file,role=="Manager" ? "open-gui" : "") {
                    UseShellExecute=true, WorkingDirectory=Path.GetDirectoryName(file)
                });
            } catch (Exception) {
                MessageBox.Show(this,"Проверьте папку программы и при необходимости повторите установку.",
                    "Не удалось открыть программу",MessageBoxButtons.OK,MessageBoxIcon.Warning);
            }
        }
    }
}
