#Importamos librerías
import numpy as np
import pandas as pd
from tkinter import Tk, filedialog, messagebox, Button, Spinbox, OptionMenu, StringVar, Label
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (FigureCanvasTkAgg, NavigationToolbar2Tk)
import pyvisa
import plotly.express as px
import os
import time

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
    canvas.get_tk_widget().grid(row=0, column=2, columnspan=8, rowspan=10, padx=padding, pady=padding)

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
    canvas.get_tk_widget().grid(row=0, column=10, columnspan=8, rowspan=10, padx=padding, pady=padding)
    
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
    Save_Capture_Values.set(All_Captures_Options_List[-1]) #Ultimo elemento de un arreglo
    Save_Capture_Menu = OptionMenu(root, Save_Capture_Values, *All_Captures_Options_List)
    Save_Capture_Menu.grid(row=1, column=1, padx=padding, pady=padding)
    #Ploteamos de manera individual
    plot_selected_capture()
    

#Hacemos un botón para volver a tomar una captura, esto para suplir una captura realizada y poder guardarla con el mismo nombre, no crear una nueva captura
def redo_capture():
    #Obtenemos el nombre de la captura que se quiere realizar otra vez
    selected_sample = Save_Capture_Values.get()
    #Hacemos la captura
    global All_Times, All_Captures, All_Captures_Options_List
    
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
    Save_Capture_Values.set(All_Captures_Options_List[index])
    plot_selected_capture()

#Clear Osc para la nueva captura
def clear_osc_capture():
    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    #Hacemos el messagebox para llamar la función de acquire_data al presionar Ok
    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de clic en aceptar")
    print(status)
    if status:  # True when OK is clicked
        acquire_data()
    

#Clear Osc para redo capture
def clear_osc_recapture():
    RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
    time.sleep(0.1)
    RTO.write("SING")
    time.sleep(0.1)
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
    time.sleep(0.1)
    RTO.write("SING")

    #Hacemos el messagebox para llamar la función de acquire_data al presionar Ok
    status = messagebox.askokcancel(title="Control de captura", message="Cuando haya realizado la captura, de clic en aceptar")
    print(status)
    if status:  # True when OK is clicked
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
    fig.show()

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
        multipliers = [1e-3, 1e-6, 1e-9, 1e-12]
        prefixes = ["ms", "µs", "ns", "ps"]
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

            #Ahora vamos a verificar que el primer elemento de la serie de datos comience en negativo
            #Si comienza en negativo, guardamos, de lo contrario mandamos un mensaje de que no se ha guardado ya que la muestra no inicia en valores negativos
            save_control = final_data_array[0]
            if save_control < 0:
                save_data(final_data_array, save_filepath)
                #Mandamos un mensaje de éxito en el guardado
                messagebox.showinfo(title="Guardado exitoso!!!", message="Se ha guardado la captura de manera exitosa")
            else:
                #Mandamos mensaje de error:
                messagebox.showwarning(title="Advertencia", message="Los datos se han guardado pero no inician en valores negativos por lo que la muestra pordía no ser útil para el servicio, intente cambiar el rango de tiempo")
            #Mandamos un mensaje comunicando al usuario que se ha guardado de manera correcta la data
            messagebox.showinfo(title="Guardado exitoso", message=f"Los datos han sido guardados de manera correcta en {save_filepath}")
        else:
            messagebox.showerror(title="Error", message="Los tiempos se encuentran fuera de los límites")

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
    multipliers = [1e-3, 1e-6, 1e-9, 1e-12]
    prefixes = ["ms", "µs", "ns", "ps"]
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
    #Vamos a hacer un arreglo para guardar los indices de aquellas muestras que no inician en valores negativos
    Non_negative_samples = []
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

            #Obtenemos los indices de las captura que no inician en valores negativos
            save_control = in_time_capture[0]
            if save_control > 0:
                #Hacemos el apprend del indice + 1
                Non_negative_samples.append(i+1)
            else:
                pass
        else:
            #Mandamos un aviso de que los tiempos no se encuentran dentro de los límites en x captura
            messagebox.showwarning(title="Error", message=f"Los tiempos seleccionados para la descarga {i+1} se encuentran fuera de los límites: min{min_time_limit}, max{max_time_limit}")
         #Checaos que haya capturas que no inicien en valores negativos
    if len(Non_negative_samples) > 0:
        messagebox.showwarning(title="Adevertencia", message=f"Las capturas se hen guardado de manera correcta pero hay algunas que no comienzan con valores negativos por lo que podrían resultar no útiles. Las capturas que no inician en valores negativos son las siguientes: {Non_negative_samples}")
    else:
        pass

