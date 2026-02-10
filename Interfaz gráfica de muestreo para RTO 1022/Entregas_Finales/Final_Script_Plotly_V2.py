#En esta versión del script vamos a mejorar el script anterior
#Mejoras
    #Se eliminan caracteríasticas que resultaban irrelevantes
    #Se aclara la lógica 
    #Se reduce el uso de recursos

#Como este script sí va a correr en terminal, agregamos prints
print("Inicializando programa ...")
print("Importando librerías ...")
#Importamos librerías
import os #Manejar directorios
import pandas as pd #Manejar archivos csv
import numpy as np #Manejar arreglos de manera eficiente
import matplotlib.pyplot as plt #Graficar datos
import pyvisa #Comunicación con NI GPIB_USB_HS
#from tkinter import * #Interfaz 
from tkinter import filedialog, Tk, messagebox
#import tkinter as tk
import nbformat
import plotly.express as px
import time #Manejar tiempos de espera

# Funciones
def condition_inputs(magnitude_in):
    magnitude_in = str(magnitude_in)
    prefixes = ["T", "G", "M", "k", "h", "da", "d", "c", "micro", "µ", "m", "n", "p", "f"]
    multipliers = [1e12, 1e9, 1e6, 1e3, 1e2, 1e1, 1e-1, 1e-2, 1e-6, 1e-6, 1e-3, 1e-9, 1e-12, 1e-15]
    acceptable_characters = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "e", "-"]

    final_value = None
    index = None
    #Se obtiene el multiplicador por el prefijo:
    for i in range(len(prefixes)):
        if prefixes[i] in magnitude_in:
            #Guaradmoas el indice y quitamos el sufijo
            index = i
            magnitude_in = magnitude_in.replace(prefixes[i], "")
        else:
            pass
    if index == None:
        multiplier = 1
    else:
        multiplier = multipliers[index]

    #Ahora obtenemos los caracteres válidos para transformar a número:
    numeric_part = ""
    for letter in magnitude_in:
        if letter in acceptable_characters:
            numeric_part += letter
        else:
            pass
    #Ya con nuestra parte numérica, procedemos a intentar transformarla a flotante
    try:
        numeric_part = float(numeric_part)
        final_value = numeric_part * multiplier
    except Exception as e:
        print("No se pudo acondicionar el valor, por favor ingresar uno válido")
        print(f"Valor ingresado originalmente: {magnitude_in}")
        print(f"Error: {e}")
    return final_value

#Iniciamos la comunicación con el Osc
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

#Adquisición
def acquire_data():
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
    time_array = np.linspace(start_time, end_time, len(data_row_array))

    #Hacemos un return del vector de tiempo y la data
    return time_array, data_row_array

#Ploteo
#Plot interactivo con Plotly
def interactive_external_plot_with_plotly(time_array, data_array, title):
    x = np.array(time_array)
    y = np.array(data_array)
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
        title= title,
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

#Hacemos una función para seleccionar un folder de guardado
def select_folder():
    root = Tk()
    root.call('wm', 'attributes', '.', '-topmost', True)
    root.withdraw()
    folder_selected = filedialog.askdirectory(title = "Selecciona un folder para guardar las capturas")
    root.destroy()
    return folder_selected

#Función para el guradado de data como csv
def save_data(data_array, save_path): #Pasamos el arreglo de data y la dirección de guardado
    #Pasamos el vector a columna
    #data_array = np.transpose(data_array)
    #Pasamos la data_array a un data frame de pandas
    df = pd.DataFrame(data_array)
    #Guardamos como csv
    df.to_csv(save_path, index=False, header=False)

#Cerramos la comunicación remota
def close_resources():
    rm = pyvisa.ResourceManager()
    rm.close()
    print("Recursos cerrados") 

#main()
#Interfaz o main()
print("Conectando con el Osciloscopio")
#Intentamos conectar con el Osc
RTO, GPIB = start_RTO()
#Si no se encuentra se saca un mensaje de error, de lo contrario abrimos la interfaz
if GPIB == None:
    window = Tk()
    window.call('wm', 'attributes', '.', '-topmost', True)
    window.withdraw()
    messagebox.showerror(title="Error de conexión", message="No fue posible conectar con el osciloscopio, verifique si este se encuentra conectado y/o encendido")
    window.destroy()
