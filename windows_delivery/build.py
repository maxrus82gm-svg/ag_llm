"""Build local, signed A/B test releases and a self-contained x64 Setup.exe."""
import datetime as dt
import hashlib
import ipaddress
import json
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
D = R / "_ultra_agent_test" / "W61AB"
RUN = D / "run"
PORTABLE = D / "portable" / "NeuropolisManager-win-x64"
EXPECTED = "04179c9b7c4ec3068adab78438b8b0be1d409dde50331529d4c84ac070a5a410"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")


def keyfile(path):
    if path.exists():
        return serialization.load_pem_private_key(path.read_bytes(), None)
    key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return key


def verify_input():
    sums = PORTABLE / "SHA256SUMS.txt"
    assert sha(sums) == EXPECTED
    count = 0
    names = set()
    for line in sums.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip("*").replace("\\", "/")
        assert sha(PORTABLE / name) == digest.lower(), name
        count += 1
        names.add(name)
    assert count == 151
    assert names == {p.relative_to(PORTABLE).as_posix() for p in PORTABLE.rglob("*") if p.is_file()} - {"SHA256SUMS.txt"}
    print("Portable verified", count, flush=True)


def compile_wrapper(output, bundle=None):
    args = [str(CSC), "/nologo", "/target:winexe", "/platform:x64", "/optimize+", "/out:" + str(output),
            "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
            "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Web.Extensions.dll"]
    if bundle:
        args += ["/define:SETUP", "/resource:" + str(bundle) + ",bundle.zip"]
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
    RUN.mkdir(exist_ok=True)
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
    bundle = RUN / "bundle.zip"
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_STORED) as z:
        for p in support.iterdir():
            if p.is_file():
                z.write(p, "support/" + p.name)
        z.write(launcher, launcher.name)
        for p in (RUN / "packages" / "A").iterdir():
            if p.is_file():
                z.write(p, "A/" + p.name)
    setup = RUN / "Setup.exe"
    compile_wrapper(setup, bundle)
    print("Setup", setup.stat().st_size, sha(setup), flush=True)


if __name__ == "__main__":
    main()
