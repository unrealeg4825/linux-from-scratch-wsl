#!/usr/bin/python3
import sys, os, shutil, gi
from pathlib import Path
gi.require_version("Gtk","3.0")
from gi.repository import Gtk, Gdk, GLib
mode=sys.argv[1]
setup=mode=="setup"
storage=mode=="storage"
preview=Path("/run/windows-space").exists()
installed=Path("/etc/desktop-installed").exists()
style=Gtk.CssProvider()
style.load_from_data(b"""
window,box {background-color:#152340;color:#ecf4ff;}
label {font: 11pt 'DejaVu Sans';}
#title {font: bold 18pt 'DejaVu Sans';color:#ffffff;}
#badge {font: bold 10pt 'DejaVu Sans';color:#84e6d0;}
#hint {color:#c4d4ec;font-size:10pt;}
#error {color:#ffc496;font-size:10pt;}
button {background-image:none;background-color:#294269;color:white;border:0;padding:10px;border-radius:6px;}
button:hover {background-color:#3b537b;}
#primary {color:#132741;background-color:#85e8d5;font-weight:bold;}
entry {padding:8px;background:#f4f7ff;color:#162237;border-radius:6px;}
progressbar trough {background:#32496a;border:none;min-height:8px;}
progressbar progress {background:#84e6d0;border:none;min-height:8px;}
""")
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),style,600)
w=Gtk.Window(title="Storage" if storage else "Desktop login")
w.set_position(Gtk.WindowPosition.CENTER)
w.set_resizable(False)
w.set_decorated(storage)
w.set_border_width(28)
w.connect("destroy",Gtk.main_quit)
box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
box.set_size_request(380,-1)
w.add(box)
def add(widget):
    box.pack_start(widget,False,False,0)
    return widget
def label(text,name=""):
    l=add(Gtk.Label(label=text,xalign=0))
    l.set_name(name)
    return l
def button(text,fn):
    b=add(Gtk.Button(label=text))
    b.connect("clicked",fn)
    return b
label("LFS   /   13.1     •     "+("WSL DESKTOP" if preview else "INSTALLED" if installed else "LIVE DESKTOP"),"badge")
ok=False
if storage:
    label("Storage","title")
    title=label("Home filesystem" if preview or installed else "Temporary live storage")
    free=label("","hint")
    bar=add(Gtk.ProgressBar())
    def update():
        total,used,avail=shutil.disk_usage("/home/live")
        free.set_text(f"{avail/2**30:.2f} GiB free of {total/2**30:.2f} GiB")
        bar.set_fraction(used/total)
        return True
    update()
    GLib.timeout_add_seconds(3,update)
    if preview:
        label("Windows drives at sign-in","badge")
        for row in Path("/run/windows-space").read_text().splitlines():
            drive,total,avail=row.split()
            label(f"{drive}:    {int(avail)/2**30:.1f} GiB free of {int(total)/2**30:.1f} GiB")
            add(Gtk.ProgressBar(fraction=1-int(avail)/int(total)))
        label("WSL shows its virtual limit. Actual space depends\non the drive holding the virtual disk.","hint")
    else:
        if not installed:label("This session uses RAM for changes.\nSave to persistent storage before shutdown.","hint")
        label("Attached drives","badge")
        disks=[]
        for device in sorted(Path("/sys/block").glob("*")):
            if not device.name.startswith(("sd","vd","nvme","mmcblk","hd","xvd")): continue
            try: size=int((device/"size").read_text())*512
            except (ValueError,OSError): continue
            if size: disks.append(f"{device.name}    {size/2**30:.1f} GiB capacity")
        for item in disks[:6] or ["No hard drive attached"]:
            label(item)
        for mount in Path("/proc/self/mounts").read_text().splitlines():
            dev,path=mount.split()[:2]
            if dev.startswith(("/dev/sd","/dev/vd","/dev/nvme","/dev/mmcblk")):
                try: space=shutil.disk_usage(path.replace(chr(92)+"040"," "))
                except OSError: continue
                label(f"{dev}    {space.free/2**30:.1f} GiB free","hint")
    button("Close",lambda *_: w.destroy())
else:
    label("Create a password" if setup else "Sign in","title")
    label("Account     live")
    if setup:
        label(("Your password will be saved." if installed else "This password lasts until shutdown.")+"\nUse at least 8 characters.","hint")
    def entry(text):
        field=add(Gtk.Entry(visibility=False,placeholder_text=text))
        field.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        field.set_max_length(128)
        return field
    password=entry("New password" if setup else "Password")
    if setup:
        confirm=entry("Confirm password")
        password.connect("activate",lambda *_:confirm.grab_focus())
    error=label("","error")
    def submit(*_):
        global ok
        secret=password.get_text()
        if setup:
            if len(secret)<8 or ":" in secret or "\n" in secret or "\r" in secret:
                error.set_text("Use 8 or more characters without colons.")
                return
            if secret!=confirm.get_text():
                error.set_text("Passwords do not match.")
                return
            print("live:"+secret,flush=True)
        else:
            import PAM
            def converse(auth,queries,data):
                return [(secret if kind==PAM.PAM_PROMPT_ECHO_OFF else "",0) for _,kind in queries]
            auth=PAM.pam()
            auth.start("login","live",converse)
            try:
                auth.authenticate()
                auth.acct_mgmt()
            except PAM.error:
                error.set_text("Sign-in failed. Try again.")
                password.set_text("")
                password.grab_focus()
                return
        ok=True
        w.destroy()
    (confirm if setup else password).connect("activate",submit)
    button("Create password" if setup else "Sign in",submit).set_name("primary")
    button("Close desktop" if preview else "Power off",lambda *_:w.destroy())
    password.grab_focus()
w.show_all()
if not storage: Path("/tmp/login-ready").touch()
Gtk.main()
sys.exit(0 if ok or storage else 2)
