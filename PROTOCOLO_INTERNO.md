# Enlace — protocolo interno de piloto (30 días)

Uso exclusivo de Metamorfosis Lab. No forma parte de la navegación del comercio.

## Alcance y resguardos
Un comercio, inicialmente El Avellano si autoriza. Operación paralela a los sistemas de caja, administrativos y tributarios vigentes. Explicar previamente qué datos se registran, con qué finalidad, quién accede y cómo se eliminarán o devolverán. Acordar autorización de la organización y participación informada de las personas; no usar tiempos para evaluar desempeño laboral individual. No enviar originales a servicios externos. Mantener control de acceso, equipo protegido, respaldo externo y un responsable de soporte. Acordar plazo de retención, por ejemplo 30 días adicionales para análisis y devolución, eliminando copias innecesarias; no borrar documentos que deban conservarse por ley. Las métricas agregadas no contienen nombre de proveedor, producto ni montos, aunque la base operacional sí contiene información comercial y datos personales posibles.

## Secuencia
- Días 1–3: consentimiento y habilitación; medir el procedimiento habitual sobre un lote representativo, anotar canales, formatos, número de partidas y minutos activos. Prueba de recuperación del respaldo y del dispositivo que realmente se usará. No usar documentos reales hasta cumplir estas condiciones.
- Días 4–10: incorporación gradual de catálogo y documentos de 2–3 proveedores; comparar extracción, corrección, asociación y verificación física. No obligar a registrar toda la caja. Probar retiros y recuentos.
- Días 11–20: ampliar a más canales si los flujos son estables; comprobar abonos, recepciones parciales, saldos y duplicados. Registrar excepciones no soportadas en el sistema habitual.
- Días 21–30: observar adopción espontánea, comparar lotes equivalentes, revisar respaldo y capacidad. Entrevista final a administradora y atención. Decidir continuar, corregir o suspender.

## Evidencia y métrica
Ejecutar `py -3 servidor.py report` desde una terminal privada. Puede redirigirse a un JSON con `> reporte.json`. Los eventos se almacenan internamente. Segundos de revisión por documento y segundos totales por lote son dos medidas distintas; no sumarlos. Los tiempos incluyen pausas y no miden necesariamente trabajo activo. Campos editados cuenta cambios de cinco grupos (tipo, proveedor, referencia, total, partidas); no mide exactitud. El reporte no registra teclas ni imágenes adicionales. La aceptación por el usuario tampoco demuestra exactitud.

Para la comparación controlada, anotar: lote, fecha, canal/formato, número de documentos y partidas, minutos activos manuales, minutos activos con Enlace (incluyendo captura, revisión y conciliación), campos esperados y correctos, partidas esperadas y correctas, asociaciones correctas, duplicados, diferencias físicas detectadas, errores críticos, necesidad de soporte y observación. Excluir información personal y valores comercialmente innecesarios del registro analítico. No duplicar la jornada administrativa: muestrear y aprovechar registros habituales.

Indicadores: mediana de minutos por documento y por partida, reducción relativa de tiempo para lotes comparables, tasa de campos y partidas correctos contrastada contra original, operaciones conciliadas correctamente / operaciones verificadas, errores de stock, retiros correctamente separados, uso espontáneo semanal y tiempo de soporte. Evaluar beneficio neto descontando trabajo adicional en mostrador y soporte.

## Criterios de continuidad propuestos (no resultados)
- 0 pérdidas de información verificadas y 0 errores críticos de saldo o stock sin resolver; si hay uno, detener el flujo afectado y usar procedimiento anterior.
- Meta exploratoria: 50% menos tiempo administrativo en lotes equivalentes; confirmar con medición de tiempo activo, no con telemetría sola.
- Meta exploratoria: 95% o más de campos y partidas correctos tras revisión humana, y 100% de asociaciones críticas verificadas; ninguna automatización sin revisión.
- Uso voluntario y utilidad percibida por la administradora y atención. Sin aumento relevante de carga para quien recibe mercadería.
- Capacidad de restauración desde copia y acceso autorizado probado.

## Comisión simulada — decisiones de diseño
Gerencia industrial, ingeniería industrial, abastecimiento: piloto paralelo y recepciones verificadas, no promesas de automatización completa. Economía aplicada, finanzas: separar movimientos, costo, caja, margen parcial y saldo. Marketing B2B, ventas consultivas, estrategia comercial: evaluar horas recuperadas antes de fijar precio. Psicología, neuromarketing, UX, UI, accesibilidad, dirección artística y comunicación: interfaz común de cuatro destinos, acciones frecuentes, sin etiquetas de laboratorio ni gráficos de evaluación. Derecho y reputación: autorización informada, originales, acceso privado, sin reputación pública ni efectos tributarios. Investigación territorial, inteligencia competitiva y alianzas: observar procesos reales de diferentes formatos y proveedores, sin obligarlos a migrar canales. Estas son perspectivas de análisis simuladas, no dictámenes externos.

## Estado de validación técnica
Pruebas de interfaz con Chromium y transporte de estado simulado (navegación HTTP directa bloqueada por el entorno), API SQLite probada por separado con HTTP local: alta de producto, retiro 2 unidades, pedido y factura, dos abonos que saldan $10.200, recepción en 10+2 unidades, persistencia al reiniciar servidor, rechazo de revisión obsoleta, PDF y OCR de muestras sintéticas con originales recuperables, generación de copia. Vistas principales con datos de prueba caben en 360×740, 390×844 y 1366×768. No se ha realizado prueba integrada de navegador con servidor real, prueba de cámara física, carga mensual, prueba con usuarios ni auditoría de seguridad. Revisar esto antes de habilitar datos reales.
