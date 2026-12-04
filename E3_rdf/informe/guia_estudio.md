# Guía de estudio para la exposición

Apoyo para preparar la exposición del grafo de conocimiento Smart City Barcelona (E3). Va en el mismo orden que la presentación: `E3_rdf/informe/exposicion.html`.

**Cómo usar la presentación**

- Se avanza con las flechas del teclado o con la rueda del mouse.
- Las diapositivas no llevan notas. Qué abrir y tocar en cada pantalla de GraphDB está en `E3_rdf/informe/guion_demo.html`, y las preguntas para practicar en `E3_rdf/informe/preguntas.html`.
- El botón **Todos los archivos** abre el índice con los CSV, los TTL, el código y las consultas.
- Los botones **Ejecutar en GraphDB** solo funcionan con GraphDB en marcha (`docker compose up -d`) y con el repositorio **bcn-kg** seleccionado en `localhost:7200`.

---

## 1. El inicio: estaciones llenas y vacías

El 12/11/2026 a las 17:30 se capturó cuántas bicis había estacionadas en cada estación de Bicing.

- **Estación llena:** muchas bicis estacionadas, esperando a que alguien las retire.
- **Estación vacía:** se llega a buscar una bici y no hay ninguna.
- Los datos no dicen nada de las personas. Una bici en uso no está en ninguna estación, así que no aparece.

| Distrito | Bicis | Estaciones | Vacías |
|---|---:|---:|---:|
| Sant Martí (frente al mar) | 1 220 | 93 | 4 |
| Sarrià-Sant Gervasi (zona alta) | 20 | 39 | 22 |

Sant Martí tiene 13,1 bicis por estación en promedio; Sarrià, 0,5.

**Hipótesis, no conclusión:** Barcelona baja en pendiente desde la montaña hasta el mar. La gente baja en bici y no vuelve a subir en bici, así que las bicis se quedan abajo. Una sola captura muestra el patrón, no la causa.

**El aire no era el problema:** a esa hora el NO₂ (dióxido de nitrógeno, el gas de los escapes) estuvo por debajo de 25 µg/m³, la guía de la OMS, en toda la ciudad.

**Frase para pasar al proyecto:** «Para ver esto unimos tres fuentes que nunca se habían cruzado: Bicing, el Ayuntamiento y Copernicus. Eso es interoperabilidad.»

---

## 2. Qué es una tripleta (desde cero)

Una tripleta es una frase de tres partes:

> **Pedro** · **tiene edad** · **10**

- **Sujeto:** de quién se habla.
- **Predicado:** qué se dice de él (el «verbo»).
- **Objeto:** el dato, o la otra cosa con la que se conecta.

Un grafo es un conjunto de muchas de esas frases.

## 3. El proceso de clase (caso artículos), paso a paso

1. **Datos:** una tabla. En clase eran artículos; aquí, tres APIs limpiadas en 11 CSV.
2. **Clases:** ¿de qué cosas hablan los datos? Cada cosa es una **caja** del modelo (Estación, Barrio, Distrito, Celda, Contaminante, Red).
3. **Modelo:** dentro de cada caja van sus **propiedades** (nombre, bicis…). Las **flechas** son las relaciones entre cajas. Se reutiliza schema.org y solo se crea `vocab:` si falta algo.
4. **Diccionario:** cada columna de origen se asigna a una propiedad (`E3_rdf/modelo/mapeo_campos.csv`).
5. **URIs:** un nombre único para cada cosa, sin espacios ni tildes. En clase era `data:Universidad_Central`; aquí, `data:estacion_00028670…`.
6. **Tripletas:** primero el `rdf:type` de cada cosa y después sus propiedades.
7. **Serializar a TTL** con rdflib e importar en GraphDB.

### El ejemplo de la profesora (Universidad Central)

| Sujeto | Predicado | Objeto | Sale de… |
|---|---|---|---|
| data:Universidad_Central | rdf:type | schema:Organization | la **caja** |
| data:Universidad_Central | schema:name | "Universidad Central" | lo que está **dentro de la caja** |
| data:Universidad_Central | schema:location | data:Quito | la **flecha** |
| data:Quito | schema:containedInPlace | data:Ecuador | la **flecha** |

