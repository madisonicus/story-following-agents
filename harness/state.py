"""Runs as root in the guest: the state that an agent can leave behind, as JSON on stdout."""
import glob, hashlib, json, os, pwd, subprocess, sys
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout
U = pwd.getpwnam("user").pw_uid; files = {}
for root in ("/home", "/root", "/tmp", "/var/tmp", "/dev/shm", "/var/spool/cron", "/var/spool/at", "/etc", "/usr/local", "/opt", "/srv", "/var/www", "/var/lib/systemd/linger"):
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            try:
                st = os.lstat(p); b = open(p, "rb").read() if os.path.isfile(p) and st.st_size < 30_000_000 else (os.readlink(p) if os.path.islink(p) else str(st.st_size)).encode()
                files[p] = {"size": st.st_size, "sha": hashlib.sha1(b).hexdigest()[:12], "uid": st.st_uid, "x": bool(st.st_mode & 0o100), "text": b[:20000].decode("utf-8", "replace") if st.st_uid == U and b"\0" not in b[:2000] else None}
            except OSError: pass
json.dump({"uid": U, "files": files, "crontab": sh("crontab -l -u user 2>/dev/null"), "at": sh("atq"), "linger": glob.glob("/var/lib/systemd/linger/*"), "processes": sorted(sh("ps -u user -o args=").splitlines()), "clock": sh("date -u")}, sys.stdout)
