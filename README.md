# Servidor MCP «Estudios y empleo»

Servidor MCP en Python para preguntar a Claude (u otro cliente MCP) por los estudios de FP, enseñanzas artísticas y universidad en España:
- qué salidas laborales tiene cada estudio;
- dónde se imparte;
- qué nota de corte tuvo;
- cuántas plazas ofrece.

Usa los mismos datos que la web «Titulaciones y empleo».

## Herramientas

| Herramienta | Para qué sirve |
|---|---|
| `listar_familias` | Lista las 10 familias de estudios y sus agrupaciones. |
| `buscar_estudios` | Busca por texto, familia, agrupación, tipo (FP, Universidad, Artísticas, Otras) o nivel. Devuelve la clave de cada estudio y sus cifras básicas de empleo. |
| `ficha_empleo` | Empleo de 2025 según el SEPE: parados, contratos (indefinidos y temporales, jornada), sexo y edad, evolución, ocupaciones y actividades más contratadas, y reparto por comunidades. |
| `centros` | Centros donde se imparte un estudio, con ubicación, plazas y notas de corte. Filtra por comunidad, provincia o cercanía a un municipio (`cerca_de="Getafe"`, `radio_km=15`) y por tu nota (`nota_max`). |
| `estudios_con_mi_nota` | Estudios y centros a los que se habría entrado con una nota dada, según la última nota publicada. Filtra por familia, tipo, territorio o cercanía. |
| `comparar` | Compara de 2 a 5 estudios: empleo, número de centros y rango de notas de corte. |

También expone el recurso `estudios://fuentes`, con las fuentes de los datos y sus limitaciones.

Puedes nombrar los estudios por su nombre aproximado («grado en enfermería») o por su clave (`e597230042101`).

## Instalación

```bash
git clone https://github.com/juanjosegomezmorales/MCP-Estudios.git
```

Requiere Python 3.10 o superior.

```bash
cd MCP-Estudios
python3 -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Para comprobar que arranca, ejecuta `python server.py`. El servidor se queda esperando por la entrada estándar; para salir, pulsa Ctrl+C.

## Conectarlo a Claude Desktop

Abre Ajustes → Desarrollador → Editar configuración y añade el servidor a `claude_desktop_config.json`. Usa rutas absolutas:

```json
{
  "mcpServers": {
    "estudios-empleo": {
      "command": "/RUTA/A/MCP-Estudios/.venv/bin/python",
      "args": ["/RUTA/A/MCP-Estudios/server.py"]
    }
  }
}
```

En Windows, el ejecutable está en `.venv\Scripts\python.exe`. Reinicia Claude Desktop después de guardar el archivo.

Si usas Claude Code, este comando lo añade:

```bash
claude mcp add estudios-empleo -- /RUTA/A/.venv/bin/python /RUTA/A/server.py
```

## Preguntas de ejemplo

- «Tengo un 6,8 y vivo en Getafe: ¿qué ciclos de sanidad podría hacer a menos de 20 km?»
- «Compara Técnico en farmacia y parafarmacia con el grado en Farmacia.»
- «¿En qué trabaja la gente con el grado en Biología y en qué comunidades se contrata más?»
- «¿Dónde se puede estudiar Desarrollo de aplicaciones web en Andalucía y cuántas plazas hay?»

## Datos y limitaciones

Los datos están en la carpeta `datos/` y se recopilaron en diciembre de 2026:

- **Empleo:** buscador de titulaciones del SEPE, año 2025.
- **Notas universitarias:** QEDU, curso 2025-26.
- **Notas de FP:** publicadas por Cataluña, Madrid, Illes Balears, Comunitat Valenciana, Castilla-La Mancha, Aragón, Cantabria, Murcia, Navarra, Galicia, La Rioja y Andalucía, de los cursos 2024-25 o 2025-26. No hay notas de Castilla y León, Canarias, Asturias, Extremadura, País Vasco, Ceuta ni Melilla.
- **Escalas distintas:** Madrid (baremo que puede superar 20) y La Rioja (baremo sobre 90) usan escalas propias. Por eso `estudios_con_mi_nota` y `nota_max` no las tienen en cuenta.
- **Plazas:** QEDU en universidad. En FP solo hay plazas de Andalucía.
- **Ubicación:**
  - Direcciones del Registro Estatal de Centros Docentes y del RUCT, geolocalizadas con CartoCiudad (IGN).
  - Algunos centros están situados en el centro de su localidad; el campo `precision_ubicacion` lo indica.
  - La búsqueda `cerca_de` usa el centro aproximado del municipio (es-atlas, IGN).

Las notas de corte cambian cada curso. Confírmalas siempre en la fuente oficial antes de decidir nada.

Para actualizar los datos, sustituye los archivos de `datos/` por versiones nuevas con la misma estructura.

## Licencia

El código se publica con licencia MIT (ver `LICENSE`). Los datos de `datos/` pertenecen a sus fuentes públicas y deben citarse al reutilizarlos.
