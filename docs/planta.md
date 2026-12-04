# Planta simulada T-101 — Diseño físico y parámetros

Depósito de agua con entrada regulada por nivel y descarga regulada por caudal mediante bomba con variador.

## 0. Esquema de control

| Elemento | Función |
|---|---|
| **T-101** | Depósito vertical |
| **LT-101** | Transmisor de nivel (%) |
| **PT-100** | Presión de alimentación (bar), medida y publicada |
| **FCV-100** | Válvula de control de entrada, mandada por LIC-101 |
| **P-101 + SC-101** | Bomba de descarga con variador (velocidad %) |
| **FT-101** | Caudalímetro Coriolis de descarga (kg/h) |
| **PT-101** | Presión de descarga de la bomba (bar) |
| **FIC-101** | Regulador de caudal: SP 700 kg/h → velocidad de bomba |
| **LIC-101** | Regulador de nivel: SP 60 % → apertura FCV-100 |
| **LSLL** | Nivel muy bajo (10 %): para la bomba (evita trabajar en seco / cavitación) |
| **LSHH** | Nivel muy alto (95 %): cierra FCV-100 |

Decisiones de diseño:

- **Un solo actuador por variable.** El caudal de descarga se regula solo con la velocidad de la bomba (no con válvula y velocidad a la vez, que harían pelear a dos PID). Ventaja extra: la degradación de la bomba aparece como más velocidad necesaria para el mismo caudal.
- **La descarga la marca el proceso aguas abajo** (consigna de 700 kg/h, más adelante con perfil por turnos) y **el nivel lo mantiene la entrada**. Así hay dos lazos que interactúan.

## 1. Depósito T-101

- Capacidad: 1000 kg de agua = 1 m³
- Diámetro 1 m → área 0,785 m² → altura útil 1,27 m
- **Nivel (%) = masa (kg) / 10**

Balance de masa:

```
dM/dt = ṁ_entrada − ṁ_salida
h     = M / (ρ · A)        altura en m (la usa el modelo de bomba)
```

Orden de magnitud de la dinámica:

- Con nivel al 60 % (600 kg) y entrada cerrada, a 700 kg/h el nivel baja ~1,2 %/min y llega al LSLL (10 %) en ~40 min.
- Un desequilibrio del 10 % (70 kg/h) mueve el nivel ~0,12 %/min.

## 2. Entrada: FCV-100 con presión variable

Ecuación de válvula para líquidos:

```
Q [m³/h] = Kv · f(x) · √(ΔP [bar] / SG)
```

- ΔP ≈ presión de alimentación (depósito a atmosférica, entrada por arriba)
- SG = 1 (agua)
- Característica isoporcentual: `f(x) = (50^x − 1) / 49`, con x = apertura de 0 a 1 (ganancia no lineal)
- **Kv = 2,5 m³/h** → a 2 bar, el punto de trabajo de 700 kg/h queda en ~61 % de apertura
- Actuador: retardo de primer orden, τ ≈ 3 s (más adelante: stiction)

Perfil de la presión de alimentación PT-100:

- Nominal 2,0 bar
- Variación lenta diaria de ±0,2 bar
- Paseo aleatorio pequeño superpuesto
- Caídas ocasionales a ~1,5 bar durante unos minutos (otro consumidor de la red arrancando)

## 3. Bomba P-101: curva de bomba + curva de sistema

Curva de bomba (leyes de afinidad, s = velocidad relativa 0–1):

```
H_bomba = H0 · s² − k_b · Q²          H0 = 30 m, k_b = 3
```

Curva de sistema (la altura del líquido en el depósito ayuda en la aspiración):

```
H_sistema = H_estática − h + k_s · Q²   H_estática = 10 m, k_s = 8,1
```

Punto de trabajo (Q en m³/h):

```
Q = √( (H0·s² + h − H_estática) / (k_b + k_s) )      (Q = 0 si el radicando ≤ 0)
```

Comportamientos que salen de este modelo:

- 700 kg/h se consiguen a ~70 % de velocidad; el máximo, al 100 %, es ~1.370 kg/h.
- **Por debajo de ~55 % de velocidad no hay caudal**: la bomba no vence la altura estática (no linealidad que el FIC tiene que gestionar).
- **El nivel afecta al caudal**: si baja el nivel, a igual velocidad sale menos caudal y el FIC acelera la bomba. Acopla ambos lazos.

Presión de descarga:

```
PT-101 [bar] = (h + H_bomba) · 0,0981          ≈ 1,4 bar en el punto de trabajo
```

Preparado para mantenimiento predictivo:

- **Desgaste del rodete**: H0 baja progresivamente (p. ej. hasta 85 % en varias semanas simuladas) → hace falta más velocidad para los 700 kg/h.
- **Cavitación**: con nivel muy bajo, ruido en caudal y subida de vibración.
- **Opcional**: corriente del motor = potencia hidráulica (ρ·g·Q·H) / rendimiento.

