using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Web.Script.Serialization;
using System.Windows.Forms;

internal static class Wrapper {
    static readonly JavaScriptSerializer Json = new JavaScriptSerializer();
    static string Quote(string text) { return "\"" + text.Replace("\"", "\\\"").TrimEnd('\\') + "\""; }
    static string Root { get { return Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location); } }
    static string Run(string root, string cmd, string val, out int exit) {
        string support = Path.Combine(root, "support");
        ProcessStartInfo info = new ProcessStartInfo(Path.Combine(support, "python.exe"),
            "-B " + Quote(Path.Combine(support, "delivery.py")) + " --root " + Quote(root) + " " + cmd + (val == null ? "" : " " + Quote(val)));
        info.WorkingDirectory = support;
        info.UseShellExecute = false; info.CreateNoWindow = true;
        info.RedirectStandardOutput = true; info.RedirectStandardError = true;
        string temp = Path.Combine(root, "Temp"); Directory.CreateDirectory(temp);
        info.EnvironmentVariables["TEMP"] = temp; info.EnvironmentVariables["TMP"] = temp;
        using (Process p = Process.Start(info)) {
            string result = p.StandardOutput.ReadToEnd();
            string err = p.StandardError.ReadToEnd(); p.WaitForExit(); exit = p.ExitCode;
            return result.Length != 0 ? result : err;
        }
    }
#if SETUP
    static string SetupResult(Dictionary<string,object> result) {
        return System.Text.RegularExpressions.Regex.Replace(Json.Serialize(result),
            @"[^\x00-\x7f]", m => "\\u" + ((int)m.Value[0]).ToString("x4"));
    }
    static string Install(string root, out int exit) {
        root = Path.GetFullPath(root);
        Directory.CreateDirectory(root);
        if ((File.GetAttributes(root) & FileAttributes.ReparsePoint) != 0) throw new IOException("Reparse point denied");
        bool existing = File.Exists(Path.Combine(root, "state.json"));
        if (existing) {
            var state=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(root,"state.json")));
            if (state["active"]!=null) return Run(root, "install", Path.Combine(root,"cache","A"), out exit);
        }
        else if (Directory.GetFileSystemEntries(root).Length != 0) throw new IOException("Select an empty installation directory.");
        string bootstrap = Path.Combine(root, ".setup-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(bootstrap);
        try {
            using (Stream raw = Assembly.GetExecutingAssembly().GetManifestResourceStream("bundle.zip")) {
                using (ZipArchive z = new ZipArchive(raw, ZipArchiveMode.Read)) {
                    foreach (ZipArchiveEntry entry in z.Entries) {
                        string dest = Path.GetFullPath(Path.Combine(bootstrap, entry.FullName));
                        if (!dest.StartsWith(bootstrap + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)) throw new IOException("Invalid embedded entry");
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));
                        using (Stream input = entry.Open()) using (FileStream output = new FileStream(dest, FileMode.CreateNew)) input.CopyTo(output);
                    }
                }
            }
            if (!existing) {
                Directory.Move(Path.Combine(bootstrap,"support"), Path.Combine(root,"support"));
                File.Move(Path.Combine(bootstrap,"NeuropolisDelivery.exe"), Path.Combine(root,"NeuropolisDelivery.exe"));
            }
            string reply = Run(root, "install", Path.Combine(bootstrap,"A"), out exit);
            if (exit != 0) return reply;
            // The offline test channel is optional. Never install B here.
            var installed = Json.Deserialize<Dictionary<string,object>>(reply);
            string feed = Path.Combine(Root, "packages", "B");
            installed["initial_check"] = "no_local_source";
            if (!new Uri(feed).IsUnc && Directory.Exists(feed)) {
                int checkedCode;
                string response = Run(root, "check", feed, out checkedCode);
                var check = Json.Deserialize<Dictionary<string,object>>(response);
                if (checkedCode == 0) {
                    check["initial_check"] = check["result"];
                    check["result"] = installed["result"];
                    return SetupResult(check);
                }
                installed["initial_check"] = "rejected";
                installed["check_reason"] = check.ContainsKey("reason") ? check["reason"] : "check_failed";
            }
            return SetupResult(installed);
        } finally { Directory.Delete(bootstrap, true); }
    }
