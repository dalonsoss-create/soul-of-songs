# Soul of Songs · puesta en marcha del motor

Pruebas del 4 de diciembre de 2026. La portada continúa en GitHub Pages y conserva el icono y las historias anteriores. El nuevo índice enlaza documentos HTML permanentes con etiquetas para compartir y enlace a WhatsApp. Su publicación permite el rastreo. La inclusión en los resultados de Google depende de Google.

| Prueba | Resultado |
| --- | --- |
| Buscar Space Oddity | La página pública identificó la obra de David Bowie y ofreció por separado otras obras y adaptaciones. |
| Solicitar Space Oddity con la API pendiente de activación | El servidor cerró la solicitud con un aviso y no envió ninguna llamada a OpenAI. [Solicitud 2](https://github.com/dalonsoss-create/soul-of-songs/issues/2) |
| Recuperar Suzanne de nuevo | GitHub Actions devolvió la página archivada y cerró la solicitud sin llamar a OpenAI. [Solicitud 1](https://github.com/dalonsoss-create/soul-of-songs/issues/1) |
| Buscar HÚRT de Johnny Cash | El navegador abrió la obra de Trent Reznor con la interpretación de Johnny Cash y el enlace de WhatsApp. |
| Reservas simultáneas | La prueba lanzó siete intentos, varios para la misma obra. Con cinco dólares simulados y un margen del 5 %, solo entraron dos reservas distintas de 2,25 dólares. |
| Coste desconocido, ausencia de datos de compra, intento de cambiar la compra | El motor conserva la reserva o detiene el gasto, según el caso. |
| Alertas | La simulación comprobó los umbrales del 50 %, 80 % y 90 % sin duplicar avisos. En producción, el propietario recibe una mención en GitHub. |
| Fuentes y grabación | Las pruebas rechazaron una referencia inventada, una respuesta incompleta y un intérprete distinto. Son controles automáticos. La veracidad de cada afirmación requiere valorar las fuentes. |
| Edición inicial | Las historias de Suzanne y Hurt se investigaron en esta sesión. El flujo facturable aún necesita una prueba con una clave y saldo confirmados. |

## Costes

Gasto de API y cargos de infraestructura ocasionados por estas pruebas: **0 €**. No se ha comprado saldo. Las pruebas contables son simulaciones. El motor calcula el coste conservador de las llamadas con datos de uso del proveedor y registra por separado las reservas pendientes. El total del recibo de prepago incluye el cambio y los impuestos. El uso del crédito comprado no constituye una segunda compra.

## Operación

El lector busca por obra o intérprete. La investigación nueva se solicita desde GitHub con una cuenta personal de al menos siete días. El servidor admite hasta dos investigaciones por cuenta y doce en total al día. El archivo publicado es de acceso libre. La cobertura de identificación depende de los créditos y las obras disponibles en MusicBrainz. Se muestran estadísticas de solicitudes enviadas, solicitantes distintos, investigaciones archivadas y costes. Los contadores excluyen las visitas anónimas.

Las reservas se guardan en la rama principal antes de enviar peticiones externas. La clave de deduplicación es la obra musical. Los cambios simultáneos se reintentan contra la última revisión del libro de gastos. Un error de red tras contactar con el proveedor conserva la reserva y requiere conciliación. Si se obtuvo respuesta, el flujo guarda un archivo de recuperación durante siete días; las historias publicadas permanecen en el repositorio. Antes de reintentar una investigación interrumpida debe comprobarse el uso facturado.

La configuración utiliza un proyecto exclusivo de OpenAI y un único prepago. En GitHub Actions, OPENAI_API_KEY es un secreto. CREDIT_USD_CENTS y PAID_EUR_CENTS son variables numéricas con los créditos en céntimos de dólar y el cargo final en céntimos de euro. El servidor rechaza importes superiores a 30 €, cambios de compra sin revisión y operaciones que comprometan más del 95 % del saldo. No existe ninguna función de recarga. La recarga automática de la cuenta se controla aparte en la plataforma de OpenAI. Las tarifas se revisarán antes de volver a investigar después del 3 de enero de 2027.

[Configuración de GitHub Actions](https://github.com/dalonsoss-create/soul-of-songs/settings/secrets/actions) · [Facturación de OpenAI](https://platform.openai.com/settings/organization/billing/overview)
