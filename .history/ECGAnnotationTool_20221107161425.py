from ast import Delete
from asyncore import read
from cProfile import label
from cgitb import text
import csv
from distutils import command
from email.mime import image
from tkinter.font import NORMAL
from turtle import bgcolor, right, width
from typing_extensions import IntVar
from unittest.mock import patch
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
from matplotlib.figure import Figure
from matplotlib.widgets import RectangleSelector
from matplotlib.patches import Rectangle
import matplotlib.image as mpimg

import matplotlib.animation as animation
from matplotlib.backend_bases import MouseButton
from matplotlib import style

import ecg_plot as ep
import plot_ecg_from_csv as ep_csv
from pathlib import Path

import json
import os
import wfdb

import numpy as np
import pandas as pd

from tkinter import TOP, PhotoImage, Variable, filedialog
import tkinter as tk
from tkinter import ttk

from PIL import ImageTk, Image

LARGE_FONT =('Verdana',12)
NORM_FONT = ('Verdana',8)
SMALL_FONT = ('Verdana',6)
style.use('ggplot')
annotation = {}
final_annotation = []
ecg_statement = {}
interval = {}
annotation_objects = []
mouse_enable = True
egecolor = ['blue','cyan','green','purple']
color_count = 0
filename = 'error'

class DrawBox:
    def __init__(self,ax,canvas):
        self.ax = ax
        self.canvas = canvas
        self.count = 0

    def connect(self):
        self.RS = RectangleSelector(
            self.ax, self.line_select_callback, drawtype='box', 
            button=[1],minspanx=5, minspany=5, spancoords='pixels', interactive=False)
        # self.keypress = self.canvas.mpl_connect('key_press_event', self.toggle_selector)
        self.mouseclick = self.canvas.mpl_connect('button_press_event', self.toggle_selector)

    def line_select_callback(self, eclick, erelease):
        global mouse_enable, egecolor,color_count
    
        if mouse_enable == True:
            'eclick and erelease are the press and release events'
            x1, y1 = eclick.xdata, eclick.ydata
            x2, y2 = erelease.xdata, erelease.ydata
            rect = Rectangle( 
                (min(x1,x2),min(y1,y2)), np.abs(x1-x2),
                np.abs(y1-y2),edgecolor = egecolor[color_count],linestyle='solid',facecolor='none',linewidth=3 )
            self.ax.add_patch(rect)

            interval['x'] = [x1,x2]
            interval['y'] = [y1,y2]

            annotation['{}'.format(self.ax.yaxis.get_label().get_text()[0:-3])] = (x1,x2)
            self.count +=1
            mouse_enable=False
        else:
            pass

    def toggle_selector(self,event):
        global mouse_enable
        if event.button is MouseButton.RIGHT:
            if(self.ax.in_axes(event)):
                key = '{}'.format(self.ax.yaxis.get_label().get_text()[0:-3])
                if len(self.ax.patches) !=0: 
                    self.ax.patches.pop()
                if key in annotation:
                    del annotation[key]
                mouse_enable = True
                self.canvas.draw()
                
    def vertical_annotation(self,interval):
        global egecolor,color_count
        y_range = self.ax.get_ylim()
        start = y_range[0]/2

        rect = Rectangle(
            (min(interval['x'][0],interval['x'][1]),start), 
            np.abs(interval['x'][1]-interval['x'][0]), 
            (np.abs(y_range[1]-y_range[0]))/2,
            edgecolor =  egecolor[color_count],linestyle='solid',facecolor='none',linewidth=3 )
        self.ax.add_patch(rect)
        self.canvas.draw()

    def clear_vertical_annotation(self):
        global mouse_enable
        if len(self.ax.patches) !=0:
            self.ax.patches.pop()

        key = '{}'.format(self.ax.yaxis.get_label().get_text()[0:-3])
        if key in annotation:
            del annotation[key]
        self.canvas.draw()
        mouse_enable = True

