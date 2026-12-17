#!/usr/bin/python3
import gi,sys,subprocess as sp,threading,json,urllib.request,datetime,re,os
gi.require_version('Gtk','3.0')
from gi.repository import Gtk as G,Gdk,GLib
mode=sys.argv[1]
w=G.Window(title=mode)
w.set_default_size(920 if mode=='Cedar' else 620,610)
w.set_position(G.WindowPosition.CENTER)
w.connect('destroy',G.main_quit)
css=G.CssProvider()
css.load_from_data(b"""
window, textview text {background:#faf8f3;color:#302d29}
label,entry,textview,button {font:11pt 'DejaVu Sans';color:#35312e}
#head {font: bold 21pt 'DejaVu Serif'}
#accent {color:#b45132;font-weight:bold}
#side {background:#edeae2;padding:14px}
button {background:#ece7df;border:none;padding:10px;border-radius:9px}
button:hover {background:#e2d6cb}
#action {background:#ad5033;color:white}
entry {background:white;border-radius:9px;padding:8px}
""")
G.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,600)
def box(horizontal=False):
 return G.Box(orientation=G.Orientation.HORIZONTAL if horizontal else G.Orientation.VERTICAL,spacing=10)
def put(parent,x,grow=False):
 parent.pack_start(x,grow,grow,0)
 return x
def label(p,s,n=''):
 x=put(p,G.Label(label=s,xalign=0)); x.set_name(n); x.set_line_wrap(True);return x
def btn(p,t,fn,main=False):
 x=put(p,G.Button(label=t));x.connect('clicked',lambda *_:fn())
 if main:x.set_name('action')
 return x
def confirm(t):
 d=G.MessageDialog(transient_for=w,modal=True,buttons=G.ButtonsType.OK_CANCEL,text=t)
 r=d.run();d.destroy();return r==G.ResponseType.OK
def bg(fn,done):
 def worker():
  try:r=fn()
  except Exception as e:r='Error — '+str(e)[:240]
  GLib.idle_add(done,r)
 threading.Thread(target=worker,daemon=True).start()
def run(*args):
 r=sp.run(args,text=True,capture_output=True)
 if r.returncode:raise RuntimeError((r.stderr or r.stdout)[-220:])
 return r.stdout
def combo(p,items):
 x=put(p,G.ComboBoxText())
 for t in items:x.append_text(t)
 x.set_active(0);return x
root=box(True);w.add(root)
if mode=='Cedar':
 side=put(root,box());side.set_name('side');side.set_size_request(185,-1)
 label(side,'✳  Cedar','head')
p=put(root,box(),True);p.set_border_width(22)
status=label(p,'','accent')
def report(s):status.set_text(s)
if mode=='Cedar':
 chats=[];current=[];busy=False
 def choose(c):
  global current
  if busy:return
  current=c
  transcript.get_buffer().set_text('\n\n'.join(('You' if m['role']=='user' else 'Cedar')+'\n'+m['content'] for m in c))
  transcript.scroll_to_iter(transcript.get_buffer().get_end_iter(),0,False,0,0)
  report('')
 def new():
  if busy:return
  c=[];chats.append(c);btn(side,'Chat '+str(len(chats)),lambda:choose(c));choose(c)
 btn(side,'＋  New chat',new,True)
 label(side,'THIS SESSION','accent')
 label(p,'What are you working on?','head')
 models=combo(p,['Free models · OpenRouter','Paid · Claude Sonnet 4.6'])
 row=put(p,box(True));key=put(row,G.Entry(visibility=False,placeholder_text='OpenRouter API key · held in memory'),True)
 btn(row,'Get key',lambda:sp.Popen(['chromium','https://openrouter.ai/keys']))
 label(p,'Sending shares this chat with OpenRouter and the selected provider.')
 scroll=put(p,G.ScrolledWindow(),True)
 transcript=G.TextView(editable=False,wrap_mode=G.WrapMode.WORD_CHAR,pixels_above_lines=4)
 scroll.add(transcript)
 row=put(p,box(True));msg=put(row,G.Entry(placeholder_text='Message Cedar…'),True)
 def send():
  global busy
  if busy or not msg.get_text().strip():return
  token=key.get_text().strip()
  if not token:return report('Enter an OpenRouter key for either option.')
  paid=models.get_active()==1
  if paid and not confirm('Send this chat to Claude Sonnet 4.6 using paid OpenRouter credits?'):return
  request=current+[dict(role='user',content=msg.get_text())]
  model='anthropic/claude-sonnet-4.6' if paid else 'openrouter/free'
  def fetch():
   req=urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',json.dumps(dict(model=model,messages=request,max_tokens=1024)).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+token})
   with urllib.request.urlopen(req,timeout=90) as f:return [json.load(f)['choices'][0]['message']['content']]
  def done(result):
   global busy
   busy=False;msg.set_sensitive(True)
   if isinstance(result,str):return report(result)
   current[:]=request+[dict(role='assistant',content=result[0])]
   msg.set_text('');choose(current);msg.grab_focus()
  busy=True;msg.set_sensitive(False);report('Thinking…');bg(fetch,done)
 btn(row,'Send ↑',send,True);msg.connect('activate',lambda *_:send());new()
