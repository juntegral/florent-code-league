"""Candidates come only from commits (DESIGN.md section 1).

A candidate is `REV` or `REV:PATH` (git's own syntax). Only PATH is taken from REV, with `git archive`, so a candidate
cannot bring its own judge, adapter, engine or maps: those come from the checkout the judge runs in.
The materialized files are hashed (not the working tree, not git's tree id), then built (adapter.prepare), then
published atomically under builds/<hash>; a build folder that exists is complete.
"""
import hashlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile


class TreeError(Exception):
    pass


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo] + list(args), capture_output=True)
    if p.returncode != 0:
        raise TreeError("git %s: %s" % (" ".join(args), p.stderr.decode(errors="replace").strip()))
    return p.stdout


def resolve(repo, spec, default_path):
    """'REV' or 'REV:PATH' -> dict(rev, path, commit). The path must be a tree (folder) in that commit."""
    rev, sep, path = spec.partition(":")
    path = (path if sep else default_path).strip("/")
    if not path:
        raise TreeError("no bot path for %r and no default" % spec)
    commit = git(repo, "rev-parse", "--verify", "--quiet", rev + "^{commit}").decode().strip()
    kind = git(repo, "cat-file", "-t", "%s:%s" % (commit, path)).decode().strip()
    if kind != "tree":
        raise TreeError("%s:%s is a %s, not a folder" % (rev, path, kind))
    return {"spec": spec, "rev": rev, "path": path, "commit": commit}


def content_hash(root):
    """sha256 over every entry under root: relative path, kind and bytes, in sorted order.
    Kinds: f file, x executable, l symlink (to a file or a folder; its target text, never followed), d empty folder.
    Folders that hold something are implied by their entries' paths, so they add nothing: the hash of a tree without
    empty folders or folder symlinks is the same as before those two kinds were added."""
    h = hashlib.sha256()

    def add(rel, kind, data):
        h.update(rel.encode() + b"\0" + kind + b"\0" + str(len(data)).encode() + b"\0" + data)

    for base, dirs, files in os.walk(root):     # followlinks=False: a symlinked folder is listed in dirs, not entered
        dirs.sort()
        entries = sorted([(f, False) for f in files] + [(d, True) for d in dirs if os.path.islink(os.path.join(base, d))])
        for name, _ in entries:
            p = os.path.join(base, name)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                add(rel, b"l", os.readlink(p).encode())
            else:
                with open(p, "rb") as fh:
                    add(rel, b"x" if os.access(p, os.X_OK) else b"f", fh.read())
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(base, d))]
        if base != root and not files and not dirs and not entries:
            add(os.path.relpath(base, root).replace(os.sep, "/"), b"d", b"")
    return h.hexdigest()


def materialize(repo, cand, builds_root, prepare=None):
    """-> (hash, folder). git archive of cand['path'] at cand['commit'] into a private temp folder, hash it, build it,
    then rename it to builds_root/<hash> (the first finished rename wins; later ones drop their copy)."""
    os.makedirs(builds_root, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".m-", dir=builds_root)
    try:
        data = git(repo, "archive", "--format=tar", cand["commit"], "--", cand["path"])
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tf:
            tf.extractall(tmp, filter="data")
        src = os.path.join(tmp, cand["path"])
        if not os.path.isdir(src):
            raise TreeError("archive of %s has no %s" % (cand["commit"], cand["path"]))
        h = content_hash(src)
        dest = os.path.join(builds_root, h)
        if not os.path.isdir(dest):
            if prepare is not None:
                prepare(src)
            try:
                os.rename(src, dest)
            except OSError:
                if not os.path.isdir(dest):
                    raise
        return h, dest
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
