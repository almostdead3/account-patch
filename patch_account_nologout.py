#!/usr/bin/env python3
"""Account.apk: do not log the user out when another OnePlus app reports "authentication failure".

AuthenticationService.onStartCommand() reacts to the intent action
"com.oneplus.account.authentication.failure" (sent by com.oneplus.membership and other apps that embed the
OnePlus account SDK when THEIR server call answers SERVICE_AUTH_TOKEN_INVALID) by removing every OnePlus account and
posting the "Login expired" notification (util.v.a(AccountApplication)).

This patch removes that one call and writes a line to logcat (tag OPDBG) instead. Nothing else changes:
manual log out, the Account app's own token checks and every other path stay as they are.

Usage: python3 patch_account_nologout.py <decoded Account dir>
"""
import sys, pathlib

root = pathlib.Path(sys.argv[1])
files = [p for d in root.iterdir() if d.is_dir() and d.name.startswith("smali")
         for p in [d / "com/oneplus/account/authenticator/AuthenticationService.smali"] if p.exists()]
if len(files) != 1:
    sys.exit("expected exactly one AuthenticationService.smali, found %d" % len(files))
f = files[0]
s = f.read_text()
if "nologout-patched" in s:
    print("already patched")
    sys.exit(0)

call = "    invoke-static {p0}, Lcom/oneplus/account/util/v;->a(Lcom/oneplus/account/AccountApplication;)V\n"
if s.count(call) != 1:
    sys.exit("force-logout call not found exactly once - wrong Account.apk version?")

new = (
    "    # nologout-patched: ignore authentication.failure reports from other apps\n"
    "    const-string p1, \"OPDBG\"\n"
    "\n"
    "    const-string p2, \"authentication.failure signal ignored (no forced logout)\"\n"
    "\n"
    "    invoke-static {p1, p2}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I\n"
)
s = s.replace(call, new)
f.write_text(s)
print("patched", f)
