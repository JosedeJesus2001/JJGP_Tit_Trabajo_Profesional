#Importamos librerías
import os  # Manejar directorios
import pandas as pd  # Manejar archivos csv
import numpy as np  # Manejar arreglos de manera eficiente
import matplotlib.pyplot as plt  # Graficar datos
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (FigureCanvasTkAgg, NavigationToolbar2Tk)
import pyvisa  # Comunicación con NI GPIB_USB_HS
from tkinter import messagebox, filedialog, Tk, Label, Spinbox, Button, OptionMenu, StringVar
import time  # Manejar tiempos de espera
import nbformat
import plotly.express as px
from bokeh.plotting import figure, show
from bokeh.models import ColumnDataSource, HoverTool
import math

#Funciones
#Función de ploteo de todos los datos
def plot_samples():
    plot_figure = Figure(figsize=(6, 6), dpi=100)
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
    canvas.get_tk_widget().grid(row=10, column=8, columnspan=8, padx=padding, pady=padding)

def plot_selected_capture(*args):
    plot_figure = Figure(figsize=(6, 6), dpi=100) #Hacemos la figura
    plot = plot_figure.add_subplot(111)

    #Obtenemos la captura y el tiempo correspondiente a la selección que realizamos
    selected_discharge = Save_Capture_Values.get()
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
    canvas.get_tk_widget().grid(row=10, column=0, columnspan=8, padx=padding, pady=padding)
    
#Función para conectar con el osciloscopio
#Esta función se ejecuta al iniciar el programa o al dar click en el botón de Remote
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

#Función para cerrar los recursos 
def acquire_data():
    global All_Times, All_Captures, All_Captures_Options_List
    channel = Channel_Values.get()
    waveform = Waveform_Type_Values.get()

    header = RTO.query(f"CHAN{channel}:WAV{waveform}:DATA:HEAD?")
    data = RTO.query(f"CHAN{channel}:WAV{waveform}:DATA:VAL?")
    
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
    Save_Capture_Values.set(All_Captures_Options_List[-1]) #Ultimo elemento de un arreglo
    Save_Capture_Menu = OptionMenu(root, Save_Capture_Values, *All_Captures_Options_List)
    Save_Capture_Menu.grid(row=0, column=5, padx=padding, pady=padding)
    #Ploteamos de manera individual
    plot_selected_capture()
    

#Hacemos un botón para volver a tomar una captura, esto para suplir una captura realizada y poder guardarla con el mismo nombre, no crear una nueva captura
def redo_capture():
    #Obtenemos el nombre de la captura que se quiere realizar otra vez
    selected_sample = Save_Capture_Values.get()
    #Hacemos la captura
    global All_Times, All_Captures, All_Captures_Options_List
    channel = Channel_Values.get()
    waveform = Waveform_Type_Values.get()
    
    header = RTO.query(f"CHAN{channel}:WAV{waveform}:DATA:HEAD?")
    data = RTO.query(f"CHAN{channel}:WAV{waveform}:DATA:VAL?")
    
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
    Save_Capture_Values.set(All_Captures_Options_List[index])
    plot_selected_capture()
 
#Clear Osc para la nueva captura
def clear_osc_capture():
    Trigger_Event = 1
    Mode = Trigger_Mode_Values.get()
    if Mode == "NORM":
        Non_Wanted_Mode = "AUTO"
    elif Mode == "AUTO":
        Non_Wanted_Mode = "NORM"
    else:
        pass
    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    #Hacemos el messagebox para llamar la función de acquire_data al presionar Ok
    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de click en aceptar")
    print(status)
    if status: #True solo si aceptar
        acquire_data()
    

#Clear Osc para redo capture
def clear_osc_recapture():
    Trigger_Event = 1
    Mode = Trigger_Mode_Values.get()
    if Mode == "NORM":
        Non_Wanted_Mode = "AUTO"
    elif Mode == "AUTO":
        Non_Wanted_Mode = "NORM"
    else:
        pass
    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    #Hacemos el messagebox para llamar la función de acquire_data al presionar Ok
    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de click en aceptar")
    print(status)
    if status:
        redo_capture()


