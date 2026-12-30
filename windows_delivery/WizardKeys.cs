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
        MethodInfo dialog = form.GetType().GetMethod("ProcessDialogKey", Internal);
        Require((bool)dialog.Invoke(form,new object[]{key}),"unhandled "+key);
        Application.DoEvents();
    }
    static void HelpKey(Form form) {
        var command=form.GetType().GetMethod("ProcessCmdKey",Internal);
        var msg=Message.Create(form.Handle,0x100,(IntPtr)Keys.F1,IntPtr.Zero);
        Require((bool)command.Invoke(form,new object[]{msg,Keys.F1}),"unhandled F1");
        Application.DoEvents();
        Require(Find<Button>(form,"Закрыть").Focused,"help did not open from field");
    }
    static void Space(CheckBox c) {
        c.Select();
        Require(c.Focused,"checkbox focus");
        foreach (var msg in new[]{0x100,0x101}) SendMessage(c.Handle,msg,(IntPtr)Keys.Space,IntPtr.Zero);
        Application.DoEvents();
    }
    static void Shot(Form form, string name) {
        var folder=Environment.GetEnvironmentVariable("W61D_TEST_REPORT_DIR");
        if (String.IsNullOrEmpty(folder)) return;
        using (var image=new Bitmap(form.Width,form.Height)) {
            form.DrawToBitmap(image,new Rectangle(Point.Empty,form.Size));
            image.Save(Path.Combine(folder,name+".png"),ImageFormat.Png);
        }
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
            if (panel!=null) Require(!panel.HorizontalScroll.Visible,"horizontal scrollbar");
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
        try { return Run(args); }
        catch (Exception ex) { Console.WriteLine(ex.ToString()); return 1; }
    }

    static int Run(string[] args) {
        string folder=Path.GetFullPath(args[0]);
        string target=Path.Combine(folder,"keys-"+Guid.NewGuid().ToString("N"));
        Application.EnableVisualStyles();
        Type wizard=Assembly.LoadFrom(Path.Combine(folder,"Setup.exe")).GetType("Wrapper+SetupWizard",true);
        using (Form form=(Form)Activator.CreateInstance(wizard,true)) {
            form.Show();
            Application.DoEvents();
            var manager=Find<CheckBox>(form,"Менеджер");
            var client=Find<CheckBox>(form,"Клиент");
            Require(manager.Focused && manager.Checked,"initial focus");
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
            HelpKey(form);
            form.GetType().GetMethod("SetDpi",Internal).Invoke(form,new object[]{
                96,new Rectangle(form.Location,new Size(780,570))});
            Application.DoEvents();
            Require(dest.Focused && dest.Text==target,"widening help must restore folder focus");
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
