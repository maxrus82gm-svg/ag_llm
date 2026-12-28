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
                        if (entry.FullName.StartsWith("roles/",StringComparison.Ordinal)) continue;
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
    static string InstallRoles(string root, string chosen, out int exit) {
        root=Path.GetFullPath(root); Directory.CreateDirectory(root);
        if((File.GetAttributes(root)&FileAttributes.ReparsePoint)!=0) throw new IOException("Каталог-ссылка запрещён");
        var roles=new HashSet<string>(chosen.Split(','),StringComparer.Ordinal);
        if(roles.Count==0 || !roles.IsSubsetOf(new[]{"Manager","Client","Studio"}) || roles.Count!=chosen.Split(',').Length) throw new IOException("Неверный состав");
        string mark=Path.Combine(root,"neuropolis-components.json");
        if(!File.Exists(mark) && Directory.GetFileSystemEntries(root).Length!=0) throw new IOException("Выберите пустой или ранее созданный каталог Нейрополиса");
        if(!File.Exists(mark)) File.WriteAllText(mark,"{\"product\":\"Neuropolis\"}");
        else if((string)Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(mark))["product"]!="Neuropolis")throw new IOException("Неизвестный каталог");
        var versions=new Dictionary<string,object>();
        if(roles.Contains("Manager")){
            string r=Install(Path.Combine(root,"Manager"),out exit);if(exit!=0)return r;
            versions["Manager"]=Json.Deserialize<Dictionary<string,object>>(r);
        }
        var other=new List<string>();foreach(string role in new[]{"Client","Studio"})if(roles.Contains(role))other.Add(role);
        if(other.Count>0){
            string stage=Path.Combine(root,".roles-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(stage);
            try{
                using(Stream raw=Assembly.GetExecutingAssembly().GetManifestResourceStream("bundle.zip"))
                using(ZipArchive z=new ZipArchive(raw,ZipArchiveMode.Read)){
                    foreach(var entry in z.Entries){
                        bool take=entry.FullName.StartsWith("support/",StringComparison.Ordinal);
                        foreach(string role in other)take|=entry.FullName.StartsWith("roles/"+role+"/",StringComparison.Ordinal);
                        if(!take)continue;
                        string dest=Path.GetFullPath(Path.Combine(stage,entry.FullName));
                        if(!dest.StartsWith(stage+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase))throw new IOException("Неверный архив");
                        Directory.CreateDirectory(Path.GetDirectoryName(dest));using(var a=entry.Open())using(var b=new FileStream(dest,FileMode.CreateNew))a.CopyTo(b);
                    }
                }
                string support=Path.Combine(stage,"support");var psi=new ProcessStartInfo(Path.Combine(support,"python.exe"),"-B "+Quote(Path.Combine(support,"unified.py"))+" --root "+Quote(root)+" --stage "+Quote(stage)+" --roles "+Quote(String.Join(",",other.ToArray())));
                psi.WorkingDirectory=support;psi.UseShellExecute=false;psi.CreateNoWindow=true;psi.RedirectStandardOutput=true;psi.RedirectStandardError=true;
                psi.EnvironmentVariables["TEMP"]=stage;psi.EnvironmentVariables["TMP"]=stage;
                using(var p=Process.Start(psi)){string output=p.StandardOutput.ReadToEnd();string err=p.StandardError.ReadToEnd();p.WaitForExit();exit=p.ExitCode;if(exit!=0)return output.Length>0?output:err;
                    var result=Json.Deserialize<Dictionary<string,object>>(output);foreach(var row in (Dictionary<string,object>)result["roles"])versions[row.Key]=row.Value;
                }
            }finally{Directory.Delete(stage,true);}
        }
        exit=0;return SetupResult(new Dictionary<string,object>{{"result","installed"},{"roles",versions}});
    }
    // Use the ordinary installed Manager's protected setup worker; no parallel
    // draft or invented configuration is created by the installer.
    static Dictionary<string,object> ApplyManager(string root,string engine,string models,int port,string slotText) {
        root=Path.GetFullPath(root);
        var state=Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(root,"state.json")));
        string release=(string)state["active"];
        if(release!="A"&&release!="B")throw new IOException("Нет установленного выпуска");
        string runtime=Path.Combine(root,"releases",release,"resources","python");
        string data=Path.Combine(root,"Data");
        var psi=new ProcessStartInfo(Path.Combine(runtime,"python.exe"),"-I -B "+Quote(Path.Combine(runtime,"core","desktop_host.py"))+" "+Quote(data)+" worker");
        psi.WorkingDirectory=runtime;psi.UseShellExecute=false;psi.CreateNoWindow=true;psi.RedirectStandardOutput=true;psi.RedirectStandardInput=true;psi.RedirectStandardError=true;
        psi.EnvironmentVariables["NEUROPOLIS_GUI_DELIVERY"]=root;
        foreach(string name in new[]{"TEMP","TMP","APPDATA","LOCALAPPDATA"}) { string temp=Path.Combine(root,"Temp",name);Directory.CreateDirectory(temp);psi.EnvironmentVariables[name]=temp; }
        using(var proc=Process.Start(psi)) {
            var stderr=proc.StandardError.ReadToEndAsync();
            proc.StandardInput.WriteLine("{\"v\":1,\"op\":\"read\"}");proc.StandardInput.Flush();
            var read=Json.Deserialize<Dictionary<string,object>>(proc.StandardOutput.ReadLine()??"{}");
            if(read.ContainsKey("error"))throw new IOException("Настройки не применены: "+read["error"]);
            if(!read.ContainsKey("revision"))throw new IOException("Закрытый профиль недоступен");
            var slots=new List<Dictionary<string,object>>();
            foreach(string line in slotText.Split(new[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries)) {
                var m=System.Text.RegularExpressions.Regex.Match(line.Trim(),@"^(\S+)\s+(\d+)(?:\s+(\*))?$");int n;
                if(!m.Success||!Int32.TryParse(m.Groups[2].Value,out n)||n<1024||n>65535)throw new IOException("Неверный слот: "+line);
                slots.Add(new Dictionary<string,object>{{"slot_id",m.Groups[1].Value},{"api_port",n},{"protected",m.Groups[3].Success}});
            }
            // Preserve the installed node identity, TLS and grants when editing.
            var fields=read.ContainsKey("fields")?read["fields"] as Dictionary<string,object>:null;
            if(fields==null)fields=new Dictionary<string,object>{{"manager_id","node-"+Guid.NewGuid().ToString("N")},{"display_name","Нейрополис"},{"bind_host","127.0.0.1"},{"allowed_client_ips",new[]{"127.0.0.1"}},{"tls_mode","auto"},{"renew",false},{"cert_file",""},{"key_file",""},{"client_id",""},{"client_digest",""},{"doctor_model",""},{"doctor_engine",""}};
            fields["colibri_root"]=engine;fields["models_root"]=models;fields["listen_port"]=port;fields["slots"]=slots;
            var request=new Dictionary<string,object>{{"v",1},{"op","save"},{"revision",read["revision"]},{"instance",read["instance"]},{"fields",fields}};
            // .NET Framework may use an OEM console encoding for redirected stdin.
            // The protected worker requires UTF-8. ASCII JSON escapes preserve
            // Cyrillic and all Unicode paths independently of the console codepage.
            proc.StandardInput.WriteLine(SetupResult(request));proc.StandardInput.Close();
            string output=proc.StandardOutput.ReadToEnd();proc.WaitForExit();
            var applied=Json.Deserialize<Dictionary<string,object>>(output);
            if(applied.ContainsKey("error"))throw new IOException("Настройки не применены: "+applied["error"]);
            if(!applied.ContainsKey("configured")||!(bool)applied["configured"])throw new IOException("Настройки не подтверждены");
            return applied;
        }
    }
    class SetupWizard : Form {
        CheckBox manager=new CheckBox{Text="Менеджер — вычисления и модели",AutoSize=true},client=new CheckBox{Text="Клиент — подключение и чаты",AutoSize=true},studio=new CheckBox{Text="Студия — рабочее пространство (OFFLINE TEST)",AutoSize=true};
        TextBox destination=new TextBox(),engine=new TextBox(),models=new TextBox(),port=new TextBox{Text="0"},slots=new TextBox{Text="slot1 8001",Multiline=true,Height=55};
        CheckBox defer=new CheckBox{Text="Настроить ядро позже",AutoSize=true,Checked=true};string settingsResult="Настройка отложена.";
        Label details=new Label{AutoSize=true,MaximumSize=new Size(650,0)};Button next=new Button{Text="Далее",AutoSize=true},back=new Button{Text="Назад",AutoSize=true};
        FlowLayoutPanel content=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,AutoScroll=true,Padding=new Padding(16)};
        int step=0;bool busy=false;int result=2;
        public int Result {get{return result;}}
        public SetupWizard(){Text="Установка Нейрополиса x64";Width=780;Height=570;MinimumSize=new Size(620,430);AutoScaleMode=AutoScaleMode.Dpi;manager.Checked=client.Checked=studio.Checked=true;
            engine.TextChanged+=(s,e)=>{if(engine.Text.Length>0)defer.Checked=false;};models.TextChanged+=(s,e)=>{if(models.Text.Length>0)defer.Checked=false;};
            var footer=new FlowLayoutPanel{Dock=DockStyle.Bottom,Height=55,Padding=new Padding(8)};var cancel=new Button{Text="Отмена",AutoSize=true};footer.Controls.AddRange(new Control[]{back,next,cancel});Controls.Add(content);Controls.Add(footer);AcceptButton=next;CancelButton=cancel;
            back.Click+=(s,e)=>{if(!busy&&step>0&&step<4){step--;Draw();}};next.Click+=(s,e)=>Advance();cancel.Click+=(s,e)=>{if(!busy)Close();};FormClosing+=(s,e)=>{if(busy)e.Cancel=true;};Draw();}
        void Button(string text,Action f){var b=new Button{Text=text,AutoSize=true};b.Click+=(s,e)=>f();content.Controls.Add(b);}
        void Label(string text){content.Controls.Add(new Label{Text=text,AutoSize=true,MaximumSize=new Size(650,0)});}
        void Field(string text,TextBox box){Label(text);box.Width=600;content.Controls.Add(box);}
        string Chosen(){var v=new List<string>();if(manager.Checked)v.Add("Manager");if(client.Checked)v.Add("Client");if(studio.Checked)v.Add("Studio");return String.Join(",",v.ToArray());}
        void OpenRole(string file,string args=""){
            try {Process.Start(new ProcessStartInfo(file,args){UseShellExecute=true,WorkingDirectory=Path.GetDirectoryName(file)});}
            catch(Exception ex){MessageBox.Show("Не удалось открыть программу. "+ex.Message,Text);}
        }
        void Draw(){content.Controls.Clear();back.Enabled=step>0&&step<4&&!busy;next.Enabled=!busy;next.Text=step==3?"Установить":step==4?"Готово":"Далее";
            if(step==0){Label("Как будете использовать этот компьютер?");Button("Всё на одном ПК",()=>{manager.Checked=client.Checked=studio.Checked=true;});Button("Рабочее место",()=>{manager.Checked=false;client.Checked=studio.Checked=true;});Button("Для вычислений",()=>{manager.Checked=true;client.Checked=studio.Checked=false;});content.Controls.AddRange(new Control[]{manager,client,studio});Label("Для связи Студии с Менеджером выберите также Клиент. Состав можно менять независимо.");}
            else if(step==1){Label("Каталог установки");Field("Путь",destination);Button("Выбрать папку…",()=>{using(var f=new FolderBrowserDialog()){if(f.ShowDialog()==DialogResult.OK)destination.Text=f.SelectedPath;}});Label("Сеть не открывается автоматически. Подключение можно настроить позже.");}
            else if(step==2){if(manager.Checked){Label("Менеджер: необязательные дополнительные настройки");Field("Папка ядра (Colibri)",engine);Field("Папка моделей",models);Field("Порт loopback (0 — выбрать автоматически)",port);Field("Слоты: ID и порт движка (по одному на строку)",slots);content.Controls.Add(defer);Button("Проверить папки и порт",()=>{int p;try{if(!Int32.TryParse(port.Text,out p)||p<0||p>65535||(p!=0&&p<1024))throw new IOException("Неверный порт");if(engine.Text.Length>0&&!Directory.Exists(engine.Text)||models.Text.Length>0&&!Directory.Exists(models.Text))throw new IOException("Папка не найдена");var l=new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback,p);l.Start();l.Stop();details.Text="Пути и доступность порта проверены; ядро и модель не запущены.";}catch(Exception ex){details.Text="Проверка: "+ex.Message;}});content.Controls.Add(details);}else Label("Подключение менеджеров можно настроить позже в Клиенте.");}
            else if(step==3){Label("Будет установлено или восстановлено: "+Chosen());Label("Каталог: "+destination.Text);Label("Данные отдельных программ сохраняются; внешняя сеть не открывается. Студия — только OFFLINE TEST.");Label("Размер полного установщика: "+(new FileInfo(Assembly.GetExecutingAssembly().Location).Length/1048576)+" МиБ; отмеченные компоненты распаковываются отдельно.");}
            else{Label("Установлены выбранные компоненты. Связь с моделью не подтверждена; доступ Windows — от текущего пользователя.");if(manager.Checked){Label(settingsResult);Button("Открыть Менеджер",()=>OpenRole(Path.Combine(destination.Text,"Manager","NeuropolisDelivery.exe"),"open-gui"));}if(client.Checked)Button("Открыть Клиент",()=>OpenRole(Path.Combine(destination.Text,"Client","Program","Open.cmd")));if(studio.Checked)Button("Открыть Студию (TEST)",()=>OpenRole(Path.Combine(destination.Text,"Studio","Program","Open.cmd")));}
        }
        async void Advance(){if(busy)return;if(step==0&&Chosen().Length==0){MessageBox.Show("Выберите хотя бы одну программу");return;}if(step==1&&String.IsNullOrWhiteSpace(destination.Text)){MessageBox.Show("Выберите каталог");return;}if(step==2&&manager.Checked){
                int p;
                if(!Int32.TryParse(port.Text,out p)||p<0||p>65535||(p!=0&&p<1024)){
                    details.Text="Введите порт от 1024 до 65535 или 0 для автоматического выбора.";
                    port.Focus();return;
                }
            }
            if(step==2&&manager.Checked&&!defer.Checked&&(String.IsNullOrWhiteSpace(engine.Text)||String.IsNullOrWhiteSpace(models.Text))){details.Text="Укажите обе папки или отложите настройку.";return;}
            if(step<3){step++;Draw();return;}if(step==4){Close();return;}
            busy=true;next.Enabled=back.Enabled=false;Label("Установка…");try{string dest=destination.Text, roles=Chosen();string reply=await System.Threading.Tasks.Task.Run(()=>{int code;string r=InstallRoles(dest,roles,out code);if(code!=0)throw new IOException(r);return r;});
                if(manager.Checked&&!defer.Checked){
                    string er=engine.Text,mo=models.Text,sl=slots.Text;int po=Int32.Parse(port.Text);
                    try{var applied=await System.Threading.Tasks.Task.Run(()=>ApplyManager(Path.Combine(dest,"Manager"),er,mo,po,sl));
                        var f=(Dictionary<string,object>)applied["fields"];settingsResult="Настройки сохранены. Порт HTTPS: "+f["listen_port"]+". "+((bool)applied["pending"]?"Применение ожидает перезапуска.":"Ядро не подтверждено до фактического запуска.");}
                    catch(Exception ex){settingsResult="Программы установлены; настройки не применены. "+ex.Message+". Исправьте их в Менеджере.";}
                }
                result=0;step=4;}catch(Exception e){MessageBox.Show("Не удалось установить. Выберите доступную папку или повторите шаг.\n"+e.Message,Text);}finally{busy=false;Draw();}}
    }
#endif
    [STAThread] static int Main(string[] args) {
        try {
            int code;
#if SETUP
            if (args.Length == 2 && args[0] == "--root") { Console.WriteLine(Install(args[1], out code)); return code; }
            if (args.Length==4 && args[0]=="--root" && args[2]=="--roles") {Console.WriteLine(InstallRoles(args[1],args[3],out code));return code;}
            Application.EnableVisualStyles();
            using (var wizard=new SetupWizard()){Application.Run(wizard);return wizard.Result;}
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
            Add("Open Manager (GUI)",()=>Action("open-gui",null));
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