elif mode=='Settings':
 label(p,'Display','head')
 outputs={}
 for line in run('xrandr','--query').splitlines():
  if ' connected' in line:out=line.split()[0];outputs[out]=[]
  elif ' disconnected' in line:out=None
  elif re.match(r'^ +[0-9]+x[0-9]+',line) and out:outputs[out].append(line.split()[0])
 modes=[o+' '+r for o,rs in outputs.items() for r in rs]
 select=combo(p,modes)
 def apply():
  if not select.get_active_text():return
  o,r=select.get_active_text().split()
  try:
   before=re.search(r'^'+re.escape(o)+r' connected (?:primary )?(\d+x\d+)',run('xrandr'),re.M)[1]
   run('xrandr','--output',o,'--mode',r)
   d=G.MessageDialog(transient_for=w,buttons=G.ButtonsType.YES_NO,text='Keep this resolution? Reverting in 15 seconds.')
   timer=GLib.timeout_add_seconds(15,lambda:d.response(G.ResponseType.NO))
   answer=d.run();d.destroy()
   if GLib.MainContext.default().find_source_by_id(timer):GLib.source_remove(timer)
   if answer!=G.ResponseType.YES:run('xrandr','--output',o,'--mode',before)
  except Exception as e:report(str(e))
 btn(p,'Apply resolution',apply,True)
 label(p,'Date and time','head')
 date=put(p,G.Entry(text=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
 label(p,'Local time · YYYY-MM-DD HH:MM:SS · turns off automatic sync')
 def clock():
  try:t=datetime.datetime.strptime(date.get_text(),'%Y-%m-%d %H:%M:%S')
  except ValueError:return report('Check the date and time format.')
  if confirm('Change the Linux system clock?'):bg(lambda:run('sudo','-n','/opt/desk/manage','clock',str(t)),report)
 btn(p,'Set time',clock)
 if os.path.isfile('/usr/lib/systemd/systemd-timesyncd'):btn(p,'Enable network time',lambda:bg(lambda:run('sudo','-n','/opt/desk/manage','sync'),report))
 btn(p,'Storage',lambda:sp.Popen(['python3','/opt/desk/panel.py','storage']))
else:
 label(p,'Software','head');label(p,'Debian applications · internet required for installation')
 def card(name,title,details):
  row=put(p,box(True));col=put(row,box(),True);label(col,title,'accent');label(col,details)
  def refresh():
   installed=sp.run(['dpkg-query','-W','-f=${Status}',name],capture_output=True).stdout.endswith(b' installed')
   b.set_label('Remove' if installed else 'Install');b.set_sensitive(True)
  def act():
   action=b.get_label().lower()
   if not confirm(action.capitalize()+' '+title+' and required dependencies?'):return
   b.set_sensitive(False);report('Working…')
   def finish(s):report(s);refresh()
   bg(lambda:run('sudo','-n','/opt/desk/manage',action,name),finish)
  b=btn(row,'',act);refresh()
 for item in [('galculator','Calculator','Scientific and everyday calculations'),('ristretto','Ristretto','Browse photos'),('xarchiver','Archive Manager','Open ZIP and tar files'),('evince','Document Viewer','Read PDF documents'),('vlc','VLC','Video and music'),('gimp','GIMP','Edit images')]:card(*item)
w.show_all();G.main()