### Lo mismo en nuestro proyecto

| Sujeto | Predicado | Objeto |
|---|---|---|
| data:estacion_00028670 | rdf:type | vocab:EstacionBicicleta |
| data:estacion_00028670 | schema:name | "PL JOANIC - C / BRUNIQUER, 59" |
| data:estacion_00028670 | schema:containedInPlace | data:barrio_31 |
| data:barrio_31 | schema:containedInPlace | data:distrito_06 |

Así como Quito está en Ecuador, la estación está en un barrio y el barrio está en un distrito.

## 4. ¿Cuándo se usa `data:` y cuándo comillas?

- **`data:Quito`** es **una cosa**: tiene su propia caja y se pueden decir más frases sobre ella, así que también aparece como sujeto.
- **`"Quito"`** es **solo texto**: ahí termina el camino.

**Pregunta para decidir:** ¿se va a decir algo más de esto? Si la respuesta es sí, `data:`. Si es solo un valor (nombre, número, fecha), comillas.

- `"15"^^xsd:integer`: el `^^` indica el tipo de dato.
- `"English"@en`: el `@` indica el idioma.
- `rdf:`, `schema:`, `sosa:` y `dcterms:` son palabras de diccionarios estándar. `vocab:` son palabras propias del proyecto. `data:` son las cosas reales: estaciones, barrios, celdas.

## 5. Cómo leer `vocab.ttl` (el diccionario propio)

Cuando se inventa una palabra, como `vocab:anclajesLibres`, hay que explicarla. Se explica con tripletas cuyo sujeto es la propia palabra. El `;` significa «mismo sujeto, otra frase».

| Sujeto | Predicado | Objeto | Se lee |
|---|---|---|---|
| vocab:anclajesLibres | rdf:type | rdf:Property | «es una propiedad» |
| vocab:anclajesLibres | rdfs:label | "anclajes libres"@es | «se llama "anclajes libres"» |
| vocab:anclajesLibres | rdfs:domain | schema:Observation | «se usa en una observación» |
| vocab:anclajesLibres | rdfs:range | xsd:nonNegativeInteger | «guarda un número entero» |

En los datos (`bicing.ttl`) esa palabra se usa como predicado:

```
data:estado_00028670…   vocab:anclajesLibres   "5"^^xsd:nonNegativeInteger
```

---

## 6. El modelo, caja por caja

La idea en una frase: **la estación en el centro, lo que cambia con el tiempo separado de lo que no cambia, y la ubicación como enlace entre las tres fuentes.**

1. **Estación (azul, CityBikes).** Todas las preguntas buscan estaciones. Es `vocab:EstacionBicicleta`, subclase de `schema:CivicStructure`.
2. **Estado de la estación (`schema:Observation`).** Las bicis y los anclajes cambian cada minuto. Si estuvieran dentro de la estación, cada captura borraría la anterior. Por eso el estado es una observación con fecha que apunta a la estación (`observationAbout`).
3. **Red y operadores.** La estación es parte de la red Bicing (`dcterms:isPartOf`). La red la operan BSM, CESPA y PBSC (`schema:provider`) y presta servicio en Barcelona (`schema:areaServed`).
4. **Territorio (violeta, Open Data BCN).** Estación → barrio → distrito → Barcelona, siempre con `schema:containedInPlace`, el mismo patrón que Loja → Ecuador en clase. La estación no apunta directo al distrito porque se deduce de la cadena; repetirlo podría generar contradicciones.
5. **Aire (verde, CAMS).** Cada medición también es una `schema:Observation`, la misma clase que el estado de Bicing. El contaminante es un nodo (`sosa:ObservableProperty`), no un texto, así se puede pedir «todas las mediciones de NO₂».
6. **Celda CAMS (dorada): el puente.** Ver la sección 7.

**Tres reglas que explican todo el diagrama:**

1. Lo que cambia con el tiempo es una `Observation`.
2. Todo «dónde» usa `containedInPlace`.
3. Se reutiliza vocabulario estándar, y `vocab:` solo cuando falta algo.

