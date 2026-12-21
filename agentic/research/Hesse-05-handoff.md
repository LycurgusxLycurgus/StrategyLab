# StrategyLab 1.0 · Cómo retomar o trasladar las fases 1–3

La unidad de trabajo es un encargo con un resultado económico verificable. La cifra de propuestas sirve para medir el coste y la selección. No multiplica la cantidad de encargos.

## Mensaje para abrir otro hilo

> Trabaja offline con StrategyLab. Lee AGENTS.md, el operador, meta_phases.md y el prompt activo. Mi objetivo es [traducción fiel, adaptación autorizada o creación]. La fuente, universo, condiciones y decisión son [detalles]. Empieza por el estado y las pruebas del último padre. Propón un protocolo finito con costes, criterio de resultado favorable, revisión de casos límite y ventanas sin usar. Autoricé [alcance exacto]. Conserva cada intento y explica qué cambiaría en el siguiente ciclo y qué hallazgo te haría desistir. Si solo autoricé investigación, entrega la especificación y detente antes de simular. Nunca actives ejecución real.

## Archivos que gobiernan el trabajo

Desde la raíz, abre `agents/translation and generation/` y lee en este orden

1. `agents/codex_phase_operator.md` y `agents/meta_phases.md`.
2. `whitebox/01_research.md`, `whitebox/02_approach_trials.md`, `whitebox/03_base_strategy.md`, según el estado del expediente.
3. Las instrucciones de arquitectura, pruebas pendientes y especialistas indicadas por AGENTS.md. Si el proyecto receptor carece de Bridgecode, conserva las preguntas de Signal y Default descritas en el metaprompt y documenta la limitación. No atribuyas una revisión que nadie hizo.

Para otro proyecto conserva la estructura de enlaces, registra la versión y los hashes de los documentos y adapta rutas, contrato de datos, motor, instrumentos y autorizaciones al proyecto receptor. Verifica que el descubrimiento del flujo siga mostrando las seis fases de StrategyLab. El metaprompt es una instrucción compartida. No se registra como fase adicional. Abre un expediente separado sin reutilizar estadísticas, validaciones, credenciales ni permisos. No copies datos con restricciones de redistribución.

## Registro mínimo por campaña

    ID, proyecto, versión, decisión, unidad, autor y responsable de aprobar
    alcance, fuente original, traducción o adaptación, padre, cambios permitidos
    lista completa de encargos y contextos, controles y rivales
    datos y hashes, cronología, información disponible al decidir y reservas
    costes, capital, exposición, riesgo, actividad y condiciones obligatorias
    definición de favorable, mínimo y justificación, banda de revisión, veto
    criterio de ranking y empate, cortes previstos, tiempo, intentos y presupuesto
    autorizaciones vigentes, fase actual, próximo paso y motivo para detenerse

## Registro por ciclo

    padre → fallo u oportunidad → hipótesis → cambio → prueba que la refutaría
    fuente y método heredados / investigados, disponibilidad y limitaciones
    candidatos, controles, descartes, coste del ciclo y acumulado
    cambio en dinero, estrés, caída, actividad y decisiones frente al padre
    aciertos / encargos iniciales y aciertos / propuestas intentadas
    ventanas consumidas, evidencia pendiente, siguiente acción, responsable

## Ejecución

- En fase 1 estudia primero qué medir en este encargo (NI) y cómo cuestionarlo con una construcción independiente (C). También puedes investigar una fuente externa o reparar una relación fallida. Elige según el diagnóstico. Entrega al menos tres hipótesis distintas por lote completo. Una traducción fiel sigue siendo una sola tarea. Si faltan alternativas autorizadas, documenta la insuficiencia. No inventes cambios para llenar el lote.
- En fase 2 prueba el lote autorizado. Compara ingresos netos, estrés y riesgo con el padre y explicaciones rivales. Un lote fallido termina ahí. Vuelve con preguntas verificables a fase 1 cuando el alcance lo permita. No pierdas un padre previo vigente. Congela la decisión antes de abrir evidencia independiente. En un único encargo manda el filtro absoluto. En una campaña usa la fracción aprobada y los límites de recursos. Si la meta falla, registra el fallo.
- En fase 3 reproduce la misma conducta. Corrige errores de implementación contra casos independientes. Una modificación de la conducta exige comparar otra vez. Un aparente ganador puede quedar retenido por fragilidad. Un fallo leve de una preferencia solo es revisable con respaldo adicional y protocolo previo. Ningún fallo obligatorio puede cruzar a fase 4. Exige autorización del motor y preserva ambas reservas.
- Al cerrar, usa meta_phases.md para registrar decisiones equivocadas, proponer una comparación futura y preparar una modificación reversible para revisión. No reescribas automáticamente las reglas.

## Ejemplo reproducible y restauración

Lee `agentic/research/Hesse-05-arquitectura-1.0.txt`. La evidencia local está en `artifacts/strategy-development/hesse-architecture-v1/`. El periodo 2005–2025 de ese estudio está consumido. Los CSV son trazas de investigación y no autorizaciones del motor. Para repetir el cálculo usa el comando del informe.

Los originales están en `agents/archive/2026-12-19-pre-hesse-v1/` con SHA256SUMS. Si se aprueba una reversión, verifica cada hash, compara los cambios posteriores y restaura únicamente los tres documentos correspondientes en whitebox. Conserva el registro del experimento y comprueba los enlaces y las pruebas de descubrimiento.