#!/usr/bin/python3 -I
import subprocess as sp,os,json,time,re,threading,tempfile
from pathlib import Path
os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',LC_ALL='C')
media=Path('/media/installer')
image=media/'live/desktop.sfs'
def cmd(*a):
    p=sp.run(a,capture_output=True,text=True)
    if p.returncode: raise RuntimeError(a[0]+' failed. '+(p.stderr or p.stdout)[-400:])
    return p.stdout.strip()
def disks():
    if not image.is_file() or not os.path.ismount(media) or Path('/etc/desktop-installed').exists():return {}
    src=cmd('findmnt','-nro','SOURCE','-M',str(media))
    if not src.startswith('/dev/'):return {}
    blocked=cmd('lsblk','-snrpo','NAME',src).split()
    found={}
    for d in json.loads(cmd('lsblk','-bJpo','NAME,TYPE,SIZE,MODEL,SERIAL,RO,MOUNTPOINTS,FSTYPE'))['blockdevices']:
        path=d['name']
        if path in blocked or d['type']!='disk' or d['ro'] or d['size']<9*2**30:continue
        if not re.fullmatch('/dev/(sd[a-z]+|vd[a-z]+|nvme[0-9]+n[0-9]+)',path):continue
        parts=d.get('children',[])
        if any(d['mountpoints'] or []):continue
        if any(any(x['mountpoints'] or []) or x.get('children') or x['type']!='part' for x in parts):continue
        seq=Path('/sys/class/block',Path(path).name,'diskseq').read_text().strip()
        d['identity']=Path('/sys/class/block',Path(path).name).stat().st_ino
        found[path]=(seq,d)
    return found
def install(path,snapshot,amount,notify):
    def check():
        if disks().get(path)!=snapshot:raise RuntimeError('Disk changed or is in use. Refresh the list.')
    check()
    maximum=snapshot[1]['size']//2**20-516
    if not 8192<=amount<=maximum:raise ValueError('Invalid root size')
    notify('Checking installation files…')
    cmd('unsquashfs','-s',str(image))
    check()
    notify('Creating GPT partitions…')
    cmd('parted','-s',path,'mklabel','gpt','mkpart','BIOS','1MiB','3MiB','set','1','bios_grub','on','mkpart','EFI','fat32','3MiB','515MiB','set','2','esp','on','mkpart','System','ext4','515MiB',str(amount+515)+'MiB')
    cmd('partprobe',path)
    cmd('udevadm','settle')
    prefix=path+('p' if path[-1].isdigit() else '')
    esp,root=prefix+'2',prefix+'3'
    expected={prefix+'1':2*2**20,esp:512*2**20,root:amount*2**20}
    for _ in range(15):
        current=disks().get(path)
        if not current or any(current[1][k]!=snapshot[1][k] for k in ('identity','model','serial','size')):raise RuntimeError('Disk identity or mount state changed')
        if {v['name']:v['size'] for v in current[1].get('children',[])}==expected:break
        time.sleep(.4)
    else:raise RuntimeError('Partition sizes or device paths did not match the requested layout.')
    notify('Formatting EFI and Linux partitions…')
    cmd('mkfs.fat','-F','32',esp)
    cmd('mkfs.ext4','-q','-L','Desktop',root)
    uuid=cmd('blkid','-s','UUID','-o','value',root)
    if not uuid:raise RuntimeError('Missing filesystem UUID')
    target=Path(tempfile.mkdtemp(dir='/mnt'))
    cmd('mount',root,str(target))
    try:
        notify('Installing the operating system…')
        cmd('unsquashfs','-no-progress','-processors','2','-d',str(target),str(image))
        boot=target/'boot'
        (boot/'grub').mkdir(parents=True,exist_ok=True)
        (boot/'efi').mkdir(exist_ok=True)
        for f in ['vmlinuz','initrd.gz']:cmd('cp',str(media/'boot'/f),str(boot/f))
        notify('Installing GRUB for BIOS and UEFI…')
        cmd('grub-install','--target=i386-pc','--boot-directory='+str(boot),path)
        cmd('mount',esp,str(boot/'efi'))
        try:
            cmd('grub-install','--target=x86_64-efi','--no-nvram','--removable','--efi-directory='+str(boot/'efi'),'--boot-directory='+str(boot))
        finally:cmd('umount',str(boot/'efi'))
        cfg=boot/'grub/grub.cfg'
        cfg.write_text(f"""set timeout=2
menuentry "Desktop Preview 5" {{
 search --no-floppy --fs-uuid --set=root {uuid}
 linux /boot/vmlinuz rdinit=/init desktop_root={uuid} quiet
 initrd /boot/initrd.gz
}}
""")
        cmd('grub-script-check',str(cfg))
        os.sync()
    finally:
        cmd('umount',str(target))
        target.rmdir()