class ECGAnnotation(tk.Tk):

    def __init__(self, *args, **kwargs):

        tk.Tk.__init__(self, *args, **kwargs)
        tk.Tk.wm_title(self,'ECG Annotation Platform')

        #change the icon
        photo = tk.PhotoImage(file='logo.png')
        tk.Tk.wm_iconphoto(self,False,photo)

        #getting screen width and height of display
        width= tk.Tk.winfo_screenwidth(self)
        height= tk.Tk.winfo_screenheight(self)

        #setting tkinter window size
        tk.Tk.wm_geometry(self,"%dx%d" % (width, height))
        # print(width,height)
        
        container = tk.Frame(self)
        container.pack()

        frame1 = StartPage(self,container)
        frame1.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)

        frame2 = TextPage(self,container)
        frame2.pack(side=tk.RIGHT,expand=False)
        
    def show_frame(self,cont):
        frame = self.frames[cont]
        frame.tkraise()

class TextPage(tk.Frame):
    def __init__(self,parent,controller):
        tk.Frame.__init__(self,parent)
        
        frame = tk.Frame(self)
        frame.grid(row=0,columnspan=2,sticky=tk.NW,padx=10)
        
        self.vars = []
        self.vertical_annotation = []
        self.leads = ['I','II','III','AVR','AVL','AVF','V1','V2','V3','V4','V5','V6']
        for lead in self.leads:
            var = tk.IntVar()
            self.vars.append(var)
            if(self.leads.index(lead)<3):
                ttk.Checkbutton(frame, text=lead,variable=var).grid(column=0,row=self.leads.index(lead),sticky=tk.NSEW)
            if(self.leads.index(lead)>=3) and (self.leads.index(lead)<6):
                ttk.Checkbutton(frame, text=lead,variable=var).grid(column=1,row=self.leads.index(lead)-3,sticky=tk.NSEW)
            if(self.leads.index(lead)>=6) and (self.leads.index(lead)<9):
                ttk.Checkbutton(frame, text=lead,variable=var).grid(column=2,row=self.leads.index(lead)-6,sticky=tk.NSEW)
            if(self.leads.index(lead)>=9) and (self.leads.index(lead)<12):
                ttk.Checkbutton(frame, text=lead,variable=var).grid(column=3,row=self.leads.index(lead)-9,sticky=tk.NSEW)
            
        ann_button = ttk.Button(frame,text='Done',command = self.draw_on_selected_lead)
        ann_button.grid(row=4,column=0,columnspan=2,sticky=tk.NW,pady=5,padx=5)

        rmv_button = ttk.Button(frame,text='Remove',command = self.clear_vertical_annotation)
        rmv_button.grid(row=4,column=2,columnspan=2,sticky=tk.NW,pady=5,padx=5)

        label1 = ttk.Label(self,text='Feature',font=LARGE_FONT)
        label1.grid(column=0,row=1,padx=10,sticky=tk.NW)
         
        features = [
           'P Wave','Q Wave',  'R Wave','S Wave','T Wave','PR Interval', 
            'QRS Interval','ST Interval', 'ST Segment',
            'QT Interval', 'PQRST','Axis','Rate','Rhythm']
            
        self.variable = tk.StringVar(self)
        self.variable.set(features[0]) # default value

        ftres = ttk.OptionMenu(self, self.variable,features[0], *features)
        ftres.grid(column=0,row=2,padx=10,sticky=tk.NW)
   
        label2 = ttk.Label(self,text='Description',font=LARGE_FONT)
        label2.grid(column=0,row=3,columnspan=2,padx=10,sticky=tk.NW)
    
        self.text3 = tk.Text(self, height=5, width=30)
        self.text3.tag_configure('bold_italics', font=NORM_FONT)
        self.text3.tag_configure('big', font=NORM_FONT)
        self.text3.tag_configure('color', foreground='#476042', font=NORM_FONT)
        self.text3.tag_bind('follow', '<1>', lambda e, t=self.text3: t.insert(tk.END, "Not now, maybe later!"))
        self.text3.grid(column=0,row=4,columnspan=2,padx=10,sticky=tk.NW)
        
        self.label_text = tk.StringVar()
        self.label_text.set('')
        
        self.label3 = ttk.Label(self,textvariable=self.label_text,font=SMALL_FONT,width=30)
        self.label3.grid(column=0,row=5,columnspan=2,sticky=tk.NW,padx=10)
        
        button2 = ttk.Button(self,text='+Add',command=self.add_annotation)
        button2.grid(column=0,row=6,padx=10,pady=5,sticky=tk.NW)

        button3 = ttk.Button(self,text='clear',command=self.clear_label)
        button3.grid(column=1,row=6,pady=5,padx=10,sticky=tk.NW)

        label4 = ttk.Label(self,text='Diagnosis',font=LARGE_FONT)
        label4.grid(column=0,row=7,columnspan=2,padx=10,sticky=tk.NW)
        
        diagnosis = [
            'Anterior Myocardial Infarction',
            'Atrial Fibrillation',
            'Atrial Flutter',
            'First Degree AV Block',
            'Inferior Myocardial Infarction',
            'Lateral Myocardial Infarction',
            'Left Bundle Branch Block',
            'Left Ventricular High Voltage',
            'Left Ventricular Hypertrophy',
            'Normal Diagnosis',
            'Posterior Myocardial Infarction',
            'Premature Atrial Beats',
            'Premature Ventricular Complex',
            'Previous Myocardial Infraction',
            'Right Atrial Enlargement',
            'Right Bundle Branch Block',
            'Right Ventricular Hypertrophy',
            'Second-degree Antrioventricular Block',
            'Septal Hypertrophy',
            'Sinus Bradycardia',
            'Sinus Rhythm',
            'Sinus Tachycardia',
            'ST Segment Depression',
            'ST Segment Elevation',
            'Supra Ventricular Tachycardia',
            'T-wave Abnormalities',
            'Wolf-parkinson-white syndrome',
            'Other Myocardial Infarction',
            'Other Diagnosis']

        self.diag_variable = tk.StringVar(self)
        self.diag_variable.set(diagnosis[0]) # default value

        self.text4 = tk.Text(self, height=4, width=30)
        self.text4.tag_configure('bold_italics', font=NORM_FONT)
        self.text4.tag_configure('big', font=NORM_FONT)
        self.text4.tag_configure('color', foreground='#476042', font=NORM_FONT)
        self.text4.tag_bind('follow', '<1>', lambda e, t=self.text4: t.insert(tk.END, "Not now, maybe later!"))
        self.text4.grid(column=0,row=9,columnspan=2,padx=10,sticky=tk.NW)
        self.text4.grid_remove()

        diag = ttk.OptionMenu(self, self.diag_variable,diagnosis[0], *diagnosis,command=self.show_other_text)
        diag.grid(column=0,row=8,columnspan=3,padx=10,sticky=tk.NW)
        
        button4 = ttk.Button(self, text='Save',command=self.save_annotation)
        button4.grid(column=0,row=10,pady=5,padx=10,sticky=tk.NW)

        self.search_entry = ttk.Entry(self, width=10)
        self.search_entry.grid(column=0,row=11, padx=10,ipadx=5,ipady=5, pady=5, sticky=tk.NW)

        search_btn = ttk.Button(self, text="search", command=self.search)
        search_btn.grid(row=11, column=1, pady=5,sticky=tk.NW)

        delete_btn = ttk.Button(self, text="Delete", command=self.delete_annotation)
        delete_btn.grid(row=12, column=0, padx=10, pady=5,sticky=tk.NW)

    def delete_annotation(self):
        confirmation = tk.messagebox.askquestion('confirm','Are you sure?')
        query = self.search_entry.get()
        file_dir = os.getcwd()
        annotatin_dir = os.path.join(file_dir,'annotation')
        path = os.path.join(annotatin_dir,query+'.png')
    
        csv_path = os.path.join(annotatin_dir,'annotation_database.csv')
        if confirmation=='yes':
            data = pd.read_csv(csv_path)
            data = data[data.filename != query]
            data.to_csv(csv_path,index=False)
            os.remove(path)
        
    def search(self):
        query = self.search_entry.get()
        popup = tk.Toplevel(self)

        size =  '1000x400'
        
        popup.geometry(size)
        # popup.resizable(0, 0)
        
        popup.wm_title("Annotation Search Result")
        TableMargin = tk.Frame(popup, width=500)
        TableMargin.pack()
        
        scrollbarx = ttk.Scrollbar(TableMargin, orient=tk.HORIZONTAL)
        scrollbary = ttk.Scrollbar(TableMargin, orient=tk.VERTICAL)

        tree = ttk.Treeview(
            TableMargin, 
            columns=('index','filename', 'lead','vertical_annotation','feature',
                'description', 'diagnosis','conclusion'), 
            height=400, selectmode="extended", 
            yscrollcommand=scrollbary.set, 
            xscrollcommand=scrollbarx.set)
        scrollbary.config(command=tree.yview)
        scrollbary.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbarx.config(command=tree.xview)
        scrollbarx.pack(side=tk.BOTTOM, fill=tk.X)
        tree.heading('index', text="index", anchor=tk.W)
        tree.heading('filename', text="filename", anchor=tk.W)
        tree.heading('lead', text="lead", anchor=tk.W)
        tree.heading('vertical_annotation', text="v_ann", anchor=tk.W)
        # tree.heading('x1', text="x1", anchor=tk.W)
        # tree.heading('x2', text="x2", anchor=tk.W)
        tree.heading('feature', text="feature", anchor=tk.W)
        tree.heading('description', text="description", anchor=tk.W)
        tree.heading('diagnosis', text="diagnosis", anchor=tk.W)
        tree.heading('conclusion', text="conclusion", anchor=tk.W)
        tree.column('#0', stretch=tk.NO, minwidth=0, width=0)
        tree.column('#1', stretch=tk.NO, minwidth=0, width=30)
        tree.column('#2', stretch=tk.NO, minwidth=0, width=100)
        tree.column('#3', stretch=tk.NO, minwidth=0, width=60)
        tree.column('#4', stretch=tk.NO, minwidth=0, width=100)
        tree.column('#5', stretch=tk.NO, minwidth=0, width=100)
        tree.column('#6', stretch=tk.NO, minwidth=0, width=200)
        tree.column('#7', stretch=tk.NO, minwidth=0, width=200)
        tree.column('#8', stretch=tk.NO, minwidth=0, width=200)
        tree.pack()
        file_dir = os.getcwd()
        annotatin_dir = os.path.join(file_dir,'annotation')

        with open(os.path.join(annotatin_dir,'annotation_database.csv')) as f:
            reader = csv.DictReader(f, delimiter=',')
            for i,row in enumerate(reader):
                index = i
                filename = row['filename']
                lead = row['lead']
                vertical_annotation = row['vertical_annotation']
                # x1 = row['x1']
                # x2 = row['x2']
                feature = row['feature']
                description = row['description']
                diagnosis = row['diagnosis']
                if row['conclusion'] is None:
                    conclusion = ''
                else: 
                    conclusion = row['conclusion']
                tree.insert("", 0, values=(index,filename, lead,vertical_annotation,feature,description,diagnosis,conclusion))
        selections = []
        for child in tree.get_children():
            if query in tree.item(child)['values']:   # compare strings in  lower cases.
                selections.append(child)
        if query:
            self.clear_fig_draw_image(query)
        tree.selection_set(selections)

    def clear_fig_draw_image(self,filename):
        global g_fig
        g_fig.clear()
        ax = g_fig.add_subplot()
        file_dir = os.getcwd()
        annotatin_dir = os.path.join(file_dir,'annotation')
        path = os.path.join(annotatin_dir,filename+'.png')

        arr_lena = mpimg.imread(path)
        imagebox = OffsetImage(arr_lena, zoom=1)
        ab = AnnotationBbox(imagebox, (0.5, 0.5))
        ax.add_artist(ab)
        g_canvas.draw()
            
    def show_other_text(self,*args):
        _grid_info = self.text4.grid_info()
        if(self.diag_variable.get()=='Other Diagnosis'):
            self.text4.grid(_grid_info)
        else:
            self.text4.grid_remove()
    def clear_vertical_annotation(self):
        global mouse_enable
        for var in self.vars:
            if var.get() == 1:
                annotation_objects[self.vars.index(var)].clear_vertical_annotation()
                if self.vertical_annotation.count(self.leads[self.vars.index(var)]) > 0:
                    self.vertical_annotation.remove(self.leads[self.vars.index(var)])
        mouse_enable = True    
    def draw_on_selected_lead(self):
        self.vertical_annotation.clear()
        for var in self.vars:
            if var.get() == 1:
                annotation_objects[self.vars.index(var)].vertical_annotation(interval)
                self.vertical_annotation.append(self.leads[self.vars.index(var)])
        
    def clear_label(self):
        global final_annotation, ecg_statement
        if bool(ecg_statement):
            ecg_statement.popitem()
            final_annotation.pop()
            txt = ''
            for key in ecg_statement:
                txt+=('{}:{}\n'.format(key,ecg_statement[key]))

            self.label_text.set(str(txt))
        else:
            self.label_text.set(str(''))

    def add_annotation(self):
        global mouse_enable,final_annotation,ecg_statement
        if bool(annotation) and self.text3.get("1.0","end-1c") != '':
            ecg_statement['{}'.format(self.variable.get())] = self.text3.get("1.0","end-1c")

            txt = ''
            for key in ecg_statement:
                txt+=('{}:{}\n'.format(key,ecg_statement[key]))
           
            lead = list(annotation.keys())[-1]
            ann = annotation[lead]

            final_annotation.append([filename,lead," ".join(map(str,self.vertical_annotation)),ann[0],ann[1],self.variable.get(),self.text3.get("1.0","end-1c")])
            self.label_text.set(str(txt))
            self.text3.delete('1.0','end')
            self.vertical_annotation.clear()

            for var in self.vars:
                var.set(0)
            mouse_enable = True

    def clear_up_things(self):
        txt = ''
        self.label_text.set(str(txt))
        final_annotation.clear()
        ecg_statement.clear()
        self.vertical_annotation.clear()

    def save_annotation(self):
        global color_count,ecg_statement
        confirmation = tk.messagebox.askquestion('confirm','Are you sure?')

        header = ['filename','lead','vertical_annotation','x1','x2','feature','description','diagnosis','conclusion']
        for ann in final_annotation:
            ann.append(self.diag_variable.get())
            if(self.diag_variable.get()=='Other Diagnosis'):
                ann.append(self.text4.get("1.0","end-1c"))    
            
        file_dir = os.getcwd()
        annotatin_dir = os.path.join(file_dir,'annotation')
        print(os.path.isdir(annotatin_dir))
        if not os.path.isdir(annotatin_dir):
            os.mkdir(annotatin_dir)
        path_to_file = os.path.join(annotatin_dir,'annotation_database.csv')

        if confirmation == 'yes':
            if os.path.exists(path_to_file):
                g_fig.savefig(os.path.join(annotatin_dir,filename+'.png'))  # save the figure to file
                with open(path_to_file,'a') as f:
                    writer = csv.writer(f)
                    writer.writerows(final_annotation)
                self.clear_up_things()
                if color_count<4:
                    color_count +=1
                else:
                    color_count = 0
            else:
                g_fig.savefig(os.path.join(annotatin_dir,filename+'.png'))  # save the figure to file
                with open(path_to_file,'w') as f:
                    writer = csv.writer(f)
                    writer.writerow(header)
                    writer.writerows(final_annotation)
                self.clear_up_things()
                if color_count<4:
                    color_count +=1
                else:
                    color_count = 0
                    