#endif
    [STAThread] static int Main(string[] args) {
        try {
            int code;
#if SETUP
            if (args.Length == 2 && args[0] == "--root") { Console.WriteLine(Install(args[1], out code)); return code; }
            Application.EnableVisualStyles();
            using (FolderBrowserDialog folder = new FolderBrowserDialog()) {
                folder.Description = "Install Neuropolis Manager x64 into an empty folder";
                if (folder.ShowDialog() != DialogResult.OK) return 2;
                string result = Install(folder.SelectedPath, out code);
                MessageBox.Show(result, "Neuropolis Manager Setup", MessageBoxButtons.OK, code == 0 ? MessageBoxIcon.Information : MessageBoxIcon.Error);
                if (code == 0) Process.Start(Path.Combine(folder.SelectedPath,"NeuropolisDelivery.exe"));
                return code;
            }
#else
            if (args.Length > 0) { string r = Run(Root,args[0],args.Length > 1 ? args[1] : null,out code); Console.WriteLine(r); return code; }
            Application.EnableVisualStyles(); Application.Run(new ControlForm()); return 0;
#endif
        } catch (Exception e) { Console.WriteLine(e.Message); if (args.Length == 0) MessageBox.Show(e.Message,"Delivery error"); return 1; }
    }
    class ControlForm : Form {
        TextBox feed = new TextBox(), details = new TextBox();
        Label summary = new Label();
        FlowLayoutPanel buttons = new FlowLayoutPanel();
        string summaryPrefix = "";
        bool busy;
        public ControlForm() {
            Text = "Neuropolis Manager — installation and updates";
            Width = 790; Height = 470; MinimumSize = new Size(680,390);
            var panel = new TableLayoutPanel { Dock=DockStyle.Fill, Padding=new Padding(16), ColumnCount=1, RowCount=5 };
            panel.RowStyles.Add(new RowStyle(SizeType.Absolute,56)); panel.RowStyles.Add(new RowStyle(SizeType.Absolute,25));
            panel.RowStyles.Add(new RowStyle(SizeType.Absolute,32)); panel.RowStyles.Add(new RowStyle(SizeType.Absolute,78));
            panel.RowStyles.Add(new RowStyle(SizeType.Percent,100));
            summary.Dock=DockStyle.Fill; summary.Font=new Font(FontFamily.GenericSansSerif,11);
            panel.Controls.Add(summary); panel.Controls.Add(new Label { Text="Update source: local folder or test loopback HTTPS", Dock=DockStyle.Fill });
            feed.Dock=DockStyle.Fill; panel.Controls.Add(feed);
            buttons.Dock=DockStyle.Fill; buttons.WrapContents=true;
            Add("Check updates",()=>Action("check",feed.Text));
            Add("Confirm update",()=> { if(MessageBox.Show("Approve this verified release for one hour? It will wait for confirmed idle work.",Text,MessageBoxButtons.YesNo)==DialogResult.Yes) Action("approve",Guid.NewGuid().ToString("N")); });
            Add("Cancel approval",()=>Action("cancel",null)); Add("Refresh waiting",()=>Action("tick",null));
            Add("Launch Manager",()=>Action("launch",null)); Add("Stop Manager",()=>Action("stop",null));
            Add("Remove app / keep data",()=> { if(MessageBox.Show("Remove releases while retaining the profile?",Text,MessageBoxButtons.YesNo)==DialogResult.Yes) Action("uninstall",null); });
            panel.Controls.Add(buttons); details.Multiline=true; details.ReadOnly=true; details.ScrollBars=ScrollBars.Vertical; details.Dock=DockStyle.Fill; panel.Controls.Add(details);
            Controls.Add(panel); Shown+=(s,e)=>Action("status",null);
        }
        void Add(string name, Action fn) { var b=new Button {Text=name,AutoSize=true}; b.Click+=(s,e)=>fn(); buttons.Controls.Add(b); }
        async void Action(string cmd, string val) {
            if (busy) return; busy=true; buttons.Enabled=false;
            try {
                int code = -1;
                string raw = await System.Threading.Tasks.Task.Run(() => Run(Root, cmd, val, out code));
                details.Text=raw;
                var data=Json.Deserialize<Dictionary<string,object>>(raw);
                if (code != 0 || data.ContainsKey("reason")) {
                    summary.Text = summaryPrefix + "rejected";
                    if (data.ContainsKey("reason")) details.Text = "Rejected: " + data["reason"] + "\r\n" + raw;
                    return;
                }
                // Stop returns just the result. Retain the last versions and check time.
                if (data.ContainsKey("app_version")) {
                    summaryPrefix = "Application: " + data["app_version"] + "   |   Delivery: " + data["kit_version"]
                        + "\r\nLast successful check (UTC): " + (data["last_success"] ?? "not checked") + "   |   ";
                }
                summary.Text = summaryPrefix + data["result"];
            } catch(Exception e) {
                summary.Text = summaryPrefix + "error";
                details.Text = e.Message;
            }
            finally {busy=false; buttons.Enabled=true;}
        }
    }
}