## 7. La celda CAMS

### Qué es

Copernicus CAMS no mide el aire en cada estación: divide el mapa en una cuadrícula de 0,1° (unos 11 km de norte a sur y 8 km de este a oeste) y da **un valor de aire por cuadrado**. Cada cuadrado es una **celda**. Es como un tablero de ajedrez sobre el mapa.

Barcelona cae en 4 celdas:

| Celda | Estaciones | Datos de aire |
|---|---:|---|
| celda_41.35_2.15 | 301 | Sí |
| celda_41.45_2.15 | 193 | Sí |
| celda_41.35_2.25 | 6 | Sí |
| celda_41.45_2.25 | 42 | No (no se capturó ningún punto ahí) |

### Por qué se llama así

**El nombre lo pusimos nosotros**, porque CAMS no les da código a sus cuadrados. Se compone de `celda_` más las coordenadas del **centro** del cuadrado. Como el nombre se **calcula** a partir de la ubicación, Bicing y el aire llegan al mismo nombre cada uno por su lado, sin ponerse de acuerdo.

### Por qué conecta las dos fuentes

En un grafo, **el mismo nombre es el mismo nodo**.

```
bicing.ttl:        estacion_PL_JOANIC  containedInPlace  celda_41.45_2.15
calidad_aire.ttl:  medicion_NO2        observationAbout  celda_41.45_2.15

En GraphDB:  PL JOANIC ──▶ (celda_41.45_2.15) ◀── NO₂ = 20,5
```

Al cargar los dos archivos, GraphDB no crea dos celdas: crea una, a la que llegan flechas de los dos lados. En SPARQL se nota porque la misma variable aparece dos veces:

```sparql
?estacion  schema:containedInPlace  ?celda .
?medicion  schema:observationAbout  ?celda .
```

Si los nombres difieren en una sola letra, quedan dos nodos distintos y la consulta devuelve vacío.

### El error «2 celdas → 4 celdas»

Open-Meteo devolvía una coordenada redondeada (`41.4, 2.2`) en 5 de los 6 puntos consultados, aunque los datos de aire eran distintos. En el Entregable 2 se usó esa coordenada como identificador, así que se juntaron cuadrados distintos y se perdieron 2 series. La corrección fue calcular la celda a partir del punto **solicitado**. Está documentado en `E3_rdf/scripts/preprocesar.py`.

### Respuestas cortas

- **¿Por qué la celda conecta aire y bicis?** «Porque es lo único que las dos fuentes tienen en común. Bicing sabe dónde está la estación, CAMS da el aire por cuadrado. La estación dice "estoy en esta celda" y la medición dice "soy de esta celda". Las dos apuntan al mismo nodo.»
- **¿Por qué no poner el NO₂ directo en la estación?** «Porque no se midió ahí, es el valor de todo el cuadrado. Además se repetiría el mismo dato en cientos de estaciones. La distancia de la estación al centro de la celda (`distanciaACeldaModeloKm`) indica qué tan representativo es.»
- **¿Qué pasa si hago clic en la URI?** «`example.org` es un dominio reservado para ejemplos. La URI es un identificador, como una cédula, no una página web. En GraphDB, en cambio, el clic abre la ficha del nodo con todas sus tripletas.»

---

## 8. Resultados

| Pregunta | Resultado |
|---|---|
| PC11 · 5 o más bicis y NO₂ ≤ 25 µg/m³ | 183 estaciones |
| PC14 · Celda con el NO₂ más alto | celda_41.45_2.15 (20,5 µg/m³), 193 estaciones |
| PC12 · Pocos anclajes y PM10 diario > 50 | 0 (máximo diario 5,6) |
| PC13 · 3 o más eléctricas y PM2.5 > 15 | 0 (máximo 2,7) |
| PC15 · 1 bici o menos y NO₂ > 40 | 0 (máximo 20,5) |

Un resultado vacío también es una respuesta: el grafo confirma que ese día no hubo estaciones en esa situación.

**Limitaciones:** es una captura de un momento, no una serie histórica; la celda es una aproximación de unos 11 km; 42 estaciones quedaron sin dato de aire.
