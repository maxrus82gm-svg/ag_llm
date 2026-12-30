"""Build local, signed A/B test releases and a self-contained x64 Setup.exe."""
import datetime as dt
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa, utils
from cryptography.x509.oid import NameOID

from delivery import APP, KIT, PRODUCT, sha

HERE = Path(__file__).resolve().parent
R = HERE.parent
D = R / "_ultra_agent_test" / "W61D"
RUN = Path(os.environ.get('W61D_BUILD_DIR',str(D/'run'/'w62gui'))).resolve()
if not RUN.is_relative_to((D/'run'/'w62gui').resolve()):raise ValueError('build output outside W61D/run')
WORK = D / "work" / "w62gui" / RUN.name
PORTABLE = WORK / "portable"
ASSETS=R / "_ultra_agent_test" / "W61AB" / "assets"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")


def keyfile(path):
    if path.exists():
        return serialization.load_pem_private_key(path.read_bytes(), None)
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return key


def verify_input():
    # check_base includes the original controller digest and is intentionally
    # run before the first edit. Rebuilds independently recheck the read-only
    # snapshot, archive digests and complete source inventory.
    import runpy
    source=json.loads((D/'input'/'source.json').read_text(encoding='utf-8'))
    assert sha(D/'input'/'source.json')=='301de9f7b9e379c39587a7a9a4c62012745155e88279b04c98c1e293de418d09'
    for row in source['files']:
        p=D/'input'/row['path'];assert sha(p)==row['sha256'] and p.stat().st_size==row['bytes'],p
    assert sha(ASSETS/'electron.zip')=='20155c8b8aa5b1f575f3757bdf21490e0bac2f19a65a26ce9ba99bcf9f2c69bd'
    assert sha(ASSETS/'python-amd64.zip')=='9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
    from colibri.prepare import prepare
    work=prepare(WORK/"colibri");desktop=work/'Manager_Ultra_LLM'/'Desktop'
    PORTABLE.mkdir(parents=True,exist_ok=True)
    if not (PORTABLE/'NeuropolisManager.exe').exists():
        with zipfile.ZipFile(ASSETS/'electron.zip') as z:z.extractall(PORTABLE)
        (PORTABLE/'electron.exe').rename(PORTABLE/'NeuropolisManager.exe')
    app=PORTABLE/'resources'/'app';app.mkdir(exist_ok=True)
    for name in ('package.json','main.cjs','window.cjs','tray.cjs','core-worker.cjs','observation.cjs','snapshot-transport.cjs','setup-draft.cjs','setup-folders.cjs','preload.cjs','neuropolis.ico'):
        shutil.copyfile(desktop/name,app/name)
    shutil.copytree(desktop/'ui',app/'ui',dirs_exist_ok=True)
    runtime=PORTABLE/'resources'/'python';runtime.mkdir(exist_ok=True)
    if not (runtime/'python.exe').exists():
        with zipfile.ZipFile(ASSETS/'python-amd64.zip') as z:z.extractall(runtime)
    if (runtime/'core').exists():
        # Only the controlled build copy; no user data in this directory.
        assert (runtime/'core').resolve().is_relative_to(D/'work')
        shutil.rmtree(runtime/'core')
    runpy.run_path(str(desktop/'bundle_core.py'))['bundle'](runtime)
    shutil.copyfile(HERE/'colibri'/'core_process.py',runtime/'core'/'core_process.py')
    print('W61D input reverified',len(source['files']),'portable files',sum(p.is_file() for p in PORTABLE.rglob('*')),flush=True)


def setup_palette():
    """Use only the verified Manager theme, with a closed set of color tokens."""
    import re
    css = D / 'input/Manager_Ultra_LLM/Desktop/ui/manager.css'
    if sha(css) != 'bf33ec90612acfdaef95d0d1b55035c4c65484a715f355d694778ec3be28a607':
        raise ValueError('Unverified Manager stylesheet')
    text = css.read_text(encoding='utf-8-sig')
    colors = dict(re.findall(r'--(\w+):(#[0-9a-f]{6})', text.split('}', 1)[0]))
    colors['focus'] = re.search(r':focus-visible\{outline:2px solid (#[0-9a-f]{6})', text)[1]
    required = dict(bg='#0c1017', sidebar='#111720', panel='#151b25',
                    accent='#8f8cff', focus='#a7a2ff')
    if any(colors[k] != v for k, v in required.items()):
        raise ValueError('Unexpected Manager palette')
    palette = WORK / 'ManagerPalette.cs'
    tokens = 'bg sidebar panel panel2 line text muted faint accent green amber focus'.split()
    fields = ['    internal static readonly Color ' + name.title() +
              ' = ColorTranslator.FromHtml("' + colors[name] + '");' for name in tokens]
    palette.write_text('using System.Drawing;\ninternal static partial class SetupTheme {\n'
                       + '\n'.join(fields) + '\n}\n', encoding='ascii')
    print('Manager palette verified', sha(css), sha(palette), flush=True)
    return palette


def compile_wrapper(output, bundle=None):
    args = [str(CSC), "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/out:" + str(output),
            "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
            "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Web.Extensions.dll"]
    if bundle:
        args += ["/define:SETUP", "/resource:" + str(bundle) + ",bundle.zip",
                 "/win32manifest:" + str(HERE / "Setup.manifest"), "/codepage:65001",
                 str(setup_palette()), str(HERE / "SetupTheme.cs"), str(HERE / "SetupWizard.cs")]
    subprocess.run(args + [str(HERE / "Wrapper.cs")], check=True, cwd=RUN)


