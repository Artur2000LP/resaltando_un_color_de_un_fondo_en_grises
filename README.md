# Color selectivo con OpenCV

> Aplicación en Python para conservar un color y convertir el resto de la imagen a escala de grises. Funciona con fotografías, videos y cámara en tiempo real.

![Demostración del color selectivo](resaltando-un-color.gif)

## Características

- Elige entre rojo, naranja, amarillo, verde, cian, azul, morado y rosa.
- Ajusta la sensibilidad del tono para incluir más o menos colores cercanos.
- Abre una fotografía y guarda el resultado procesado.
- Procesa video o cámara en tiempo real, con opción de vista espejo.
- Guarda el fotograma actual como una imagen JPG.

## Requisitos

- Python 3
- OpenCV
- NumPy
- Pillow
- Tkinter, incluido normalmente con Python

Instala las dependencias desde una terminal:

```bash
pip install opencv-python numpy Pillow
```

En algunas distribuciones de Linux, Tkinter se instala por separado mediante el gestor de paquetes del sistema.

## Cómo ejecutar

Desde esta carpeta, ejecuta:

```bash
python color_selectivo_menu.py
```

En la aplicación, selecciona **Foto** para abrir una imagen o **Tiempo real** para usar la cámara o abrir un archivo de video. Ajusta el color y la sensibilidad según el resultado. Las imágenes guardadas se crean en `Resultados_Color_Selectivo`.

## Cómo funciona

La imagen se convierte del espacio de color BGR a HSV. El programa crea una máscara para el tono seleccionado, conserva esos píxeles en color y convierte los píxeles restantes a escala de grises. También aplica un filtro mediano y una operación morfológica para reducir ruido en la máscara.

## Más información

- [Artículo sobre el proyecto](https://omes-va.com/resaltando-color-de-un-fondo-en-grises/)
- [Video del proyecto](https://youtu.be/AEsqJSTQJgk)
- [Mi sitio web y contacto](https://arturoletonaporras.com/)
