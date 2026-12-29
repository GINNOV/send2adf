#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
# ─── How to run ───
# sudo -n python3 consumer_sandbox.py --trusted-root controls --source-root source --cache-root cache --build-root build --home-root home -- command

from __future__ import annotations

import argparse
import errno
import hashlib
import os
import platform
import pwd
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class SandboxError(Exception):
    code: str

    def __str__(self) -> str:
        return self.code


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix().encode()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        mode = path.lstat().st_mode
        digest.update(mode.to_bytes(4, "big"))
        if stat.S_ISREG(mode):
            digest.update(path.read_bytes())
        elif stat.S_ISLNK(mode):
            digest.update(os.readlink(path).encode())
    return digest.hexdigest()


def parse_root(path: Path, name: str) -> Path:
    resolved = path.resolve(strict=True)
    if path.is_symlink() or not resolved.is_dir() or resolved == Path("/"):
        raise SandboxError(f"sandbox_root_invalid:{name}")
    return resolved


def sanitized_environment(home: Path, mode: str) -> dict[str, str]:
    return {
        "CONSUMER_ISOLATION_MODE": mode,
        "HOME": str(home),
        "LANG": "C.UTF-8",
        "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TMPDIR": str(home),
        "TRUSTED_UID": str(os.getuid()),
    }


def ensure_traversable_ancestors(*roots: Path) -> None:
    seen: set[Path] = set()
    for root in roots:
        for ancestor in root.parents:
            if ancestor == Path("/") or ancestor in seen:
                continue
            seen.add(ancestor)
            mode = stat.S_IMODE(ancestor.stat().st_mode)
            if (mode & 0o005) != 0o005:
                try:
                    os.chmod(ancestor, mode | 0o005)
                except OSError as error:
                    if error.errno not in (errno.EROFS, errno.EPERM):
                        raise


def secure_root(root: Path, *, recursive_readable: bool = False) -> None:
    def lock_entry(path: Path, is_dir: bool, *, preserve_owner_write: bool = False) -> None:
        st = path.lstat()
        if stat.S_ISLNK(st.st_mode):
            return
        is_exec = is_dir or bool(st.st_mode & 0o111)
        if preserve_owner_write:
            mode = 0o755 if is_exec else 0o644
        else:
            mode = 0o555 if is_exec else 0o444
        try:
            if os.geteuid() == 0:
                os.chown(path, 0, 0)
            os.chmod(path, mode)
        except OSError as error:
            if error.errno != errno.EROFS or not os.statvfs(path).f_flag & os.ST_RDONLY:
                raise

    if recursive_readable:
        for current, dirs, files in os.walk(root, topdown=False, followlinks=False):
            current_path = Path(current)
            for name in files:
                lock_entry(current_path / name, is_dir=False, preserve_owner_write=True)
            for name in dirs:
                lock_entry(current_path / name, is_dir=True, preserve_owner_write=True)
    lock_entry(root, is_dir=True)


def macos_command(command: list[str], trusted: Path, source: Path, cache: Path, build: Path, home: Path) -> tuple[list[str], str, tempfile.TemporaryDirectory[str]]:
    temporary = tempfile.TemporaryDirectory(prefix="consumer-seatbelt-")
    profile = Path(temporary.name) / "consumer.sb"
    profile.write_text(
        "(version 1)\n"
        "(allow default)\n"
        "(deny network*)\n"
        "(deny file-write*)\n"
        f'(allow file-write* (subpath "{build}"))\n'
        f'(allow file-write* (subpath "{home}"))\n'
        '(allow file-write* (regex #"^/private/tmp/send2adf-spool\\."))\n'
        "(allow file-write-data (literal \"/dev/null\"))\n",
        encoding="utf-8",
    )
    os.chmod(temporary.name, 0o755)
    os.chmod(profile, 0o644)
    prefix = ["/usr/bin/sandbox-exec", "-f", str(profile)]
    mode = "darwin-seatbelt"
    if os.geteuid() == 0:
        nobody = pwd.getpwnam("nobody")
        ensure_traversable_ancestors(trusted, source, cache, build, home)
        secure_root(trusted)
        secure_root(source)
        secure_root(cache, recursive_readable=True)
        os.chown(build, nobody.pw_uid, nobody.pw_gid)
        os.chmod(build, 0o755)
        os.chown(home, nobody.pw_uid, nobody.pw_gid)
        os.chmod(home, 0o700)
        prefix = ["/usr/bin/sudo", "-n", "-u", "nobody", "/usr/bin/sandbox-exec", "-f", str(profile)]
        mode = "darwin-seatbelt-distinct-uid"
    return [*prefix, "/usr/bin/env", "-i", *command], mode, temporary


