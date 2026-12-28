"""Create the Client credential directory with its owner and protected DACL.

Same three principals as Prepare-ClientPrivate.ps1; no post-creation ACL
mutation and no repair of an existing directory. The caller still performs
its existing private-directory ACL admission on every use.
"""
import ctypes as c
from ctypes import wintypes as w
import os
from pathlib import Path
import stat

from windows_process import NativeWindows


class SecurityAttributes(c.Structure):
    _fields_ = [('size', w.DWORD), ('descriptor', c.c_void_p), ('inherit', w.BOOL)]


def create_private_directory(folder):
    folder = Path(folder)
    if not folder.is_absolute():
        raise PermissionError('Absolute private directory required')
    # Do not adopt or rewrite an existing profile, even an empty one.
    for component in (folder, *folder.parents):
        try: info=component.lstat()
        except FileNotFoundError: continue
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
            raise PermissionError('Credential directory cannot cross a reparse point')
    if folder.exists():
        raise FileExistsError('Refusing to modify existing private directory')
    # Existing setup supports a new hierarchy. Only the leaf contains secrets;
    # it is created with the explicit protected DACL in a single native call.
    folder.parent.mkdir(parents=True,exist_ok=True)
    n=NativeWindows()
    with n.process(os.getpid()) as h:sid=n.identity(h)['owner_sid']
    sd=c.c_void_p()
    convert=n.a.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes=[w.LPCWSTR,w.DWORD,c.POINTER(c.c_void_p),c.POINTER(w.ULONG)]
    convert.restype=w.BOOL
    sddl=f'O:{sid}D:P(A;OICI;FA;;;{sid})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)'
    if not convert(sddl,1,c.byref(sd),None):raise c.WinError(c.get_last_error())
    try:
        attrs=SecurityAttributes(c.sizeof(SecurityAttributes),sd,False)
        create=n.k.CreateDirectoryW;create.argtypes=[w.LPCWSTR,c.POINTER(SecurityAttributes)];create.restype=w.BOOL
        if not create(str(folder),c.byref(attrs)):raise c.WinError(c.get_last_error())
    finally:n.k.LocalFree(sd)
    # Read back the owner and protected DACL using the same native descriptor;
    # caller independently executes the existing PowerShell ACL verifier.
    check=n.a.GetNamedSecurityInfoW;check.argtypes=[w.LPWSTR,c.c_int,w.DWORD,c.c_void_p,c.c_void_p,c.c_void_p,c.c_void_p,c.POINTER(c.c_void_p)];check.restype=w.DWORD
    get_owner=n.a.GetSecurityDescriptorOwner;get_owner.argtypes=[c.c_void_p,c.POINTER(c.c_void_p),c.POINTER(w.BOOL)];get_owner.restype=w.BOOL
    get_control=n.a.GetSecurityDescriptorControl;get_control.argtypes=[c.c_void_p,c.POINTER(w.WORD),c.POINTER(w.DWORD)];get_control.restype=w.BOOL
    actual=c.c_void_p();error=check(str(folder),1,5,None,None,None,None,c.byref(actual))
    if error:raise c.WinError(error)
    try:
        owner=c.c_void_p();default=w.BOOL();control=w.WORD();revision=w.DWORD()
        if not get_owner(actual,c.byref(owner),c.byref(default)) or not get_control(actual,c.byref(control),c.byref(revision)):
            raise c.WinError(c.get_last_error())
        value=w.LPWSTR()
        if not n.a.ConvertSidToStringSidW(owner,c.byref(value)):raise c.WinError(c.get_last_error())
        try:
            if value.value!=sid or not control.value&0x1000:raise PermissionError('Client directory owner or inheritance mismatch')
        finally:n.k.LocalFree(c.cast(value,c.c_void_p))
    finally:n.k.LocalFree(actual)
    return folder
