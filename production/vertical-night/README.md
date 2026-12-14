# Soul of Songs · producción vertical (14 de diciembre de 2026)

Pipeline local, gratuito, aislado de la web. No usa API de IA de pago, canciones, fonogramas, fotos de artistas ni servicios de generación externos. Los gráficos vectoriales se producen por código a partir de las escenas de cada guion. Los vídeos no se publican desde el renderizador.

## Instalar una vez

Python 3.11+, FFmpeg/ffprobe con libx264 y AAC, y fuentes DejaVu Sans y DejaVu Serif (Ubuntu/Debian: paquete fonts-dejavu-core). Crear el entorno virtual fuera de cualquier carpeta que se publique.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r renderer/requirements.txt
python renderer/prepare_voice.py /ruta/privada/voices
```

El modelo DaveFX (español de España) está fijado a la revisión indicada en prepare_voice.py, con SHA-256 comprobado. Su [ficha de modelo](https://huggingface.co/rhasspy/piper-voices/blob/b955d4c0b44d917ff51af8cd5710545f874ccc54/es/es_ES/davefx/medium/MODEL_CARD) indica licencia CC0 del conjunto de datos y de la base rdh; Piper documenta su [uso comercial](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md). No se redistribuyen el modelo ni ejecutables.

## Descubrir, revisar y producir

```sh
# Ejecutar desde production/vertical-night; indicar raíz del repositorio:
python renderer/discover.py ../.. episodes/catalog.json review_queue.json
python renderer/render.py episodes/catalog.json /ruta/privada/voices/narrator-aligned.onnx ./renders
# Prueba individual: añadir --slug hurt. --force regenera.
python renderer/quality.py episodes/catalog.json ./renders
```

discover.py enumera fichas de portada, historias e investigaciones.json; vincula guiones conocidos y crea una cola con las nuevas fichas o contenido cambiado. No genera ni inventa hechos. Antes de incorporar una historia nueva, Almu o Lele comprueban fuentes primarias, créditos y versiones; adaptan la narración al esquema del catálogo (6 escenas, fuentes, dirección gráfica y pronunciación) y registran el hash de la ficha vigente. Repetir el render vuelve a utilizar resultados que coinciden con la entrada y el modelo. Se puede ejecutar por lotes; no hay servicio permanente instalado ni activación automática de publicación.

El vídeo resultante es 1080 × 1920, H.264/AAC, 25 fps, 60–180 s. Cada frase se sintetiza íntegra y se divide en subtítulos a partir de la alineación fonética. Cuando el número de palabras no coincide (por ejemplo, números o pronunciaciones expandidas), cada grupo se sintetiza por separado para mantener tiempos comprobables. Los bordes se redondean al fotograma más cercano; no se inventan offsets. Los títulos, créditos y subtítulos están dentro de márgenes de lectura. El diccionario de pronunciación modifica solo la locución, no los subtítulos. Cada vídeo conserva portada JPG, SRT, información de publicación y QA JSON. El manifiesto de subida empieza con qa_passed=false.

## Controles antes de publicar

- Revisar fuentes, autor e intérprete, y no dar por hecho rumores o interpretaciones.
- Validar formato, duración, subtítulos completos, sincronización A/V, negro y nivel de audio. quality.py permite opcionalmente ASR local mediante faster-whisper y un modelo ya descargado: `--asr-model /ruta/modelo`. Un reconocimiento automático no sustituye una escucha humana, particularmente en nombres propios.
- Inspeccionar fotogramas de cada escena; revisar en un móvil, verificar la locución y registrar el resultado. No usar música protegida.
- Publicar exclusivamente en el canal Soul of Songs verificado, con privacidad pública, después de la aprobación requerida y de comprobar que no existe un duplicado. El archivo publisher/README.md documenta el adaptador de YouTube Data API y la protección contra duplicados. Este adaptador no tiene OAuth configurado ni prueba real. Alternativamente, usar vidIQ conectado al canal correcto y su flujo de borrador aprobado; no contratar planes de pago.

## Resultados

El archivo episodes/catalog.json contiene veinte guiones editoriales y las fuentes de cada historia. Los archivos generados (MP4 y portadas) se conservan fuera del repositorio público, para no afectar GitHub Pages o publicar contenido de forma accidental. Los informes pueden incorporarse como archivos de estado sin credenciales.

Para un lote reproducible, `python pipeline.py --repo ../.. --output /ruta/privada/renders --voice /ruta/privada/voices/narrator-aligned.onnx --jobs 2` ejecuta la detección de fichas, excluye historias nuevas o modificadas que necesitan revisión editorial y renderiza los guiones verificados antes del control técnico. `--scan-only` solo genera la cola. Nunca inicia sesión ni publica contenido por sí solo.

Tras el render, `python renderer/prepare_metadata.py episodes/catalog.json ./renders` aplica los títulos editoriales y etiquetas del piloto, sin modificar voz, vídeo, subtítulos ni publicar. Cada manifiesto incluye fuentes y enlace a la ficha.
