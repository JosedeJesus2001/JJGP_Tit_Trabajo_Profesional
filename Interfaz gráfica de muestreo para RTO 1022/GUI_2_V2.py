import os #Manejar directorios
import pandas as pd #Manejar archivos csv
import numpy as np #Manejar arreglos de manera eficiente
import matplotlib.pyplot as plt #Graficar datos
import pyvisa #Comunicación con NI GPIB_USB_HS
from tkinter import Tk, filedialog, messagebox, Label, OptionMenu, Spinbox, StringVar, Button
import time #Manejar tiempos de espera
import nbformat
import plotly.express as px
import tkinter as tk
from matplotlib.backends.backend_tkagg import (FigureCanvasTkAgg, NavigationToolbar2Tk)
from matplotlib.figure import Figure
import plotly.express as px
#Funciones
def start_RTO():
    #Vamos a establecer comunicación utilizando PyVISA
    #rm -> Resource manager
    rm = pyvisa.ResourceManager() #Establecemos comunicación
    resource_list = rm.list_resources() #Buscamos dispositivos GPIB conectados
    print(f"Recursos conectados: {resource_list}\n")
    GPIB_Osc = None
    #Se puede preguntar identificador con id = visa.instrument(GPIBX::XX::INSTR)
    #Vamos a checar los identificadores de cada GPIB
    for resource in resource_list:
        if "GPIB" in resource: #No se utiliza ASRL ya que estos se utilizan para los puertos COM
            try:
                RTO  = rm.open_resource(resource)
                print(RTO.query('*IDN?', delay=0.1)) #Se pregunta el identificador, se espera para poder hacer el read
                #Con query se verifica el read and write al instumento
                print(f"Osciloscopio en {resource}\n")
                GPIB_Osc = resource
            except Exception as e:
                #print(f"Error: {e}")
                #print(f"No se pudo obtener el IDN del disposivo en {resource} \n")
                pass
        else:
            pass
    if GPIB_Osc == None:
        print("No se encontró el osciloscopio")
    return RTO, GPIB_Osc

#Vamos a hace una función que transforme los valores de los widgets de tkinter al arreglo de valores y otro viceversa
def obtain_values_from_config_optionMenu():
    current_values = str(Config_Values.get()) #En esta parte no declaramos como global ya que no vamos a modificar la variable, sola a leerla
    #Obtenemos cada uno de los valores
    current_values = current_values.replace(" ", "") #Primero quitamos los espacios

    aux_string = ""
    #Vamos a iterar en el string para remover los caracteres problemáticos
    problematic_characters = "[]()'"
    for character in current_values:
        if character not in problematic_characters: #Solo si no es un caracter problemático, lo añadimos
            aux_string += character
        else: #Si es un caracter no lo saltamos y no lo incluimos en el arreglo
            pass

    #Vamos a auitar las comillas simples: '
    current_values = current_values.replace("'", "")
    #Ahora separamos por comas para crear el arreglo del que sacar 
    current_values = current_values.split(",") #Split debe regresar un arreglo

    #Asignamos los elementos de la configuración a sus variables
    #Resolución de muestreo [1 - 100]ps
    Sampling_Resolution = float(current_values[0].replace("(", ""))
    #Escala horizontal [ns/div]
    Horizontal_Scale = float(current_values[1])
    #Escala vertical [mV/div]
    Vertical_Scale = float(current_values[2])
    #Posición [0 - 100]
    Time_Ref = int(current_values[3])
    #Trigger Line [ON, OFF]
    Trigger_Line = current_values[4]
    #Trigger Level [mV]
    Trigger_Level = float(current_values[5])
    #Channel Position [-5, 5]
    Channel_Pos = float(current_values[6].replace(")", ""))

    #Regresamos todos los valores
    return Sampling_Resolution, Horizontal_Scale, Vertical_Scale, Time_Ref, Trigger_Line, Trigger_Level, Channel_Pos


#Vamos a hacer una función para mandar los valores cuando se seleccione alguna opción del las configuraciones
#También hay que hacer un set a los valores para que aparezcan en los valores de los menús
def change_config_from_options(*args):
    #Obtenemos los valores del arreglo y los separamos de manera individual
    current_values = str(Config_Values.get()) #En esta parte no declaramos como global ya que no vamos a modificar la variable, sola a leerla
    #Obtenemos cada uno de los valores
    #Vamos a eliminar primero los espacios
    current_values = current_values.replace(" ", "")
    #Vamos a eliminar algunos caracteres problemáticos
    aux_values_string = ""
    problematic_characters = "[]()"
    for character in current_values:
        if character not in problematic_characters: #Iteramos en nuestro string de configuración
            aux_values_string += character #Agregamos el caracter si no es problematico
        else:
            pass
    #Terminado eso igualamos el string acondicionado (auxiliar) con el que vamos a utilizar de trabajo
    current_values = aux_values_string
    #Vamos a auitar las comillas simples: '
    current_values = current_values.replace("'", "")
    #Ahora separamos por comas para crear el arreglo del que sacar 
    current_values = current_values.split(",") #Split debe regresar un arreglo

    #Se obtienen los valores de las opcciones del arreglo de configuración
    Sampling_Resolution = float(current_values[0])
    #Escala horizontal [ns/div]
    Horizontal_Scale = float(current_values[1])
    #Escala vertical [mV/div]
    Vertical_Scale = float(current_values[2])
    #Posición [0 - 100]
    Time_Ref = int(current_values[3])
    #Trigger Line [ON, OFF]
    Trigger_Line = current_values[4]
    #Trigger Level [mV]
    Trigger_Level = float(current_values[5])
    #Channel Position [-5, 5]
    Channel_Pos = float(current_values[6].replace(")", ""))

    #Algunos valores no se reciben de la manera correcta para hacer el display :
    #Ej:
    #Segundos para escala horizontal = 10e-9
    #Voltaje para escala vertical = 200e-3
    #Segundos para la resolución de muestreo = 1e-12

    #Vamos a imprimir los valores para ver como salen antes de transformarse a enteros
    print(f"Sampling Res: {Sampling_Resolution}")
    print(f"Horizontal Scale: {Horizontal_Scale}")
    print(f"Vertical_Scale: {Vertical_Scale}")
    print(f"Time_Ref: {Time_Ref}")
    print(f"Trigger Line: {Trigger_Line}")
    print(f"Trigger Level: {Trigger_Level}")
    print(f"Channel Position: {Channel_Pos}")

    #Hacemos el set para los menús de opciones
    #Tengo que ponerlos de una manera que corresponda de manera correcta
    #Vamos a obtener el valor de la magnitud y el prefijo de la sampling resolution
    #La sampling resolution se recibe del arreglo como segundos por lo que hay que pasarla a ps)
    Sampling_Resolution_Var.set(int(Sampling_Resolution*1e12)) 
    #Para la escala horizontal es necesario transformsr de s a ns por lo que vamos a multiplicar
    Horizontal_Scale_Var.set(int(Horizontal_Scale*1e9)) #Pasamos a enteros para que se vea mejor
    Vertical_Scale_Var.set(int(Vertical_Scale*1e3)) #Transformamos de V a mV
    Time_Ref_Var.set(int(Time_Ref))
    Trigger_Line_Var.set(Trigger_Line)
    Trigger_Level_Var.set(int(Trigger_Level*1e3)) #En este caso también pasamos de V a mV
    Channel_Pos_Var.set(float(Channel_Pos)) #Sí utilizamos float ya que el incremento es de 0.01