else:# Si se encuentra algún puerto GPIB
    csv_path = "presets.csv"
    #Creamos la base en caso de no encontrarla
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

        #Mandamos los parámetros que se puedan
    #Cargamos la base de datos
    df = pd.read_csv(csv_path, on_bad_lines="skip")
    
    df_list = []
    rows, cols = df.shape

    for i in range(rows):
        df_list.append(list(df.iloc[i]))

    #Obtenemos los headers
    Headers = list(df.columns.values)

    #Preguntamos si desea utilizar alguna configuración
    print("A continuación se meustran las configuraciones disponibles:")
    print(Headers)
    for i in range(len(df_list)):
        row_to_print = df_list[i]
        row_to_print = [str(row_to_print[j]) for j in range(len(row_to_print))]
        print(row_to_print)
    answer_yes_or_no = input("Desea utilizar alguna de las configuraciones? (S/N): ")
    while answer_yes_or_no not in "SsNn":
        answer_yes_or_no = input("Entrada no válida ingrese (S/N): ")
    #En caso de no, el set se hace manual
    if answer_yes_or_no in "Nn":
        #Establecemos los arreglos de parámetros y límites para cada uno de los parámetros
        Parameters = ["Resolución de Muestreo [ps]", "Escala Horizontal [ns]", "Escala Vertical [mV]",
                    "Posición [0-100]", "Trigger Line [ON, OFF]", "Trigger Level [mV]", "Channel Position"]
        Limits_or_options = [[1, 100], [10, 1000], [50, 1000],
                            [0, 100], ["ON", "OFF"], [50, 1000], [-5, 5]]
        
        Config_array = [] #Aquí hacemos el append de las configuraciones

        #Iteramos en cada parámetro para pedir el valor
        for i in range(len(Parameters)):
            print(f"Ingrese el valor para {Parameters[i]}")
            if i == 4:
                parameter_value = input(f"Ingrese alguna de las siguientes opciones: {Limits_or_options[i]}")
                while parameter_value not in Limits_or_options[i]:
                    parameter_value = input(f"Ingresa una opción válida, opciones: {Limits_or_options}")
            else:
                min_limit = Limits_or_options[i][0]
                max_limit = Limits_or_options[i][1]
                parameter_value = input(f"Ingrese un valor entero dentro de los siguientes límites: {Limits_or_options[i]}")
                #Vamos a tratar de pasarlos a entero para compararlo
                while True:
                    try:
                        parameter_value = int(parameter_value)
                        if min_limit <= parameter_value <= max_limit:
                            break
                        else:
                            parameter_value = input(f"Ingresar un valor dentro de los límites {Limits_or_options}: ")                        
                    except Exception as e:
                        parameter_value = input("Ingresar un valor numérico: ")
            #Hacemos el append
            Config_array.append(parameter_value)
  
    #En caso de sí, utilizamos alguno de los valores de la base de datos
    else:
        #Vamos a mostrar las configuraciones con sus indices
        print(f"[Indice] {Headers}")
        allowed_indexes = []
        for i in range(rows):
            row_to_print = df_list[i]
            row_to_print = [str(row_to_print[j]) for j in range(len(row_to_print))]
            print(f"[{i}], {row_to_print}")
            allowed_indexes.append(i)
        config_to_use = input("Ingresar el índice de la opción a utilizar: ")
        while True:
            try:
                config_to_use = int(config_to_use)
                if config_to_use in allowed_indexes:
                    break
                else:
                    config_to_use = input("Ingresar un indice válido: ")
            except Exception as e:
                config_to_use = input("Ingresar un valor numérico: ")
        
        Config_array = df_list[config_to_use] #Lo reasignamos para poder utilizar una sola variable "Config_array" para todo el programa

    #Ya de una u otra manera, tenemos el Config_array
    #Asignamos los valores a cada parámetro de manera individual a partir del arreglo
    Channel = 1
    Non_Wanted_Channel = 2
    Coupling = "DC"
    Channel_Impedance = 50
    Trigger_Event =  1
    Trigger_Mode = "NORM"
    Non_Wanted_Mode = "AUTO"
    Trigger_Type = "EDGE"
    View_Status = "ON"
    Waveform = 1

    #En el caso de los valores personalizables es necesario hacer una distinción si se obtienen por entrada manual o seleccionando alguna configuración
    if answer_yes_or_no in "Nn":
        Sampling_Res = float(Config_array[0])*1e-12 #Pasamos de ps a s
        Horizontal_Scale = float(Config_array[1])*1e-9 #Pasamos de ns a s
        Vertical_Scale = float(Config_array[2])*1e-3 #Pasamos de mV/div a V/div
        Trigger_Level = float(Config_array[5])*1e-3 #Pasamos de mV a V

    else:
        #En caso de haberlas obtenido de la base las pasamos así directo como van
        Sampling_Res = float(Config_array[0])
        Horizontal_Scale = float(Config_array[1])
        Vertical_Scale = float(Config_array[2])
        Trigger_Level = float(Config_array[5])

    #Las que no necesitan modificación las pasamos fuera de los condicionales 
    Time_Ref = int(Config_array[3])
    Trigger_Line = Config_array[4] 
    Channel_Pos = float(Config_array[6])

    #Vamos a imprimir los valores para poder hacer un debug
    #Debug
    #Imprimimos tipo y valor
    '''
    print("Parámetro, Valor, Tipo")
    print(f"Channel, {Channel}, {type(Channel)}")
    print(f"Non_Wanted_Channel, {Non_Wanted_Channel}, {type(Non_Wanted_Channel)}")
    print(f"Coupling, {Coupling}, {type(Coupling)}")
    print(f"Channel_Impedance, {Channel_Impedance}, {type(Channel_Impedance)}")
    print(f"Sampling_Res, {Sampling_Res}, {type(Sampling_Res)}")
    print(f"Horizontal_Scale, {Horizontal_Scale}, {type(Horizontal_Scale)}")
    print(f"Vertical_Scale, {Vertical_Scale}, {type(Vertical_Scale)}")
    print(f"Time_Ref, {Time_Ref}, {type(Time_Ref)}")
    print(f"Trigger_Event, {Trigger_Event}, {type(Trigger_Event)}")
    print(f"Trigger_Line, {Trigger_Line}, {type(Trigger_Line)}")
    print(f"Trigger_Mode, {Trigger_Mode}, {type(Trigger_Mode)}")
    print(f"Non_Wanted_Mode, {Non_Wanted_Mode}, {type(Non_Wanted_Mode)}")
    print(f"Trigger_Type, {Trigger_Type}, {type(Trigger_Type)}")
    print(f"Trigger_Level, {Trigger_Level}, {type(Trigger_Level)}")
    print(f"View_Status, {View_Status}, {type(View_Status)}")
    print(f"Waveform, {Waveform}, {type(Waveform)}")
    print(f"Channel_Pos, {Channel_Pos}, {type(Channel_Pos)}")
    '''


    #Mandamos todos los comandos que se puedan de una vez
    RTO.write("FORM:DATA ASCii") #Hacemos que los datos se manden en ASCII
    #Mandamos de una vez el view status
    RTO.write(f"SYST:DISP:UPD {View_Status}")
    #Dejamos encendido solo el canal 1
    RTO.write(f"CHAN{Channel}:STAT ON") #Prendemos el canal
    RTO.write(f"CHAN{Non_Wanted_Channel}:STAT OFF") #Prendemos el canal
    #Ajustamos el acoplamiento
    RTO.write(f"CHAN{Channel}:COUP {Coupling}")
    #Ajustamos la impedancia
    RTO.write(f"CHAN{Channel}:IMP {Channel_Impedance}")
    #Sampling Resolution
    RTO.write(f"ACQ:RES {Sampling_Res}")
    #Horizontal Scale
    RTO.write(f'TIM:SCAL {Horizontal_Scale}')
    #Vertical Scale
    RTO.write(f"CHAN{Channel}:SCAL {Vertical_Scale}")
    #Time Reference
    RTO.write(f"TIM:REF {Time_Ref}")
    #Channel Pos
    RTO.write(F"CHAN{Channel}:POS {Channel_Pos}")
    #Vamos con el trigger
    RTO.write(f"DISP:TRIG:LIN {Trigger_Line}") #Trigger lines
    RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}") #Trigger mode
    RTO.write(f"TRIG{Trigger_Event}:SOUR {Channel}") #Trigger source
    RTO.write(f"TRIG{Trigger_Event}:TYPE {Trigger_Type}") #Trigger type 
    RTO.write(f"TRIG{Trigger_Event}:LEV {Trigger_Level}") #Trigger level

    #Preguntamos por el número de capturas
    number_of_discharges = input("Ingresa el número de descargas a realizar: ")
    while True:
        try:
            number_of_discharges = int(number_of_discharges)
            break
        except Exception as e:
            number_of_discharges = input("Ingresar una entrada válida: ")
    
    #Hacemos un arreglo para guardar las capturas
    #Vamos a hacer un ciclo para ir capturando las descargas
    #Hacemos un vector para guardar las capturas y otro para duardar los tiempos
    all_conditioned_times = []
    all_conditioned_data = []

    cont = 0
    while cont < number_of_discharges:
        good_or_bad_capture = "O"
        while good_or_bad_capture not in "SsNn":
            print(f"Realizando descarga {cont+1}")
            #Mandamos algunos comandos para limpiar el Osc y preparar la adquisición
            RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
            time.sleep(0.1)
            RTO.write("SING")
            time.sleep(0.1)
            RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
            time.sleep(0.1)
            RTO.write("SING")
            capture_answer = input("Cuando haya realizado la descarga ingrese C: ")
            while capture_answer not in "Cc":
                capture_answer = input("Entrada inválida, ingresar C despues de haber realizado la descarga: ")
            #Buena captura o no
            #Hacemos la captura y mostramos los datos
            #Adquirimos la data
            time_array, data_row_array = acquire_data()
            #Verificamos que se encuentre dentro de los límites
            min_time_limit = time_array[0] #Primer elemento
            max_time_limit = time_array[-1] #ültimo elemento
            #Ploteamos
            interactive_external_plot_with_plotly(time_array, data_row_array, f"Descarga {cont+1}")
            #Preguntamos si la captura fue hecha de manera correcta
            good_or_bad_capture = input("La captura fue realizada de manera correcta? (S/N): ")
            while good_or_bad_capture not in "SsNn":
                good_or_bad_capture = input("Ingresar una entrada válida (S/N): ")
            if good_or_bad_capture in "Ss":
                #Pedimos tiempos de inicio y final
                while True:
                    try:
                        init_time = condition_inputs(input("Ingresar tiempo de inicio: "))
                        conditioned_data = [data_row_array[i] for i, time_value in enumerate(time_array) if init_time <= time_value]
                        #Obtenemos el primer valor de data y checamos que inicie en negativo
                        #También checamos que el tiempo de inicio sea mayor al límite inferior
                        if min_time_limit <= init_time:
                            if conditioned_data[0] >= 0:
                                print("La muestra correspondiente al tiempo de inicio no empieza en valores negativos por lo que puede que no sea útil en en el análisis ") 
                                confirm_time = input("Desea volver a indicar un tiempo de inicio? (S/N) ")
                                while confirm_time not in "SsNn":
                                    confirm_time = input("Ingresar una entrada válida (S/N): ")
                                if confirm_time in "Ss":
                                    print("Vamos a cambiar el tiempo debido a que los datos no inician en negativo")
                                else:
                                    break
                            else:
                                break
                        else:
                            print("Tiempo de inicio fuera de rango")
                    except Exception as e:
                        print(e)

                #Solo preguntamos por el tiempo final en la primera captura
                if cont == 0:
                    #Enter del tiempo final
                    while True:
                        try:
                            final_time = condition_inputs(input("Ingresar el tiempo final: "))
                            if final_time <= max_time_limit:
                                break
                            else:
                                print("Tiempo final fuera de rango")
                        except Exception as e:
                            print(e)
                    print("Selecciona un folder de guardado")
                    save_folder = select_folder()
                else:
                    pass
                
                #Recortamos datos
                #Hacemos un ciclo para comprobar que los datos se encuentren dentro de los límites
                conditioned_time = [time_value for time_value in time_array if init_time <= time_value <= final_time]
                conditioned_data = [data_row_array[i] for i, time_value in enumerate(time_array) if init_time <= time_value <= final_time]

                #Hacemos el append del vector de tiempo y de la data
                all_conditioned_times.append(conditioned_time)
                all_conditioned_data.append(conditioned_data)

                #Hacemos el guardado de una vez en la carpeta
                full_save_path = os.path.join(save_folder, f"{cont+1}.csv")
                save_data(conditioned_data, full_save_path)
                #Aumentamos contador
                cont += 1
            else:
                #Volvemos a  intentar la misma descarga
                print("Volviendo a intentar la descarga")
            good_or_bad_capture = ""

    #Ploteo al finalizar
    #Ya finalizadas las capturas procedemos a plotear las gráficas finales
    plt.figure(dpi=300)
    plt.title("Descargas")
    for i in range(len(all_conditioned_data)):
        plt.plot(all_conditioned_times[i], all_conditioned_data[i], label = f"Descarga {i+1}")
    plt.xlabel("Tiempo [s]")
    plt.ylabel("Voltaje [V]")
    plt.legend(loc="upper right")
    plt.grid(True, "both", "both")
    plt.show()

    #Desea repetir captura?
    #Preguntamos
    while True:
        repeat_answer = input("Desea repetir alguna captura? (S/N): ")
        while repeat_answer not in "SsNn":
            repeat_answer = input("Ingresar una entrada válida (S/N): ")
        if repeat_answer in "Nn":
            break
        else:
            #Ingresamos alguno de los indices 
            valid_indexes = [i+1 for i in range(len(all_conditioned_data))]
            selected_index = input(f"Ingresa el número de captura que desea repetir, capturas disponibles {valid_indexes}: ")
            while selected_index not in valid_indexes:
                try:
                    selected_index = int(selected_index)
                    #Verificamos que se encuentre dentro de los indices válidos
                    if selected_index not in valid_indexes:
                        selected_index = input(f"Ingrese un indice válido, indices: {valid_indexes} ")
                    else:
                        #Aquí ya debería cumplir las condiciones del while para salir del ciclo
                        pass
                except Exception as e:
                    selected_index = input("Ingresar una entrada numérica: ")

            #Preparamos para la captura
            RTO.write(f"TRIG{Trigger_Event}:MODE {Non_Wanted_Mode}")
            time.sleep(0.1)
            RTO.write("SING")
            time.sleep(0.1)
            RTO.write(f"TRIG{Trigger_Event}:MODE {Trigger_Mode}")
            time.sleep(0.1)
            RTO.write("SING")

            #Ingresamos la c para generar la captura
            capture_answer = input("Cuando haya realizado la descarga ingrese C: ")
            while capture_answer not in "Cc":
                capture_answer = input("Entrada inválida, ingresar C despues de haber realizado la descarga: ")
            #Recuperamos la data, acondicionamos y ponemos en el arreglo de all_data sustituyendo
            time_array, data_row_array = acquire_data()
            #Verificamos que se encuentre dentro de los límites
            min_time_limit = time_array[0] #Primer elemento
            max_time_limit = time_array[-1] #ültimo elemento
            #Ploteamos
            interactive_external_plot_with_plotly(time_array, data_row_array, f"Descarga {selected_index}")
            #Preguntamos si la captura fue hecha de manera correcta
            good_or_bad_capture = input("La captura fue realizada de manera correcta? (S/N)")
            while good_or_bad_capture not in "SsNn":
                good_or_bad_capture = input("Ingresar una entrada válida (S/N): ")
            if good_or_bad_capture in "Ss":
                #Pedimos tiempos de inicio y final
                while True:
                    try:
                        init_time = condition_inputs(input("Ingresar tiempo de inicio: "))
                        conditioned_data = [data_row_array[i] for i, time_value in enumerate(time_array) if init_time <= time_value]
                        #Obtenemos el primer valor de data y checamos que inicie en negativo
                        #También checamos que el tiempo de inicio sea mayor al límite inferior
                        if min_time_limit <= init_time:
                            if conditioned_data[0] >= 0:
                                print("La muestra correspondiente al tiempo de inicio no empieza en valores negativos por lo que puede que no sea útil en en el análisis ") 
                                confirm_time = input("Desea volver a indicar un tiempo de inicio? (S/N) ")
                                while confirm_time not in "SsNn":
                                    confirm_time = input("Ingresar una entrada válida (S/N): ")
                                if confirm_time in "Ss":
                                    print("Vamos a cambiar el tiempo debido a que los datos no inician en negativo")
                                else:
                                    break
                            else:
                                break
                        else:
                            print("Tiempo de inicio fuera de rango")
                    except Exception as e:
                        print(e)
                
                #Recortamos datos
                conditioned_time = [time_value for time_value in time_array if init_time <= time_value <= final_time]
                conditioned_data = [data_row_array[i] for i, time_value in enumerate(time_array) if init_time <= time_value <= final_time]
                
                #Sustituimos en el arreglo de all_conditioned_times y all_conditioned_data 
                index_to_change = selected_index - 1
                #Iteramos para modificar los arreglos
                aux_data_array = []
                aux_time_array = []

                for i in range(len(all_conditioned_data)):
                    if i == index_to_change:
                        aux_data_array.append(conditioned_data)
                        aux_time_array.append(conditioned_time)
                    else:
                        aux_data_array.append(all_conditioned_data[i])
                        aux_time_array.append(all_conditioned_times[i])

                #Procedemos a guardar la data
                full_save_path = os.path.join(save_folder, f"{int(selected_index)+1}.csv")
                save_data(conditioned_data, full_save_path)
                #Volvemos a plotear las capturas por si se desea capturar alguna otra vez
                plt.figure(dpi=300)
                plt.title("Descargas")
                for i in range(len(all_conditioned_data)):
                    plt.plot(all_conditioned_times[i], all_conditioned_data[i], label = f"Descarga {i+1}")
                plt.xlabel("Tiempo [s]")
                plt.ylabel("Voltaje [V]")
                plt.legend(loc="upper right")
                plt.grid(True, "both", "both")
                plt.show()

    #Cerrar recursos
    close_resources()
    