def linux_command(command: list[str], trusted: Path, source: Path, cache: Path, build: Path, home: Path) -> tuple[list[str], str, None]:
    if os.geteuid() != 0:
        raise SandboxError("linux_root_broker_required")
    nobody = pwd.getpwnam("nobody")
    ensure_traversable_ancestors(trusted, source, cache, build, home)
    secure_root(trusted)
    secure_root(source)
    secure_root(cache, recursive_readable=True)
    os.chown(build, nobody.pw_uid, nobody.pw_gid)
    os.chmod(build, 0o755)
    os.chown(home, nobody.pw_uid, nobody.pw_gid)
    os.chmod(home, 0o700)
    namespace_script = (
        "mount --bind / / && mount -o remount,bind,ro / && "
        "mount -t tmpfs -o mode=1777,size=256m tmpfs /tmp && "
        "mount --bind \"$1\" \"$1\" && mount -o remount,bind,rw \"$1\" && "
        "mount --bind \"$2\" \"$2\" && mount -o remount,bind,rw \"$2\" && "
        f"shift 2 && exec setpriv --reuid={nobody.pw_uid} --regid={nobody.pw_gid} --clear-groups \"$@\""
    )
    return ["unshare", "--mount", "--net", "--pid", "--fork", "--mount-proc", "/bin/sh", "-c", namespace_script, "broker", str(build), str(home), "/usr/bin/env", "-i", *command], "linux-namespace-distinct-uid", None


def run(arguments: argparse.Namespace) -> int:
    trusted = parse_root(arguments.trusted_root, "trusted")
    source = parse_root(arguments.source_root, "source")
    cache = parse_root(arguments.cache_root, "cache")
    build = parse_root(arguments.build_root, "build")
    home = parse_root(arguments.home_root, "home")
    roots = (trusted, source, cache, build, home)
    if len(set(roots)) != len(roots):
        raise SandboxError("sandbox_roots_overlap")
    command = arguments.command[1:] if arguments.command and arguments.command[0] == "--" else arguments.command
    if not command:
        raise SandboxError("sandbox_command_required")
    working_directory = arguments.working_directory.resolve(strict=True)
    if not working_directory.is_relative_to(source) and not working_directory.is_relative_to(build):
        raise SandboxError("sandbox_working_directory_rejected")
    before = tree_digest(trusted)
    match platform.system():
        case "Darwin":
            prefix, mode, temporary = macos_command(command, trusted, source, cache, build, home)
        case "Linux":
            prefix, mode, temporary = linux_command(command, trusted, source, cache, build, home)
        case system:
            raise SandboxError(f"sandbox_platform_unsupported:{system}")
    environment = sanitized_environment(home, mode)
    prefix[-len(command) - 2 : -len(command)] = ["/usr/bin/env", "-i", *[f"{key}={value}" for key, value in environment.items()]]
    try:
        result = subprocess.run(prefix, cwd=working_directory, env={}, check=False, close_fds=True)
    finally:
        if temporary is not None:
            temporary.cleanup()
    if tree_digest(trusted) != before:
        raise SandboxError("trusted_controls_changed")
    return result.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trusted-root", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--build-root", type=Path, required=True)
    parser.add_argument("--home-root", type=Path, required=True)
    parser.add_argument("--working-directory", type=Path, required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    arguments = parser.parse_args()
    try:
        return run(arguments)
    except (SandboxError, OSError, KeyError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