#Resolución de muestreo
def adjust_sampling_resolution(*args):
    #Obtenemos el valor y el prefijo
    Sample_Res = Sampling_Resolution_Spinbox.get()

    #Iteramos
    Horizontal_Scale = Horizontal_Scale_Var.get() #Tenemos que mandar también la escala horizontal ya que al cambiar la resolución de muestreo se modifica un poco esta
    Horizontal_Scale = float(Horizontal_Scale)*1e-9 #Pasamos de ns a s
    #Obtenemos el valor final
    try:
        Sample_Res = float(Sample_Res)*1e-12 #Pasamos de ps a s
        #Mandamos el comando
        RTO.write(f"ACQ:RES {Sample_Res}")
        RTO.write(f'TIM:SCAL {Horizontal_Scale}')


        #Imprimimos para debug
        print("Sampling Resolution (Tiempo s)")
        print(Sample_Res)
    except Exception as e:
        messagebox.showerror(title="Error", message=f"{e}")


def change_horizontal_scale(*args):
    #Obtenemos la escala horizontal
    Horizontal_Scale = Horizontal_Scale_Var.get()
    try:
        #Tenemos que pasar de nanosegundos a segundos
        Horizontal_Scale = float(Horizontal_Scale)*1e-9
        RTO.write(f'TIM:SCAL {Horizontal_Scale}')

        #Imprimimos para debug
        print("Escala horizontal (Tiempo s)")
        print(Horizontal_Scale)
    except Exception as e:
        messagebox.showerror(title="Error", message=f"{e}")

#Escala vertical
#Tenemos que multiplicar por 1e-3 para tansformar de milivolts a volts
def change_vertical_scale(*args):
    #Obtenemos el canal
    Channel = 1
    #Obtenemos la escala vertical
    Vertical_Scale = Vertical_Scale_Var.get()
    try:
        Vertical_Scale = float(Vertical_Scale)*1e-3
        #Mandamos el comando
        RTO.write(f"CHAN{Channel}:SCAL {Vertical_Scale}")

        #Imprimimos para debug
        print(f"Escala vertical (Voltaje) V: {Vertical_Scale}")
    except Exception as e:
        #Mandamos un aviso de error:
        messagebox.showinfo(title="Error", message=f"{e}")

#Cambio de referencia del tiempo
def change_time_reference(*args):
    Time_Ref = Time_Ref_Var.get()
    try:
        Time_Ref = int(Time_Ref)
        RTO.write(f"TIM:REF {Time_Ref}")

        #Imprimimos para debug
        print("Time Reference")
        print(Time_Ref)

    except Exception as e:
        messagebox.showerror(title="Error", message=f"{e}")

#Función para hacer visible o invisible la Trigger_Line
def change_trigger_line(*args):
    Trigger_Line = Trigger_Line_Var.get()
    RTO.write(f"DISP:TRIG:LIN {Trigger_Line}") #Trigger lines

#Cambiar el channel or vertical position
def set_channel_pos(*args):
    #Obtenemos el canal
    Channel = 1
    #Posición en div
    Channel_Position = Channel_Pos_Var.get()
    RTO.write(F"CHAN{Channel}:POS {Channel_Position}")


#Trigger Level
def change_trigger_level(*args):
    Trigger_Event = 1
    Trigger_Level = int(Trigger_Level_Var.get())*1e-3 #Pasamos de mV a V
    RTO.write(f"TRIG{Trigger_Event}:LEV {Trigger_Level}") #Trigger level

#Función para guardar la configuración nueva en la base de datos
def save_config():
    #Pasamos de ps a s
    Sampling_Resolution = int(Sampling_Resolution_Var.get())*1e-12
    #Pasamos de ns a s
    Horizontal_Scale = int(Horizontal_Scale_Var.get())*1e-9 #ns/div
    #Pasamos de mV/div a V/div
    Vertical_Scale = int(Vertical_Scale_Var.get())*1e-3
    #Posición horizontal
    Time_Ref = int(Time_Ref_Var.get())
    #Trigger Line
    Trigger_Line = Trigger_Line_Var.get()
    #Trigger Level
    Trigger_Level = int(Trigger_Level_Var.get())*1e-3 #Pasamos de mV a V
    #Channel Position
    Channel_Pos = float(Channel_Pos_Var.get())
    #Los pasamos a un arreglo
    new_config = [Sampling_Resolution, Horizontal_Scale, Vertical_Scale, Time_Ref, Trigger_Line, Trigger_Level,Channel_Pos]
    
    #Iteramos sobre la base de datos y comparamos
    df = pd.read_csv("presets.csv", on_bad_lines= "skip")
    rows, cols = df.shape[0], df.shape[1]
    headers = list(df.columns.values)
    df_list = []
    control = 0 #Variable de control para saber si la configuración se encuentra ya en la base
    for i in range(rows):
        list_row = list(df.iloc[i])
        df_list.append(list_row)
        if list_row == new_config:
            control = 1 #Cambiamos a uno si es que se encontró la configuración ya en la base
        else:
            pass
    #Ahora mandamos un aviso para cualquiera de las dos situaciones
    #Si no estaba en la base informamos que ya se agregó
    if control == 0:
        try:
            df_list.append(new_config)
            messagebox.showinfo(title="Guardado exitoso!!!", message="La configuración se ha añadido a la base de datoas de manera exitosa")
        except Exception as e:
            messagebox.showerror(title="Error", message=f"{e}")
    #Si ya se encontraba en la base de datos, informamos que no se ha agregado ya que ya se encontraba registrada
    else:
        messagebox.showinfo(title="Configuración ya en base", message="La configuración ya se encuentra disponible en la base de datos")
    
    #Ahora hacemos el dataframe y guardamos
    df = pd.DataFrame(data=df_list, headers = headers)
    #Pasamos a csv
    df.to_csv("presets.csv", index=False)

    #Mandamos un mensaje para notificar que ya se ha guardado la configuración
    messagebox.showinfo(title="Exito !!!", message="La configuración ha sido añadida a la base de daros")

#Cerramos la comunicación remota
def close_resources():
    rm = pyvisa.ResourceManager()
    rm.close()
    print("Recursos cerrados") 


