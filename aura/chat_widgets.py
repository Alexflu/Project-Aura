"""Native chat navigation and explicit connection/call controls."""
import math
import tkinter as tk

BG, PANEL, TEXT, MUTED, ACCENT = '#151A29', '#20283B', '#F1EFFA', '#ADB5CC', '#BCA4FF'


def waveform(master, color='#416FD0', end=False):
    """An original waveform symbol, drawn for Aura's native call button."""
    icon=tk.PhotoImage(master=master,width=32,height=32)
    for y in range(32):
        for x in range(32):
            if (x-15.5)**2+(y-15.5)**2<=15**2:icon.put(color,to=(x,y,x+1,y+1))
    if end:
        icon.put('#FFFFFF',to=(11,11,21,21))
    else:
        for x,h in ((7,7),(11,15),(15,21),(19,12),(23,6)):
            lo=(32-h)//2;icon.put('#FFFFFF',to=(x,lo,x+2,lo+h))
    return icon


class CallButton(tk.Button):
    def __init__(self,parent,command):
        super().__init__(parent,command=command,text='Start call',compound='left',
            bg=PANEL,fg=TEXT,activebackground='#303E5B',activeforeground=TEXT,
            disabledforeground=MUTED,relief='flat',padx=10,pady=3,
            font=('Segoe UI',10,'bold'),cursor='hand2',highlightthickness=1,highlightbackground=PANEL,highlightcolor=ACCENT)
        self.icons={'start':waveform(self),'end':waveform(self,'#B84859',True),
                    'disabled':waveform(self,'#495267')}
        self.displayed=None

    def show_call(self,active,ready,pending=False,ending=False):
        key='end' if active else 'start' if ready and not pending else 'disabled'
        label='Ending call…' if ending else 'End call' if active else 'Starting call…' if pending else 'Start call'
        # Ending a starting or established call remains available immediately.
        state='normal' if not ending and (active or (ready and not pending)) else 'disabled'
        value=(key,label,state)
        if value!=self.displayed:
            self.configure(text=label,image=self.icons[key],state=state)
            self.displayed=value


class ConnectionButton(tk.Button):
    """Shows Aura's chat connection, rather than the PC's Wi-Fi signal."""
    def __init__(self,parent,command):
        super().__init__(parent,command=command,text='Connecting',compound='left',
            bg=BG,fg=MUTED,activebackground=PANEL,activeforeground=TEXT,
            relief='flat',padx=6,pady=4,font=('Segoe UI',9),cursor='hand2',
            highlightthickness=1,highlightbackground=BG,highlightcolor=ACCENT)
        self.icons={}
        self.displayed=None

    def show_connection(self,state,retry=False):
        color={'connected':'#66E3B2','connecting':'#EBC580','offline':'#F19B9B'}[state]
        if state not in self.icons:
            icon=tk.PhotoImage(master=self,width=24,height=24)
            for y in range(24):
                for x in range(24):
                    dx,dy=x-11.5,19-y;r=math.hypot(dx,dy)
                    angle=abs(math.atan2(dx,dy)) if dy>=0 else math.pi
                    if angle<=.83 and any(abs(r-radius)<1.0 for radius in (7,12,17)):
                        icon.put(color,to=(x,y,x+1,y+1))
                    if (x-11.5)**2+(y-19)**2<=2.4**2:icon.put(color,to=(x,y,x+1,y+1))
            self.icons[state]=icon
        label={'connected':'Chat connected','connecting':'Reconnecting…' if retry else 'Connecting…',
               'offline':'Retrying…' if retry else 'Offline'}[state]
        value=state,label
        if value!=self.displayed:
            self.configure(image=self.icons[state],text=label,state='disabled' if state=='connecting' else 'normal')
            self.displayed=value


class ScrollPage(tk.Frame):
    def __init__(self,parent):
        from tkinter import ttk
        super().__init__(parent,bg=BG)
        self.canvas=tk.Canvas(self,bg=BG,highlightthickness=0)
        bar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side='right',fill='y');self.canvas.pack(side='left',fill='both',expand=True)
        self.content=ttk.Frame(self.canvas,padding=16)
        item=self.canvas.create_window(0,0,window=self.content,anchor='nw')
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(item,width=e.width))
        self.content.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind_all('<MouseWheel>',self.wheel,add='+')

    def wheel(self,event):
        target=self.winfo_containing(event.x_root,event.y_root);widget=target
        while widget is not None:
            if widget is self:
                if target.winfo_class() not in ('TCombobox','TEntry','Text'):
                    self.canvas.yview_scroll(-int(event.delta/120),'units')
                    return 'break'
                return
            widget=getattr(widget,'master',None)


class PageNavigation(tk.Frame):
    """Large page buttons, a visible divider and selected-page treatment."""
    def __init__(self,parent):
        super().__init__(parent,bg='#101522',padx=14,pady=10)
        self.buttons=[]
        self.pages=[]

    def attach(self,notebook,pages):
        self.notebook=notebook;self.pages=list(pages)
        for i,(page,label) in enumerate(self.pages):
            if i:tk.Frame(self,bg='#566079',width=1).pack(side='left',fill='y',padx=12,pady=3)
            button=tk.Button(self,text=label,command=lambda p=page:self.notebook.select(p),
                bg=PANEL,fg=TEXT,activebackground='#35415B',activeforeground=TEXT,
                relief='flat',padx=20,pady=9,font=('Segoe UI',11,'bold'),cursor='hand2',
                highlightthickness=2,highlightbackground='#30394F',highlightcolor='#E2D6FF')
            button.pack(side='left')
            button.bind('<Left>',lambda event,index=i:self.move(index,-1))
            button.bind('<Right>',lambda event,index=i:self.move(index,1))
            self.buttons.append(button)
        notebook.bind('<<NotebookTabChanged>>',self.refresh,add='+')
        self.refresh()

    def move(self,index,step):
        selected=(index+step)%len(self.pages)
        self.notebook.select(self.pages[selected][0]);self.buttons[selected].focus_set()
        return 'break'

    def refresh(self,_event=None):
        selected=self.notebook.select()
        for (page,label),button in zip(self.pages,self.buttons):
            active=str(page)==selected
            button.configure(bg=ACCENT if active else PANEL,fg=BG if active else TEXT,
                highlightbackground=ACCENT if active else '#46516B',relief='sunken' if active else 'flat')