class StartPage(tk.Frame):
    def __init__(self,parent,controller):
        tk.Frame.__init__(self,parent)
        frame1 = tk.Frame(self)#,bg='#12ADB3')
        frame1.pack(side=tk.TOP,fill=tk.X)

        button1 = tk.Button(frame1,text='Open ECG Signal',command=self.load_file)
        button1.pack(side=tk.RIGHT,padx=10)
        button1.configure(bg='#12ADB3')

        # label1 = ttk.Label(frame1,text='Open ECG Signal')
        # label1.pack(side=tk.RIGHT)
        
        label2 = ttk.Label(frame1,text='Ethiopian Artificial Intelligence Institute')
        label2.pack(side=tk.LEFT, padx=40)

        self.label_text = tk.StringVar()
        self.label_text.set('')

        label3 = ttk.Label(frame1,textvariable=self.label_text,text='')
        label3.pack(side=tk.LEFT, padx=5)

        width= tk.Tk.winfo_screenwidth(self)
        height= tk.Tk.winfo_screenheight(self)
               
        self.fig,self.axes = ep.create_figure(12,figsize=(int(width*0.015),int(height*0.10)))
        self.fig.subplots_adjust(hspace=0.015, wspace=0,left=0.025,right=1,bottom=0.02,top=0.995)

        global g_fig,g_canvas
        g_fig = self.fig

        self.canvas = FigureCanvasTkAgg(self.fig,self)
        g_canvas = self.canvas

        # NavigationToolbar2Tk.toolitems = [t for t in NavigationToolbar2Tk.toolitems if t[0] not in ('Save','Subplots')]

        self.toolbar = NavigationToolbar2Tk(self.canvas,self)
        self.toolbar.update()

        # b = ttk.Button(self.toolbar,text='next',command=self.next_figure)
        # b.pack(side=tk.LEFT)
 
        self.canvas.get_tk_widget().pack(fill=tk.BOTH,expand=True)
        self.canvas._tkcanvas.pack()

    def next_figure(event):
        print('none')


    def load_file(self):
        file = filedialog.askopenfilename(filetypes=(("dat or csv files",["*.dat","*.csv"]),("All files","*.*")))

        if  len(file) == 0:
            return
        else:
            global filename,final_annotation,mouse_enable
            filename = Path(file).stem

            path = os.getcwd()
            file_dir = os.path.join(path,'RequiredFile/select_ecg.csv')
            df = pd.read_csv(file_dir)

            for f in range(df.shape[0]):
                if df.iloc[f]['filename_lr'][-8:] == filename: 
                    self.label_text.set(str(filename)+':'+str(df.iloc[f]['diagnostic']))
                    break

            self.fig.clear()
            self.axes = ep.create_axes(12,self.fig)
            self.fig.subplots_adjust(hspace=0.01, wspace=0,left=0.025,right=1,bottom=0.02,top=0.995)

            if(os.path.splitext(file)[-1]=='.dat'):
                record = wfdb.rdrecord(file[0:-4])
                (signal, fs, ylabel, record_name, sig_units) = ep.get_wfdb_plot_items(record=record, plot_sym=False)
            
                ep.plot_items(signal=signal, fs=fs, time_units='seconds', ylabel=ylabel, title='', 
                            sig_units=sig_units, ecg_grids='all', return_fig=False,fig=self.fig,axes=self.axes)

            if(os.path.splitext(file)[-1]=='.csv'):
                record = pd.read_csv(file)
                record = record.to_numpy()

                (signal, fs, ylabel, record_name, sig_units) = ep_csv.get_wfdb_plot_items(
                record=record,fs=500,   record_name= 'ecg',
                sig_name=['I','II','III','AVR','AVL','AVF','V1','V2','V3','V4','V5','V6'],
                    units=['mv', 'mv', 'mv', 'mv', 'mv', 'mv',
                           'mv', 'mv', 'mv', 'mv', 'mv', 'mv'])
                    # units=['uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv', 'uv'])

                self.fig,self.axes = ep_csv.plot_items(signal=signal, fs=100, 
                        time_units='seconds', ylabel=ylabel, title='', 
                        sig_units=sig_units, ecg_grids='all',return_fig_axes=True,fig=self.fig,axes=self.axes)

            annotation_objects.clear()
            final_annotation.clear()
            ecg_statement.clear()
            interval.clear()
            mouse_enable = True
            global color_count
            color_count = 0
            for a in range(12):
                dr = DrawBox(self.axes[a],self.canvas)
                dr.connect()
                annotation_objects.append(dr)
                
            self.canvas.draw()
            annotation.clear()



app = ECGAnnotation()
app.mainloop()
