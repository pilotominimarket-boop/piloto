# Enlace — Piloto 03

Aplicación local para pruebas en casa (Windows, VS Code, Python 3.11). **No desplegar en GitHub Pages**: necesita Python y SQLite. El ZIP no contiene la base privada ni claves del repositorio anterior. Al iniciar crea `datos/` localmente. El CSV de 99 referencias se importa automáticamente y no constituye inventario.

## Primera ejecución

1. Extrae el ZIP en una carpeta nueva (por ejemplo `Enlace_Piloto_03`). En VS Code abre esa carpeta, no el archivo suelto.
2. En la terminal PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe servidor.py
```

Alternativa: ejecutar `INICIAR_WINDOWS.bat`. El servidor imprime la URL `http://127.0.0.1:8765`, usuario `comercio`, contraseña y clave administrativa. Mantener privadas. Abre la URL en Edge o Chrome. No usar Live Server. Si el puerto está ocupado, detener el servidor anterior o iniciar con `--port 8766`.

## Escanear

- Inicio > icono de cámara en búsqueda. Permite cámara, enfoca un código completo y con buena iluminación. Puedes adjuntar una foto o escribir los dígitos (Enter también funciona en la búsqueda principal).
- Si existe en el catálogo local, se completa nombre, marca y formato. Asigna costo y precio, confirma identidad y guarda. El stock inicial contado es opcional; si no lo sabes déjalo vacío.
- Si falta, pulsa Buscar en catálogo abierto. Para evitar pulsarlo cada vez, activa la opción en Más > Importar catálogo (solo se envía el código al proveedor externo). Si no aparece, registra el nombre una vez. Los resultados positivos se guardan en el catálogo local.
- Guardar y escanear otro permite incorporar productos consecutivos. El lector usa la API del navegador o zxing-cpp local. La cámara requiere un contexto seguro (localhost en este computador). Un teléfono conectado a otra dirección necesita HTTPS confiable; no se ha habilitado ese acceso.
- No uses precios ni existencias reales del minimarket hasta comprobar la operación. Los datos de prueba del hogar deben mantenerse separados del futuro piloto.

## Ampliar referencias sin eliminar las existentes

Detén el servidor con Ctrl+C y ejecuta:

```powershell
.\.venv\Scripts\python.exe catalogo_chile.py --desde 2 --paginas 5
.\.venv\Scripts\python.exe servidor.py
```

Requiere Internet. Respeta las limitaciones de la API y preserva el CSV si falla; pueden aparecer duplicados entre páginas. No garantiza encontrar todos los productos. No hace falta importar manualmente después del reinicio. Más > Importar catálogo muestra el total y permite añadir CSV autorizados. Consulta CATALOGO_FUENTE.md.

## OCR y documentos

PDF digital: PyMuPDF. Imágenes impresas y PDF escaneado: Tesseract externo instalado con spa y eng, accesible en PATH (`tesseract --version`, `tesseract --list-langs`). Sin OCR se conserva el original y se permite revisión manual. No se garantiza reconocimiento de escritura manuscrita. La lectura de códigos de barras usa zxing-cpp y no necesita Tesseract.

## Datos y GitHub

Mantén un repositorio **privado nuevo** para el código limpio. Desactiva GitHub Pages y el flujo de publicación anterior. El ZIP anterior incluía claves y archivos SQLite: considera las claves comprometidas; eliminar archivos de un nuevo commit no los elimina del historial o de artefactos publicados. Revoca exposición de Pages, revisa artefactos y elimina el historial sensible siguiendo https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository . No publiques `datos/`, respaldos, credenciales ni documentos de clientes. El .gitignore no elimina archivos ya rastreados.

Para conservar datos locales anteriores: detener ambos servidores, hacer respaldo con el servidor anterior (`servidor.py backup`), copiar la carpeta local `datos` a la nueva carpeta **sin subirla a GitHub**, y ejecutar `servidor.py rotate-credentials` antes de iniciar. La copia limpia es preferible para las pruebas en casa. No reutilices las claves antiguas.

Para respaldar: `servidor.py backup`; para métricas internas: `servidor.py report` (anteponer el ejecutable Python del entorno). Los datos permanecen locales. No publicar métricas ni protocolo interno en un sitio público.

## Validación inicial

Prueba 5–10 envases reales, anota cuántos fueron identificados localmente, mediante API o manualmente; compara nombre y presentación. Cierra y reabre Enlace y comprueba que precios y catálogo persisten. Prueba también cerrar cámara y ventanas, fiado y retiro autorizado, factura XML y fotografía. No es aún un sistema de producción: faltan pruebas de uso real, seguridad independiente y acceso remoto.

Para opciones de acceso desde teléfonos y despliegue, consulta NUBE.md.
