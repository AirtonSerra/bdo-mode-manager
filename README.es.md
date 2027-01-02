# 🎮 BDO Mode Manager

[Português](README.md) | [English](README.en.md) | **Español**

Aplicación para Windows con cuatro perfiles para Black Desert Online: **Patata**, **Semi Patata**, **DXVK - Normal** y **Original**. Los tres primeros usan DXVK, una capa que traduce DirectX 11 a Vulkan; Original elimina esa capa para restaurar el DirectX del juego.

**La distribución actual es un instalador `.exe`. No necesitas instalar Python ni Tkinter, ni descargar DLL por separado:** el paquete ya incluye todo lo que necesita el gestor.

## 📥 Descargar e instalar

1. Abre la página de [Releases](https://github.com/AirtonSerra/bdo-mode-manager/releases/latest).
2. En **Assets**, descarga el instalador `BDO-Mode-Manager-v<VERSIÓN>-Setup.exe`. **Source code (zip)** y **Source code (tar.gz)** son para desarrollo.
3. Ejecuta el instalador y autoriza la solicitud de administrador.
4. Lee el aviso de uso. Para avanzar, desplaza el texto hasta el final y marca la aceptación. Si no estás de acuerdo, cancela la instalación.
5. Elige la carpeta de destino y completa la instalación. El destino predeterminado es `Archivos de programa\BDO Mode Manager`.
6. Abre **BDO Mode Manager** desde el menú Inicio o desde el acceso directo del escritorio, que el instalador crea de forma predeterminada.

La aplicación se instala para todos los usuarios del equipo. No hace falta extraer un ZIP, ejecutar archivos `.vbs` ni configurar accesos directos a mano. La instalación silenciosa se rechaza porque el aviso debe leerse y aceptarse en pantalla.

El instalador y la aplicación siguen el idioma de Windows: portugués, inglés o español, e inglés para cualquier otro idioma. Puedes cambiar el idioma de la aplicación en **Configuración**.

## 🖥️ Requisitos

- Windows de 64 bits compatible con el instalador.
- Black Desert Online instalado, con acceso de escritura a su carpeta `bin64`.
- Tarjeta gráfica y controlador con soporte de Vulkan compatible con las DLL de DXVK incluidas.
- Permiso de administrador para instalar y desinstalar el gestor.

Python solo es necesario para trabajar con el código fuente o generar una nueva distribución. Esas instrucciones están en el [README de desarrollo](scripts/README.md), en portugués.

## ▶️ Cómo usarlo

1. Cierra Black Desert Online.
2. Abre el gestor. Reutiliza la ruta guardada si sigue siendo válida; si no, busca el juego en segundo plano y muestra el progreso.
3. Si no se encuentra el juego, usa **Cambiar carpeta** y selecciona la carpeta de instalación que contiene `bin64`.
4. Haz clic en **Aplicar** en el perfil que quieras. Tras el mensaje de éxito, abre el juego normalmente.
5. Para volver al DirectX original, cierra el juego y haz clic en **Aplicar** en el perfil **Original**.

| Perfil | Qué aplica |
|---|---|
| 🥔 **Patata** | DXVK/Vulkan con ajustes que reducen la calidad visual: LOD de texturas alto, MSAA desactivado y ajustes de teselación y filtrado anisotrópico. |
| **Semi Patata** | Simplificación más moderada de las texturas, que prioriza el rendimiento y conserva algunos detalles. Usa DXVK/Vulkan con LOD +3, adaptado de SEMIPOTATO.nip y validado en el juego. |
| 🖼️ **DXVK - Normal** | Texturas sin simplificación, con DXVK/Vulkan. Mantiene las demás opciones del perfil, incluidos los ajustes de rendimiento. |
| **Original** | Aspecto original de BDO, con DirectX y sin DXVK ni simplificación de texturas. Al seleccionarlo, se elimina DXVK si está instalado. |

**DXVK - Normal también usa Vulkan: no restaura el renderizado original de BDO.** Para volver al DirectX original, aplica **Original**. La mejora de rendimiento depende del hardware, del controlador y de la configuración del juego.

La aplicación impide aplicar y eliminar perfiles mientras detecta Black Desert abierto. Si no puede comprobar los procesos, tampoco modifica los archivos.

## 📁 Qué incluye el instalador

| Contenido | Finalidad |
|---|---|
| `BDO Mode Manager.exe` | Aplicación con interfaz gráfica. |
| Runtime de Python, Tcl/Tk y bibliotecas auxiliares | Permiten ejecutar el gestor sin instalar Python ni Tkinter. |
| `bin64/d3d11.dll` y `bin64/dxgi.dll` | DLL de DXVK destinadas a la carpeta `bin64` del juego. |
| `game_modes/Batata/dxvk.conf`, `game_modes/Semi Batata/dxvk.conf` y `game_modes/Normal/dxvk.conf` | Configuración de los perfiles Patata, Semi Patata y DXVK - Normal. Los nombres de las carpetas están en portugués. |
| `assets/` | Imágenes e icono de la aplicación. |
| `README.es.md`, `LICENSE` y `AVISO-DE-USO.es.txt` | Instrucciones, licencia y aviso de uso. |

El EXE instalado usa los archivos que lo acompañan. Mantén la carpeta de instalación completa y usa el instalador para elegir el destino, en lugar de mover solo el ejecutable.

## ⚙️ Cómo se modifican los archivos del juego

Al aplicar un perfil, el gestor coloca su `dxvk.conf` en la carpeta `bin64` del juego y copia las DLL que falten. **Las DLL que ya existen no se sobrescriben.** Los ejecutables originales del juego no se modifican.

Durante la aplicación, el gestor conserva temporalmente el contenido anterior de `dxvk.conf`. Si ocurre un fallo, intenta restaurarlo y eliminar las DLL copiadas en esa operación. Esa copia solo existe mientras se aplica; no es una copia de seguridad permanente de la instalación original.

Aplicar **Original** borra el `dxvk.conf` y los archivos del juego con los mismos nombres que las DLL incluidas en la `bin64` del gestor, actualmente `d3d11.dll` y `dxgi.dll`. Esto puede borrar DLL con esos nombres que ya estaban en el juego antes de usar la aplicación. Haz una copia de seguridad de la carpeta `bin64` original antes del primer uso. Original representa el juego sin DXVK y no tiene un `dxvk.conf` propio. También se reconoce en el primer inicio cuando el juego no tiene configuración ni DLL de DXVK.

## 🎨 Perfil activo e interfaz

El perfil **Activo** se identifica comparando las opciones del `dxvk.conf` instalado con los perfiles disponibles. Los comentarios, el orden de las opciones, los espacios alrededor y los saltos de línea no influyen.

Original aparece como activo cuando la carpeta del juego no tiene `dxvk.conf` ni DLL con los nombres que gestiona la aplicación. Las DLL sin configuración no se identifican como Original.

Cuando no hay una coincidencia única, la interfaz indica si la configuración falta, es personalizada o desconocida, es ilegible o no válida, o si hay perfiles equivalentes. Esto no confirma que el juego esté usando Vulkan.

En la pestaña **Configuración** puedes:

- elegir el tema **Igual que Windows**, **Claro** u **Oscuro**, que se aplica al momento;
- elegir el idioma: **Igual que Windows**, **Português**, **English** o **Español**;
- activar o desactivar la búsqueda de actualizaciones al abrir;
- después de aplicar un perfil, mantener el gestor abierto (predeterminado), minimizarlo o cerrarlo;
- después de aplicar un perfil, abrir el juego, siempre que el juego y el launcher estén cerrados: **No** (predeterminado), **Launcher** o **Mi archivo**. En la versión de Steam, el launcher lo abre la propia Steam y puede solicitar permiso de administrador. Usa **Mi archivo** si inicias el juego con un archivo propio (`.bat`, `.cmd`, `.vbs` o `.exe`), por ejemplo para definir los núcleos del procesador. Los archivos `.bat` y `.cmd` se abren como administrador, porque de lo contrario Windows no aplica esos núcleos al launcher. No se admiten accesos directos;
- minimizar a la bandeja de Windows, junto al reloj (desactivado de forma predeterminada). También se aplica al minimizar después de aplicar un perfil. Haz clic en el icono para volver a abrir la ventana, o usa el botón derecho para abrir o cerrar el gestor.

Solo se abre una instancia por sesión de Windows: al abrir el gestor de nuevo, la ventana existente pasa al frente y se restaura si estaba minimizada, incluso si ejecutas otra copia desde otra carpeta.

Para anclarlo a la barra de tareas, abre la aplicación, haz clic derecho en su icono de la barra y selecciona **Anclar a la barra de tareas**. Si tras actualizar el elemento anclado sigue apuntando a la versión anterior, desánclalo y ancla la versión actual.

## 🔄 Configuración, actualización y desinstalación

La ruta del juego y las preferencias se guardan por usuario en:

```text
%LOCALAPPDATA%\BDOModeManager\config.json
```

Este archivo está separado de la instalación y se conserva al actualizar y desinstalar. Si aún no existe, la aplicación intenta importar un `config.json` antiguo situado junto al ejecutable. Si la versión anterior estaba en otra carpeta, puede que tengas que seleccionar el juego de nuevo.

El gestor consulta en GitHub si hay nuevas versiones estables, en segundo plano al abrir, salvo que lo desactives en **Configuración**. Antes de consultar, borra los instaladores descargados por actualizaciones anteriores. También puedes usar **Buscar actualizaciones**. Cuando haya una versión nueva, haz clic en **Actualizar a X.Y.Z** y confirma.

En la actualización rápida, la aplicación descarga de la release oficial solo los archivos que cambiaron, comprueba el SHA-256 de cada uno, pide la autorización de Windows, reemplaza los archivos y se vuelve a abrir sola. Si algo falla durante el reemplazo, se restaura la versión anterior.

El instalador completo se usa cuando la actualización rápida no está disponible, por ejemplo si cambian los términos de uso o si la versión instalada aún no tiene esta función. En ese caso, la aplicación descarga el instalador oficial, comprueba el SHA-256 publicado y abre el asistente. El gestor solo se cierra cuando Windows acepta abrir el instalador. Autoriza la solicitud de administrador y completa los pasos y la aceptación en el asistente. No hay instalación silenciosa.

El instalador reutiliza la carpeta de la aplicación instalada y la configuración personal permanece en `%LOCALAPPDATA%\BDOModeManager`. Actualizar la aplicación no vuelve a aplicar perfiles ni modifica el juego automáticamente. Si la consulta o la descarga falla, la aplicación sigue abierta y permite intentarlo de nuevo. La descarga debe estar completa y superar la verificación de integridad, que se repite antes de la ejecución. También puedes descargar la release oficial y ejecutar el instalador manualmente.

Para desinstalar, usa la opción de Windows para quitar aplicaciones y cierra antes Black Desert y el gestor. El desinstalador solicita permiso de administrador, consulta las carpetas de BDO guardadas en la configuración de los usuarios y revisa su `bin64`. Si encuentra `dxvk.conf`, `d3d11.dll` o `dxgi.dll`, los borra antes de quitar el gestor. Esto también funciona con instalaciones antiguas, sin exigir un registro de quién colocó los archivos. Los demás archivos del juego se conservan. Los archivos con esos tres nombres se eliminan aunque ya existieran antes de usar la aplicación.

Se aceptan componentes ausentes y carpetas del juego eliminadas. Si el juego está abierto, el desinstalador pide cerrarlo. Los errores de permisos, una configuración no válida o un fallo en la limpieza interrumpen la desinstalación, con opción de reintentar; los archivos de la aplicación siguen disponibles para el nuevo intento. Si la carpeta del juego cambió, actualízala en el gestor antes de desinstalar.

## 🔧 Problemas comunes

- **Juego no encontrado:** usa **Cambiar carpeta** y selecciona la carpeta que contiene `bin64`.
- **Sin permiso para modificar el juego:** comprueba el acceso de escritura a la carpeta del juego. Si hace falta, abre el gestor como administrador.
- **Operación bloqueada con el juego abierto:** cierra Black Desert e inténtalo de nuevo.
- **Perfil personalizado o desconocido:** el `dxvk.conf` instalado no coincide con los perfiles disponibles. Aplicar un perfil reemplaza esa configuración.
- **Faltan archivos de la aplicación:** reinstala con el instalador para recuperar el paquete completo.

## 💬 Comentarios y soporte

¿Dudas, sugerencias o problemas? Usa **Enviar comentarios**, junto a las pestañas de la aplicación, o entra en el [Discord de BDO Mode Manager](https://discord.gg/v543T28Vpy).

## ⚠️ Aviso de uso

La aplicación es gratuita, de código abierto, y no tiene vínculo con Pearl Abyss ni autorización declarada de la operadora. El aviso incluido en el instalador informa de que el uso de DLL de terceros puede infringir las políticas de Black Desert Online y provocar advertencias, la suspensión o el bloqueo de la cuenta. Consulta las reglas oficiales antes de decidir usar el programa.

La compilación actual no tiene firma digital. Si Windows muestra una advertencia o la bloquea, comprueba que el archivo procede de la release del proyecto. El archivo `.exe.sha256` publicado junto al instalador permite verificar su integridad; no sustituye a una firma digital.

El texto completo de las condiciones acompaña a la instalación en [AVISO-DE-USO.es.txt](installer/AVISO-DE-USO.es.txt). El software se distribuye bajo la [Licencia MIT](LICENSE).