#Cerramos la comunicación remota
def close_resources():
    rm = pyvisa.ResourceManager()
    rm.close()
    print("Recursos cerrados") 

#Vamos a hacer una función de ploteo externo para ver la muestra de manera interactiva
def interactive_external_plot_with_plotly():
    selected_sample = Save_Capture_Values.get()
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
        width=1200,  # Width of the graph
        height=800,  # Height of the graph
        title= "Descarga",  #Save_Capture_Values.get()
        title_x=0.5,  # Center the title
        margin=dict(
            t=50,  # Top margin
            b=50,  # Bottom margin
            l=50,  # Left margin
            r=50   # Right margin
        ),
        autosize=True,  # Automatically adjust size
        xaxis=dict(
            range=[min(x), max(x)],  # Define the range for the x-axis (time array)
            title="Tiempo (s)",       # Title for the x-axis
            type="linear"             # Linear scale for x-axis (can also be "log" for log scale)
        ),
        yaxis=dict(
            range=[min(y) - 0.1*(max(y) + min(y)), max(y) + 0.1*(max(y) + min(y))],  # Set the range for the y-axis based on the data
            title="Voltaje (V)",     # Title for the y-axis
            type="linear"            # Linear scale for y-axis (can also be "log" for log scale)
        )
    )

    # Show the Plotly figure (interactive)
    fig.show()

def interactive_external_plot_with_bokeh():
    selected_sample = Save_Capture_Values.get()
    for i in range(len(All_Captures_Options_List)):
        if selected_sample == All_Captures_Options_List[i]:
            sample_index = i
            break
    # Correct the y-axis to use voltage data, not time
    selected_sample = All_Captures[sample_index]
    selected_time = All_Times[sample_index]

    x = np.array(selected_time)
    y = np.array(selected_sample)  # Corrected: Using voltage data for y

    x_array = x.flatten()
    y_array = y.flatten()

    def format_hover_value_seconds(x): 
        magnitude = math.log10(abs(x))
        if magnitude >= 0:  # Seconds (s)
            return f"{x:.2f} s"
        elif magnitude >= -3:  # Milliseconds (ms)
            return f"{x * 1e3:.2f} ms"
        elif magnitude >= -6:  # Microseconds (µs)
            return f"{x * 1e6:.2f} µs"
        elif magnitude >= -9:  # Nanoseconds (ns)
            return f"{x * 1e9:.2f} ns"
        elif magnitude >= -12:  # Picoseconds (ps)
            return f"{x * 1e12:.2f} ps"
        else:  # Femtoseconds (fs)
            return f"{x * 1e15:.2f} fs"
        
    def format_hover_value_voltage(y):
        magnitude = math.log10(abs(y))
        if magnitude >= 0:  # Voltage (V)
            return f"{y:.2f} V"
        elif magnitude >= -3:  # Millivolts (mV)
            return f"{y * 1e3:.2f} mV"
        else:  # Microvolts (µV)
            return f"{y * 1e6:.2f} µV"

    source = ColumnDataSource(data={'x': x_array, 'y': y_array})

    # Add formatted values to the source
    source.add([format_hover_value_seconds(x) for x in x_array], 'formatted_x')
    source.add([format_hover_value_voltage(y) for y in y_array], 'formatted_y')

    # Layout adjustments
    p = figure(title="Descarga", 
               x_axis_label='Time [s]', y_axis_label='Voltage [V]', 
               width=1280, height=720)

    p.line(x='x', y='y', source=source, line_width=4, line_color="blue")

    hover = HoverTool()
    hover.tooltips = [
        ("x", "@formatted_x"),  # Display formatted x values with time suffix
        ("y", "@formatted_y")   # Display formatted y values
    ]

    p.add_tools(hover)
    show(p)