#Ploteo
#Función de ploteo de todos los datos
def plot_samples():
    plot_figure = Figure(figsize=(5, 5))
    plot = plot_figure.add_subplot(111)

    for i in range(len(All_Captures)):
        x_data = All_Times[i]
        y_data = All_Captures[i]
        plot_label = All_Captures_Options_List[i]  # Obtiene la etiqueta para la captura
        plot.plot(x_data, y_data, label=plot_label)
    
    plot.set_title("Descargas")
    plot.set_xlabel("Tiempo [s]")
    plot.set_ylabel("Voltaje [V]")
    plot.legend(loc="upper right")
    plot.grid(True, "both", "both")

    canvas = FigureCanvasTkAgg(plot_figure, master=root)
    canvas.draw()
    canvas.get_tk_widget().grid(row=0, column=7, rowspan=10, columnspan=4, padx=padding, pady=padding)

def plot_selected_capture(*args):
    plot_figure = Figure(figsize=(5, 5)) #Hacemos la figura
    plot = plot_figure.add_subplot(111)

    #Obtenemos la captura y el tiempo correspondiente a la selección que realizamos
    selected_discharge = Selected_Capture_Values .get()
    #Iteramos para obtener el indice correspondiente y sacar la data y el tiempo
    index = None
    for i in range(len(All_Captures_Options_List)):
        if All_Captures_Options_List[i] == selected_discharge:
            index = i
            break
        else:
            pass
    
    #Obtenemos los datos y tiempo correspondientes:
    x_data = All_Times[index]
    y_data = All_Captures[index]

    #Ploteamos
    plot.plot(x_data, y_data)
    plot.set_title(selected_discharge)
    plot.set_xlabel("Tiempo [s]")
    plot.set_ylabel("Voltaje [V]")
    #plot.legend(loc="upper right")
    plot.grid(True, "both", "both")

    canvas = FigureCanvasTkAgg(plot_figure, master=root)
    canvas.draw()
    canvas.get_tk_widget().grid(row=0, column=3, rowspan=10, columnspan=4, padx=padding, pady=padding)

#Vamos con la capura de datos
#Adquirir muestras nuevas
def acquire_data():
    global All_Times, All_Captures, All_Captures_Options_List
    global Selected_Capture_Menu
    Channel = 1
    Waveform = 1

    header = RTO.query(f"CHAN{Channel}:WAV{Waveform}:DATA:HEAD?")
    data = RTO.query(f"CHAN{Channel}:WAV{Waveform}:DATA:VAL?")
    
    # Guardamos el header y la data
    header_array = header.split(",")
    data_row_array = data.split(",")
    header_array = [float(header_array[i]) for i in range(len(header_array))]
    data_row_array = [float(data_row_array[i]) for i in range(len(data_row_array))]
    number_of_samples = len(data_row_array)
    
    # Evitamos que se repitan las muestras
    if number_of_samples >= 100000:
        data_row_array = data_row_array[0:99999] #Tomamos solo la primera parte

    # Ahora sí, ya con las muestras obtenemos el vector de tiempo
    start_time = header_array[0]
    end_time = header_array[1]
    # Ensure the length of time array matches the number of samples in data
    time_array = np.linspace(start_time, end_time, len(data_row_array))

    #Hacemos el append de los datos capturados
    All_Times.append(time_array)
    All_Captures.append(data_row_array)

    # Actualizamos dinámicamente el nombre de las opciones de captura
    All_Captures_Options_List.append(f"Captura {len(All_Captures_Options_List) + 1}")

    # Añadimos la función de plot samples
    plot_samples()  # Al capturar los datos también queremos que se grafiquen las muestras

    #Al hacer un nuevo append volvemos a definir el optionMenu para que se actualice
    #Hacemus un set a la última captura y graficamos de manera individual
    Selected_Capture_Values.set(All_Captures_Options_List[-1]) #Ultimo elemento de un arreglo
    Selected_Capture_Menu = OptionMenu(root, Selected_Capture_Values, *All_Captures_Options_List)
    Selected_Capture_Menu.grid(row=11, column=5, padx=padding, pady=padding)
    #Ploteamos de manera individual
    plot_selected_capture()

#Primero vamos a crear funciones para los botones de nueva adq y rehacer adq
def new_adq_func_button(): #Limpia el Osc
    #Primero limpiamos del Osc
    Trigger_Event = 1
    Trigger_Mode = "NORM"
    Non_Wanted_Mode = "AUTO"

    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de clic en aceptar")
    print(status)
    if status:  # True when OK is clicked
        acquire_data()

#Hacemos un botón para volver a tomar una captura, esto para suplir una captura realizada y poder guardarla con el mismo nombre, no crear una nueva captura
def redo_capture():
    #Obtenemos el nombre de la captura que se quiere realizar otra vez
    selected_sample = Selected_Capture_Values.get()
    #Hacemos la captura
    global All_Times, All_Captures, All_Captures_Options_List
    Channel = 1
    Waveform = 1
    
    header = RTO.query(f"CHAN{Channel}:WAV{Waveform}:DATA:HEAD?")
    data = RTO.query(f"CHAN{Channel}:WAV{Waveform}:DATA:VAL?")
    
    # Guardamos el header y la data
    header_array = header.split(",")
    data_row_array = data.split(",")
    header_array = [float(header_array[i]) for i in range(len(header_array))]
    data_row_array = [float(data_row_array[i]) for i in range(len(data_row_array))]
    number_of_samples = len(data_row_array)
    
    # Evitamos que se repitan las muestras
    if number_of_samples >= 100000:
        data_row_array = data_row_array[0:99999] #Tomamos solo la primera parte

    # Ahora sí, ya con las muestras obtenemos el vector de tiempo
    start_time = header_array[0]
    end_time = header_array[1]
    # Ensure the length of time array matches the number of samples in data
    time_array = np.linspace(start_time, end_time, len(data_row_array))

    #Creamos vectores auxiliares para:
    #La data de las capturas
    aux_All_Captures = []
    #Los vectores de tiempo
    aux_All_Times = []
    #Ahora iteramos en todos los arreglos para excluir el seleccionado y cambiarlo por uno recién capturado
    for i in range(len(All_Captures_Options_List)):
        if All_Captures_Options_List[i] == selected_sample:
            #Hacemos el append de la data y tiempo recién capturados
            aux_All_Captures.append(data_row_array)
            aux_All_Times.append(time_array)
            index = i
        else: #Hacemos el append de los datos que ya estaban
            aux_All_Captures.append(All_Captures[i])
            aux_All_Times.append(All_Times[i])

    #Ahora igualamos los originales a los auxiliares
    All_Captures = aux_All_Captures
    All_Times = aux_All_Times

    #Ploteamos todas las capturas
    plot_samples()
    #También ploteamos la captura buena de manera individual
    Selected_Capture_Values.set(All_Captures_Options_List[index]) #Creo que podemos evitar el set
    plot_selected_capture()

    #Vamos ahora a cambiar el rango de los tiempos en el 

