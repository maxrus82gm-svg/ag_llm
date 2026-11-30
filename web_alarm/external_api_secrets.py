"""Windows user-bound DPAPI storage. No provider requests, no plaintext on disk."""
import contextlib
import ctypes
import os
import re
import stat
from pathlib import Path
from ctypes import wintypes

from .colibri_bridge_transport import BridgeFault, _windows_private_acl
from .file_state import is_link_or_reparse_point

class SecretError(RuntimeError):
    pass

class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p),
                ("bInheritHandle", wintypes.BOOL)]

def _crypt(data, protect):
    if os.name != "nt" or not isinstance(data, bytes) or not 0 < len(data) <= 65536:
        raise SecretError("protected storage unavailable")
    try:
        crypt = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
        fn.argtypes = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
        fn.restype = wintypes.BOOL
        free = kernel.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free.restype = ctypes.c_void_p
        buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
        src, dst = _Blob(len(data), buf), _Blob()
        try:
            if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(dst)):
                raise SecretError("protected storage unavailable")
            if not 0 < dst.cbData <= 65536:
                raise SecretError("protected storage invalid")
            return ctypes.string_at(dst.pbData, dst.cbData)
        finally:
            ctypes.memset(buf, 0, len(data))
            if dst.pbData:
                if not protect:
                    ctypes.memset(dst.pbData, 0, dst.cbData)
                free(ctypes.cast(dst.pbData, ctypes.c_void_p))
    except SecretError:
        raise
    except Exception:
        raise SecretError("protected storage unavailable") from None

def protect_secret(key):
    if type(key) is not str or not 1 <= len(key) <= 4096 or any(not 33 <= ord(c) <= 126 for c in key):
        raise SecretError("invalid API key")
    encoded = key.encode("ascii")
    sealed = _crypt(encoded, True)
    if _crypt(sealed, False) != encoded:
        raise SecretError("protected storage verification failed")
    return sealed

def _verify_path(path, *, directory):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if is_link_or_reparse_point(path):
        raise SecretError("protected storage path requires review")
    if directory:
        valid = stat.S_ISDIR(info.st_mode)
    else:
        valid = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not valid:
        raise SecretError("protected storage path requires review")
    return True


def verify_profile_paths(settings, lock):
    try:
        parents = {parent for target in (settings, lock)
                   for parent in Path(os.path.abspath(target)).parents}
        for path in sorted(parents, key=lambda path: len(path.parts)):
            _verify_path(path, directory=True)
        for path in (settings, lock):
            _verify_path(path, directory=False)
    except OSError:
        raise SecretError("protected storage path requires review") from None


@contextlib.contextmanager
def _private_security_attributes(*, directory):
    import win32api
    import win32con
    import win32security as security

    if os.name != "nt":
        raise SecretError("protected storage unavailable")
    token = security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        actor = security.ConvertSidToStringSid(security.GetTokenInformation(token, security.TokenUser)[0])
    finally:
        token.Close()
    inherit = "OICI" if directory else ""
    sddl = f"O:{actor}D:P(A;{inherit};FA;;;{actor})(A;{inherit};FA;;;SY)(A;{inherit};FA;;;BA)"
    descriptor = ctypes.c_void_p()
    parse_sddl = ctypes.WinDLL("advapi32", use_last_error=True).ConvertStringSecurityDescriptorToSecurityDescriptorW
    parse_sddl.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
    parse_sddl.restype = wintypes.BOOL
    if not parse_sddl(sddl, 1, ctypes.byref(descriptor), None):
        raise ctypes.WinError(ctypes.get_last_error())
    free = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    try:
        yield _SecurityAttributes(ctypes.sizeof(_SecurityAttributes), descriptor, False)
    finally:
        free(descriptor)


def _create_private_directory(path):
    create_directory = ctypes.WinDLL("kernel32", use_last_error=True).CreateDirectoryW
    create_directory.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(_SecurityAttributes)]
    create_directory.restype = wintypes.BOOL
    with _private_security_attributes(directory=True) as attributes:
        if not create_directory(str(path), ctypes.byref(attributes)):
            raise ctypes.WinError(ctypes.get_last_error())


