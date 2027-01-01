// Visible host for real WinForms controls. No desktop-wide input or DPI changes.
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Windows.Forms;

internal static class WizardKeys {
    const BindingFlags Internal = BindingFlags.Instance | BindingFlags.NonPublic;
    [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr hwnd,int message,IntPtr wp,IntPtr lp);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hwnd);
    [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern int GetWindowStyle(IntPtr hwnd,int index);
    [DllImport("user32.dll")] static extern bool GetKeyboardState([Out] byte[] state);
    [DllImport("user32.dll")] static extern bool SetKeyboardState(byte[] state);
    static readonly uint HostPid=(uint)System.Diagnostics.Process.GetCurrentProcess().Id;

    // Report interference separately from a wrong focus target within the wizard.
    sealed class InputError : Exception {
        internal InputError(string reason) : base(reason) {}
    }
    static void CheckInput(Form form, Control target) {
        Require(form!=null && form.IsHandleCreated && form.Visible,"missing test window");
        if (!form.ContainsFocus && GetForegroundWindow()!=form.Handle)
            throw new InputError("test window inactive; input not delivered");
        Require(form.ContainsFocus,"active wizard lost focus");
        Require(target!=null && target.FindForm()==form && target.IsHandleCreated,"wrong input target");
        foreach (var c in new Control[]{form,target}) {
            uint pid;
            if (GetWindowThreadProcessId(c.Handle,out pid)!=GetCurrentThreadId() || pid!=HostPid)
                throw new InputError("window outside the test process or UI thread");
        }
    }

    static void Require(bool ok, string description) {
        if (!ok) throw new InvalidOperationException(description);
    }
    static IEnumerable<Control> Descendants(Control root) {
        foreach (Control c in root.Controls) {
            if (!c.Visible) continue;
            yield return c;
            foreach (var nested in Descendants(c)) yield return nested;
        }
    }
    static T Find<T>(Control parent, string name) where T:Control {
        var control=Descendants(parent).OfType<T>().SingleOrDefault(c=>c.AccessibilityObject.Name==name);
        Require(control!=null,"missing "+name);
        return control;
    }
    static void Key(Form form, Keys key) {
        CheckInput(form,form.ActiveControl);
        MethodInfo dialog = form.GetType().GetMethod("ProcessDialogKey", Internal);
        Require((bool)dialog.Invoke(form,new object[]{key}),"unhandled "+key);
        Application.DoEvents();
        if (form.Visible) CheckInput(form,form.ActiveControl);
    }
    static void HelpKey(Form form) {
        CheckInput(form,form.ActiveControl);
        var command=form.GetType().GetMethod("ProcessCmdKey",Internal);
        var msg=Message.Create(form.Handle,0x100,(IntPtr)Keys.F1,IntPtr.Zero);
        Require((bool)command.Invoke(form,new object[]{msg,Keys.F1}),"unhandled F1");
        Application.DoEvents();
        CheckInput(form,form.ActiveControl);
        Require(Find<Button>(form,"Закрыть").Focused,"help did not open from field");
    }
    static void Space(CheckBox c) {
        var form=c.FindForm();
        CheckInput(form,c);
        Require(c.Focused,"checkbox focus");
        // WM_KEYDOWN looks up modifiers in the calling thread's queue. Leave
        // system input alone and restore this thread before pumping messages.
        var saved=new byte[256];
        if (!GetKeyboardState(saved)) throw new InputError("cannot read test queue");
        var modifiers=Control.ModifierKeys;
        try {
            if (modifiers!=Keys.None) {
                var neutral=(byte[])saved.Clone();
                foreach (var key in new[]{Keys.ShiftKey,Keys.LShiftKey,Keys.RShiftKey,
                    Keys.ControlKey,Keys.LControlKey,Keys.RControlKey,Keys.Menu,Keys.LMenu,Keys.RMenu})
                    neutral[(int)key]=0;
                if (!SetKeyboardState(neutral) || Control.ModifierKeys!=Keys.None)
                    throw new InputError("cannot isolate Space");
                Console.WriteLine("Isolated Space from {0} on test thread",modifiers);
            }
            foreach (var msg in new[]{0x100,0x101}) {
                CheckInput(form,c);
                Require(c.Focused,"Space target lost focus");
                SendMessage(c.Handle,msg,(IntPtr)Keys.Space,IntPtr.Zero);
            }
        } finally {
            if (modifiers!=Keys.None && (!SetKeyboardState(saved) || Control.ModifierKeys!=modifiers))
                throw new InputError("cannot restore test queue");
        }
        Application.DoEvents();
        CheckInput(form,form.ActiveControl);
    }
    static void Screens(Form form, CheckBox manager) {
        var origin=Screen.FromControl(form);
        var other=Screen.AllScreens.FirstOrDefault(s=>s.DeviceName!=origin.DeviceName);
        Console.WriteLine("HOST PID={0}, hwnd={1}, DPI={2}, monitor={3}",HostPid,form.Handle,
            GetDpiForWindow(form.Handle),origin.Bounds);
        if (other==null) { Console.WriteLine("NOT RUN monitor transfer: one display"); return; }
        var initial=form.Bounds;
        foreach (var screen in new[]{other,origin}) {
            CheckInput(form,manager);
            var area=screen.WorkingArea;
            form.Bounds=screen==origin ? initial : new Rectangle(area.Left,area.Top,
                Math.Min(form.Width,area.Width),Math.Min(form.Height,area.Height));
            Application.DoEvents();
            CheckInput(form,manager);
            Require(Screen.FromControl(form).DeviceName==screen.DeviceName,"wrong display after move");
            Require(manager.Focused && manager.Checked,"selection or focus lost on monitor transfer");
            Console.WriteLine("MOVE {0} window={1} DPI={2}",screen.Bounds,form.Bounds,GetDpiForWindow(form.Handle));
            Shot(form,screen==origin ? "monitor-return" : "monitor-other");
        }
    }
    static void Shot(Form form, string name) {
        var folder=Environment.GetEnvironmentVariable("W61D_TEST_REPORT_DIR");
        if (String.IsNullOrEmpty(folder)) return;
        using (var image=new Bitmap(form.Width,form.Height)) {
            form.DrawToBitmap(image,new Rectangle(Point.Empty,form.Size));
            image.Save(Path.Combine(folder,name+".png"),ImageFormat.Png);
        }
    }
    static void CheckColumn(Panel panel) {
        // A stale native scrollbar can coexist with HorizontalScroll.Visible == false.
        const int GWL_STYLE=-16, WS_HSCROLL=0x00100000;
        Require(!panel.HorizontalScroll.Visible && (GetWindowStyle(panel.Handle,GWL_STYLE)&WS_HSCROLL)==0,
            "horizontal scrollbar: "+panel.AccessibleName);
    }
    static void CheckError(Form form, TextBox port) {
        var view=Find<Panel>(form,"Параметры установки");
        var error=Descendants(view).Single(c=>c.Text==port.AccessibleDescription);
        foreach (var c in new Control[]{port,error}) {
            var rect=view.RectangleToClient(c.RectangleToScreen(c.ClientRectangle));
            Require(view.ClientRectangle.Contains(rect),"invalid port or error outside viewport: "+rect);
        }
        CheckColumn(view);
    }
    static void Layout(Form form,int dpi,Size size) {
        var bounds=new Rectangle(form.Location,new Size(size.Width*dpi/96,size.Height*dpi/96));
        form.GetType().GetMethod("SetDpi",Internal).Invoke(form,new object[]{dpi,bounds});
        Application.DoEvents();
        var next=Find<Button>(form,"Далее");
        Require(next.Enabled && next.Parent.ClientRectangle.Contains(next.Bounds),"footer bounds");
        var guide=Descendants(form).FirstOrDefault(c=>c.AccessibleName=="Справка по шагу");
        Require((guide!=null)==(size.Width>=780),"unexpected help layout");
        foreach (var c in Descendants(form)) {
            var panel=c as Panel;
            if (panel!=null) CheckColumn(panel);
            if (c is ButtonBase || c is TextBox) {
                Require(!String.IsNullOrWhiteSpace(c.AccessibleName),"unnamed control");
                Require(c.Left>=0 && c.Right<=c.Parent.ClientSize.Width,"clipped "+c.AccessibleName);
                foreach (Control other in c.Parent.Controls)
                    if (other!=c && other.Visible && other is ButtonBase)
                        Require(!other.Bounds.IntersectsWith(c.Bounds),"buttons overlap");
            }
        }
        Shot(form,"layout-"+size.Width+"-"+dpi);
        Console.WriteLine("SIM {0} dpi {1}x{2} actual {3}x{4}",dpi,size.Width,size.Height,form.Width,form.Height);
    }

    [STAThread] static int Main(string[] args) {
        SetProcessDPIAware();
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
        try {
            string folder=Path.GetFullPath(args[0]);
            return Run(folder,Assembly.LoadFrom(Path.Combine(folder,"Setup.exe")));
        }
        catch (InputError ex) { Console.WriteLine("INPUT ERROR: "+ex.Message); return 2; }
        catch (Exception ex) { Console.WriteLine(ex.ToString()); return 1; }
    }

    static int Run(string folder, Assembly setup) {
        string target=Path.Combine(folder,"Проверка клавиш "+Guid.NewGuid().ToString("N"));
        Application.EnableVisualStyles();
        Type wizard=setup.GetType("Wrapper+SetupWizard",true);
        using (Form form=(Form)Activator.CreateInstance(wizard,true)) {
            form.Show();
            Application.DoEvents();
            var manager=Find<CheckBox>(form,"Менеджер");
            var client=Find<CheckBox>(form,"Клиент");
            CheckInput(form,manager);
            Require(manager.Focused && manager.Checked,"initial focus");
            Screens(form,manager);
            Key(form,Keys.Tab);
            Require(client.Focused,"Tab order");
            Key(form,Keys.Shift | Keys.Tab);
            Require(manager.Focused,"reverse Tab order");
            Space(manager);
            Require(!manager.Checked && client.Checked,"Space deselect");
            Space(manager);
            Require(manager.Checked,"Space select");
            foreach (var dpi in new[]{96,120,144}) {
                Layout(form,dpi,new Size(1080,704));
                Layout(form,dpi,new Size(780,570));
                var main=Find<Panel>(form,"Параметры установки");
                var help=Find<Panel>(form,"Справка по шагу");
                Find<Button>(form,"На одном компьютере").PerformClick();
                Require(main.VerticalScroll.Visible && help.VerticalScroll.Visible,"two scroll regions");
                main.AutoScrollPosition=new Point(0,74);
                Require(main.AutoScrollPosition.Y<0,"main scroll");
                int y=main.AutoScrollPosition.Y;
                help.AutoScrollPosition=new Point(0,100);
                Require(help.AutoScrollPosition.Y<0 && main.AutoScrollPosition.Y==y,"help scroll isolation");
                Find<Button>(form,"На одном компьютере").PerformClick();
                Layout(form,dpi,new Size(580,460));
                var info=Find<Button>(form,"Справка");
                info.Select();
                Key(form,Keys.Enter);
                Require(Find<Button>(form,"Закрыть").Focused && !manager.Visible,"narrow help");
                Shot(form,"help-"+dpi);
                Key(form,Keys.Escape);
                Require(info.Focused && manager.Visible,"help focus return");
            }
            Find<Button>(form,"Далее").Select();
            Key(form,Keys.Enter);
            var dest=Find<TextBox>(form,"Папка установки");
            dest.Text=target;
            dest.Select();
            HelpKey(form);
            Key(form,Keys.Escape);
            Require(dest.Focused && dest.Text==target,"F1/Esc must restore folder focus");
            Shot(form,"folder-after-esc");
            HelpKey(form);
            form.GetType().GetMethod("SetDpi",Internal).Invoke(form,new object[]{
                96,new Rectangle(form.Location,new Size(780,570))});
            Application.DoEvents();
            CheckInput(form,dest);
            Require(dest.Focused && dest.Text==target,"widening help must restore folder focus");
            Shot(form,"folder-after-widen");
            form.Size=new Size(620,430);
            Application.DoEvents();
            Key(form,Keys.Enter);
            var defer=Find<CheckBox>(form,"Настроить ядро позже");
            Require(defer.Checked,"defer default");
            Space(defer);
            Find<TextBox>(form,"Папка ядра Colibri").Text=folder;
            Find<TextBox>(form,"Папка моделей").Text=folder;
            var port=Find<TextBox>(form,"Порт HTTPS");
            port.Text="70000";
            port.Select();
            Key(form,Keys.Enter);
            Require(port.Focused && port.AccessibleDescription.Contains("65535"),"active port rejected");
            HelpKey(form);
            Key(form,Keys.Escape);
            Require(port.Focused && port.Text=="70000","F1/Esc must restore invalid port focus");
            Shot(form,"port-after-esc");
            CheckError(form,port);
            HelpKey(form);
            form.Width=1080;
            Application.DoEvents();
            CheckInput(form,port);
            Require(port.Focused && port.Text=="70000" && port.AccessibleDescription.Contains("65535"),
                "widening help must restore invalid port focus, text and error");
            Shot(form,"port-after-widen");
            CheckError(form,port);
            Console.WriteLine("PASS F1: folder and invalid port, Esc and widening (4/4)");
            defer.Select();
            Space(defer);
            Require(!Descendants(form).Contains(port) && port.FindForm()==null && !port.CanFocus && defer.Checked,
                "deferred fields still attached");
            Key(form,Keys.Enter);
            Require(Find<Button>(form,"Установить").Enabled,"review reachable");
            Key(form,Keys.Escape);
            Require(!form.Visible && !Directory.Exists(target),"escape left output");
        }
        Console.WriteLine("PASS accessible names, Tab, Shift+Tab, Space, Enter, Esc, scroll, help, F1 field return, deferred port, 9 layouts");
        return 0;
    }
}