def redo_adq_func_button():
    #Primero limpiamos del Osc
    Trigger_Event = 1
    Trigger_Mode = "NORM"
    Non_Wanted_Mode = "AUTO"

    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de clic en aceptar")
    print(status)
    if status:  # True when OK is clicked
        redo_capture()


#Guardado de la data en csv

#Vamos a hacer la función save_data que es utilizada por la función save_sample()
def save_data(data_array, save_path): #Pasamos el arreglo de data y la dirección de guardado
    #Pasamos la data_array a un data frame de pandas
    df = pd.DataFrame(data_array)
    #Guardamos como csv
    df.to_csv(save_path, index=False, header=False)

#Vamos a guardar la info con el botón de save
def save_sample():
    selected_sample = Selected_Capture_Values.get()
    #Vamos a obtener el indice  de las opciones iterando en ellas y obteniendo el indice
    #El índice nos sirve para saber que gráficas vamos a guardar utilizando 
    index = None
    for i in range(len(All_Captures_Options_List)):
        if selected_sample == All_Captures_Options_List[i]:
            index = i
            break
        else:
            pass
    if index != None:
        selected_sample = All_Captures[i]
        corresponding_time = All_Times[i]
    else:
        #Si no se encontró una descarga, mandamos un aviso
        messagebox.showwarning(title="Error", message= "No se encuentra la descarga seleccionada")

    #Obtenemos el valor mínimo y máximo para comprobar que los tiempos 
    min_time_limit = min(corresponding_time) #También puede ser así: corresponding_time[0]
    max_time_limit = max(corresponding_time) ##También puede ser así: corresponding_time[-1]

    #Comprobamos que los tiempos seleccionados se encuentren dentro de los límites
    #Obtenemos también los tiempos de los spinboxes 
    try:
        start_time = float(Init_Time_Value_Spinbox.get())
        end_time = float(End_Time_Value_Spinbox.get())
        #Aquí multiplicamos por los sufijos
        #Obtenemos el valor de los sufijos
        sufijo_start_time = Init_Time_Prefix_Var.get()
        sufijo_end_time = End_Time_Prefix_Var.get()
        #Buscamos los multiplicadores que les corresponden
        prefixes = ["s", "ms", "μs", "ns", "ps"]
        multipliers = [1, 1e-3, 1e-6, 1e-9, 1e-12]
        for i in range(len(prefixes)):
            if sufijo_start_time == prefixes[i]:
                multplier_1 = multipliers[i]
            else:
                pass
            if sufijo_end_time == prefixes[i]:
                multplier_2 = multipliers[i]
            else:
                pass
        #Multiplicamos el tiempo por su multiplicador correspondiente para obtener el start_time y end_time final
        start_time = start_time * multplier_1
        end_time = end_time * multplier_2

        #Comprobamos que los tiempos se encuentren dentro de los límites
        if start_time >= min_time_limit and end_time <= max_time_limit:
            #Procedemos a obtener el vector de data y guardarlo como csv
            final_data_array = [selected_sample[i] for i, time_value in enumerate(corresponding_time) if start_time <= time_value <= end_time]
            #Guardamos como csv
            #Obtenemos el path con filedialog
            root = Tk()
            root.call('wm', 'attributes', '.', '-topmost', True)
            root.withdraw()
            save_filepath = filedialog.asksaveasfile(title="Guardar captura de datos", mode="w", defaultextension=".csv")
            save_filepath = save_filepath.name

            save_data(final_data_array, save_filepath)
            #Vamos a checar si el elemento inicial de la muestra es mayor a cero
            first_value = final_data_array[0]

            if first_value > 0:
                messagebox.showwarning(title="Atención!!!", message="Se ha guardado la descarga pero no inicia en valores negativos por lo que podría resultar no útil en el analisis.")
            else:
                #Mandamos un mensaje comunicando al usuario que se ha guardado de manera correcta la data
                messagebox.showinfo(title="Guardado exitoso", message=f"Se ha guardado la descarga de manera correcta en {save_filepath}")
        else:
            messagebox.showwarning(title="Error", message="Los tiempos se encuentran fuera de los límites")

    except Exception as e:
        #Mandamos un mensaje
        messagebox.showwarning(title="Error", message=f"{e}")

#Ahora vamos con el botón para guardar todas las muestras
def save_all_captures():
    #Seleccionamos el folder para el guardado de la data
    #Vamos a obtener los valores de start_time y end_time junto con los multiplicadores
    start_time = float(Init_Time_Value_Spinbox.get())
    end_time = float(End_Time_Value_Spinbox.get())
    #Aquí multiplicamos por los sufijos
    #Obtenemos el valor de los sufijos
    sufijo_start_time = Init_Time_Prefix_Var.get()
    sufijo_end_time = End_Time_Prefix_Var.get()
    #Buscamos los multiplicadores que les corresponden
    prefixes = ["s", "ms", "μs", "ns", "ps"]
    multipliers = [1, 1e-3, 1e-6, 1e-9, 1e-12]
    #Obtenemos los valores accondicionados del tiempo
    for i in range(len(prefixes)):
        if prefixes[i] == sufijo_start_time:
            start_time = start_time*multipliers[i]
        else:
            pass
        if prefixes[i] == sufijo_end_time:
            end_time = end_time*multipliers[i]
        else:
            pass
    #Preguntamos por el folder de guardado
    save_folder = filedialog.askdirectory(title="Selecciona un folder para el guardado de las capturas")
    #Ya con los datos vamos a iterar entre toda la data para guardar los valores que se encuentran dentro de los límites
    #Iteramos entre las capturas
    non_negative_values_array = []
    for i in range(len(All_Captures)):
        capture = All_Captures[i]
        corresponding_time = All_Times[i]
        #Creamos el arreglo para hacer los appends dentro de los tiempos de la captura correspondiente
        in_time_capture = []
        #Obtenemos los límites
        min_time_limit = min(corresponding_time)
        max_time_limit = max(corresponding_time)
        #Veficamos que los tiempos seleccionados entren en los límites
        if start_time >= min_time_limit and end_time <= max_time_limit:
            #Procedemos a filtrar los datos por tiempo y guardar como csv
            for j in range(len(corresponding_time)):
                if start_time <= corresponding_time[j] <= end_time:
                    in_time_capture.append(capture[j])
                else:
                    pass  
            full_path = os.path.join(save_folder, f"{i+1}.csv")       
            #Guardamos con la función
            save_data(in_time_capture, full_path)     

            #Vamos a checar que el valor inicial sea negativo
            first_value = in_time_capture[0]
            if first_value > 0:
                non_negative_values_array.append(i+1) #Guardamos el número de captura que no inicia en negativo por si el usuario desea volverla a hacer o capturar otros tiempos
            else:
                pass
        else:
            #Mandamos un aviso de que los tiempos no se encuentran dentro de los límites en x captura
            messagebox.showwarning(title="Error", message=f"Los tiempos seleccionados para la descarga {i+1} se encuentran fuera de los límites: min{min_time_limit}, max{max_time_limit}")
    #Mandamos un mensaje informando que ya se han guardado todos los datos
    #Avisamos de los datos que no inician en negativo
    #Solo mandamos el aviso si hay elementos de captura que no hayan iniciado en negativo
    if len(non_negative_values_array) > 0:
        messagebox.showwarning(title="Atención!!!", message=f"Se han guardado todas las descargas pero algunas de ellas no inician en valores negativos por lo que podrían resultar no útiles en el analisis. Las graficas problemáticas son las siguientes: {non_negative_values_array}")
    else:
        messagebox.showinfo(title="Guardado correcto", message="Se han guardado todas las capturas")


