# Canguro Matemático 2026 — Cuaderno de Olimpiada para R36 Ultra (720×720, POO + Pygame)

Cuaderno interactivo de Olimpiada con los **10 exámenes oficiales de Canguro Matemático 2026 (KSF 2026)** —desde **1° de primaria hasta 11° año** (**264 problemas reales** con sus ilustraciones originales y claves oficiales)— construido en **Python 3 + Pygame (POO)** para la pantalla cuadrada **720×720 IPS** de la consola **R36 Ultra (ArkOS)**.

## ¿Qué incluye este Cuaderno de Olimpiada?

- **Los 10 Niveles Oficiales KSF 2026 (264 problemas con sus figuras originales):**
  - **Pre-Ecolier 1°** (12 preguntas · 3/4/5 pts)
  - **Pre-Ecolier 2°** (24 preguntas · 3/4/5 pts)
  - **Ecolier 3°** (24 preguntas · 3/4/5 pts)
  - **Ecolier 4°** (24 preguntas · 3/4/5 pts — *Nivel Iker*)
  - **Benjamín 5°** (30 preguntas · 3/4/5 pts — *Nivel Itzel*)
  - **Benjamín 6°** (30 preguntas · 3/4/5 pts)
  - **Cadete 7°** (30 preguntas · 3/4/5 pts)
  - **Cadete 8°** (30 preguntas · 3/4/5 pts)
  - **Junior 9°** (30 preguntas · 3/4/5 pts)
  - **Junior 10°–11°** (30 preguntas · 3/4/5 pts)
- **3 Modos de Examen + Modo Revisión:**
  - **Aventura Práctica:** Corrección al instante, racha de combos (`🔥`), confeti y sello animado.
  - **Simulacro Oficial KSF:** Reloj real (60 o 75 min), puntuación oficial Canguro (base `N`, correcta `+3/+4/+5`, blanco `0`, error `-0.75/-1/-1.25`), **Hoja Óptica** (`SELECT`) con banderas de duda (`★`) y entrega final.
  - **Reto Relámpago 5×:** 5 preguntas sorpresa balanceadas (2 de 3 pts, 2 de 4 pts y 1 de 5 pts) para entrenar en 5 minutos.
- **Herramientas Creativas de Olimpiada:**
  - **Lupa HD 1.55× (`X`):** Acerca diagramas y fórmulas pequeñas con desplazamiento libre en D-Pad/Stick.
  - **Pizarra Borrador Mágica (`Y`):** Abre una hoja borrador persistente por pregunta con 5 colores, borrador y modo **Calco Transparente (`X`)** para rayar y contar directamente encima del diagrama.
  - **Descarte por Eliminación (`B`):** Tacha opciones descartadas `(A)–(E)` o deja la pregunta en blanco en Simulacro.
- **Perfiles Familiares, Medallero y Diplomas Wi-Fi:**
  - Perfiles independientes (**Iker**, **Itzel**, **Papá / Pro**, **Invitado**) guardados en `save_canguro2026.json`.
  - **Sala de Trofeos:** Medallero de los 10 niveles (**Gran Canguro, Oro, Plata, Bronce, Explorador**) y 8 logros olímpicos.
  - **Diplomas PNG 1200×900 + Impresión Wi-Fi (`http://<IP-R36>:8087/`):** Al terminar cualquier examen puedes generar tu diploma oficial e imprimirlo desde tu celular.
  - **5 Temas Visuales (`R2`)** (*Olimpiada Canguro, Azul Panda, Morado Mágico, Bosque Australiano, Galaxia Nocturna*) y **2 Transiciones (`L2`)** (*Vuelta de Hoja ▸* ↔ *Portal Matemático ★*).

## Controles en R36 Ultra

| Botón | Acción |
| --- | --- |
| **D-Pad / Stick Izq.** | Elegir opción `(A)–(E)`, mover cursor en Lupa/Pizarra o navegar menús |
| **A** | Confirmar respuesta / Dibujar en Pizarra / Entrar |
| **B** | Tachar opción (descarte) o dejar en blanco / Borrador en Pizarra / Volver |
| **X** | Activar/Salir de **Lupa HD 1.55×** / Calco transparente en Pizarra / Bandera ★ en Mapa |
| **Y** | Abrir/Cerrar **Pizarra Borrador Mágica** / Calificar en Hoja Óptica |
| **L1 / R1** | Pregunta anterior / Pregunta siguiente (o cambiar color en Pizarra) |
| **L2** | Alternar transición **Vuelta de Hoja ▸** ↔ **Portal Matemático ★** |
| **R2** | Cambiar tema visual (5 temas) |
| **SELECT** | Abrir **Hoja Óptica / Mapa del Examen** (o limpiar Pizarra) |
| **START** | Menú del Cuaderno (Perfil, Niveles, Trofeos, Tema, Sonido, Salir) |
| **SELECT + START** | Salida rápida segura a EmulationStation |

## Instalación en R36 Ultra (1 comando desde Termux / SSH)

```bash
curl -fsSL https://raw.githubusercontent.com/agustsirk/canguro-matematico-2026-r36/main/instalar_r36ultra.sh | bash
```

Después entra a **Ports → Canguro_2026** (o reinicia EmulationStation si aún no aparece).