def write_credential(root, identity, sealed):
    """Create a new encrypted file with its own explicit owner/DACL; verify before publication."""
    if os.name != "nt" or type(sealed) is not bytes or not 0 < len(sealed) <= 65536:
        raise SecretError("protected storage unavailable")
    path = secret_path(root, identity, create=True)
    created = False
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                           ctypes.POINTER(_SecurityAttributes), wintypes.DWORD,
                           wintypes.DWORD, wintypes.HANDLE]
        create.restype = wintypes.HANDLE
        write = kernel.WriteFile
        write.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
                          ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        write.restype = wintypes.BOOL
        flush = kernel.FlushFileBuffers
        flush.argtypes = [wintypes.HANDLE]
        flush.restype = wintypes.BOOL
        close = kernel.CloseHandle
        close.argtypes = [wintypes.HANDLE]
        close.restype = wintypes.BOOL
        with _private_security_attributes(directory=False) as attributes:
            # GENERIC_WRITE, no sharing, CREATE_NEW, NORMAL | OPEN_REPARSE_POINT.
            # Never open, truncate, or change the ACL of a pre-existing file.
            handle = create(str(path), 0x40000000, 0, ctypes.byref(attributes),
                            1, 0x00200080, None)
            if handle is None or handle == ctypes.c_void_p(-1).value:
                raise ctypes.WinError(ctypes.get_last_error())
            created = True
            try:
                written = wintypes.DWORD()
                buffer = ctypes.create_string_buffer(sealed)
                if not write(handle, buffer, len(sealed), ctypes.byref(written), None):
                    raise ctypes.WinError(ctypes.get_last_error())
                if written.value != len(sealed):
                    raise SecretError("protected storage write incomplete")
                if not flush(handle):
                    raise ctypes.WinError(ctypes.get_last_error())
            finally:
                if not close(handle):
                    raise ctypes.WinError(ctypes.get_last_error())
        # A successful write is not enough: reject an unexpected owner/DACL or
        # bytes before the settings transaction can reference this credential.
        if not _verify_path(path, directory=False):
            raise SecretError("protected storage verification failed")
        _windows_private_acl(path)
        with path.open("rb") as stream:
            if stream.read(65537) != sealed:
                raise SecretError("protected storage verification failed")
        return path
    except Exception:
        if created:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass  # unreferenced encrypted file; never publish the failed credential
        raise SecretError("protected storage write or verification failed") from None


def secret_path(root, identity, *, create=False):
    if type(identity) is not str or not re.fullmatch(r"[0-9a-f]{32}", identity):
        raise SecretError("invalid protected storage identity")
    root = Path(root)
    directory = root / "external-api-secrets"
    name = "external-api-" + identity + ".dpapi"
    try:
        if create and not _verify_path(directory, directory=True):
            root.mkdir(parents=True, exist_ok=True)
            _verify_path(root, directory=True)
            _create_private_directory(directory)
        if _verify_path(directory, directory=True):
            _windows_private_acl(directory)
            path = directory / name
            if _verify_path(path, directory=False):
                _windows_private_acl(path)
                return path
        if create:
            return directory / name
        # A pre-review profile may have a DPAPI blob next to its settings.
        # Validate its path and contents before showing the credential as present.
        legacy = root / name
        if _verify_path(legacy, directory=False):
            return legacy
        return directory / name
    except (OSError, BridgeFault):
        raise SecretError("protected storage path requires review") from None
    except Exception as exc:
        if isinstance(exc, SecretError):
            raise
        raise SecretError("protected storage unavailable") from None


def read_credential(root, identity):
    try:
        path = secret_path(root, identity)
        with path.open("rb") as handle:
            encoded = _crypt(handle.read(65537), False)
        if 1 <= len(encoded) <= 4096 and all(33 <= char <= 126 for char in encoded):
            return encoded.decode("ascii")
    except (OSError, SecretError):
        pass
    raise SecretError("protected storage requires review")


def credential_state(root, identity):
    try:
        read_credential(root, identity)
    except SecretError:
        return "REVIEW"
    return "VALID"


def remove_credential(root, identity):
    try:
        secret_path(root, identity).unlink(missing_ok=True)
    except (OSError, SecretError):
        return False
    return True