def interactive_external_plot_with_plotly():
    selected_sample = Selected_Capture_Values.get()
    for i in range(len(All_Captures_Options_List)):
        if selected_sample == All_Captures_Options_List[i]:
            sample_index = i
            break
        else:
            pass
    #Vamos a obtener el vector de las samples por si es que deseamos guardarlo o graficarlo
    selected_sample = All_Captures[sample_index]
    selected_time = All_Times[sample_index]

    x = np.array(selected_time)
    y = np.array(selected_sample)
    x = x.flatten()
    y = y.flatten()

    #Creamos el dataframe
    df = pd.DataFrame({'x': x, 'y': y})

    #Creamos el plot interactivo
    fig = px.line(df, x="x", y="y", title="Descarga")

    # Customize the hover data
    fig.update_traces(mode="lines+markers", hovertemplate='x: %{x}<br>y: %{y}<extra></extra>')

    # Custom layout options
    fig.update_layout(
        width=1200,  
        height=800,
        title= "Descarga",
        title_x=0.5,  
        margin=dict(
            t=50, 
            b=50,  
            l=50,  
            r=50   
        ),
        autosize=True, 
        xaxis=dict(
            range=[min(x), max(x)], 
            title="Tiempo (s)",      
            type="linear"          
        ),
        yaxis=dict(
            range=[min(y) - 0.1*(max(y) + min(y)), max(y) + 0.1*(max(y) + min(y))],
            title="Voltaje (V)",
            type="linear"         
        )
    )
    fig.show()

#Mandamos los parámetros al inicio con la siguiente función
def send_parameters_at_the_beginning():
    #Primero vamos por los valores que se dejan fijos:
    Channel = 1
    Coupling = "DC"
    Channel_Impedance = 50
    Trigger_Event = 1
    Trigger_Mode = "NORM"
    Trigger_Type = "EDGE"

    #Ahora vamos con los elementos varían segpun lo que se seleccione
    Sampling_Resolution = int(Sampling_Resolution_Var.get())*1e-12 #Pasamos de ps a s
    Horizontal_Scale = int(Horizontal_Scale_Var.get())*1e-9 #Pasamos de ns a s
    Vertical_Scale = int(Vertical_Scale_Var.get())*1e-3 #Pasamos de mV/div a V/div
    Time_Ref = int(Time_Ref_Var.get())
    Trigger_Line = Trigger_Line_Var.get()
    Trigger_Level = int(Trigger_Level_Var.get())*1e-3 #Pasamos de mV/div a V/div
    Channel_Pos = float(Channel_Pos_Var.get() )

    RTO.write(f"CHAN{Channel}:COUP {Coupling}")
    RTO.write(f"CHAN{Channel}:IMP {Channel_Impedance}")
    RTO.write(f"ACQ:RES {Sampling_Resolution}")
    RTO.write(f'TIM:SCAL {Horizontal_Scale}')
    RTO.write(f"CHAN{Channel}:SCAL {Vertical_Scale}")
    RTO.write(f"TIM:REF {Time_Ref}")
    RTO.write(F"CHAN{Channel}:POS {Channel_Pos}")
    RTO.write(f"SYST:DISP:UPD {View_Status}")
    RTO.write(f"DISP:TRIG:LIN {Trigger_Line}") #Trigger lines
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}") #Trigger mode
    RTO.write(f"TRIG{Trigger_Event}:SOUR {Channel}") #Trigger source
    RTO.write(f"TRIG{Trigger_Event}:TYPE {Trigger_Type}") #Trigger type
    RTO.write(f"TRIG{Trigger_Event}:LEV {Trigger_Level}") #Trigger level

#Vamos a hacer una función para plotear gráficas en blanco
def plot_blank_graphs():
    plot_figure_1 = Figure(figsize=(5, 5))
    plot_1 = plot_figure_1.add_subplot(111)

    plot_1.set_title("Descarga")
    plot_1.set_xlabel("Tiempo [s]")
    plot_1.set_ylabel("Voltaje [V]")
    plot_1.grid(True, "both", "both")

    canvas_1 = FigureCanvasTkAgg(plot_figure_1, master=root)
    canvas_1.draw()
    canvas_1.get_tk_widget().grid(row=0, column=3, rowspan=10, columnspan=4, padx=padding, pady=padding)

    #Vamos ahora a plotear la gráfica reservada para las muestras en conjunto
    plot_figure_2 = Figure(figsize=(5, 5))
    plot_2 = plot_figure_2.add_subplot(111)

    plot_2.set_title("Descargas")
    plot_2.set_xlabel("Tiempo [s]")
    plot_2.set_ylabel("Voltaje [V]")
    plot_2.grid(True, "both", "both")

    canvas_2 = FigureCanvasTkAgg(plot_figure_2, master=root)
    canvas_2.draw()
    canvas_2.get_tk_widget().grid(row=0, column=7, rowspan=10, columnspan=4, padx=padding, pady=padding)