## 4. Caudalímetro FT-101

- Coriolis, mide masa directamente: FT-101 [kg/h] = Q [m³/h] · 1000
- Ruido de medida ±0,1 %
- Fallo futuro: deriva

## 5. Lazos de control

| Lazo | Mide → actúa | Tipo | Punto de partida |
|---|---|---|---|
| **FIC-101** | FT-101 → velocidad P-101 | PI rápido | Kp ≈ 0,5, Ti ≈ 5 s |
| **LIC-101** | LT-101 → FCV-100 | PI lento | Kp ≈ 1–2, Ti ≈ 5–10 min |

- El lazo de nivel debe ser **al menos 5–10 veces más lento** que el de caudal para evitar interacción y oscilaciones.
- El nivel es un **proceso integrador**: sin control no se estabiliza solo, y eso condiciona la sintonía.
- Los valores son de arranque: sintonizar con ensayos de escalón y **método lambda**, como en una puesta en marcha.
- Ejecución de los PID: cada 1 s, igual que el integrador del modelo.

## 6. Resumen de parámetros

| Parámetro | Valor |
|---|---|
| Capacidad / diámetro / altura útil | 1000 kg / 1 m / 1,27 m |
| Fluido | Agua (ρ = 1000 kg/m³, SG = 1) |
| SP nivel / LSLL / LSHH | 60 % / 10 % / 95 % |
| SP caudal de descarga | 700 kg/h |
| Presión de alimentación | 2,0 bar ± perturbaciones |
| FCV-100 | Kv 2,5 m³/h, isoporcentual R = 50, τ 3 s |
| Bomba P-101 | H0 30 m, k_b 3, k_s 8,1, H_estática 10 m |
| FIC-101 (arranque) | Kp 0,5, Ti 5 s |
| LIC-101 (arranque) | Kp 1–2, Ti 5–10 min |
| Paso de simulación y publicación | 1 s |

## 7. Lista de tags

Criterio general: **el transmisor mide el depósito entero (0–100 %); el 95 % es el límite de operación**, no el del instrumento. Si el enclavamiento falla, hay que poder ver que el depósito se acerca a rebosar. Los límites se escalonan: alarma de alto con margen y disparo al 95 %.

### 7.1 Medidas analógicas

| Tag | Descripción | Unidad | Rango instrumento | Normal | LL / L / H / HH | Ruido (σ) |
|---|---|---|---|---|---|---|
| **LT-101** | Nivel T-101 | % | 0–100 | 60 | 10 / 20 / 85 / **95** | 0,15 % |
| **PT-100** | Presión de alimentación | bar | 0–4 | 2,0 | 1,3 / 1,6 / 2,5 / – | 0,01 bar |
| **FT-101** | Caudal de descarga (Coriolis) | kg/h | 0–1500 | 700 | Desviación \|PV−SP\| > 50 kg/h durante 30 s | 0,1 % |
| **TT-101** | Temperatura del agua (del Coriolis) | °C | 0–50 | 15–20, ciclo diario | – / 5 / 30 / – | 0,05 °C |
| **PT-101** | Presión de descarga | bar | 0–4 | ~1,4 | – / 0,5 / 2,8 / – | 0,01 bar |
| **VT-101** | Vibración de la bomba (RMS) | mm/s | 0–20 | 1,2 | – / – / 2,8 / 4,5 | 0,05 mm/s |
| **IT-101** *(opcional)* | Corriente del motor | A | 0–2 | ~0,9 | – / – / 1,5 / – | 0,01 A |

Justificación:

- **LT-101**: SP 60 %. H al 85 % avisa con margen; HH al 95 % coincide con el disparo LSHH (cierra FCV-100). Simétrico abajo: L 20 %, LL 10 % = LSLL (para la bomba).
- **PT-101**: el rango cubre la presión máxima posible (bomba al 100 % con descarga bloqueada: 30 m + nivel ≈ 3,1 bar). H en 2,8 bar indica descarga bloqueada.
- **FT-101**: con consigna variable no sirven alarmas fijas; se vigila la desviación respecto al SP con retardo para no saltar en transitorios.
- **VT-101**: umbrales según ISO 10816 para máquinas pequeñas (< 1,8 mm/s satisfactorio, ≥ 2,8 vigilar, ≥ 4,5 inaceptable).
- **IT-101**: bomba pequeña (≈ 25 W hidráulicos a 700 kg/h y ~13 m → motor de 0,37 kW). Opcional, para la fase de mantenimiento predictivo.

### 7.2 Lazos y actuadores

