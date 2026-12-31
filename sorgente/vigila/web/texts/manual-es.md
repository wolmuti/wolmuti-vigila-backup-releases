Wolmuti Vigila Backup lee el buzón donde llegan los correos de las copias de seguridad de tus clientes y te avisa si una copia ha fallado, si necesita atención o si el correo no ha llegado. Funciona en Windows, macOS y Linux, en cinco idiomas.
> Esta es una versión **BETA gratuita**: puede contener errores. No te fíes solo de Wolmuti Vigila Backup: sigue comprobando las copias en los programas que las hacen y prueba de vez en cuando a restaurarlas.
## 1. Instalar
Descarga el programa solo desde wolmuti.com: la página propone el archivo adecuado para tu ordenador. Junto a los archivos están sus huellas SHA-256, para comprobar que la descarga está íntegra.
### Windows
Para Windows 10 (desde la versión 1809), Windows 11 y Windows Server 2019 o posteriores. Usa el archivo `Windows_x64_setup.exe`, o `Windows_arm64_setup.exe` si el ordenador tiene un procesador ARM: si te equivocas, el instalador te lo dice. Si aparece «Windows protegió su PC», pulsa Más información y luego Ejecutar de todas formas: el programa todavía no está firmado digitalmente. Una vez instalado, arranca con el ordenador, aunque nadie haya iniciado sesión.
### macOS
Para macOS 13 o posterior: un solo archivo, `macOS_universal.dmg`, para todos los Mac. Ábrelo, arrastra el programa a Aplicaciones y ábrelo desde ahí. La primera vez macOS puede bloquearlo: ve a Ajustes del Sistema, Privacidad y seguridad, baja y pulsa **Abrir igualmente**. A partir de entonces arranca cuando inicias sesión en el Mac.
### Linux
Para distribuciones con systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky y AlmaLinux 9, o posteriores. Los archivos `x64` son para procesadores Intel y AMD, `arm64` para los ARM.
- Ubuntu, Debian y Mint: `sudo apt install ./nombre-del-archivo.deb`
- Fedora, Rocky y AlmaLinux: `sudo dnf install ./nombre-del-archivo.rpm`
El programa se convierte en un servicio con su propio usuario, sin permisos de administrador. Estado: `systemctl status vigila-backup`.
### Versión portátil
Para Windows y Linux. Extrae el archivo en una carpeta y ejecuta `vigila.exe` (en Linux, `vigila`). Vigila las copias solo mientras la ventana está abierta y guarda los datos junto al programa, en la carpeta `Vigila Backup - dati`.
### Primer arranque
Se usa desde el navegador, en la dirección `http://localhost:8420`: también puedes abrirlo desde el menú Inicio, desde Aplicaciones o desde la lista de programas. Lee y acepta las condiciones. El idioma se cambia abajo a la derecha, el tema claro u oscuro en **[[nav.settings]]**.
¿Quieres ver cómo es antes de configurarlo? Pulsa **[[demo.start]]**: los clientes y los correos son inventados y desaparecen con **[[demo.stop]]**.
![Antes de empezar](vuoto)
## 2. Conectar el buzón
En **[[nav.settings]]** pulsa **[[settings.add_mailbox]]** y escribe servidor, usuario y contraseña. Al guardar, el programa prueba enseguida el acceso y te dice si funciona. Puedes conectar todos los buzones que quieras.
- **Gmail y Google Workspace**: servidor `imap.gmail.com`, con una contraseña de aplicación.
- **Microsoft 365**: pulsa **[[settings.add_microsoft]]** y sigue la parte de abajo. La contraseña se escribe solo en el sitio de Microsoft.
- **Otros proveedores**: usa el servidor IMAP que te indiquen.
El programa solo lee: no borra, no mueve y no marca los correos como leídos. La primera vez lee los últimos 7 días.
Si durante media hora no se puede leer un buzón, recibes un aviso: sin correos nadie puede saber cómo van las copias.
### Microsoft 365
Escribe un nombre y, si los correos llegan a un buzón compartido, su dirección. Después de **[[form.save]]** pulsa **[[microsoft.go]]** y accede con la cuenta que puede leer el buzón. El programa solo pide permiso para leer el correo (`Mail.Read`, o `Mail.Read.Shared` para los buzones compartidos): no puede eliminar, mover ni enviar nada.
Normalmente Microsoft 365 pide el consentimiento de un administrador, una sola vez por organización. El acceso se renueva solo; si el programa está apagado 90 días, si cambias la contraseña o si alguien lo retira, recibes un aviso y lo repites.
Si el programa pide el **[[microsoft.client_id]]**, un administrador registra la aplicación en Microsoft Entra (`entra.microsoft.com`):
- En Registros de aplicaciones crea un registro nuevo, para una sola organización o para varias.
- Como plataforma elige «Aplicaciones móviles y de escritorio», no Web, con la dirección de retorno `http://localhost/microsoft/return`.
- En Permisos de API añade los permisos delegados de Microsoft Graph `Mail.Read`, `offline_access`, `openid` y `profile`, más `Mail.Read.Shared` para los buzones compartidos. Después concede el consentimiento de administrador.
- Copia en el programa el ID de aplicación. Si la registraste para una sola organización, escribe también su dominio. No hace falta ningún secreto de cliente.
![Conectar un buzón](casella)
## 3. Elegir las copias que vigilar
Cada copia que vigilar es una **tarea**. Lo más rápido es partir de un correo ya recibido: en **[[unmatched.title]]** pulsa **[[unmatched.create]]** y encontrarás ya rellenos remitente, asunto y programa. Comprueba que el asunto no contenga partes que cambian cada día, como fechas o números.
- **[[jobform.match]]**: remitente, texto del asunto o texto del correo. Si rellenas más de un campo, deben cumplirse todos. Con `*@cliente.es` aceptas todas las direcciones de ese dominio.
- **[[jobform.when]]**: cada día, de lunes a viernes, los días que elijas, o al menos uno cada cierto número de horas. Si el correo no está a la hora prevista más la tolerancia, sale el aviso.
- **[[jobform.words]]**: solo hacen falta si el programa no entiende por sí solo si una copia ha salido bien.
![Una tarea nueva](job)
### Programas reconocidos
Veeam, Acronis, Synology, Proxmox, Duplicati y Windows Server Backup. Para todos los demás, scripts incluidos, el programa busca en el correo palabras como «fallido», «error» o «completado», en cinco idiomas.
## 4. Recibir los avisos
En **[[nav.settings]]** elige dónde recibirlos: **correo**, **Telegram** o **Microsoft Teams**, también a la vez. Para cada canal decides qué avisos enviar. Luego pulsa **[[settings.test]]**.
En **[[general.title]]** decides cada cuánto repetir un aviso mientras el problema siga y a qué hora recibir el resumen de las copias que revisar.
> Activa **Informe diario**: es un mensaje que llega cada día aunque todo vaya bien. Si un día falta, el ordenador que vigila las copias está apagado, sin red o parado, y no tiene otra forma de avisarte.
## 5. Usarlo cada día
![La página de inicio](oggi)
La página **[[nav.today]]** pone arriba lo que te necesita: rojo para las copias fallidas y los correos que faltan, naranja para las que hay que revisar, verde para las correctas. Junto al color está siempre la palabra.
![El detalle de una copia](dettaglio)
Abre una copia para leer el correo original y el historial. **[[job.ack]]** detiene los recordatorios de ese problema; **[[job.mute]]** detiene todos sus avisos durante un día.
![Los clientes](clienti)
En **[[nav.clients]]** encuentras todas las tareas con sus últimos 14 resultados y un campo de búsqueda. En **[[nav.log]]** ves todos los avisos y los que no se han podido enviar.
## 6. Datos y seguridad
Correos, historial, configuración y contraseñas se quedan en tu ordenador. Las contraseñas están cifradas, pero la clave está en el mismo ordenador, porque el programa tiene que leer el correo por sí solo: protege el ordenador y sus copias de seguridad. El archivo de correos no está cifrado.
Dónde están los datos:
- **Windows**: `C:\ProgramData\Vigila Backup`, accesible solo a los administradores
- **macOS**: `Biblioteca/Application Support/Vigila Backup`, en tu carpeta de inicio
- **Linux**: `/var/lib/vigila-backup`
Para guardarlo todo, detén el programa y copia la carpeta entera: hacen falta tanto `config.yaml` como `vigila.key`. Para llevar tus datos a otro programa pulsa **[[export.button]]** en **[[nav.settings]]**.
### Abrirlo desde otros ordenadores
Al principio la página solo se abre en el ordenador donde está instalado, y cualquiera que use ese ordenador puede abrirla. Para añadir una contraseña, o para llegar a ella desde la red, cambia la parte `web` del archivo `config.yaml` y reinicia el programa: con `host: 0.0.0.0` el usuario y la contraseña son obligatorios. La conexión no está cifrada: úsala solo en una red de confianza o a través de una VPN.
## 7. Actualizar, detener y desinstalar
**Actualizar**: descarga la nueva versión desde wolmuti.com e instálala encima de la anterior. La configuración y el historial se conservan, y el programa copia el archivo antes de cambiar su formato. En Windows, si la nueva versión no arranca, el instalador vuelve a poner la anterior. El programa comprueba una vez al día si hay una versión nueva, pero no se actualiza solo.
En Mac, si tenías la 0.2.0, mueve la antigua app `Vigila Backup` a la Papelera después de actualizar: ahora se llama `Wolmuti Vigila Backup`.
**Desinstalar**:
- **Windows**: Configuración, Aplicaciones, Wolmuti Vigila Backup, Desinstalar. Te pregunta si quieres eliminar también los datos.
- **macOS**: en **[[nav.settings]]** pulsa **[[settings.quit]]** y luego arrastra la app a la Papelera. Para eliminar también los datos, borra la carpeta indicada arriba.
- **Linux**: `sudo apt remove vigila-backup` conserva los datos, `sudo apt purge vigila-backup` los elimina. En Fedora y similares, `sudo dnf remove vigila-backup` los conserva: para eliminarlos, borra la carpeta indicada arriba.
## 8. Lo que todavía no se ha probado
- Los correos reales de cada programa de copias: el reconocimiento se ha probado con ejemplos. Comprueba los primeros resultados a mano.
- Los buzones de Microsoft 365 de organizaciones reales: la lectura se ha probado con un servidor de prueba que responde como el de Microsoft.
- La instalación en ordenadores distintos de los usados en las pruebas automáticas.
- Un uso prolongado con muchos buzones y muchos clientes.
## 9. Asistencia
En **[[nav.support]]** puedes escribir a wolmuti directamente desde el programa. **[[support.preview]]** muestra todo lo que sale antes de enviarlo. El registro de errores solo se envía si lo eliges. O escribe a **support@wolmuti.com**.
© 2026 Fly System di Toto Alex – wolmuti. [[support.marks]]
