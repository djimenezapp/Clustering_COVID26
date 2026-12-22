// Cifras del manuscrito y resultados de su revisión.
const ART = {
  // K, silueta, Davies-Bouldin, Calinski-Harabasz, inercia, estabilidad entre corridas
  K: [[2,.968,.390,2144,4397,.29],[3,.673,.433,4273,1836,.99],[4,.672,.238,4276,1321,.97],[5,.689,.380,5163,873,.94],[6,.648,.453,5743,647,.77],[7,.579,.470,6528,484,.83],[8,.589,.524,7045,389,.81],[9,.522,.538,7557,320,.63],[10,.518,.532,8117,267,.60]],
  // Porcentaje de alta severidad por perfil, con los conteos de la base
  alta: [.7,.7,.7,1.3,2.2,11.1,2.8,12.6,100],
  poblaciones: [
    ["Tabla de perfiles", 14732296, "Suma de la columna Cases. Casi el doble de los 7.5 millones de confirmados oficiales a marzo de 2023: incluye no confirmados o hay duplicados."],
    ["Figuras de comorbilidades", 2759677, "Suma de las barras. Media de 0.41 comorbilidades y mediana 0."],
    ["Resumen e histogramas", 58497, "Media de 59.25 años y 1.86 comorbilidades; nadie con severidad 0. Parece un subgrupo grave."],
    ["Municipios agrupados", 2450, "La unidad del PCA y del agrupamiento."]],
  ncom: [2029088,459353,183419,63626,17461,4943,1288,249,73,177],
  prev: [["Hipertensión",11.6],["Diabetes",8.6],["Obesidad",7.7],["Tabaquismo",4.8],["Asma",2.5],["Enf. cardiovascular",1.6],["Enf. renal crónica",1.4],["EPOC",1.3],["Inmunosupresión",1.2]],
  pares: [["Diabetes + hipertensión",134204],["Hipertensión + obesidad",66401],["Diabetes + obesidad",46487],["Hipertensión + renal",26815],["Obesidad + tabaquismo",24622],["Hipertensión + cardiovascular",24049],["Hipertensión + tabaquismo",23119],["Diabetes + renal",21005],["EPOC + hipertensión",18526],["Diabetes + tabaquismo",18022]],
  dic: [["Edad","EDAD","Media municipal en años; se descartan edades fuera de 0 a 120"],["Comorbilidades","DIABETES, EPOC, ASMA, INMUSUPR, HIPERTENSION, CARDIOVASCULAR, OBESIDAD, RENAL_CRONICA, TABAQUISMO","Suma de nueve condiciones por paciente (0 a 9), promediada por municipio"],["Severidad","NEUMONIA, UCI, INTUBADO","Suma por paciente (0 a 3), promediada por municipio"],["Alta severidad","Derivada de severidad","Proporción de pacientes con índice de 2 o más (por confirmar)"],["Defunción","FECHA_DEF","Proporción de registros con fecha de defunción válida"]],
  figuras: [
    ["Metodología",1,"Seis fases, igual que el texto."],["Preparación de datos",0,"Menciona «Hotspots», que el artículo no analiza."],["Histogramas municipales",0,"Salen de promedios truncados a enteros."],["Correlaciones",0,"Se recalcula con los promedios sin truncar."],["Plano PC1–PC2",0,"Dos municipios de un caso estiran la escala."],["K-means",0,"Repetir con los datos nuevos."],["Fuzzy C-means",0,"Repetir con los datos nuevos."],["Mapa de K-means",0,"Usa perfiles de una corrida anterior."],["Mapa de Fuzzy C-means",0,"Usa perfiles de una corrida anterior."],["Caja de comorbilidades",0,"Usa 2.76 millones de registros, no 58,497."],["Número de comorbilidades",0,"La barra de 9 (177 casos) está dibujada demasiado alta."],["Pares de comorbilidades",0,"Otra población; rehacer con r3."],["Prevalencias",0,"Otra población; rehacer con r3."],["Edad estandarizada",0,"La línea de la media está cerca de 45 y debe ir en 59.25."],["Comorbilidades estandarizadas",0,"La media impresa es 1.86; las barras dan 1.95."],["Severidad estandarizada",0,"La línea de la media no está en 1.96."],["Comorbilidades por perfil",0,"Un grupo tiene 100 % de asma: es un agrupamiento de pacientes, no de municipios."],["Cargas del PCA",0,"Repetir: dos variables casi no tienen datos."],["Proyección por perfil difuso",0,"Repetir con los datos nuevos."],["Mapa de pertenencia",0,"Usa una corrida anterior."]],
  pendientes: [
    ["alcance","Definir el alcance y el periodo","Nacional u Oaxaca. El manuscrito dice 2020–2024, pero la base SIGES tiene tablas de 2020 a 2023 y Drive, de 2020 a 2022."],
    ["sql","Calcular los indicadores nacionales","Hecho para 2020–2022: 7,267,388 casos confirmados en 2,450 municipios. Guardado en resultados/ del repositorio."],
    ["poblacion","Dejar una sola población en todo el artículo","Ninguna población de 2020–2022 da 14,732,296, 2,759,677 ni 58,497. Conviene sustituirlas por los 7,267,388 confirmados."],
    ["severidad","Confirmar el índice de severidad","Neumonía, UCI e intubación (0 a 3), y alta severidad como índice de 2 o más."],
    ["minimo","Fijar un mínimo de casos por municipio","567 de los 2,450 municipios tienen menos de 30 casos confirmados. Los resultados guardados usan 30."],
    ["k","Volver a elegir K","Las métricas eligen 2 grupos en K-means, K-means++, C-means y Fuzzy C-means. K = 3 es una alternativa estable si se justifica por interpretación. Falta decidir."],
    ["modelo","Repetir PCA, K-means y Fuzzy C-means","Hecho para K de 2 a 10. Falta pasarlo al manuscrito."],
    ["figuras","Rehacer las figuras","19 de 20 cambian con los datos nuevos."],
    ["mapas","Rehacer los tres mapas en QGIS","Al final, con los perfiles definitivos."],
    ["texto","Actualizar resultados y discusión","Revisar «clear linear structure» y «strong correlations»: la correlación máxima es 0.45."]],
  cambios: ["Introducción y Related Work: citas reasignadas a lo que cada trabajo hace y cinco referencias nuevas, cuatro con datos de México.","La brecha se plantea como composición clínica del municipio, no como nivel individual.","Índice de severidad con tres componentes en todo el texto.","Tabla de selección de K: la columna Calinski–Harabasz tenía los valores de la inercia; ya tiene el índice correcto.","Tabla de perfiles: el pie decía medias sin ponderar; son ponderadas por casos.","Notas internas eliminadas del texto y de la bibliografía.","El proyecto compila sin errores de LaTeX."]
};
