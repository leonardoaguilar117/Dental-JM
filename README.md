# Odontrick

Software para consultorios dentales: agenda, pacientes e historia clínica con odontograma y tipodonto 3D, tratamientos y cobros, gastos compartidos, recordatorios por WhatsApp e inventario. Hecho con FastAPI; corre en Windows, Docker o Render.

## Primer arranque

La primera vez, la app abre el asistente de instalación (`/instalar`): se captura el nombre del consultorio y se crea la cuenta de administrador. No hay usuarios ni contraseñas de fábrica.

- **En un servidor** (Render o `ENVIRONMENT=production`) pide un **código de instalación**, que aparece en el log al arrancar. Así nadie más puede apropiarse de una instalación nueva. También se puede fijar con `SETUP_CODE`.
- **En tu computadora** no pide código.

Después, en **Configuración**, el administrador cambia los datos del consultorio, agrega usuarios, les da permiso de inventario, les quita el acceso o les pone una contraseña nueva.

La **clave secreta** que firma las sesiones se genera sola, distinta en cada instalación, y se guarda en `DATA_DIR/secret_key`. No la compartas ni la subas al repositorio.

## Windows

Doble clic en `run_local.bat` (requiere Python). Los datos quedan en la carpeta `data`: respáldala.

Para ver una demostración con datos ficticios, sin tocar los datos reales: `run_local.bat demo` (usuarios `ana` y `pablo`, contraseña `demo123`). Para reiniciarla: `run_local.bat demo reset`.

## Docker

```bash
docker build -t odontrick .
docker run -p 8000:8000 -v odontrick-datos:/app/data odontrick
# http://localhost:8000
```

## Render

1. **New → Blueprint** y elige el repositorio; `render.yaml` crea el servicio. En un servicio que ya existe basta con definir `DATA_DIR=/var/data`.
2. Para conservar los datos hace falta un plan de pago con un **disco persistente** en `/var/data` (**Disks → Add Disk**). **En el plan gratuito la base se borra** en cada despliegue y cada vez que el servicio se duerme: úsalo solo para probar.
3. Al terminar el despliegue, copia el código de instalación de **Logs** y abre `https://tu-servicio.onrender.com/instalar`.

## Variables de entorno

Todas son opcionales, salvo `DATA_DIR` en un servidor.

| Variable | Uso |
|---|---|
| `DATA_DIR` | Carpeta de la base SQLite y la clave secreta (`data` por defecto) |
| `DATABASE_URL` | PostgreSQL en lugar de SQLite. En ese caso define también `SECRET_KEY` |
| `SECRET_KEY` | Clave propia (≥ 32 caracteres) en lugar de la que genera la app |
| `SETUP_CODE` | Código de instalación fijo |
| `SEED=demo` | Carga la demostración en una base vacía. En un servidor exige `DEMO_PASSWORD` |
| `CLINIC_*` | Datos iniciales del consultorio; lo capturado en la app tiene prioridad |
| `TZ_CONSULTORIO`, `WHATSAPP_COUNTRY_CODE` | Zona horaria y lada (`America/Mexico_City`, `52`) |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | Sincronización con Google Calendar |

## Expediente clínico

La historia clínica toma como base la NOM-004-SSA3-2012 (expediente clínico) y la NOM-013-SSA2-2015 (salud bucal): identificación, antecedentes, exploración, odontograma con CPOD, notas no editables con cédula del médico, consentimiento con firma y bitácora de accesos. Es una herramienta de apoyo: cada consultorio debe revisar con su responsable sanitario que cubre lo que pide su autoridad.

## Seguridad

En producción usa cookies solo por HTTPS, oculta `/api/docs`, bloquea 10 minutos tras 5 intentos fallidos, valida el origen de los formularios y no guarda en caché los datos clínicos.

Cada instalación es para **un solo consultorio**: usa un servicio y una base distintos para cada cliente.

## Autoría y licencia

© 2026 Leonardo Aguilar Martínez. Todos los derechos reservados.

Odontrick es **software propietario**, no de código abierto. Está prohibido copiarlo, modificarlo, distribuirlo u ofrecerlo como servicio sin autorización por escrito del autor. Consulta [LICENSE](LICENSE).