| Tag | Descripción | Unidad | Rango | Normal | Notas |
|---|---|---|---|---|---|
| **FIC-101.SP** | Consigna de caudal | kg/h | 0–1500 | 700 | Más adelante vendrá del perfil de demanda |
| **FIC-101.OUT** | Salida PID → variador | % | 0–100 | ~70 | |
| **FIC-101.MODE** | Modo | enum | MAN / AUTO / CAS | AUTO | |
| **SC-101** | Velocidad real de la bomba | % | 0–100 | ~70 | Realimentación del variador, con rampa |
| **LIC-101.SP** | Consigna de nivel | % | **limitada a 20–85** | 60 | El operador no puede fijarla fuera de los límites de alarma |
| **LIC-101.OUT** | Salida PID → válvula (demanda) | % | 0–100 | ~59 | |
| **LIC-101.MODE** | Modo | enum | MAN / AUTO | AUTO | |
| **ZT-100** | Posición real de FCV-100 | % | 0–100 | ~59 | Comparada con LIC-101.OUT permite detectar stiction |

### 7.3 Señales digitales y estados

| Tag | Descripción | Valores |
|---|---|---|
| **P-101.RUN** | Bomba en marcha | 0/1 |
| **P-101.FAULT** | Fallo del variador o motor | 0/1 |
| **LSLL-101** | Interruptor de nivel muy bajo | 0/1 |
| **LSHH-101** | Interruptor de nivel muy alto | 0/1 |
| **T-101.MODE** | Modo de planta | PARO / RÉGIMEN (más adelante ARRANQUE y CIP) |

**LSLL y LSHH se simulan como interruptores independientes**, calculados con el nivel real del modelo y no a partir del LT-101. Si el LT-101 deriva, el interruptor salta cuando el transmisor dice que todo va bien: discrepancia detectable como anomalía.

### 7.4 Reglas comunes

- **Publicación**: analógicas cada 1 s a frecuencia fija (cómodo para ML). Digitales y modos por cambio (como un SCADA) más un latido cada 60 s.
- **Calidad**: `good` en condiciones normales; `uncertain` si la lectura sale ligeramente del rango; `bad` si supera el 105 % del rango o el sensor está en fallo.

## 8. Tiempo de simulación

- **La simulación tiene opción de acelerar** (factor configurable, p. ej. ×1, ×10, ×60).
- El `ts` de cada mensaje es **siempre el tiempo simulado** (tiempo del evento).
- Modo **"rellenar y seguir"**: arrancar el reloj simulado en el pasado (p. ej. hace 30 días), ejecutar acelerado hasta alcanzar la hora actual y continuar en tiempo real. Da histórico para entrenar y datos en vivo a la vez.

## 9. Catálogo de fallos

### 9.1 Principio: valor real frente a valor medido

El simulador tiene tres capas separadas:

1. **Proceso real**: nivel, caudal, presión que hay de verdad en depósito y bomba.
2. **Instrumento**: lo que mide el transmisor = valor real + ruido + fallo (si lo hay).
3. **Comunicación**: lo que llega por MQTT, que puede llegar tarde, duplicado o no llegar.

**Los PID trabajan con el valor medido, no con el real.** Un fallo de sensor se propaga al proceso: si LT-101 deriva +5 %, el LIC "corrige" y el nivel real acaba en 55 %.

### 9.2 Sensores (solo cambian el valor medido)

| ID | Fallo | Tags | Cómo se simula | Efecto en la planta |
|---|---|---|---|---|
| **F01** | Pico | Cualquier analógica | Una muestra aislada de ±5–10 % del rango | Ninguno si el PID filtra; golpe en la salida si no |
| **F02** | Congelado | LT-101, FT-101 | Repite el último valor, sin ruido, durante minutos u horas | Con LT congelado el LIC deja la válvula quieta, el nivel real se va y salta LSLL o LSHH |
| **F03** | Deriva | LT-101, FT-101 | Error creciente lento (p. ej. +2 % por hora simulada) | El lazo sigue "contento" mientras el proceso real se aleja; se delata porque los interruptores no cuadran con el transmisor |
| **F04** | Sesgo | PT-101, TT-101 | Error constante que aparece de golpe (mala calibración) | Solo afecta a la medida; se detecta comparando con el modelo físico |
| **F05** | Ruido aumentado | FT-101, VT-101 | σ ×5 (cable o conector en mal estado) | El PID se mueve más y desgasta el actuador |
| **F06** | Fallo de lazo 4–20 mA | Cualquier analógica | Valor a −2,5 % o 106 % del rango (NAMUR NE43: < 3,6 mA o > 21 mA), calidad `bad` | El PID debería pasar a MAN o congelar la salida |

### 9.3 Actuadores