#Interfaz
RTO, GPIB = start_RTO()
if GPIB != None:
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

    #Vamos a deretminar de una vez el canal, waveform type y modo
    Channel = 1
    Waveform = 1
    Trigger_Event = 1
    Trigger_Mode = "NORM"
    Non_Wanted_Mode = "EDGE"

    #Agregamos los botones de Local View y Remote Control
    Local_View_Button = Button(root, text="Local View", command=close_resources)
    Remote_Control_Button = Button(root, text="Remote Control", command=start_RTO)
    Local_View_Button.grid(row=0, column=0, padx=padding, pady=padding)
    Remote_Control_Button.grid(row=0, column=1, padx=padding, pady=padding)

    #Creamos el label de las descargas y su valor
    #El OptionMenu, set y grid se añaden hasta que se añade una captura para tener algo que seleccionar y no tener un error
    Discharge_Label = Label(root, text="Descarga:")
    Save_Capture_Values = StringVar(root)
    Discharge_Label.grid(row=1, column=0, padx=padding, pady=padding)
    Save_Capture_Values.trace("w", callback=plot_selected_capture)

    #Botones de Nueva Captura y Rehacer Captura
    New_Capture_Button = Button(root, text="Nueva Captura", command=clear_osc_capture)
    Redo_Capture_Button = Button(root, text="Rehacer Captura", command= clear_osc_recapture)
    New_Capture_Button.grid(row=2, column=0, padx=padding, pady=padding)
    Redo_Capture_Button.grid(row=2, column=1, padx=padding, pady=padding)

    #Tiempos
    prefixes = ["ms", "µs", "ns", "ps"]
    #Inicio
    Init_Time_Label = Label(root, text="Tiempo de inicio: ")
    Init_Time_Var = StringVar(root)
    Init_Time_Var.set("-200")
    Init_Time_Spinbox = Spinbox(from_=-500, to=500, increment=5, textvariable=Init_Time_Var)
    Time_Prefixes_1_Var = StringVar(root)
    Time_Prefixes_1_Var.set(prefixes[-1])
    Time_Prefixes_1_OptionMenu = OptionMenu(root, Time_Prefixes_1_Var, *prefixes)
    Init_Time_Label.grid(row=3, column=0, padx=padding, pady=padding)
    Init_Time_Spinbox.grid(row=4, column=0, padx=padding, pady=padding)
    Time_Prefixes_1_OptionMenu.grid(row=4, column=1, padx=padding, pady=padding)

    #Final
    End_Time_Label = Label(root, text="Tiempo Final:")
    End_Time_Var = StringVar(root)
    End_Time_Var.set("60")
    End_Time_Spinbox = Spinbox(from_=-500, to=500, increment=5, textvariable=End_Time_Var)
    Time_Prefixes_2_Var = StringVar(root)
    Time_Prefixes_2_Var.set(prefixes[2])
    Time_Prefixes_2_OptionMenu = OptionMenu(root, Time_Prefixes_2_Var, *prefixes)
    End_Time_Label.grid(row=5, column=0, padx=padding, pady=padding)
    End_Time_Spinbox.grid(row=6, column=0, padx=padding, pady=padding)
    Time_Prefixes_2_OptionMenu.grid(row=6, column=1, padx=padding, pady=padding)

    #Vamos con los botones para capturar
    #Captura Individual
    Save_Capture_Button = Button(root, text="Guardar captura individual", command=save_sample)
    Save_Capture_Button.grid(row=7, column=0, padx=padding, pady=padding)

    #Todas las capturas
    Save_All_Captures_Button = Button(root, text="Guardar todas las capturas", command=save_all_captures)
    Save_All_Captures_Button.grid(row=7, column=1, padx=padding, pady=padding)

    #Plot Interactivo con Plotly
    Interactive_Plotly_Plot_Button = Button(root, text="Plot interactivo con Plotly", command=interactive_external_plot_with_plotly)  
    Interactive_Plotly_Plot_Button.grid(row=8, column=0, padx=padding, pady=padding)

    root.mainloop()
    close_resources()    
else:
    root = Tk()
    root.call('wm', 'attributes', '.', '-topmost', True)
    root.withdraw()
    messagebox.showerror(title="Error de conexión", message="No fue posible conectar con el osciloscopio, verifique si este se encuentra conectado y/o encendido")