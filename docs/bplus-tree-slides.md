# Cómo se construyeron las slides de Árboles B+

## Resultado

- 232 slides en HTML (reveal.js), publicadas en GitHub Pages: https://crola1702.github.io/DSA-Resources/slides/bplus-tree/
- Cada slide es un video corto. Se avanza con las flechas y la tecla `S` abre la vista de presentador con notas.
- Código fuente: [`src/bplus-tree/`](../src/bplus-tree/) en este repositorio.

## Herramientas (versiones exactas)

- Python 3.14.3, en un entorno virtual (`.venv`).
- Manim Community 0.22.0 (renderizador Cairo, por CPU).
- manim-slides 5.7.1, con PySide6 6.12.1 para el modo `present` (sin PySide6 falla con "No Qt bindings could be found").
- PyAV 19.0.2, que manim usa para codificar el video con libx264.
- black 26.12.0, para dar formato al código que aparece en pantalla (largo de línea 60).
- Fuentes del sistema: Liberation Sans y Liberation Mono.

## Estructura del código

- `eda_10_bplus_v2.py`: la escena `EDA10BPlusSlides`, que hereda de `Slide` (manim-slides). Es el único archivo que se renderiza.
- `eda_10_arboles_bplus.py`: árboles de ejemplo y funciones de dibujo que reutiliza la escena.
- `eda_common.py` y `common.py`: estilo y utilidades compartidas de la serie de videos del curso.
- `narrate.py`: versión mínima de las utilidades de voz en off. Las slides no tienen voz, así que solo se necesitan tres funciones.
- Cada `self.next_slide(notes="...")` marca una pausa: el presentador avanza con un clic, y el texto de `notes` es la nota de esa slide.
- `skip_reversing = True`: al retroceder salta a la slide anterior en vez de reproducir la animación al revés (generar los clips en reversa fallaba en PyAV a 720p).
- Las pausas internas quedan en máximo 0,05 s, para que la animación arranque apenas se presiona la flecha.
- El desvanecimiento al cerrar una sección ocurre al inicio de la slide siguiente, así ninguna slide queda en blanco.

## Contenido y verificación

- El código del árbol B+ sigue el estilo de la documentación del curso (https://isis1225devs.github.io/ISIS1225-Structure-Documentation/): diccionarios en vez de clases, constructores `new_*`, funciones recursivas sobre los nodos (`insert_node`, `get_node`, `keys_range`) y el orden (`order`) guardado en el árbol. El ejemplo es de orden 4.
- Ese mismo código se ejecuta con un rastreador de líneas (`sys.settrace`), y cada paso que se ve en pantalla (línea resaltada a la izquierda, nodo resaltado a la derecha) sale de esa ejecución real.
- Cada árbol, cada recorrido y cada cifra (lecturas, tamaños, tiempos) se comprueba con `assert` en el mismo archivo antes de renderizar. Importar el módulo ya ejecuta todas las comprobaciones.

## Estilo visual

- Copia el formato de las presentaciones del curso: fondo azul marino `#16242F`, recuadros `#1F3240` con tres puntos (rojo, amarillo, verde), acentos rosado `#EB8FD8`, verde `#B9D4B4` y morado `#BA94E9`.
- Texto en Liberation Sans, código en Liberation Mono, el texto vertical "Estructuras de Datos y Algoritmos" en el borde izquierdo y el número de página abajo a la derecha.
- Nodos del árbol: recuadros redondeados con la llave en negrita; hojas en verde, nodos internos en morado y coral cuando un nodo se desborda.

## Comandos

Desde `src/bplus-tree/`:

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/manim-slides render -qm eda_10_bplus_v2.py EDA10BPlusSlides      # 720p30 (-ql para borradores en 480p)
.venv/bin/manim-slides convert EDA10BPlusSlides slides/EDA10BPlusSlides.html --to html --offline
.venv/bin/manim-slides present EDA10BPlusSlides                            # presentación local, sin navegador
```

- El render en 720p tarda unos 10 minutos en un portátil.
- `--offline` incluye reveal.js dentro de la carpeta `_assets`, así que el HTML no depende de internet.
- La salida queda en `slides/EDA10BPlusSlides.html` y `slides/EDA10BPlusSlides_assets/`.

## Publicación

- Se copian el HTML (como `slides/bplus-tree/index.html`) y su carpeta `EDA10BPlusSlides_assets/`, solo con los archivos que el HTML usa.
- Un workflow de GitHub Actions ([`.github/workflows/pages.yml`](../.github/workflows/pages.yml), con `actions/upload-pages-artifact@v3` y `actions/deploy-pages@v4`) publica el repositorio en GitHub Pages en cada push a `main`.
