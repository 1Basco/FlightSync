import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from layouts import SIZES, MODES, geometry
from motor import run, EXT


def window():
    root=tk.Tk()
    root.title("VooSync  •  DaVinci Resolve")
    root.geometry("716x680")
    root.minsize(655,635)
    style=ttk.Style()
    style.configure("TButton",padding=7,font=("Segoe UI",10))
    style.configure("TLabel",font=("Segoe UI",10))
    frame=ttk.Frame(root,padding=24)
    frame.pack(fill="both",expand=True)
    frame.columnconfigure(0,weight=1)
    ttk.Label(frame,text="VooSync",font=("Segoe UI Semibold",23)).grid(sticky="w")
    ttk.Label(frame,text="Sincronize os voos e abra as duas câmeras no DaVinci Resolve.").grid(sticky="w",pady=(0,18))
    selections=[[],[]]
    buttons=[]
    paths=[tk.StringVar(value="Nenhum vídeo selecionado") for _ in selections]
    destination=tk.StringVar(value=str(Path.home()))
    status=tk.StringVar(value="Os vídeos ficam no computador. Só os projetos e o resumo serão salvos.")
    events=queue.Queue()
    result=[None]

    def select(i,folder):
        if folder:
            path=filedialog.askdirectory()
            if not path:
                return
            files=[p for p in Path(path).iterdir() if p.suffix.lower() in EXT and p.is_file()]
        else:
            files=list(map(Path,filedialog.askopenfilenames(filetypes=[("Vídeos"," ".join("*"+s for s in sorted(EXT)))])))
            if not files:
                return
        selections[i]=files
        paths[i].set(f"{len(files)} vídeos  •  {files[0].parent.name}" if files else "Pasta sem vídeos")
        start.configure(state="normal" if all(selections) else "disabled")

    for i,title in enumerate(("1   Câmera do drone","2   Segunda câmera")):
        row=ttk.Frame(frame)
        row.grid(sticky="ew",pady=8)
        row.columnconfigure(0,weight=1)
        ttk.Label(row,text=title,font=("Segoe UI Semibold",12)).grid(row=0,column=0,sticky="w")
        ttk.Label(row,textvariable=paths[i],width=36).grid(row=1,column=0,sticky="w")
        for k,label in enumerate(("Vídeos…","Pasta…")):
            button=ttk.Button(row,text=label,command=lambda i=i,k=k:select(i,k))
            button.grid(row=0,column=k+1,rowspan=2,padx=3)
            buttons.append(button)

    def output():
        path=filedialog.askdirectory()
        if path:
            destination.set(path)

    panel=ttk.LabelFrame(frame,text=" 3   Projeto ",padding=10)
    panel.grid(sticky="ew",pady=6)
    camera=tk.StringVar(value="DVR")
    mode=tk.StringVar(value="PiP")
    ratio=tk.StringVar(value="1:1")
    menus=[]
    for i,(title,var,values) in enumerate([
            ("Segunda câmera",camera,("DVR","Stickcam")),
            ("Layout",mode,(*MODES,"Todos")),("Formato",ratio,tuple(SIZES))]):
        ttk.Label(panel,text=title).grid(row=i,column=0,sticky="w",padx=8)
        box=ttk.Combobox(panel,textvariable=var,state="readonly",values=values,width=19)
        box.grid(row=i,column=1,pady=5,padx=8)
        menus.append(box)
    canvas=tk.Canvas(panel,width=205,height=112,bg="#162534",highlightthickness=0)
    canvas.grid(row=0,column=2,rowspan=3,padx=16)
    def preview(*args):
        canvas.delete("all")
        w,h=SIZES[ratio.get()]
        factor=min(192/w,104/h)
        w,h=w*factor,h*factor
        cx,cy=102,56
        canvas.create_rectangle(cx-w/2,cy-h/2,cx+w/2,cy+h/2,fill="black",outline="")
        if mode.get() in ("Todos","Só sincronizar"):
            text="4 layouts" if mode.get()=="Todos" else "2 faixas"
            canvas.create_text(cx,cy,text=text,fill="white",font=("Segoe UI",8))
            return
        for lane,aspect,color in [(1,4/3,"#4686B0"),(2,16/9,"#F4B95D")]:
            x,y,scale=geometry(mode.get(),ratio.get(),lane,dict(width=aspect,height=1))
            x,y=cx+x*h/100,cy-y*h/100
            a=min(w,h*aspect)*scale/2
            b=a/aspect
            canvas.create_rectangle(max(cx-w/2,x-a),max(cy-h/2,y-b),min(cx+w/2,x+a),min(cy+h/2,y+b),fill=color,outline="")
            if a>20 and b>7:
                canvas.create_text(x,y,text="Action" if lane==1 else camera.get(),fill="white" if lane==1 else "black",font=("Segoe UI",7))
    for var in (mode,ratio,camera):
        var.trace_add("write",preview)
    preview()
    row=ttk.Frame(frame)
    row.grid(sticky="ew",pady=10)
    ttk.Label(row,text="4   Salvar em",font=("Segoe UI Semibold",12)).pack(anchor="w")
    button=ttk.Button(row,text="Alterar…",command=output)
    button.pack(side="right")
    buttons.append(button)
    ttk.Entry(row,textvariable=destination,state="readonly").pack(side="left",fill="x",expand=True,padx=(0,8))
    bar=ttk.Progressbar(frame,mode="indeterminate")
    bar.grid(sticky="ew",pady=12)
    ttk.Label(frame,textvariable=status,wraplength=600).grid(sticky="w")
    controls=ttk.Frame(frame)
    controls.grid(sticky="ew",pady=14)

    def poll():
        while not events.empty():
            kind,value=events.get()
            if kind=="progress":
                status.set(value)
                continue
            bar.stop()
            for menu in menus:
                menu.configure(state="readonly")
            for b in buttons:
                b.configure(state="normal")
            if kind=="error":
                status.set("Não foi possível concluir a análise.")
                messagebox.showerror("VooSync",value)
            else:
                result[0],n,left=value
                status.set(f"{n} voo(s) • {left} arquivo(s) sem par. Importe o arquivo .fcpxml no Resolve.")
                show.configure(state="normal")
                os.startfile(result[0])
            return
        root.after(150,poll)

    def launch():
        for b in buttons+[show]:
            b.configure(state="disabled")
        bar.start()
        status.set("Preparando análise…")
        dest=destination.get()
        options = (mode.get(),ratio.get(),camera.get())
        for menu in menus:
            menu.configure(state="disabled")
        def work():
            try:
                events.put(("done",run(*selections,dest,lambda text: events.put(("progress",text)),*options)))
            except Exception as e:
                events.put(("error",str(e)))
        threading.Thread(target=work,daemon=True).start()
        poll()

    start=ttk.Button(controls,text="Criar projetos",command=launch,state="disabled")
    start.pack(side="left")
    buttons.append(start)
    show=ttk.Button(controls,text="Abrir resultado",command=lambda:os.startfile(result[0]),state="disabled")
    show.pack(side="left",padx=10)
    root.update_idletasks()
    root.minsize(max(655,root.winfo_reqwidth()),max(635,root.winfo_reqheight()+25))
    return root


if __name__=="__main__":
    gui=window()
    if "--check" in sys.argv:
        gui.withdraw()
        gui.update()
        gui.destroy()
    else:
        gui.mainloop()