#Vamos a hacer la función save_data que es utilizada por la función save_sample()
def save_data(data_array, save_path): #Pasamos el arreglo de data y la dirección de guardado
    #Pasamos el vector a columna
    #data_array = np.transpose(data_array)
    #Pasamos la data_array a un data frame de pandas
    df = pd.DataFrame(data_array)
    #Guardamos como csv
    df.to_csv(save_path, index=False, header=False)



#Vamos a guardar la info con el botnón de save
def save_sample():
    selected_sample = Save_Capture_Values.get()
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
        start_time = float(Init_Time_Spinbox.get())
        end_time = float(End_Time_Spinbox.get())
        #Aquí multiplicamos por los sufijos
        #Obtenemos el valor de los sufijos
        sufijo_start_time = Time_Prefixes_1_Var.get()
        sufijo_end_time = Time_Prefixes_2_Var.get()
        #Buscamos los multiplicadores que les corresponden
        prefixes = ["s", "ms", "µs", "ns", "ps", "fs"]
        multipliers = [1, 1e-3, 1e-6, 1e-9, 1e-12, 1e-15]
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
            #Mandamos un mensaje comunicando al usuario que se ha guardado de manera correcta la data
            messagebox.showinfo(title="Guardado exitoso", message=f"Los datos han sido guardados de manera correcta en {save_filepath}")
        else:
            messagebox.showwarning(title="Error", message="Los tiempos se encuentran fuera de los límites")

    except Exception as e:
        #Mandamos un mensaje
        messagebox.showwarning(title="Error", message=f"{e}")

#Ahora vamos con el botón para guardar todas las muestras
def save_all_captures():
    #Seleccionamos el folder para el guardado de la data
    #Vamos a obtener los valores de start_time y end_time junto con los multiplicadores
    start_time = float(Init_Time_Spinbox.get())
    end_time = float(End_Time_Spinbox.get())
    #Aquí multiplicamos por los sufijos
    #Obtenemos el valor de los sufijos
    sufijo_start_time = Time_Prefixes_1_Var.get()
    sufijo_end_time = Time_Prefixes_2_Var.get()
    #Buscamos los multiplicadores que les corresponden
    multipliers = [1, 1e-3, 1e-6, 1e-9, 1e-12, 1e-15]
    prefixes = ["s", "ms", "µs", "ns", "ps", "fs"]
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
        else:
            #Mandamos un aviso de que los tiempos no se encuentran dentro de los límites en x captura
            messagebox.showwarning(title="Error", message=f"Los tiempos seleccionados para la descarga {i+1} se encuentran fuera de los límites: min{min_time_limit}, max{max_time_limit}")

#Función para el botón de eliminar descarga
def delete_discharge():
    global All_Captures, All_Times, All_Captures_Options_List
    discharge_to_delete = Save_Capture_Values.get()

    aux_all_captures = []
    aux_all_times = []
    aux_all_captures_option_list = []

    for i in range(len(All_Captures_Options_List)):
        if All_Captures_Options_List[i] != discharge_to_delete:
            aux_all_captures.append(All_Captures[i])
            aux_all_times.append(All_Times[i])
            aux_all_captures_option_list.append(All_Captures_Options_List[i])

    All_Captures = aux_all_captures
    All_Times = aux_all_times  # Corrected here
    All_Captures_Options_List = aux_all_captures_option_list

    #Ploteamos en la gráfica donde están todas las muestras
    plot_samples()

