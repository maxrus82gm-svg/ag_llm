// Test host for a local W61D Setup.exe. No system input, DPI or registry edits.
using System;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

internal static class WizardKeys {
    static readonly BindingFlags Internal = BindingFlags.Instance | BindingFlags.NonPublic;
    static void Require(bool ok, string test) {
        if (!ok) throw new InvalidOperationException(test);
    }
    static void Key(Form form, Keys key) {
        MethodInfo dialog = typeof(Form).GetMethod("ProcessDialogKey", Internal);
        Require((bool)dialog.Invoke(form, new object[] {key}), "unhandled " + key);
        Application.DoEvents();
    }
    [STAThread] static void Main(string[] args) {
        string folder = Path.GetFullPath(args[0]);
        string target = Path.Combine(folder, "keys-" + Guid.NewGuid().ToString("N"));
        Application.EnableVisualStyles();
        Type wizard = Assembly.LoadFrom(Path.Combine(folder,"Setup.exe")).GetType("Wrapper+SetupWizard",true);
        using (Form form = (Form)Activator.CreateInstance(wizard,true)) {
            TextBox dest = (TextBox)wizard.GetField("destination",Internal).GetValue(form);
            TextBox port = (TextBox)wizard.GetField("port",Internal).GetValue(form);
            Control next = (Control)wizard.GetField("next",Internal).GetValue(form);
            FieldInfo step = wizard.GetField("step",Internal);
            form.Show();
            Application.DoEvents();
            next.Select();
            Key(form,Keys.Enter);
            Require((int)step.GetValue(form)==1,"enter on welcome");
            dest.Text = target;
            dest.Select();
            Key(form,Keys.Enter);
            Require((int)step.GetValue(form)==2,"enter on destination");
            port.Text="70000";
            Key(form,Keys.Enter);
            Require((int)step.GetValue(form)==2,"port rejected");
            port.Text="0";
            Key(form,Keys.Enter);
            Require((int)step.GetValue(form)==3,"review step");
            form.Scale(new SizeF(1.5f,1.5f));
            Application.DoEvents();
            Require(next.Visible && next.Enabled && next.Parent.ClientRectangle.Contains(next.Bounds),"scaled footer");
            Key(form,Keys.Escape);
            Require(!form.Visible && !Directory.Exists(target),"escape left output");
            Console.WriteLine("PASS Enter, port validation, simulated 1.5x footer, Escape, target absent");
        }
    }
}
