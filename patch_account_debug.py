#!/usr/bin/env python3
"""Debug patch for OnePlus Account.apk: print the app's own (normally encrypted) log lines in plain text.

The Account app writes its info-level log lines ("authTokenVaildInner: response=...",
"exchangeNewToken: response=...", login replies, ...) through com.oneplus.account.util.k, which
RSA-encrypts every line with a OnePlus public key (util.r.c) - that is the unreadable base64 in logcat.

This patch makes r.c(String) also write the plain text to logcat, tag OPDBG, before it is encrypted.
Nothing else changes (the original encrypted line is still logged, same as before).

Usage: python3 patch_account_log.py <decoded Account dir>
"""
import re, sys, pathlib

root = pathlib.Path(sys.argv[1])
files = [p for d in root.iterdir() if d.is_dir() and d.name.startswith("smali")
         for p in [d / "com/oneplus/account/util/r.smali"] if p.exists()]
if len(files) != 1:
    sys.exit("expected exactly one com/oneplus/account/util/r.smali, found %d" % len(files))
f = files[0]
s = f.read_text()
if "OPDBG" in s:
    print("already patched")
    sys.exit(0)

head = ".method public static c(Ljava/lang/String;)Ljava/lang/String;\n    .locals 2\n"
if s.count(head) != 1:
    sys.exit("r.c(String) not found exactly once (or .locals changed) - wrong Account.apk version?")

# body: v0 = "OPDBG", v1 = String.valueOf(p0) (null safe), Log.i(v0, v1); v0/v1 are assigned again later in the method
add = (
    "\n"
    "    const-string v0, \"OPDBG\"\n"
    "\n"
    "    invoke-static {p0}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;\n"
    "\n"
    "    move-result-object v1\n"
    "\n"
    "    invoke-static {v0, v1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I\n"
)
s = s.replace(head, head + add)
f.write_text(s)
print("patched", f)
