# Vídeos horizontales de Soul of Songs

Producción local sin claves, suscripciones ni publicación automática. Desde la raíz del repositorio, con Python 3.11 o posterior, FFmpeg con libx264, fontconfig y las fuentes Playfair Display y DM Sans instaladas:

```sh
python -m venv production/.venv
. production/.venv/bin/activate
pip install -r production/requirements.txt
python production/prepare_voice.py production/models
python production/from_story.py Hurt production/models/narrator.onnx Hurt.mp4 --thumbnail Hurt-portada.jpg
```

El último comando acepta un título exacto o un identificador de investigaciones.json. Primero busca un guion dirigido. Para otra historia, por ejemplo Suzanne, monta un extracto consecutivo de sus párrafos, ajusta el número de frases a la duración real y usa las cuatro ilustraciones ambientales comunes. La selección automática es un primer montaje editorial. Si no hay un corte entre 45 y 60 segundos, pide un guion específico.

## Portada y subtítulos

El primer plano se compone como una portada en 16:9. Incluye «La historia de la canción», el título, el autor y el intérprete de la grabación. La opción `--thumbnail` guarda esa misma composición en JPG sin el subtítulo de la pregunta inicial. En los planos siguientes se mantienen los créditos arriba y se pinta cada subtítulo completo dentro de un único bloque, a resolución nativa. El montaje mide los caracteres y reserva márgenes para las dos líneas. Los campos `author` y `performer` identifican la versión concreta. En fichas antiguas se recuperan los créditos de la historia y, si hay una única interpretación recomendada, del enlace «Volver a escuchar».

## Dirección por episodio

Copiar la estructura de hurt/episode.json y su carpeta art. Cada fila de scenes contiene un nombre de ilustración JPG seguido de una o más frases completas. El orden de las filas decide el montaje. El símbolo | marca un cambio de subtítulo dentro de la misma toma de voz. La frase se sintetiza entera para respetar su entonación. Los tiempos se extraen de las duraciones fonéticas del modelo. Si el número de palabras no coincide, se conserva la frase entera en pantalla. El diccionario pronunciation afecta solo a la lectura. El texto se conserva tal como figura en la ficha. Para conservar la voz, los tiempos y los subtítulos de una exportación:

```sh
python production/render.py production/hurt/episode.json production/models/narrator.onnx Hurt.mp4 --work /tmp/sos-hurt
```

Los archivos de trabajo pueden reutilizarse con `--reuse-voice` si el guion y el orden de las imágenes son idénticos. Si ya existe un MP4 con la mezcla final, `--master-audio anterior.mp4` junto con esos tiempos copia su pista de audio. El campo opcional `vertical_framing` mueve el recorte de cada ilustración desde su borde superior (0) al inferior (1). Sonido AAC estéreo a 48 kHz, mezcla objetivo de −16 LUFS, H.264 a 25 fps y 1920 × 1080. La cortinilla sonora se genera con score.py y no usa fragmentos de canciones. La velocidad, las pausas y el timbre se controlan en narrate.py. Las fuentes documentales del episodio están en episode.json.

## Voz y derechos

Se probó la apertura con Jorge en Microsoft Clipchamp y se generaron muestras locales con CarlFM y DaveFX. DaveFX permite automatización fuera de línea. La copia elegida es es_ES-davefx-medium, versión entrenada sobre rdh. Su ficha especifica CC0 para el conjunto de datos y la base rdh. El proyecto Piper la incluye en su relación de voces con cadena de entrenamiento apta para uso comercial, incluida la monetización en YouTube. El instalador comprueba la huella del archivo antes de modificar el grafo para extraer duraciones. La versión anterior entrenada sobre lessac tiene otra procedencia. No se distribuye el ejecutable ni el modelo de voz.

- [Ficha de la revisión utilizada](https://huggingface.co/rhasspy/piper-voices/blob/b955d4c0b44d917ff51af8cd5710545f874ccc54/es/es_ES/davefx/medium/MODEL_CARD)
- [Guía de uso comercial de Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md)
- [Editor de voz de Microsoft](https://clipchamp.com/es/features/ai-voice-over-generator/)

Las nueve imágenes narrativas proceden de los fotogramas de un GIF original de 309 × 553. Se recortaron los textos incrustados. La mano sobre el piano procede de otra ilustración original a mayor resolución. Las imágenes son recreaciones. La frase sobre la despedida expresa una lectura de la interpretación.
