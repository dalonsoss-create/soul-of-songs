# Integración de ChatGPT — estado y solicitud de acceso

Fecha: 4 de diciembre de 2026. **No se ha obtenido autorización ni Client ID.**

## Proyecto
- Nombre: Soul of Songs
- Web pública: https://dalonsoss-create.github.io/soul-of-songs/
- Código abierto: https://github.com/dalonsoss-create/soul-of-songs
- Aplicación: frontend estático alojado en GitHub Pages; **no cuenta con backend seguro**.
- Presupuesto máximo de esta fase: **0 €**, sin facturación, sin secretos en el repositorio.
- Piloto previsto: propietario y Elena (dos usuarios iniciales).

## Solicitud a OpenAI (pendiente de presentación)
Solicitamos acceso al programa Sign in with ChatGPT para una **aplicación web pública alojada remotamente**, incluyendo el permiso específico de uso del plan ChatGPT del usuario con Responses API, si procede. Solicitamos confirmar expresamente:
1. Acceso para usuarios ChatGPT Plus/Pro que autoricen el permiso y que el uso se cargue solo a sus límites/plan, sin facturar a Soul of Songs.
2. Disponibilidad de la herramienta de búsqueda web para investigaciones con fuentes originales bajo dicho acceso.
3. Derecho a mostrar íntegramente dentro de nuestro propio dominio los resultados obtenidos mediante la integración autorizada.
4. Condiciones de almacenamiento, reutilización, publicación e indexación por Google de historias generadas y revisadas, con consentimiento explícito del usuario.
5. Posibilidad de implementar OAuth en una aplicación pública, método de registro de client ID, URLs de callback, revisión y entorno de pruebas.
6. Requisitos de marca, privacidad, seguridad y licencias.

## Arquitectura condicionada a autorización
- Frontend: buscador, lector, consentimiento separado para publicar, compartir por WhatsApp, lectura cacheada.
- Backend sin secretos en cliente: OAuth 2.0 Authorization Code + PKCE, estado/nonce, validación de ID token, cookies HttpOnly Secure SameSite, almacenamiento cifrado y expiración/renovación.
- Solo solicitar scopes aprobados; comprobar explícitamente `chatgpt.tokens.use.direct` antes de llamar a Responses.
- Investigación con web search **solo si la cuenta/modelo/integración autorizada lo permiten**, verificación de fuentes y enlace a interpretaciones.
- Canonicalización por obra (MusicBrainz Work ID cuando exista), versión/intérprete y revisión editorial; deduplicación y caché compartida de historias publicadas.
- Antes de publicar: consentimiento granular, revisión de afirmaciones y licencias/copyright, atribución de fuentes, retirada, protección de datos.
- Generación de páginas estáticas canónicas, sitemap e indexación. No usar texto inventado para rellenar.
- Sin habilitar proveedor de backend ni coste antes de comprobar condiciones y presupuesto.

## No ejecutar hasta recibir autorización
- No registrar dinámicamente un cliente OSS local y reutilizarlo indebidamente en esta web pública.
- No usar tokens de sesión de chatgpt.com, scraping de interfaz, secretos de usuarios ni métodos OAuth no autorizados.
- No llamar a un endpoint de pago sin permiso.
- No afirmar que las historias nuevas se guardan automáticamente. Hoy solo se archivan historias previamente publicadas.

## Fuentes oficiales
- https://developers.openai.com/siwc/token-sharing-open-source
- https://developers.openai.com/siwc/quickstart
- https://developers.openai.com/siwc/website
- https://developers.openai.com/siwc/request-client-id
- https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations

**Estado de solicitud**: no enviada. Requiere el formulario oficial de interés o acceso autorizado a OAuth apps en OpenAI Platform.
