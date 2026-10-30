"""
╔═══════════════════════════════╗
║      PROJET OSI 1e FENETRE    ║
╚═══════════════════════════════╝
"""

from tkinter import *
from tkinter import messagebox
import os 
import socket
import _server_dualwar as serv

f = Tk()

#Initialisation
f.title("Aluminium Sucré")
f.config(background="#9AA0AB")#9aa0ab
f.geometry("540x360")
f.minsize(400,360)

#Fct
def quitter(): #Pour quitter proprement 
    f.destroy()

def Choix():
    if opt.get() == "Hote":
        IpA = GetId()
        lb1.configure(text=("L'adresse IP de l'hôte est : ",IpA))
        lbtxt1.destroy()
        Client.config(state="disabled")
        sb.config(state="normal")
    if opt.get() == "Client":
        Centry.config(state="normal")
        Hote.config(state="disabled")
        eb.config(state="normal")
        lbtxt1.config(text="Entrez l'adresse IP de l'hôte")
        lbtxt1.place(x=120,y=180)
    

    
def GetId(): #Permet d'obteir l'IP en tant qu'hôte facilement
    localHostname = socket.gethostname()
    ipAdresses = socket.gethostbyname_ex(localHostname)
    Ipstr = str(ipAdresses[2])
    return Ipstr

def PseudoEntry(): #Pseudo à utiliser pour le jeu
    Pentry.config(state="disabled")
    eb2.config(state="disabled")
    Hote.config(state="normal")
    Client.config(state="normal")
    Pseudo = PourPseudo.get()
    return True

        
def ClientEntry(): #Là où le client doit entrer l'adresse de l'hôte
    Centry.config(state="disabled")
    Hote.config(state="disabled")
    Client.config(state="disabled")
    sb.config(state="normal")
    ip = PourHote.get()
    print(PourHote.get())
    print(ip)
    return True

def Start():
    if opt.get() == "Hote":
        serv._main()
    if opt.get() == "Client":
        os.system("game.py")
        sb.config(state="disabled")
    pass


#Variables
opt = StringVar()
PourHote= StringVar()
PourPseudo = StringVar()
Pseudo = "A" # A utiliser par le client 
ip = "127.0.0.12" #A utiliser par le client pour trouver le bon hote


#Label
lb1 = Label(f, text = "Votre adresse IP est : ")
lb1.place(x=120,y=123)
lbtxt1 = Label(f,text = "Vous êtes ?")
lbtxt1.place(x=40, y=80)


#Button
qb = Button(f,text="Quitter", font="Courier" ,command=quitter)
qb.place(x=1,y=1)
sb = Button(f,text="Commencer", font="Courier", command=Start, state="disabled")
sb.place(x=220,y=300)
eb = Button(f,text="Envoyer", font=("Courier",12), command=ClientEntry,state="disabled")
eb. place(x=310,y=205)
eb2 = Button(f,text="Envoyer", font=("Courier",12), command=PseudoEntry,state="normal")
eb2. place(x=380,y=80)


#Entry
Centry = Entry(f,textvariable=PourHote,font=("Arial",12), state="disabled")
Centry.place(x=120,y=210)
Pentry = Entry(f, textvariable=Pseudo ,font=("Arial",12), state="normal")
Pentry.place(x=180,y=80)


#Radiobutton
Hote = Radiobutton(f, text="Hôte", variable=opt, value="Hote", indicatoron=False , command=Choix, state="disabled")
Hote.place(x=40,y=120)
Client = Radiobutton(f, text="Client", variable=opt, indicatoron=False, value="Client", command=Choix,state="disabled")
Client.place(x=40,y=210)


# f.after_idle(Choix)
f.mainloop()