#Vamos a hacer la función para añadir un nuevo nivel
def capture_new_level():
    #Vaciamos primero nuestras variables
    global Current_Level_Index, Captured_Levels_Array #Variables relacionadas con el index
    global Previous_Levels_Data, Previous_Levels_Time, Previous_Captures_Option_List #Variables de guardado de nivel
    global All_Captures, All_Times, All_Captures_Options_List #Guardado de capturas de un nivel en concreto

    #Definimos como global el Captured_Levels_OptionMenu ya que lo vamos a modificar
    global Captured_Levels_OptionMenu
    #También vamos a modificar la variable de Captured_Levels_Var con un set por lo que vamos a declarala como variable global
    global Captured_Levels_Var
    #También llamamos como global a Selected_Capture_Values ya que vamos a hacer una modificación con set
    #global Selected_Capture_Values
    #No vamos a modificar en este caso los valores del menú, vamos a cambiar únicamente la visibilidad del Selected_Capture_Menu
    global Selected_Capture_Menu 

    #Checamos si hay algo dentro de Previous_Levels_Data
    #Vamos a imprimir la longitud de Previous_Level_Data
    print(f"Cantidad de elementos en Previous_Level_Data: {len(Previous_Levels_Data)}")
    if len(Previous_Levels_Data) == 0:
        Previous_Levels_Data.append(All_Captures)
        Previous_Levels_Time.append(All_Times)
        Previous_Captures_Option_List.append(All_Captures_Options_List) #Aquí no hacemos append ya que ya existe una 
    else:
        Previous_Levels_Data[Current_Level_Index] = All_Captures
        Previous_Levels_Time[Current_Level_Index] = All_Times
        Previous_Captures_Option_List[Current_Level_Index] = All_Captures_Options_List
        #Vamos a imprimir el nivel correspondiente al indice obtenido
        print(f"Index: {Current_Level_Index}, nivel -> {Current_Level_Index + 1}")
        #Vamos a imprimir también la cantidad de elementos dentro de cada uno de los arreglos de manejo de nivel
        print(len(Previous_Levels_Data))
        print(len(Previous_Levels_Time))
        print(len(Previous_Captures_Option_List)) #La cantidad de elementos debería ser igual al nivel

    #Aumentamos lo relacionado con el índice de control
    Captured_Levels_Array.append(f"Nivel {len(Captured_Levels_Array) + 1}")
    #Vamos a imprimir tamnién el último elemento del arreglo que vendría siendo el último nivel creado
    print(f"Último nivel: {Captured_Levels_Array[-1]}")
    Current_Level_Index = len(Captured_Levels_Array) - 1 #Restamos 1 ya que el indexado en Python comienza desde 0
    print(f"Índice correspondiente al nivel: {Current_Level_Index}")

    #Reinciamos las variables
    All_Captures = []
    All_Times = []
    All_Captures_Options_List = []

    #Hacemos el append de esos ahora que aunque vacios, reservan el espacio del nuevo nivel
    Previous_Levels_Data.append(All_Captures)
    Previous_Levels_Time.append(All_Times)
    Previous_Captures_Option_List.append(All_Captures_Options_List)

    #Vamos a evitar que se muestre el OptionMenu
    #Vamos a utilizar el método grid _remove() 
    Selected_Capture_Menu.grid_remove()
    #No hacemos nada con el set de Selected_Capture_Values ya que no queremos que haya un error al hacer un ser de una serie que no existe

    #Volvemos a poner ahora el OptionMenu con el arreglo de niveles nuevo
    Captured_Levels_Var.set(Captured_Levels_Array[-1])
    Captured_Levels_OptionMenu = OptionMenu(root, Captured_Levels_Var, *Captured_Levels_Array)
    Captured_Levels_OptionMenu.grid(row=1, column=11, padx=padding, pady=padding) #Lo ponemos en el display

    #Graficamos en blanco ya que es un nuevo nivel
    plot_blank_graphs()

#Vamos ahora a hacer una función para controlar los cambios en el optioMenu de niveles
def change_discharge_level(*args):
    #Primero vaciamos nuestras variables
    global Current_Level_Index, Captured_Levels_Array #Variables relacionadas con el index
    global Previous_Levels_Data, Previous_Levels_Time, Previous_Captures_Option_List #Variables de guardado de nivel
    global All_Captures, All_Times, All_Captures_Options_List #Guardado de capturas de un nivel en concreto

    #Vamos a declarar las variables del menú de opción de capturas 
    global Selected_Capture_Values, Selected_Capture_Menu


    #Vamos a imprimir algunas variables para hacer el debug
    print(f"Index que llega a la función: {Current_Level_Index}")
    print(f"Previous Data Dim: {len(Previous_Levels_Data)}") #Tamaño de los arreglo de control de nivel
    print(f"Previous Time Dim: {len(Previous_Levels_Time)}")
    print(f"Previous Cap Option List: {len(Previous_Captures_Option_List)}")

    #Antes de cambiar las variables vamos a guardar los cambios hechos en el otro nivel
    Previous_Levels_Data[Current_Level_Index] = All_Captures
    Previous_Levels_Time[Current_Level_Index] = All_Times
    Previous_Captures_Option_List[Current_Level_Index] = All_Captures_Options_List

    #Ahora vamos a buscar el nuevo indice correspondiente
    Selected_Level = Captured_Levels_Var.get()
    for i in range(len(Captured_Levels_Array)):
        if Captured_Levels_Array[i] == Selected_Level:
            Current_Level_Index = i
            break
    
    #Obtenemos los datos correspondientes al índice
    All_Captures = Previous_Levels_Data[Current_Level_Index]
    All_Times = Previous_Levels_Time[Current_Level_Index]
    All_Captures_Options_List = Previous_Captures_Option_List[Current_Level_Index]

    #Hacemos el plot nuevo
    if len(All_Captures) == 0:
        plot_blank_graphs() #Graficado en blanco ya que no encontró plots
        #Ocultamos el Selected_Capture_Menu
        Selected_Capture_Menu.grid_remove()
    else:
        plot_samples() #Graficamos todas las capturas
        Selected_Capture_Values.set(All_Captures_Options_List[0]) #Seleccionamos por defecto la captura 1
        Selected_Capture_Menu = OptionMenu(root, Selected_Capture_Values, *All_Captures_Options_List)
        Selected_Capture_Menu.grid(row=11, column=5, padx=padding, pady = padding) #Volvemos a mostrar con el grid
        plot_selected_capture() #Hacemos un plot de la captura seleccionada

#Interfaz con el main
#Primero checamos si se encuenttra el Osc
RTO, GPIB = start_RTO()
padding = 5

if GPIB == None:
    #Desplegamos un mensaje de que el Osc no se encuentra conectado o no se reconoce
    root = Tk()
    root.call('wm', 'attributes', '.', '-topmost', True)
    root.withdraw()
    messagebox.showerror(title="Error de conexión", message="No fue posible conectar con el osciloscopio, verifique si este se encuentra conectado y/o encendido")
    root.destroy()
