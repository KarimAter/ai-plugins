"""What differs between operating systems, in one place, for ai_bridge.py and the plan hook.

Both halves below define the same names, and the callers never ask which system they run on:
locks, private files, finding a tool, starting, checking and stopping a process, and the few rules
that differ. The POSIX half is the code that was in ai_bridge.py before Windows support. Stdlib only,
Python 3.9.
"""
import errno
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import time
import uuid
import datetime as dt

IS_WINDOWS = sys.platform == "win32"


class BridgeError(Exception):
    def __init__(self, code, label, message):
        super().__init__(message)
        self.code = code
        self.label = label


def version_key(name):
    return tuple(int(n) for n in re.findall(r"\d+", name))


if IS_WINDOWS:
    import ctypes
    import msvcrt
    from ctypes import wintypes

    STOP_SIGNALS = (signal.SIGTERM, signal.SIGBREAK)
    SHELL_TOOLS = ("Bash", "PowerShell")
    # AppData is the Windows counterpart of ~/Library. ~/_netrc is what curl and git read instead of ~/.netrc.
    EXTRA_PROTECTED = ["~/AppData", "~/_netrc"]
    # Popen reports a missing working folder as NotADirectoryError on Windows.
    MISSING_CWD_ERRORS = (FileNotFoundError, NotADirectoryError)
    # Claude Code may offer both shells on Windows. Review and discuss must have neither.
    READ_ONLY_CLAUDE_FLAGS = ["--disallowedTools", "Bash,PowerShell"]
    RESERVED_NAME_RE = re.compile(r"^(con|prn|aux|nul|com[0-9]|lpt[0-9])$", re.IGNORECASE)

    # -------------------------------------------------------- Windows API

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _adv = ctypes.WinDLL("advapi32", use_last_error=True)

    def _api(dll, name, restype, *argtypes):
        func = getattr(dll, name)
        func.restype, func.argtypes = restype, list(argtypes)
        return func

    _H, _D, _B, _P, _S = wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, ctypes.c_void_p, wintypes.LPCWSTR
    _CloseHandle = _api(_k32, "CloseHandle", _B, _H)
    _LocalFree = _api(_k32, "LocalFree", _P, _P)
    _OpenProcess = _api(_k32, "OpenProcess", _H, _D, _B, _D)
    _GetCurrentProcess = _api(_k32, "GetCurrentProcess", _H)
    _WaitForSingleObject = _api(_k32, "WaitForSingleObject", _D, _H, _D)
    _GetProcessTimes = _api(_k32, "GetProcessTimes", _B, _H, *[ctypes.POINTER(wintypes.FILETIME)] * 4)
    _QueryImageName = _api(_k32, "QueryFullProcessImageNameW", _B, _H, _D, wintypes.LPWSTR, ctypes.POINTER(_D))
    _CreateJob = _api(_k32, "CreateJobObjectW", _H, _P, _S)
    _OpenJob = _api(_k32, "OpenJobObjectW", _H, _D, _B, _S)
    _AssignToJob = _api(_k32, "AssignProcessToJobObject", _B, _H, _H)
    _TerminateJob = _api(_k32, "TerminateJobObject", _B, _H, wintypes.UINT)
    _SetJobInfo = _api(_k32, "SetInformationJobObject", _B, _H, ctypes.c_int, _P, _D)
    _QueryJobInfo = _api(_k32, "QueryInformationJobObject", _B, _H, ctypes.c_int, _P, _D, _P)
    _IsProcessInJob = _api(_k32, "IsProcessInJob", _B, _H, _H, ctypes.POINTER(_B))
    _Snapshot = _api(_k32, "CreateToolhelp32Snapshot", _H, _D, _D)
    _Thread32First = _api(_k32, "Thread32First", _B, _H, _P)
    _Thread32Next = _api(_k32, "Thread32Next", _B, _H, _P)
    _OpenThread = _api(_k32, "OpenThread", _H, _D, _B, _D)
    _ResumeThread = _api(_k32, "ResumeThread", _D, _H)
    _OpenProcessToken = _api(_adv, "OpenProcessToken", _B, _H, _D, ctypes.POINTER(_H))
    _GetTokenInformation = _api(_adv, "GetTokenInformation", _B, _H, ctypes.c_int, _P, _D, ctypes.POINTER(_D))
    _SidToString = _api(_adv, "ConvertSidToStringSidW", _B, _P, ctypes.POINTER(_P))
    _SddlToDescriptor = _api(_adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", _B, _S, _D,
                             ctypes.POINTER(_P), _P)
    _GetDescriptorDacl = _api(_adv, "GetSecurityDescriptorDacl", _B, _P, ctypes.POINTER(_B), ctypes.POINTER(_P),
                              ctypes.POINTER(_B))
    _GetNamedSecurity = _api(_adv, "GetNamedSecurityInfoW", _D, _S, ctypes.c_int, _D, ctypes.POINTER(_P), _P,
                             ctypes.POINTER(_P), _P, ctypes.POINTER(_P))
    _SetNamedSecurity = _api(_adv, "SetNamedSecurityInfoW", _D, wintypes.LPWSTR, ctypes.c_int, _D, _P, _P, _P, _P)
    _GetAce = _api(_adv, "GetAce", _B, _P, _D, ctypes.POINTER(_P))

    class _BasicLimits(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _ExtendedLimits(ctypes.Structure):
        pass

    _ExtendedLimits._fields_ = [("Basic", _BasicLimits), ("IoInfo", ctypes.c_uint64 * 6),
                                ("Memory", ctypes.c_size_t * 4)]

    class _ThreadEntry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ThreadID", wintypes.DWORD),
                    ("th32OwnerProcessID", wintypes.DWORD), ("tpBasePri", wintypes.LONG),
                    ("tpDeltaPri", wintypes.LONG), ("dwFlags", wintypes.DWORD)]

    CREATE_SUSPENDED = 0x4
    HIDDEN = 0x08000000 | 0x200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    BREAKAWAY = 0x01000000
    JOB_KILL_ON_CLOSE, JOB_BREAKAWAY_OK, JOB_SILENT_BREAKAWAY = 0x2000, 0x800, 0x1000
    JOB_QUERY, JOB_TERMINATE = 0x4, 0x8
    JOB_PREFIX = "Local\\ai-bridge-"

    def _win_error(what):
        code = ctypes.get_last_error()
        return OSError(errno.EIO, f"{what}: {ctypes.FormatError(code).strip()} (Windows error {code})")

    # -------------------------------------------------------- text and locks

    def setup_stdio():
        """Windows gives pipes the ANSI code page, which breaks Arabic, arrows and the plan hash. Use UTF-8, LF."""
        if sys.stdin is not None:
            sys.stdin.reconfigure(encoding="utf-8")
        for stream in (sys.stdout, sys.stderr):
            if stream is not None:
                stream.reconfigure(encoding="utf-8", errors="backslashreplace", newline="\n")

    # Windows locks are mandatory: a locked byte can't be read by anyone else. So lock one byte far past
    # any content, and readers are never blocked.
    LOCK_OFFSET = 1 << 30
    LOCK_WAIT_SECONDS = 60

    def _lock_byte(fh, mode):
        fd = fh.fileno()
        position = os.lseek(fd, 0, os.SEEK_CUR)
        os.lseek(fd, LOCK_OFFSET, os.SEEK_SET)
        try:
            msvcrt.locking(fd, mode, 1)
        finally:
            os.lseek(fd, position, os.SEEK_SET)

    def try_lock(fh):
        """Take the exclusive lock if it is free. Return False when another holder has it."""
        try:
            _lock_byte(fh, msvcrt.LK_NBLCK)
            return True
        except OSError as exc:
            if exc.errno not in (errno.EACCES, errno.EDEADLK):
                raise
            return False

    def lock(fh):
        """Wait for the exclusive lock. msvcrt.LK_LOCK is not used: it gives up after about 10 seconds."""
        deadline = time.monotonic() + LOCK_WAIT_SECONDS
        while not try_lock(fh):
            if time.monotonic() >= deadline:
                raise OSError(errno.EACCES, "another process holds the lock")
            time.sleep(0.05)

    def unlock(fh):
        _lock_byte(fh, msvcrt.LK_UNLCK)

    # -------------------------------------------------------- files

    SHARING_WAIT_SECONDS = 2.0

    def _retry(action, worth_it):
        """Windows refuses to replace or open a file while another process has it open. Those moments are short."""
        deadline = time.monotonic() + SHARING_WAIT_SECONDS
        while True:
            try:
                return action()
            except PermissionError:
                if time.monotonic() >= deadline or not worth_it():
                    raise
                time.sleep(0.02)

    def replace(src, dst):
        _retry(lambda: os.replace(src, dst), lambda: os.path.exists(src) and not os.path.isdir(dst))

    def open_shared(path, **kwargs):
        """Open for reading a file that another process may be replacing."""
        return _retry(lambda: open(path, **kwargs), lambda: not os.path.isdir(path))

    def is_link(path):
        """True for anything that redirects elsewhere: a symlink, a junction or a mount point.

        That is the "name surrogate" bit of the reparse tag. OneDrive placeholders don't have it.
        """
        try:
            return bool(os.lstat(path).st_reparse_tag & 0x20000000)
        except (OSError, ValueError):
            return False

    def through_link(root, rel):
        """True if a folder on the way from root to root/rel is a link. Git for Windows lists the files behind
        an untracked junction as if they were in the repo."""
        folder = os.path.dirname(rel.replace("/", os.sep))
        while folder:
            if is_link(os.path.join(root, folder)):
                return True
            folder = os.path.dirname(folder)
        return False

    def _fold(path):
        return os.path.normcase(os.path.normpath(path)).casefold()

    def inside(path, base):
        path, base = _fold(path), _fold(base).rstrip(os.sep)
        return path == base or path.startswith(base + os.sep)

    def holds_home(root, home):
        """True if root is the home folder, a parent of it, or a drive root."""
        return inside(home, root) or os.path.dirname(root) == root

    def refused_root(path):
        """Why --add-dir can't take this path because it is a whole drive, or None."""
        if path.startswith(("\\\\?\\", "\\\\.\\")):
            return "it is a device path"
        if os.path.dirname(path) == path:
            return "it is the root folder"
        return None

    def reserved_name(name):
        """Windows treats names such as nul and com1 as devices, in every folder."""
        return bool(RESERVED_NAME_RE.match(name))

    def creation_time(st):
        return getattr(st, "st_birthtime", None) or st.st_ctime

    # -------------------------------------------------------- who may use a file (access lists)
    # os.chmod and the mode bits mean nothing here. Accounts are compared by SID, never by name, because
    # names are translated.

    SID_SYSTEM, SID_ADMINS, SID_OWNER_RIGHTS = "S-1-5-18", "S-1-5-32-544", "S-1-3-4"
    SID_CREATOR_OWNER = "S-1-3-0"
    SID_INSTALLER = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
    INHERIT_ONLY = 0x8
    FULL_CONTROL = 0x1F01FF
    # delete, change permissions, take ownership, generic all, generic write
    _TAKE_OVER = 0x10000 | 0x40000 | 0x80000 | 0x10000000 | 0x40000000
    FILE_WRITE = _TAKE_OVER | 0x2 | 0x4     # write data, append data
    FOLDER_WRITE = _TAKE_OVER | 0x2 | 0x40  # add file, delete child

    def _sid_text(sid):
        out = _P()
        if not _SidToString(sid, ctypes.byref(out)):
            raise _win_error("cannot read a SID")
        try:
            return ctypes.wstring_at(out.value)
        finally:
            _LocalFree(out)

    _USER_SID = []

    def user_sid():
        if not _USER_SID:
            token, size = _H(), _D()
            if not _OpenProcessToken(_GetCurrentProcess(), 0x8, ctypes.byref(token)):
                raise _win_error("cannot open the process token")
            try:
                _GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
                buf = ctypes.create_string_buffer(size.value)
                if not _GetTokenInformation(token, 1, buf, size, ctypes.byref(size)):
                    raise _win_error("cannot read the process token")
                _USER_SID.append(_sid_text(ctypes.cast(buf, ctypes.POINTER(_P))[0]))
            finally:
                _CloseHandle(token)
        return _USER_SID[0]

    def read_acl(path):
        """Return (owner_sid, [(sid, mask, flags)]) of the allow entries. Raise OSError if it can't be read
        or holds something this code does not understand. The caller must then treat the file as unsafe."""
        owner, dacl, descriptor = _P(), _P(), _P()
        code = _GetNamedSecurity(path, 1, 0x1 | 0x4, ctypes.byref(owner), None, ctypes.byref(dacl), None,
                                 ctypes.byref(descriptor))
        if code:
            raise OSError(errno.EACCES, ctypes.FormatError(code).strip(), path)
        try:
            if not dacl.value or not owner.value:
                raise OSError(errno.EACCES, "it has no access list, so anyone can change it", path)
            entries = []
            count = ctypes.cast(dacl.value + 4, ctypes.POINTER(wintypes.WORD))[0]
            for i in range(count):
                ace = _P()
                if not _GetAce(dacl, i, ctypes.byref(ace)):
                    raise _win_error("cannot read an access entry")
                kind, flags = ctypes.cast(ace, ctypes.POINTER(ctypes.c_ubyte))[0:2]
                if kind in (1, 6, 10, 12):  # deny entries only take rights away
                    continue
                if kind not in (0, 9):  # not a plain or conditional allow entry
                    raise OSError(errno.EACCES, f"it has an access entry of unknown type {kind}", path)
                mask = ctypes.cast(ace.value + 4, ctypes.POINTER(wintypes.DWORD))[0]
                entries.append((_sid_text(ace.value + 8), mask, flags))
            return _sid_text(owner), entries
        finally:
            _LocalFree(descriptor)

    def others_can_write(path, mask):
        """Return why path is not safely owned, or None. The counterpart of the POSIX uid and mode checks."""
        try:
            owner, entries = read_acl(path)
        except OSError as exc:
            return f"its permissions can't be checked ({exc.strerror or exc})"
        trusted = {user_sid(), SID_SYSTEM, SID_ADMINS, SID_INSTALLER}
        if owner not in trusted:
            return "it is owned by another user"
        for sid, rights, flags in entries:
            if not flags & INHERIT_ONLY and rights & mask and sid not in trusted | {SID_OWNER_RIGHTS}:
                return "a group or others can write to it"
        return None

    def is_private(path):
        owner, entries = read_acl(path)
        me = user_sid()
        allowed = {me, SID_SYSTEM, SID_ADMINS, SID_OWNER_RIGHTS, SID_CREATOR_OWNER}
        mine = any(sid == me and rights & FULL_CONTROL == FULL_CONTROL and not flags & INHERIT_ONLY
                   for sid, rights, flags in entries)
        return owner in (me, SID_SYSTEM, SID_ADMINS) and mine and all(sid in allowed for sid, _, _ in entries)

    def make_private(path, mode):
        """Only you, SYSTEM and Administrators may use path. The counterpart of chmod 600 and 700.

        The whole access list is replaced and inheritance is cut, then it is read back.
        """
        try:
            if is_private(path):
                return
            flags = "OICI" if os.path.isdir(path) else ""
            sddl = "D:P" + "".join(f"(A;{flags};FA;;;{sid})" for sid in (user_sid(), SID_SYSTEM, SID_ADMINS))
            descriptor, dacl, present, defaulted = _P(), _P(), _B(), _B()
            if not _SddlToDescriptor(sddl, 1, ctypes.byref(descriptor), None):
                raise _win_error("cannot build the access list")
            try:
                if not _GetDescriptorDacl(descriptor, ctypes.byref(present), ctypes.byref(dacl),
                                          ctypes.byref(defaulted)):
                    raise _win_error("cannot build the access list")
                code = _SetNamedSecurity(path, 1, 0x4 | 0x80000000, None, None, dacl, None)
                if code:
                    raise OSError(errno.EACCES, ctypes.FormatError(code).strip(), path)
            finally:
                _LocalFree(descriptor)
            if is_private(path):
                return
            reason = "other accounts can still use it"
        except OSError as exc:
            reason = str(exc)
        raise BridgeError(2, "BAD_PATH", f"cannot make {path} private: {reason}")

    # -------------------------------------------------------- finding the tools

    NPM_PACKAGES = {"copilot": ("@github", "copilot"), "claude": ("@anthropic-ai", "claude-code")}

    def _path_dirs():
        """Absolute PATH folders. The current folder is never searched: a repo could hold its own copilot.exe."""
        for entry in os.environ.get("PATH", "").split(os.pathsep):
            entry = os.path.expandvars(entry.strip().strip('"'))
            if os.path.isabs(entry) and os.path.splitdrive(entry)[0]:
                yield entry

    def _is_vscode_launcher(folder):
        """VS Code puts a `copilot` launcher on PATH that only offers to install the real CLI."""
        return os.path.basename(os.path.normpath(folder)).lower() == "copilot-shim"

    def _in_folder(folder, name, extensions=(".exe", ".cmd")):
        if _is_vscode_launcher(folder):
            return
        for ext in extensions:
            path = os.path.join(folder, name + ext)
            if os.path.isfile(path):
                yield path

    def _find_program(name):
        """The first name.exe on PATH, as an absolute path, or None."""
        return next((p for d in _path_dirs() for p in _in_folder(d, name, (".exe",))), None)

    def tool_dirs():
        env = os.environ.get
        wanted = [(env("APPDATA"), "npm"), (env("NVM_SYMLINK"), ""), (env("ProgramFiles"), "nodejs"),
                  (env("LOCALAPPDATA"), "Microsoft\\WinGet\\Links"), (env("LOCALAPPDATA"), "GitHubCopilotCLI")]
        return [os.path.join(base, rest) if rest else base for base, rest in wanted if base]

    def tool_candidates(name):
        """Yield (path, found_on_path) in the order the tool is looked for."""
        for folder in _path_dirs():
            for path in _in_folder(folder, name):
                yield path, True
        dirs = os.environ.get("AI_BRIDGE_TOOL_DIRS")
        for folder in (dirs.split(os.pathsep) if dirs is not None else tool_dirs()):
            if os.path.isabs(folder):
                for path in _in_folder(folder, name):
                    yield path, False
        for path in _in_folder(os.path.join(os.path.expanduser("~"), ".local", "bin"), name):
            yield path, False

    def missing_tool_hint(name):
        if name == "copilot" and any(_is_vscode_launcher(d) for d in _path_dirs()):
            return (" VS Code's `copilot` launcher is on PATH, but it only offers to install Copilot CLI: "
                    "the CLI itself is not installed.")
        return ""

    def _file_problem(path):
        """Check a file that will be run, and its folder: a program also loads DLLs from its own folder."""
        real = os.path.realpath(path)
        if not os.path.isfile(real):
            return "it is not a regular file" if os.path.exists(real) else "the file does not exist"
        problem = others_can_write(real, FILE_WRITE)
        if problem:
            return problem
        problem = others_can_write(os.path.dirname(real), FOLDER_WRITE)
        return f"its folder is not safe: {problem}" if problem else None

    def _npm_command(path):
        """[node.exe, script] for an npm .cmd shim, read from the package's own package.json.

        The .cmd is never run: cmd.exe would read the arguments a second time, and text in them could
        become a command. Raise ValueError with the reason if this is not such a shim.
        """
        name = os.path.splitext(os.path.basename(path))[0].lower()
        folder = os.path.dirname(os.path.realpath(path))
        if name not in NPM_PACKAGES:
            raise ValueError("it is a .cmd file that does not come from npm")
        package = os.path.join(folder, "node_modules", *NPM_PACKAGES[name])
        try:
            with open(os.path.join(package, "package.json"), encoding="utf-8") as fh:
                bins = json.load(fh).get("bin")
        except (OSError, ValueError, AttributeError):
            raise ValueError("it is a .cmd file with no npm package beside it")
        entry = bins.get(name) if isinstance(bins, dict) else bins
        if not isinstance(entry, str):
            raise ValueError(f"its npm package names no '{name}' program")
        script = os.path.realpath(os.path.join(package, entry))
        if not inside(script, os.path.realpath(package)):
            raise ValueError("its npm package points outside its own folder")
        if script.lower().endswith(".exe"):
            files = [script]
        else:
            node = os.path.join(folder, "node.exe")
            node = node if os.path.isfile(node) else _find_program("node")
            if not node:
                raise ValueError("it needs node.exe, which is not on PATH")
            files = [node, script]
        for item in files:
            problem = _file_problem(item)
            if problem:
                raise ValueError(f"it runs {item}, but {problem}")
        return files

    def unusable_reason(path):
        """Return why path is not a safe tool file, or None. Safe: an .exe, or an npm .cmd shim, that is yours
        or the system's and that no one else can write."""
        ext = os.path.splitext(path)[1].lower()
        if not os.path.exists(path):
            return "the file does not exist"
        if _is_vscode_launcher(os.path.dirname(path)):
            return "it is VS Code's launcher, not Copilot CLI itself"
        if ext not in (".exe", ".cmd"):
            return "it is not an .exe or an npm .cmd file"
        problem = _file_problem(path)
        if problem:
            return problem
        if ext == ".cmd":
            try:
                _npm_command(path)
            except ValueError as exc:
                return str(exc)
        return None

    def tool_command(path):
        """The start of the command line for a tool that unusable_reason accepted."""
        if not path.lower().endswith(".cmd"):
            return [path]
        try:
            return _npm_command(path)
        except ValueError as exc:
            raise BridgeError(2, "MISSING_TOOL", f"{path} can't be used: {exc}.")

    def git_command():
        path = _find_program("git")
        if not path:
            raise BridgeError(2, "MISSING_TOOL", "'git' was not found on PATH. Install Git for Windows.")
        return [path]

    # -------------------------------------------------------- what is allowed

    def check_delegate(target):
        """Delegate needs an OS sandbox that is proven to hold. Native Windows has none for either tool yet."""
        why = {"claude": "Claude Code has no active OS sandbox on native Windows",
               "copilot": "on Windows, Copilot can turn its sandbox off by itself and go on without it"}
        raise BridgeError(15, "UNSAFE_POLICY", f"delegate is off on native Windows: {why.get(target, 'no sandbox')}. "
                          "Nothing was sent. Run the task from WSL2, or use review or discuss, which are read-only.")

    # -------------------------------------------------------- processes
    # A tool and everything it starts live in one named Job Object, the counterpart of a POSIX process
    # group. The random name is saved in job.json. Whoever can open that name has the right job, so no
    # process is ever ended by its number alone. When the bridge process that made the job dies, Windows
    # ends everything in it.

    _JOBS = {}  # job name -> handle, only in the process that started the tool

    def _process_state(pid):
        """Return (alive, identity). identity is (start_time, program), or None if Windows won't tell us."""
        if not isinstance(pid, int) or pid <= 0:
            return False, None
        handle = _OpenProcess(0x100000 | 0x1000, False, pid)  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5, None  # access denied: it exists, but is not ours to see
        try:
            if _WaitForSingleObject(handle, 0) != 258:  # an ended process can still be opened
                return False, None
            times = [wintypes.FILETIME() for _ in range(4)]
            size = _D(32768)
            name = ctypes.create_unicode_buffer(size.value)
            if (not _GetProcessTimes(handle, *map(ctypes.byref, times))
                    or not _QueryImageName(handle, 0, name, ctypes.byref(size))):
                return True, None
            return True, (str(times[0].dwHighDateTime << 32 | times[0].dwLowDateTime), name.value)
        finally:
            _CloseHandle(handle)

    def proc_identity(pid):
        """Return (start_time, program) for a live pid, or None if Windows can't tell us."""
        return _process_state(pid)[1]

    def pid_alive(pid):
        """True if the process exists and has not ended. Sends nothing to it."""
        return _process_state(pid)[0]

    def identity_known(record):
        """True if the record holds a start time we can read. Without one we can't prove which process it is."""
        start = record.get("start") if record else None
        return isinstance(start, str) and start.isdigit()

    def _job_name(record):
        name = record.get("job") if record else None
        return name if isinstance(name, str) and name.startswith(JOB_PREFIX) else None

    def unverified(record):
        """True if the recorded process is alive but we can't prove what it is. A job name is proof enough."""
        return (bool(record) and bool(record.get("pid")) and not _job_name(record) and not identity_known(record)
                and pid_alive(record["pid"]))

    def _job_pids(handle):
        room = 64
        while True:
            class PidList(ctypes.Structure):
                _fields_ = [("assigned", wintypes.DWORD), ("listed", wintypes.DWORD), ("pids", ctypes.c_size_t * room)]
            found = PidList()
            ok = _QueryJobInfo(handle, 3, ctypes.byref(found), ctypes.sizeof(found), None)
            if not ok and ctypes.get_last_error() != 234:  # ERROR_MORE_DATA
                raise _win_error("cannot list the job")
            if ok and found.listed >= found.assigned:
                return [int(p) for p in found.pids[:found.listed]]
            room *= 2

    def group_members(record):
        """Live processes in the recorded job. Nothing when the job is gone or the record has none."""
        name = _job_name(record)
        handle = _OpenJob(JOB_QUERY, False, name) if name else None
        if not handle:
            return []
        try:
            return _job_pids(handle)
        finally:
            _CloseHandle(handle)

    def _end_job(name):
        handle = _OpenJob(JOB_QUERY | JOB_TERMINATE, False, name)
        if handle:
            try:
                if _job_pids(handle):
                    _TerminateJob(handle, 1)
            finally:
                _CloseHandle(handle)

    def kill_group(record, grace):
        """End every process in the recorded job. Return True once none is left.

        There is no gentle first step (grace is unused): a hidden Windows process can't be asked to stop.
        """
        name = _job_name(record)
        if not name:
            return True
        _end_job(name)
        deadline = time.monotonic() + 15
        while group_members(record):
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.05)
        handle = _JOBS.pop(name, None)
        if handle:
            _CloseHandle(handle)
        return True

    def kill_child(proc, grace):
        """End a child we started with spawn, and everything it started."""
        _end_job(proc.bridge_job)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            pass

    def _resume(pid):
        """Start the one thread of a process made with CREATE_SUSPENDED."""
        snapshot = _Snapshot(0x4, 0)
        if snapshot in (None, ctypes.c_void_p(-1).value):
            raise _win_error("cannot list threads")
        resumed = False
        try:
            entry = _ThreadEntry()
            entry.dwSize = ctypes.sizeof(entry)
            more = _Thread32First(snapshot, ctypes.byref(entry))
            while more:
                if entry.th32OwnerProcessID == pid:
                    thread = _OpenThread(0x2, False, entry.th32ThreadID)
                    if thread:
                        resumed = _ResumeThread(thread) != 0xFFFFFFFF or resumed
                        _CloseHandle(thread)
                more = _Thread32Next(snapshot, ctypes.byref(entry))
        finally:
            _CloseHandle(snapshot)
        if not resumed:
            raise OSError(errno.EIO, "the new process could not be started")

    def spawn(cmd, **kwargs):
        """Start a tool in its own job. It is created suspended, so nothing of it ever runs outside the job."""
        name = JOB_PREFIX + uuid.uuid4().hex
        ctypes.set_last_error(0)
        job = _CreateJob(None, name)
        if not job:
            raise _win_error("cannot create a job")
        proc = None
        try:
            if ctypes.get_last_error() == 183:  # the name was taken: this would be someone else's job
                raise OSError(errno.EEXIST, "the job name is already in use")
            limits = _ExtendedLimits()
            limits.Basic.LimitFlags = JOB_KILL_ON_CLOSE
            if not _SetJobInfo(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                raise _win_error("cannot set up the job")
            proc = subprocess.Popen(cmd, creationflags=CREATE_SUSPENDED | HIDDEN, **kwargs)
            if not _AssignToJob(job, int(proc._handle)):
                raise _win_error("cannot put the tool in its job")
            _resume(proc.pid)
        except BaseException:
            if proc is not None:
                proc.kill()
                proc.wait()
            _CloseHandle(job)
            raise
        proc.bridge_job = name
        _JOBS[name] = job
        return proc

    def bare_record(proc):
        return {"pid": proc.pid, "job": proc.bridge_job, "start": None, "comm": None}

    def check_background():
        """Refuse a background start when Windows would end the runner together with the calling shell."""
        in_job = _B()
        _IsProcessInJob(_GetCurrentProcess(), None, ctypes.byref(in_job))
        if not in_job.value:
            return
        limits = _ExtendedLimits()
        if not _QueryJobInfo(None, 9, ctypes.byref(limits), ctypes.sizeof(limits), None):
            return
        flags = limits.Basic.LimitFlags
        if flags & JOB_KILL_ON_CLOSE and not flags & (JOB_BREAKAWAY_OK | JOB_SILENT_BREAKAWAY):
            raise BridgeError(1, "JOB_NOT_STARTED", "this shell ends all its processes when it closes, so a background "
                              "job would die with it. Start the task from another terminal.")

    def spawn_runner(cmd, **kwargs):
        """Start the background runner with no window, outside the caller's job when Windows allows that."""
        try:
            return subprocess.Popen(cmd, creationflags=HIDDEN | BREAKAWAY, **kwargs)
        except PermissionError:
            return subprocess.Popen(cmd, creationflags=HIDDEN, **kwargs)

    def kill_runner(runner):
        """End our own runner, not yet reaped. The tool it started is in its job, so it ends too."""
        try:
            runner.kill()
        except OSError:
            pass

    def kill_hint(record):
        return f"taskkill /PID {record['pid']} /T /F"

    def script_command(cwd, script, rest):
        """The command to run the bridge script, in both shells Claude Code may use. rest(quote) gives the
        arguments. Windows PowerShell 5.1 has no &&, and it quotes a quote by doubling it."""
        def ps(text):
            return "'" + text.replace("'", "''") + "'"
        bash_cd = f"cd {shlex.quote(cwd)} && " if cwd else ""
        ps_cd = f"Set-Location -LiteralPath {ps(cwd)}; " if cwd else ""
        return (f"[Git Bash] {bash_cd}{shlex.quote(sys.executable)} {shlex.quote(script)} {rest(shlex.quote)} "
                f"[PowerShell] {ps_cd}& {ps(sys.executable)} {ps(script)} {rest(ps)}")

else:
    import fcntl

    STOP_SIGNALS = (signal.SIGTERM, signal.SIGHUP)
    SHELL_TOOLS = ("Bash",)
    EXTRA_PROTECTED = []
    MISSING_CWD_ERRORS = (FileNotFoundError,)
    READ_ONLY_CLAUDE_FLAGS = []

    def setup_stdio():
        pass

    def try_lock(fh):
        """Take the exclusive lock if it is free. Return False when another holder has it."""
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError as exc:
            if exc.errno not in (errno.EAGAIN, errno.EACCES):
                raise
            return False

    def lock(fh):
        fcntl.flock(fh, fcntl.LOCK_EX)

    def unlock(fh):
        fcntl.flock(fh, fcntl.LOCK_UN)

    replace = os.replace
    open_shared = open
    is_link = os.path.islink

    def through_link(root, rel):
        """Never: git does not look behind a folder symlink."""
        return False

    def make_private(path, mode):
        os.chmod(path, mode)

    def inside(path, base):
        return path == base or path.startswith(base + os.sep)

    def holds_home(root, home):
        """True if root is the home folder, a parent of it, or the root folder."""
        return root in (home, "/") or home.startswith(root + os.sep)

    def refused_root(path):
        """Why --add-dir can't take this path because it is the whole disk, or None."""
        try:
            return "it is the root folder" if os.path.samefile(path, os.sep) else None
        except OSError:
            return None

    def reserved_name(name):
        return False

    def creation_time(st):
        """macOS has st_birthtime. Elsewhere this falls back to the last modification time."""
        return getattr(st, "st_birthtime", None) or st.st_mtime

    # -------------------------------------------------------- finding the tools

    # Fixed folders searched for the tools when PATH does not hold them. AI_BRIDGE_TOOL_DIRS (os.pathsep
    # separated) replaces this list. Tests use it; so can a power user.
    TOOL_DIRS = ["/opt/homebrew/bin", "/usr/local/bin"]

    def unusable_reason(path):
        """Return why path is not a safe tool file, or None. Safe: a regular executable file owned by you
        or root that no group or world can write."""
        try:
            st = os.stat(path)
        except OSError:
            return "the file does not exist"
        if not stat.S_ISREG(st.st_mode):
            return "it is not a regular file"
        if not os.access(path, os.X_OK):
            return "it is not executable"
        if st.st_uid not in (os.getuid(), 0):
            return "it is owned by another user"
        if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            return "a group or others can write to it"
        return None

    def tool_candidates(name):
        """Yield (path, found_by_which) in the order the tool is looked for."""
        found = shutil.which(name)
        if found:
            yield found, True
        home = os.path.expanduser("~")
        nvm = os.path.join(home, ".nvm", "versions", "node")
        try:
            versions = sorted(os.listdir(nvm), key=version_key, reverse=True)
        except OSError:
            versions = []
        for v in versions:
            yield os.path.join(nvm, v, "bin", name), False
        dirs = os.environ.get("AI_BRIDGE_TOOL_DIRS")
        for d in (dirs.split(os.pathsep) if dirs is not None else TOOL_DIRS):
            if d:
                yield os.path.join(d, name), False
        yield os.path.join(home, ".local", "bin", name), False

    def missing_tool_hint(name):
        return ""

    def tool_command(path):
        return [path]

    def git_command():
        return ["git"]

    # -------------------------------------------------------- what is allowed

    def check_delegate(target):
        """Both tools have an OS sandbox here, and delegate sets it up."""

    def check_background():
        pass

    # -------------------------------------------------------- processes

    def ps_run(args):
        """Run ps with the C locale, so dates are always English. Only the child gets the setting."""
        env = dict(os.environ, LC_ALL="C", LANG="C")
        return subprocess.run(["ps"] + args, capture_output=True, encoding="utf-8", errors="replace", env=env)

    def proc_identity(pid):
        """Return (start_time, command) for a live pid, or None if ps can't tell us."""
        try:
            start = ps_run(["-o", "lstart=", "-p", str(pid)])
            comm = ps_run(["-o", "comm=", "-p", str(pid)])
        except OSError:
            return None
        start_text, comm_text = start.stdout.strip(), comm.stdout.strip()
        if start.returncode != 0 or comm.returncode != 0 or not start_text or not comm_text:
            return None
        return start_text, comm_text

    def pid_alive(pid):
        """True if ps lists the pid. Sends no signal."""
        try:
            proc = ps_run(["-o", "pid=", "-p", str(pid)])
        except OSError:
            return False
        return proc.returncode == 0 and bool(proc.stdout.strip())

    def parse_lstart(value):
        """Parse a ps start time such as "Tue Oct 27 17:54:27 2026". Return None if it can't be read."""
        if not isinstance(value, str):
            return None
        try:
            return dt.datetime.strptime(" ".join(value.split()), "%a %b %d %H:%M:%S %Y")
        except ValueError:
            return None

    def identity_known(record):
        """True if the record holds a start time we can read. Without one we can't prove which process it is."""
        return bool(record) and parse_lstart(record.get("start")) is not None

    def unverified(record):
        """True if the recorded process is alive but its identity is unknown."""
        return bool(record) and bool(record.get("pid")) and not identity_known(record) and pid_alive(record["pid"])

    def group_members(record):
        """Live processes in the recorded tool group that started no earlier than the tool.

        With an unknown identity this returns nothing, so no caller can act on the group.
        """
        if not record or not record.get("pgid") or not identity_known(record):
            return []
        started = parse_lstart(record["start"])
        proc = ps_run(["-A", "-o", "pid=,pgid=,stat=,lstart="])
        members = []
        for line in proc.stdout.splitlines():
            fields = line.split(None, 3)
            if len(fields) == 4 and fields[1] == str(record["pgid"]) and not fields[2].startswith("Z"):
                when = parse_lstart(fields[3])
                if when is not None and when >= started:
                    try:
                        members.append(int(fields[0]))
                    except ValueError:
                        continue
        return members

    def kill_group(record, grace):
        """SIGTERM then SIGKILL the verified group. Return True once no member is left."""
        if not group_members(record):
            return True
        for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 15)):
            try:
                os.killpg(record["pgid"], sig)
            except ProcessLookupError:
                return True
            except PermissionError:
                # macOS refuses killpg when one member can't be signalled; signal the rest one by one.
                for pid in group_members(record):
                    try:
                        os.kill(pid, sig)
                    except (ProcessLookupError, PermissionError):
                        pass
            deadline = time.monotonic() + wait
            while time.monotonic() < deadline:
                if not group_members(record):
                    return True
                time.sleep(0.5)
        return not group_members(record)

    def kill_child(proc, grace):
        """SIGTERM then SIGKILL a child we started and have not reaped yet.

        The Popen handle proves the identity, so no start-time check is needed. The child leads its own
        group, so its group id is its pid and that id can't be reused while the child is unreaped.
        """
        for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 15)):
            try:
                os.killpg(proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                try:
                    proc.send_signal(sig)
                except (ProcessLookupError, PermissionError):
                    pass
            try:
                proc.wait(timeout=wait)
                return
            except subprocess.TimeoutExpired:
                pass

    def spawn(cmd, **kwargs):
        """Start a tool in its own session, so it leads its own process group."""
        return subprocess.Popen(cmd, start_new_session=True, **kwargs)

    def bare_record(proc):
        return {"pid": proc.pid, "pgid": proc.pid, "start": None, "comm": None}

    spawn_runner = spawn

    def kill_runner(runner):
        try:
            os.killpg(runner.pid, signal.SIGKILL)  # our own child, not yet reaped
        except OSError:
            pass

    def kill_hint(record):
        return f"kill {record['pid']} (or kill -- -{record.get('pgid') or record['pid']} for its group)"

    def script_command(cwd, script, rest):
        """The command to run the bridge script from cwd. rest(quote) gives the arguments."""
        cd = f"cd {shlex.quote(cwd)} && " if cwd else ""
        return f"{cd}python3 {shlex.quote(script)} {rest(shlex.quote)}"


# ---------------------------------------------------------------- the same on every system

def same_process(record):
    if not record or not record.get("pid"):
        return False
    ident = proc_identity(record["pid"])
    return ident is not None and ident[0] == record.get("start") and ident[1] == record.get("comm")


def tool_record(proc):
    ident = proc_identity(proc.pid)
    start, comm = ident if ident else (None, None)
    return dict(bare_record(proc), start=start, comm=comm)
