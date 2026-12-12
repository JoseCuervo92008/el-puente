# Versiones de la portada

Puntos de retorno por si hay que deshacer un cambio de diseño.

| Nombre | Commit | Fecha | Qué es |
|---|---|---|---|
| **Completa (v1)** | `f67d7374fa638bf42766c0ef3b089b61914d8499` | 12/12/2026 | Cada tarjeta muestra a la vista resumen, visión de tu mirada, fecha, cobertura y punto ciego, con el botón «Análisis completo». |
| **Simplificada** | (este cambio) | 12/12/2026 | La tarjeta muestra foto, tema, impacto, titular, fecha y cobertura. «Detalles» despliega el resumen, la visión y el punto ciego; desde ahí «Análisis completo» abre la ficha entera. «Ocultar» la vuelve a plegar. |

## Cómo volver a la versión completa

La portada solo depende de `site/assets/app.js` y `site/assets/style.css`. Para recuperar la versión completa sin tocar las noticias:

```bash
git checkout f67d737 -- site/assets/app.js site/assets/style.css
git commit -m "Vuelve a la portada completa (v1)"
git push
```

En GitHub también se puede revertir el pull request de la versión simplificada con el botón «Revert».