def hook(raw, release):
    before = b"await createWindow({setupStore:createDraftStore(profile), worker, shell});"
    assert raw.count(before) == 1
    code = '''const deliveryWindow = await createWindow({setupStore:createDraftStore(profile), worker, shell});
    // Test delivery handshake, enabled only by an explicit isolated launcher.
    const control = process.env.NEUROPOLIS_DELIVERY_CONTROL;
    const nonce = process.env.NEUROPOLIS_DELIVERY_NONCE;
    if (control && /^[0-9a-f]{32}$/.test(nonce || "") && process.env.NEUROPOLIS_DEV_PROFILE) {
      const fs=require("node:fs"), p=require("node:path");
      const ready=p.join(control,"ready.json");
      fs.writeFileSync(ready+".tmp",JSON.stringify({pid:process.pid,nonce,release:"RELEASE",window:deliveryWindow.isVisible()}));
      fs.renameSync(ready+".tmp",ready);
      const timer=setInterval(()=>{
        try { const q=JSON.parse(fs.readFileSync(p.join(control,"quit.json"),"utf8"));
          if(q.nonce===nonce){ clearInterval(timer); app.quit(); }
        } catch (_) {}
        try { const file=p.join(control,"show.json"); const q=JSON.parse(fs.readFileSync(file,"utf8"));
          if(q.nonce===nonce){ fs.unlinkSync(file); deliveryWindow.setSkipTaskbar(false); deliveryWindow.show(); if(deliveryWindow.isMinimized())deliveryWindow.restore(); deliveryWindow.focus(); }
        } catch (_) {}
      },200);
      app.once("before-quit",()=>clearInterval(timer));
    }'''.replace("RELEASE", release).encode()
    return raw.replace(before, code)


def build_release(release, key):
    out = RUN / "packages" / release
    out.mkdir(parents=True, exist_ok=True)
    contents = {}
    with zipfile.ZipFile(out / "package.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for p in sorted(PORTABLE.rglob("*")):
            if not p.is_file() or p.name == "SHA256SUMS.txt":
                continue
            name = p.relative_to(PORTABLE).as_posix()
            if name == "resources/app/main.cjs":
                data = hook(p.read_bytes(), release)
                z.writestr(name, data)
                contents[name] = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
            else:
                z.write(p, name)
                contents[name] = {"size": p.stat().st_size, "sha256": sha(p)}
        data = json.dumps({"app_version": APP, "kit_version": KIT[release], "release": release}).encode()
        z.writestr("delivery-release.json", data)
        contents["delivery-release.json"] = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    package = out / "package.zip"
    m = {"product": PRODUCT, "architecture": "win-x64", "app_version": APP, "kit_version": KIT[release],
         "release": release, "from": None if release == "A" else "A", "size": package.stat().st_size,
         "sha256": sha(package), "files": contents}
    raw = json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
    (out / "manifest.json").write_bytes(raw)
    (out / "manifest.sig").write_bytes(key.sign(raw, padding.PKCS1v15(), hashes.SHA256()))
    (out / "package.sig").write_bytes(key.sign(bytes.fromhex(m["sha256"]), padding.PKCS1v15(), utils.Prehashed(hashes.SHA256())))
    print(release, m["size"], m["sha256"], flush=True)


def main():
    RUN.mkdir(parents=True,exist_ok=True)
    verify_input()
    keys = RUN / "private-test-keys"
    keys.mkdir(exist_ok=True)
    key = keyfile(keys / "release-rsa.pem")
    tls_key = keyfile(keys / "tls-key.pem")
    support = RUN / "support"
    support.mkdir(exist_ok=True)
    runtime = PORTABLE / "resources" / "python"
    for p in runtime.iterdir():
        if p.is_file():
            shutil.copyfile(p, support / p.name)
    (support / "python313._pth").write_text("python313.zip\n.\n", encoding="ascii")
    shutil.copyfile(HERE / "delivery.py", support / "delivery.py")
    shutil.copyfile(HERE / "core_supervisor.py",support/"core_supervisor.py")
    shutil.copyfile(HERE / "unified.py",support/"unified.py")
    pub = key.public_key().public_numbers()
    (support / "trust.json").write_text(json.dumps({"n": format(pub.n, "x"), "e": pub.e}), encoding="ascii")
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Neuropolis test loopback only")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(tls_key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(days=1))
            .not_valid_after(now+dt.timedelta(days=30)).add_extension(x509.BasicConstraints(ca=True,path_length=0),True)
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]),False)
            .sign(tls_key, hashes.SHA256()))
    (support / "loopback-ca.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    for release in KIT:
        if "--reuse-releases" not in sys.argv:
            build_release(release, key)
        else:
            from delivery import verify
            m=verify(RUN/"packages"/release, support)
            print("Reused verified",release,m["sha256"],flush=True)
    launcher = RUN / "NeuropolisDelivery.exe"
    compile_wrapper(launcher)
    from role_build import build_roles
    role_packages=build_roles(R,WORK,RUN,key)
    bundle = RUN / "bundle.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_STORED) as z:
        for p in support.iterdir():
            if p.is_file():
                z.write(p, "support/" + p.name)
        z.write(launcher, launcher.name)
        for p in (RUN / "packages" / "A").iterdir():
            if p.is_file():
                z.write(p, "A/" + p.name)
        for role,folder in role_packages.items():
            for p in folder.iterdir():
                z.write(p,"roles/"+role+"/"+p.name)
    setup = RUN / "Setup.exe"
    compile_wrapper(setup, bundle)
    print("Setup", setup.stat().st_size, sha(setup), flush=True)


if __name__ == "__main__":
    main()