| ID | Fallo | Tags | Cómo se simula | Efecto |
|---|---|---|---|---|
| **F07** | Stiction FCV-100 | ZT-100 | La posición solo se mueve cuando la diferencia con la orden supera una banda (2–4 %), y entonces salta | Ciclo límite: nivel en diente de sierra |
| **F08** | Válvula atascada | ZT-100 | Posición fija aunque cambie la orden | El LIC satura (windup) y se pierde el nivel |
| **F09** | Disparo del variador | P-101.FAULT | La bomba se para | Caudal a 0, sube el nivel; prueba LIC y LSHH |

### 9.4 Equipo y proceso (cambian el proceso real)

| ID | Fallo | Cómo se simula | Firma en los datos |
|---|---|---|---|
| **F10** | Desgaste del rodete | H0 baja de 30 a ~25,5 m a lo largo de semanas simuladas | SC-101 sube para dar los mismos 700 kg/h; VT-101 crece. Caso de RUL |
| **F11** | Cavitación | No se inyecta: aparece con nivel muy bajo | Ruido en FT-101, oscilación en PT-101, +2 mm/s en VT-101 |
| **F12** | Fuga en el depósito | Salida de 20–80 kg/h no medida | El LIC abre más la entrada sin cambio en la descarga |
| **F13** | Filtro de descarga sucio | k_s sube poco a poco | PT-101 sube y hace falta más velocidad. Distinguible de F10: aquí la presión sube, en F10 baja |
| **F14** | Desequilibrio de la bomba | Escalón en VT-101 sin cambios hidráulicos | Solo vibración: no todo fallo se ve en el proceso |

Nota F12: no hay caudalímetro de entrada, pero el caudal de entrada se estima con la ecuación de válvula a partir de PT-100 y ZT-100 (sensor virtual). Con él se cierra el balance de masa y se detecta la fuga.

### 9.5 Perturbaciones (no son fallos, pero se registran)

| ID | Evento | Para qué sirve |
|---|---|---|
| **E01** | Caída de presión de alimentación | Que el detector aprenda que **no** es una anomalía del equipo |
| **E02** | Cambio de consigna o perfil de demanda | Distinguir operación normal de fallo |
| **E03** | Paro programado | Cambio de modo, no anomalía |

### 9.6 Datos y comunicación (capa de publicación)

| ID | Fallo | Cómo se simula | Qué pone a prueba |
|---|---|---|---|
| **D01** | Hueco | No se publica durante N segundos | Tratamiento de huecos (interpolar o marcar) |
| **D02** | Duplicados | Mismo mensaje enviado dos veces | Idempotencia de la ingesta |
| **D03** | Llegada tardía o desordenada | Envío retrasado conservando el `ts` original | Tiempo del evento frente a tiempo de ingesta |
| **D04** | Reloj desfasado | Un tag publica con `ts` desplazado ±N s | Alineación de series |
| **D05** | Mensaje corrupto | JSON roto o `value: NaN` | Validación de entrada; a cola de rechazados |

### 9.7 Inyección

Cada fallo es una entrada en la configuración con uno de tres modos de disparo:

- **Programado**: inicio y duración fijos (pruebas reproducibles).
- **Aleatorio**: tasa media (p. ej. 2/día), llegadas según Poisson, duración y magnitud dentro de rangos.
- **Condicional**: se activa cuando el proceso cumple una condición (p. ej. cavitación con nivel < 15 %).

Reglas:

- Tasas expresadas en **tiempo simulado** (funcionan igual en modo acelerado).
- **Semilla aleatoria configurable**: misma semilla, misma historia; permite comparar modelos sobre los mismos datos.
- Al principio, **no se permiten dos fallos simultáneos sobre el mismo tag**.

### 9.8 Registro (etiquetas reales / ground truth)

- El simulador publica inicio y fin de cada fallo en un topic aparte: `demo/planta1/tanques/T101/_eventos`. **Nunca mezclado con los datos de los tags.**
- Campos: id, tipo de fallo, categoría (sensor, actuador, proceso, perturbación, datos), tag afectado, inicio, fin, parámetros, severidad.
- En TimescaleDB se guarda en la tabla `eventos_simulados`, separada de las medidas.
- Los fallos de datos (D01–D05) se registran **antes** de enviar nada, para saber qué pasó aunque el fallo impida que llegue el mensaje.

### 9.9 Fases

| Fase | Fallos | Objetivos |
|---|---|---|
| **MVP** | F01, F02, F03, F06, E01, E02, D01, D02, D03 | Análisis exploratorio, detección de anomalías, calidad de datos |
| **2ª iteración** | F04, F05, F07, F08, F09 | Monitorización de lazos |
| **3ª iteración** | F10, F11, F12, F13, F14 | Mantenimiento predictivo, detección de fugas |
| **Al escalar** | D04, D05 | Ingesta robusta a escala |

## 10. Siguiente paso

Diseño de la planta cerrado. Siguiente: montar el entorno en el ordenador (Docker, Git, Python, MQTT Explorer, DBeaver) y levantar broker, base de datos y Grafana.