else:
    root = Tk() #Ventana de la aplicación
    root.title("Interfaz 2 de Control de Osciloscopio") #Título de la ventana
    screen_width, screen_height = 1700, 800
    root.geometry(f"{screen_width}x{screen_height}")
    root.resizable(True, True)

    #Leemos las configuraciones si es que hay
    csv_path = "presets.csv"
    
    #Creamos en caso de no encontrar la base de configuraciones
    if os.path.exists(csv_path) == False:
        #Columnas (Header)
        Headers = ["Resolución de Muestreo", "Escala Horizontal", "Escala Vertical", "Posición", "Trigger Line", "Trigger Level", "Channel Position"]

        df_list = [[1e-12, 10e-9, 200e-3, 20, "ON", 200e-3, -4],
                   [1e-12, 10e-9, 400e-3, 20, "ON", 400e-3, -4],
                   [1e-12, 10e-9, 600e-3, 20, "ON", 600e-3, -4],
                   [1e-12, 10e-9, 800e-3, 20, "ON", 800e-3, -4],
                   [1e-12, 10e-9, 150e-3, 20, "ON", 150e-3, -4]]
        
        #Lo hacemos dataframe y la creamos
        df = pd.DataFrame(data=df_list, columns=Headers)

        #Pasamos a csv
        df.to_csv(csv_path, index= False)
    
    #Procedemos a leer
    #No hace falta el else ya que en caso de que exista o no, el procedimiento para ambas desde este punto es el mismo
    #Leemos la base
    df = pd.read_csv(csv_path, on_bad_lines="skip")

    #Pasamos a lista
    df_list = []
    rows, cols = df.shape

    for i in range(rows):
        df_list.append(list(df.iloc[i]))
    
    #De paso obtenemos los nombres de las columnas o parámetros
    Headers = list(df.columns.values)
    current_values = df_list[0] #Obtenemos los valores con los que se planea iniciar esto

    #Iniciamos con los widgets
    Config_Label = Label(root, text ="Configuraciones disponibles: ")
    Config_Values = StringVar(root)
    Config_Values.set(current_values) #Inicializamos con los valores de la primera configuración
    Config_OptionMenu = OptionMenu(root, Config_Values, *df_list)
    Config_Label.grid(row=0, column=0, padx=padding, pady=padding)
    Config_OptionMenu.grid(row=0, column=1, padx=padding, pady=padding)
    Config_Values.trace("w", callback= change_config_from_options) #Mandamos todas las modificaciones si se cambia esta y hacemos un set a los demás valores además de mandar los comandos

    #Obtenemos los valores 
    Sampling_Resolution, Horizontal_Scale, Vertical_Scale, Time_Ref, Trigger_Line, Trigger_Level, Channel_Pos = obtain_values_from_config_optionMenu()

    #Definimos los valores que se mantienen como constantes
    #De una vez mandamos todos los comandos que tienen que ver con estos parámetros
    Channel = 1
    Non_Wanted_Channel = 2
    Coupling = "DC"
    Channel_Impedance = 50
    Trigger_Event = 1
    Trigger_Mode = "NORM"
    Trigger_Type = "EDGE"
    View_Status = "ON"

    #Mandamos de una vez el view status
    RTO.write(f"SYST:DISP:UPD {View_Status}")

    #Dejamos encendido solo el canal 1
    RTO.write(f"CHAN{Channel}:STAT ON") #Prendemos el canal
    RTO.write(f"CHAN{Non_Wanted_Channel}:STAT OFF") #Prendemos el canal
    #Ajustamos el acoplamiento
    RTO.write(f"CHAN{Channel}:COUP {Coupling}")
    #Ajustamos la impedancia
    RTO.write(f"CHAN{Channel}:IMP {Channel_Impedance}")
    
    #Vamos con el trigger
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}") #Trigger mode
    RTO.write(f"TRIG{Trigger_Event}:SOUR {Channel}") #Trigger source
    RTO.write(f"TRIG{Trigger_Event}:TYPE {Trigger_Type}") #Trigger type  

    #Vamos a hacer las gráficas en blanco al inicio
    plot_blank_graphs()

    #Vamos ahora a crear los widgets y añadirles funciones
    #Sampling_Resolution
    #Pasamos la sampling resolution de s a ps
    Sampling_Resolution = float(Sampling_Resolution)
    Sampling_Resolution_Label = Label(root, text="Resolución de muestreo: [1 - 100] ps")
    Sampling_Resolution_Var  = StringVar(root)
    Sampling_Resolution_Var.set(int(Sampling_Resolution*1e12))
    Sampling_Resolution_Spinbox = Spinbox(root, from_=1, to=100, increment=1, textvariable=Sampling_Resolution_Var)
    Sampling_Resolution_Label.grid(row=1, column=0, padx=padding, pady=padding)
    Sampling_Resolution_Spinbox.grid(row=1, column=1, padx=padding, pady=padding)
    Sampling_Resolution_Var.trace("w", callback=adjust_sampling_resolution)

    #Horizontal_Scale
    Horizontal_Scale = float(Horizontal_Scale)
    Horizontal_Scale_Label = Label(root, text="Escala Horizontal: [ns/div]")
    Horizontal_Scale_Var = StringVar(root)
    Horizontal_Scale_Var.set(int(Horizontal_Scale*1e9)) #Pasamos de s a ns
    Horizontal_Scale_Spinbox = Spinbox(root, from_=5, to= 1000, increment=5, textvariable=Horizontal_Scale_Var)
    Horizontal_Scale_Label.grid(row=2, column=0, padx=padding, pady=padding)
    Horizontal_Scale_Spinbox.grid(row=2, column=1, padx=padding, pady=padding)
    Horizontal_Scale_Var.trace("w", callback=change_horizontal_scale)

    #Vertical Scale
    Vertical_Scale = float(Vertical_Scale)
    Vertical_Scale_Label = Label(root, text= "Escala Vertical [mV/div]")
    Vertical_Scale_Var = StringVar(root)
    Vertical_Scale_Var.set(int(Vertical_Scale*1e3))
    Vertical_Scale_Spinbox = Spinbox(root, from_=50, to=1000, increment=50, textvariable=Vertical_Scale_Var)
    Vertical_Scale_Label.grid(row = 3, column=0, padx=padding, pady=padding)
    Vertical_Scale_Spinbox.grid(row=3, column=1, padx=padding, pady=padding)
    Vertical_Scale_Var.trace("w", callback=change_vertical_scale)

    #Time_Position
    Time_Ref_Label = Label(root, text="Posición: [0 - 100]")
    Time_Ref_Var = StringVar(root)
    Time_Ref_Var.set(Time_Ref)
    Time_Ref_Spinbox = Spinbox(root, from_=0, to=100, increment=1, textvariable=Time_Ref_Var)
    Time_Ref_Label.grid(row=4, column=0, padx=padding, pady=padding)
    Time_Ref_Spinbox.grid(row=4, column=1, padx=padding, pady=padding)
    Time_Ref_Var.trace("w", callback=change_time_reference)

    #Trigger Line
    Trigger_Line_Label = Label(root, text="Trigger Line: [ON, OFF]")
    Trigger_Line_Var = StringVar(root)
    Trigger_Line_Var.set(Trigger_Line)
    Trigger_Line_Options = ["ON", "OFF"]
    Trigger_Line_OptionMenu = OptionMenu(root, Trigger_Line_Var, *Trigger_Line_Options)
    Trigger_Line_Label.grid(row=5, column=0, padx=padding, pady=padding)
    Trigger_Line_OptionMenu.grid(row=5, column=1, padx=padding, pady=padding)
    Trigger_Line_Var.trace("w", callback=change_trigger_line)

    #Trigger_Level
    Trigger_Level = float(Trigger_Level)
    Trigger_Level_Label = Label(root, text="Trigger Level: [mV]")
    Trigger_Level_Var = StringVar(root)
    Trigger_Level_Var.set(int(Trigger_Level*1e3)) #Pasamos de V a mV
    Trigger_Level_Spinbox = Spinbox(root, from_=50, to=1000, increment=50, textvariable=Trigger_Level_Var)
    Trigger_Level_Label.grid(row=6, column=0, padx=padding, pady=padding)
    Trigger_Level_Spinbox.grid(row=6, column=1, padx=padding, pady=padding)
    Trigger_Level_Var.trace("w", callback=change_trigger_level)

    #Channel_Pos
    Channel_Pos_Label = Label(root, text="Channel Pos: [5, -5]")
    Channel_Pos_Var = StringVar(root)
    Channel_Pos_Var.set(Channel_Pos)
    Channel_Pos_Spinbox = Spinbox(root, from_=-5, to=5, increment=0.01, textvariable=Channel_Pos_Var)
    Channel_Pos_Label.grid(row=7, column=0, padx=padding, pady=padding)
    Channel_Pos_Spinbox.grid(row=7, column=1, padx=padding, pady=padding) 
    Channel_Pos_Var.trace("w", callback=set_channel_pos)

    #Inicializamos nuestros arreglos para guardar lso datos, los tiempos y el número de capturas para ir añadiendolas cuando se mande el comando
    #Hacemos la parte para seleccionar una descarga en específico
    Current_Discharge_Label = Label(root, text="Descarga: ")
    #Creamos los arreglos de data, tiempo y descargas
    All_Captures = []
    All_Times = []
    All_Captures_Options_List = []
    Selected_Capture_Values = StringVar(root)
    Selected_Capture_Values.trace("w", callback=plot_selected_capture)
    Current_Discharge_Label.grid(row=10, column=5, padx=padding, pady=padding)

    # Vamos a ver si el problema se soluciona añadiendo la variable en el código principal
    Selected_Capture_Menu = None #El problema se solucionó, solo es necesario declarar la variable como global en las funciones que la modifiquen

    #Vamos a hacer un botón para guardar la configuración
    Save_Config_Button = Button(root, text= "Guardar configuración en base de datos", command=save_config)
    Save_Config_Button.grid(row=8, column=0, padx=padding, pady=padding)

    #Vamos a hacer los botones para la captura
    New_Acq_Button = Button(root, text="Nueva adquisición", command=new_adq_func_button)
    New_Acq_Button.grid(row = 10, column=4, padx=padding, pady=padding)
    Redo_Acq_Button = Button(root, text="Rehacer adquisición", command=redo_adq_func_button)
    Redo_Acq_Button.grid(row=11, column=4, padx=padding, pady=padding)

    #Botones para guardar una captura y todas las capturas
    Save_Capture_Button = Button(root, text="Guardar captura individual", command= save_sample)
    Save_All_Captures_Button = Button(root, text="Guardar todas las capturas", command= save_all_captures)
    Save_Capture_Button.grid(row=10, column=6, padx=padding, pady=padding)
    Save_All_Captures_Button.grid(row=11, column=6, padx=padding, pady=padding)

    #Botón para el ploteo con Plotly
    Plot_with_Plotly_Button = Button(root, text="Plot con Plotly", command=interactive_external_plot_with_plotly)
    Plot_with_Plotly_Button.grid(row = 10, column=7, padx=padding, pady=padding)

    #Añadimos una label para ver los niveles
    Captured_Levels_Label = Label(root, text="Niveles")
    Captured_Levels_Label.grid(row=0, column= 11, padx=padding, pady=padding)

    #Vamos a añadir también una optionMenu para poder ver todos los niveles que hemos añadido
    #Añadimos primero un arreglo que guarde los niveles
    Current_Level_Index = 0 #Agregamos una variable para rastrear el nivel en el que estamos
    Captured_Levels_Array = ["Nivel 1"]
    Previous_Levels_Data = [] #Aquí guardamos los arreglos de data de capturas de niveles anteriores
    Previous_Levels_Time = [] #Aquí guardamos los arreglos de tiempo de las capturas de niveles anteriores
    Previous_Captures_Option_List = [] #Aquí guardamos los titulos o labels de las capturas de niveles anteriores
    #Procedemos a hacer la spinbox
    Captured_Levels_Var = StringVar(root)
    Captured_Levels_Var.set(Captured_Levels_Array[Current_Level_Index])
    Captured_Levels_OptionMenu = OptionMenu(root, Captured_Levels_Var, *Captured_Levels_Array)
    Captured_Levels_OptionMenu.grid(row=1, column=11, padx=padding, pady=padding)
    Captured_Levels_Var.trace("w", change_discharge_level)

    #Vamos a añadir un botón para hacer una nueva captura y evitar cerrar el programa cada que queremos realizar la captura de un nuevo nivel
    New_Level_Button = Button(root, text = "Capturar nuevo nivel", command=capture_new_level) #En el comando vamos a agregar un arreglo en el que hacemos el append de las capturas de cada nivel
    #Cada que hacemos el cambio o selección de nivel ploteamos las gráficas y cambiamos el nivel seleccionado como nivel actual
    New_Level_Button.grid(row = 2, column = 11, padx=padding, pady=padding)

    #Vamos a crear los widgets para obtener los tiempos de inicio y final
    Prefix_Options = ["s", "ms", "μs", "ns", "ps"]
    #Tiempos de captura de incio y final
    Init_Time_Label = Label(root, text="Tiempo Inicial:")
    Init_Time_Prefix_Var = StringVar(root)
    Init_Time_Prefix_Var.set(Prefix_Options[-1])
    Init_Time_OptionMenu = OptionMenu(root, Init_Time_Prefix_Var, *Prefix_Options)
    Init_Time_Value_Var = StringVar(root)
    Init_Time_Value_Var.set(-200) #Vamos a hacer el set a -200 y añadir los OptionMenu para los prefijos
    Init_Time_Value_Spinbox = Spinbox(root, from_=-500, to=500, increment=5, textvariable=Init_Time_Value_Var)
    Init_Time_Label.grid(row=12, column=4, padx=padding, pady=padding)
    Init_Time_Value_Spinbox.grid(row=12, column=5, padx=padding, pady=padding)
    Init_Time_OptionMenu.grid(row=12, column=6, padx=padding, pady=padding)

    End_Time_Label = Label(root, text="Tiempo Final")
    End_Time_Prefix_Var = StringVar(root)
    End_Time_Prefix_Var.set(Prefix_Options[3])
    End_Time_OptionMenu = OptionMenu(root, End_Time_Prefix_Var, *Prefix_Options)
    End_Time_Value_Var = StringVar(root)
    End_Time_Value_Var.set(60)
    End_Time_Value_Spinbox = Spinbox(root, from_=-500, to=500, increment=5, textvariable=End_Time_Value_Var)
    End_Time_Label.grid(row=13, column=4, padx=padding, pady=padding)
    End_Time_Value_Spinbox.grid(row=13, column=5, padx=padding, pady=padding)
    End_Time_OptionMenu.grid(row=13, column=6, padx=padding, pady=padding)

    #Mandamos la configuración inicial
    send_parameters_at_the_beginning()

    root.mainloop()

    #Cerramos los recursos 
    close_resources()