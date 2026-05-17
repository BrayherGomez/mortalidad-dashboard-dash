# Aplicación web interactiva para el análisis de mortalidad en Colombia (2019)

Autor: **Brayher Gómez Reyes**  
Curso: 2026-1 Aplicaciones | Actividad 4  

---

## 1. Introducción del proyecto

Esta aplicación web interactiva analiza la mortalidad en Colombia para el año 2019 utilizando Python, Plotly y Dash.  
El objetivo principal es ofrecer un tablero analítico accesible que permita explorar patrones de mortalidad por territorio, sexo, causa de muerte y ciclo de vida, apoyando procesos de análisis descriptivo y toma de decisiones.

La aplicación se alimenta de los microdatos de defunciones no fetales del DANE (EEVV 2019) y se despliega en una plataforma como servicio (PaaS) para garantizar su disponibilidad en línea.

---

## 2. Objetivo

**Objetivo general**

Desarrollar y desplegar una aplicación web dinámica que visualice de forma interactiva los datos de mortalidad en Colombia para 2019, facilitando la identificación de patrones demográficos y regionales mediante gráficos y tablas.

**Objetivos específicos**

- Representar la distribución de las muertes por departamento y municipio.
- Analizar la evolución mensual del número de muertes.
- Identificar las principales causas de muerte a nivel nacional.
- Comparar la mortalidad por sexo y por ciclo de vida (GRUPO_EDAD1).
- Publicar la aplicación en la nube utilizando un servicio PaaS.

---

## 3. Estructura del proyecto

```text
mortalidad_2019_dash/
├─ app.py                 # Código principal de la aplicación Dash
├─ requirements.txt       # Dependencias del proyecto
├─ Procfile               # Comando de ejecución (para Render / Railway)*
├─ data/
│   ├─ NoFetal2019.xlsx      # Defunciones no fetales 2019
│   ├─ CodigosDeMuerte.xlsx  # Catálogo de causas de muerte (CIE-10)
│   └─ Divipola.xlsx         # División político-administrativa (lat/lon)
└─ README.md              # Este documento
```

\*El archivo `Procfile` es opcional, dependiendo de la plataforma PaaS elegida.

---

## 4. Requisitos

Para ejecutar el proyecto se requiere:

- **Python** 3.9 o superior.
- Conexión a internet (para cargar la app en el navegador).
- Librerías de Python (instaladas desde `requirements.txt`):

  - `dash`
  - `plotly`
  - `pandas`
  - `openpyxl`
  - `gunicorn` (para despliegue en la nube)

Los archivos de datos deben estar ubicados en la carpeta `data/` con los nombres indicados.

---

## 5. Despliegue (ejemplo en Render)

La aplicación se despliega en la nube utilizando **Render** como plataforma PaaS.  
Pasos generales seguidos:

1. Creación del repositorio en **GitHub** con todo el código del proyecto.
2. Configuración del archivo `requirements.txt` con las dependencias del proyecto.
3. Creación del archivo `Procfile` con el siguiente contenido:

   ```text
   web: gunicorn app:server
   ```

4. Ingreso a Render y creación de un **Web Service** conectado al repositorio de GitHub.
5. Configuración de comandos:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:server`
6. Despliegue automático y obtención de una URL pública, por ejemplo:

   ```text
   https://mortalidad-2019-brayher.onrender.com
   ```

*(Reemplazar por la URL real generada al momento del despliegue).*

---

## 6. Software utilizado

- **Lenguaje:** Python
- **Framework de visualización web:** Dash (Plotly Dash)
- **Librería de gráficos:** Plotly
- **Procesamiento de datos:** Pandas
- **Lectura de archivos Excel:** openpyxl
- **Servidor WSGI para producción:** gunicorn
- **Plataforma PaaS:** Render (o equivalente: Railway, Google App Engine, AWS)

---

## 7. Instalación y ejecución local

1. Clonar el repositorio:

   ```bash
   git clone https://github.com/usuario/mortalidad_2019_dash.git
   cd mortalidad_2019_dash
   ```

2. (Opcional) Crear y activar un entorno virtual:

   ```bash
   python -m venv .venv

   # Windows
   .venv\Scripts\activate

   # Linux / macOS
   # source .venv/bin/activate
   ```

3. Instalar dependencias:

   ```bash
   pip install -r requirements.txt
   ```

4. Verificar que la carpeta `data/` contenga:

   - `NoFetal2019.xlsx`
   - `CodigosDeMuerte.xlsx`
   - `Divipola.xlsx`

5. Ejecutar la aplicación en modo local:

   ```bash
   python app.py
   ```

6. Abrir el navegador en:

   ```text
   http://127.0.0.1:8050/
   ```

---

## 8. Visualizaciones y explicaciones de resultados

La aplicación integra los siguientes elementos visuales, todos conectados a filtros interactivos por **departamento** y **sexo**:

1. **Mapa de distribución de muertes por departamento (2019)**  
   - Muestra la cantidad total de muertes por departamento, representadas mediante un mapa con marcadores proporcionales al número de casos.  
   - Permite identificar rápidamente los departamentos con mayor carga de mortalidad.

2. **Gráfico de líneas: muertes por mes**  
   - Representa el total de muertes por mes a lo largo de 2019.  
   - Facilita observar variaciones estacionales y posibles picos de mortalidad.

3. **Gráfico de barras: 5 ciudades más violentas**  
   - Visualiza las 5 ciudades con mayor número de muertes asociadas a homicidios (códigos CIE-10 seleccionados para violencia).  
   - Permite identificar territorios con mayor carga de mortalidad violenta.

4. **Gráfico circular: 10 ciudades con menor mortalidad**  
   - Muestra las 10 ciudades con menor número de muertes registradas en el año.  
   - Resalta municipios con índices de mortalidad relativamente bajos.

5. **Gráfico de barras apiladas: muertes por sexo y departamento**  
   - Compara el número de muertes de hombres y mujeres en cada departamento.  
   - Permite evaluar diferencias de mortalidad por género a nivel territorial.

6. **Histograma por ciclo de vida (GRUPO_EDAD1)**  
   - Agrupa las muertes según las categorías de edad definidas (neonatal, infantil, niñez, adolescencia, juventud, adultez, vejez, longevidad, edad desconocida).  
   - Ayuda a identificar en qué etapas del ciclo de vida se concentra la mayor mortalidad.

7. **Tabla: Top 10 causas de muerte**  
   - Presenta las 10 principales causas de muerte en Colombia para 2019, con:
     - Código CIE-10
     - Descripción de la causa
     - Total de casos
   - Permite reconocer las causas más relevantes en términos de carga de mortalidad.

---

## 9. Conclusiones generales (resumen)

- La aplicación demuestra cómo Python, Plotly y Dash permiten construir tableros interactivos basados en datos oficiales del DANE.
- El uso de filtros y gráficos complementarios facilita una exploración intuitiva de la mortalidad por región, sexo, causa y edad.
- El despliegue en una plataforma PaaS garantiza la accesibilidad en línea, cumpliendo con los requisitos de la actividad académica.

---

## 10. Datos y fuentes

- **NoFetal2019.xlsx** – Defunciones no fetales 2019 (EEVV – DANE).  
- **CodigosDeMuerte.xlsx** – Catálogo CIE-10 de causas de muerte.  
- **Divipola.xlsx** – División político-administrativa de Colombia (departamentos y municipios con coordenadas geográficas).

Estos archivos fueron suministrados en el contexto académico de la actividad y se utilizan exclusivamente con fines educativos.