if __name__=='__main__':
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk as G,GLib
    w=G.Window(title='Install Desktop Preview 5')
    w.set_default_size(640,480);w.set_border_width(26)
    box=G.Box(orientation=G.Orientation.VERTICAL,spacing=12);w.add(box)
    def add(x):box.pack_start(x,False,False,0);return x
    def line(t):
        l=add(G.Label(label=t,xalign=0));l.set_line_wrap(True);l.set_max_width_chars(72);return l
    line('').set_markup('<span size="xx-large"><b>Install to a dedicated disk</b></span>')
    line('All files and partitions on the chosen disk will be erased. Back up your files first. Mounted disks and the installer medium are excluded.')
    choice=add(G.ComboBoxText());refresh=add(G.Button(label='Refresh disks'))
    details=line('');line('Linux partition size in MiB • minimum 8192')
    size=add(G.SpinButton.new_with_range(8192,8193,1))
    plan=line('');warning=line('');entry=add(G.Entry())
    button=add(G.Button(label='Erase disk and install'));status=line('')
    busy=False
    def update(*_):
        p=choice.get_active_id()
        button.set_sensitive(bool(p and entry.get_text()=='ERASE '+p and not busy))
        if p:plan.set_text('GPT  •  BIOS 2 MiB  •  EFI 512 MiB  •  Linux %.1f GiB  •  Unallocated %.1f GiB'%(size.get_value()/1024,(size.get_adjustment().get_upper()-size.get_value())/1024))
    def changed(*_):
        p=choice.get_active_id();entry.set_text('');update()
        if not p:return
        d=items[p][1];limit=d['size']//2**20-516
        size.set_range(8192,limit);size.set_value(limit)
        details.set_text('Existing partitions\n'+('\n'.join('%s   %.1f GiB   %s'%(v['name'],v['size']/2**30,v['fstype'] or '') for v in d.get('children',[])) or 'None detected'))
        warning.set_text('To confirm permanent deletion, type ERASE '+p);update()
    def reload(*_):
        global items
        items=disks();choice.remove_all();details.set_text('');plan.set_text('');warning.set_text('');entry.set_text('')
        for p,(_,d) in items.items():choice.append(p,f"{p}   {d['size']/2**30:.1f} GiB   {d['model'] or ''}   {d['serial'] or ''}")
        status.set_text('Select a disk to review the proposed layout.' if items else 'No eligible unmounted disk found. Minimum capacity is 9 GiB.');update()
    def start(*_):
        global busy
        p=choice.get_active_id()
        if not p or entry.get_text()!='ERASE '+p:return
        busy=True;amount=size.get_value_as_int();box.set_sensitive(False)
        def finish(msg):
            global busy
            busy=False;status.set_text(msg);status.set_sensitive(True)
        def worker():
            try:
                install(p,items[p],amount,lambda s:GLib.idle_add(status.set_text,s))
                msg='Installation complete. Shut down, remove the installer and boot the disk. Create a new password on first boot.'
            except Exception as e:msg='Installation stopped. '+str(e)
            GLib.idle_add(finish,msg)
        threading.Thread(target=worker).start()
    refresh.connect('clicked',reload);button.connect('clicked',start)
    choice.connect('changed',changed);entry.connect('changed',update);size.connect('value-changed',update)
    w.connect('delete-event',lambda *_:busy);w.connect('destroy',G.main_quit)
    reload();w.show_all();G.main()