#GUI
RTO, GPIB = start_RTO()
if GPIB != None:

    # Parte principal
    root = Tk()
    #root.call('wm', 'attributes', '.', '-topmost', True)
    root.title("Interfaz 1: Adquisición de datos")
    root.geometry("1500x850")
    root.resizable(True, True)
    padding = 5

    #Al iniciar intentamos abrir los recursos
    #Ponemos la vizualización
    RTO.write("SYST:DISP:UPD ON")

    # Vamos a hacer una prueba graficando  
    All_Captures = []  # Aquí vamos a hacer el append de las capturas
    All_Times = []  # Aquí ponemos los vectores de tiempo según las capturas realizadas
    All_Captures_Options_List = []

    # Declaramos las opciones
    Trigger_Mode_List = ["NORM", "AUTO"]  # Modo del trigger
    Waveform_Type_List = [1, 2, 3]  # Waveform Type
    Channel_List = [1, 2]  # Canal

    #Lista de sufijos para los tiempos
    prefixes = ["s", "ms", "µs", "ns", "ps", "fs"]

    # Labels
    Channel_Label = Label(root, text="Canal")
    Waveform_Type_Label = Label(root, text="Waveform")
    Trigger_Mode_Label = Label(root, text="Modo del Trigger")


    # Widgets (Modificadores)
    Channel_Values = StringVar(root)  # Channels
    Channel_Values.set(Channel_List[0])
    Channel_Menu = OptionMenu(root, Channel_Values, *Channel_List)

    Waveform_Type_Values = StringVar(root)  # Waveforms
    Waveform_Type_Values.set(Waveform_Type_List[0])
    Waveform_Type_Menu = OptionMenu(root, Waveform_Type_Values, *Waveform_Type_List)

    Trigger_Mode_Values = StringVar(root)  # Trigger Mode
    Trigger_Mode_Values.set(Trigger_Mode_List[0])
    Trigger_Mode_Menu = OptionMenu(root, Trigger_Mode_Values, *Trigger_Mode_List)

    #Tiempo
    #Label que va encima
    Init_Time_Label = Label(root, text="Tiempo de Inicio: ")
    End_Time_Label = Label(root, text="Tiempo Final")
    # Vamos a hacerlos números enteros con amplio rango y agregamos un multiplicador [s, ms, μs, ps]
    #Declaramos los valores por default
    Init_Time_Var = StringVar(root)
    Init_Time_Var.set("-200")
    End_Time_Var = StringVar(root)
    End_Time_Var.set("60")
    #Hacemos los Spinboxes
    Init_Time_Spinbox = Spinbox(from_=-500, to=500, increment=5, textvariable=Init_Time_Var)
    End_Time_Spinbox = Spinbox(from_=-500, to=500, increment=5, textvariable=End_Time_Var)
    #Hacemos el OptionMenu de los prefijos del tiempo de inicio
    Time_Prefixes_1_Var = StringVar(root)
    Time_Prefixes_1_Var.set(prefixes[4])
    Time_Prefixes_1_Menu = OptionMenu(root, Time_Prefixes_1_Var, *prefixes)
    #Ahora el optionMenu de los prefijos del tiempo final
    Time_Prefixes_2_Var = StringVar(root)
    Time_Prefixes_2_Var.set(prefixes[3])
    Time_Prefixes_2_Menu = OptionMenu(root, Time_Prefixes_2_Var, *prefixes)

    # Botones
    # Botón para conectar por remoto
    Remote_Button = Button(root, text="Remote Control", command=start_RTO)
    # Botón para liberar a local
    Local_Button = Button(root, text="Local View", command= close_resources)
    # Capturar descarga
    Capture_Button = Button(root, text="Nueva captura", command=clear_osc_capture) #Cambiamos por clear Osc y desplegar un messagebox
    # Eliminar captura
    #Delete_Capture_Button = Button(root, text="Eliminar", command= deleate_discharge)
    #Vamos a hacer un botón para poder realizar capturas otra vez
    Re_Capture_Button = Button(root, text= "Rehacer captura", command=clear_osc_recapture) #Cambiamos por clear Osc y desplegar un messagebox
    # Guardar captura
    Save_Capture_Button = Button(root, text="Guardar captura individual", command= save_sample)
    # Guardar todas las capturas
    Save_All_Captures = Button(root, text="Guardar todas las capturas", command= save_all_captures)

    #Vamos a hacer un botón para ver las gráfias de manera interactiva con Plotly
    Interactive_Plotly_Plot_Button = Button(root, text= "Plot con Plotly", command= interactive_external_plot_with_plotly)

    #Hacemos un plot interactivo ahora con Bokeh
    Interactive_Bokeh_Plot_Button = Button(root, text= "Plot con Bokeh", command= interactive_external_plot_with_bokeh)

    # Hacemos el label para el guardado de una captura en particular
    Save_Capture_Label = Label(root, text="Descarga: ")


    #Esta parte es para crear un optionMenu en el que se puede seleccionar una descarga en específico 
    # Vamos a hacer un OptionMenu para la captura que se desea guardar
    Save_Capture_Values = StringVar(root)
    #Save_Capture_Menu = OptionMenu(root, Save_Capture_Values, *All_Captures_Options_List)
    Save_Capture_Values.trace("w", callback=plot_selected_capture)


    #Vamos a crear un botón limpiar la pantalla del osciloscopio y otro para el ploteo interactivo
    #Clean_Osc_Button = Button(root, text= "Clear Osc", command=clean_osc)    

    
    # Los ponemos ahora en la ventana
    # Botones de Remote y Local
    Local_Button.grid(row=0, column=0, padx=padding, pady=padding)
    Remote_Button.grid(row=0, column=1, padx=padding, pady=padding)

    # Labels
    Channel_Label.grid(row=1, column=0, padx=padding, pady=padding)
    Waveform_Type_Label.grid(row=2, column=0, padx=padding, pady=padding)
    Trigger_Mode_Label.grid(row=3, column=0, padx=padding, pady=padding)

    # Widgets
    Channel_Menu.grid(row=1, column=1, padx=padding, pady=padding)
    Waveform_Type_Menu.grid(row=2, column=1, padx=padding, pady=padding)
    Trigger_Mode_Menu.grid(row=3, column=1, padx=padding, pady=padding)

    # Botones de las capturas
    # Iniciamos por el de capturar 
    # La row se mantiene, cambian las columnas
    Capture_Button.grid(row=2, column=4, padx=padding, pady=padding)
    #Vamos a añadir el botón para volver a hacer una captura
    Re_Capture_Button.grid(row=2, column=5, padx=padding, pady=padding)
    #Vamos a añadir los botones para el plot interactivo y limpiar el OSC
    #Clean_Osc_Button.grid(row=2, column=6, padx=padding, pady=padding)
    


    #Tiempo
    #Labels
    Init_Time_Label.grid(row=7, column=4, padx=padding, pady=padding)
    End_Time_Label.grid(row=7, column=6, padx=padding, pady=padding)
    #Spinboxes
    Init_Time_Spinbox.grid(row=8, column=4, padx=padding, pady=padding)
    End_Time_Spinbox.grid(row=8, column=6)
    #Multiplicadores
    Time_Prefixes_1_Menu.grid(row=8, column=5, padx=padding, pady=padding)
    Time_Prefixes_2_Menu.grid(row=8, column=7, padx=padding, pady=padding)


    # Ahora vamos a poner la parte de guardado selectivo
    Save_Capture_Label.grid(row=0, column=4, padx=padding, pady=padding)
    # Vamos con el MenuOption
    #Save_Capture_Menu.grid(row=0, column=5, padx=padding, pady=padding)
    # Botón de guardado
    Save_Capture_Button.grid(row=0, column=6, padx=padding, pady=padding)
    # Vamos a poner el de guardar todas las capturas
    Save_All_Captures.grid(row=1, column=6, padx=padding, pady=padding)

    #Botones de ploteo interactivo
    Interactive_Plotly_Plot_Button.grid(row = 0, column=8, padx=padding, pady=padding) #Plotly
    Interactive_Bokeh_Plot_Button.grid(row= 1, column=8, padx=padding, pady=padding) #Bokeh

    #Al inicio mandamos un clear
    #clean_osc()

    root.mainloop()
    close_resources()
else:
    #Desplegamos un mensaje de que el Osc no se encuentra conectado o no se reconoce
    root = Tk()
    root.call('wm', 'attributes', '.', '-topmost', True)
    root.withdraw()
    messagebox.showerror(title="Error de conexión", message="No fue posible conectar con el osciloscopio, verifique si este se encuentra conectado y/o encendido")