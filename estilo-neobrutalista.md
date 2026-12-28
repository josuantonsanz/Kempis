# Estilo neobrutalista para las webs

Guía para mantener el mismo aire en todas las herramientas y páginas. Sirve para consultarla a mano o para pegarla en un asistente al empezar un proyecto nuevo.

## Principios

Las webs son gratuitas, funcionan en el navegador y respetan la privacidad: los archivos del usuario se procesan en su propio equipo. Se publican en GitHub Pages, así que todo tiene que ser estático.

En lo visual manda el contraste. Los bloques se ven como piezas sólidas, con borde negro y sombra dura, y la jerarquía se consigue con tamaño, peso y color plano.

## Base fija

| Elemento | Valor |
|---|---|
| Color principal | Amarillo `#FFE500` |
| Tipografía de títulos | Archivo Black |
| Bordes | Negros y bien visibles |
| Sombras | Duras, desplazadas y sin desenfoque |

## Valores complementarios (orientativos)

Estos completan la base y se pueden ajustar en cada web.

```css
@import url('https://fonts.googleapis.com/css2?family=Archivo+Black&display=swap');

:root {
  --amarillo: #FFE500;
  --negro: #000000;
  --blanco: #FFFFFF;
  --fondo: #FFFDF0;

  --borde: 3px solid var(--negro);
  --sombra: 6px 6px 0 var(--negro);
  --sombra-s: 3px 3px 0 var(--negro);
  --radio: 0;

  --fuente-titulo: 'Archivo Black', 'Arial Black', sans-serif;
  --fuente-texto: system-ui, -apple-system, 'Segoe UI', sans-serif;
}
```

## Componentes

```css
*, *::before, *::after { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--fondo);
  color: var(--negro);
  font: 1rem/1.55 var(--fuente-texto);
}

h1, h2, h3 {
  font-family: var(--fuente-titulo);
  line-height: 1.1;
}

.cabecera {
  background: var(--amarillo);
  border-bottom: var(--borde);
  padding: 1.5rem;
}

.tarjeta {
  background: var(--blanco);
  border: var(--borde);
  border-radius: var(--radio);
  box-shadow: var(--sombra);
  padding: 1.25rem;
}

.boton {
  background: var(--amarillo);
  color: var(--negro);
  border: var(--borde);
  box-shadow: var(--sombra-s);
  font-family: var(--fuente-titulo);
  padding: .7rem 1.2rem;
  cursor: pointer;
  transition: transform .08s, box-shadow .08s;
}
.boton:hover  { transform: translate(-1px, -1px); box-shadow: 4px 4px 0 var(--negro); }
.boton:active { transform: translate(3px, 3px);   box-shadow: none; }

input, select, textarea {
  background: var(--blanco);
  color: var(--negro);
  border: var(--borde);
  font: inherit;
  padding: .6rem .8rem;
  width: 100%;
}

:focus-visible {
  outline: 3px solid var(--negro);
  outline-offset: 3px;
}

.zona-soltar {
  border: 3px dashed var(--negro);
  background: var(--blanco);
  padding: 2.5rem 1rem;
  text-align: center;
}
.zona-soltar.activa { background: var(--amarillo); }
```

## Composición

Una columna centrada de unos 900 px suele bastar para las herramientas. Entre bloques conviene dejar aire (1,5 a 2 rem) para que las sombras respiren. En móvil las tarjetas se apilan y los botones principales ocupan todo el ancho.

El recorrido habitual de una herramienta es: cabecera con nombre y una frase, zona de entrada, opciones, resultado y descarga.

## Qué evitar

- Degradados, sombras difuminadas y efectos de cristal.
- Grises muy claros para texto o bordes.
- Texto amarillo sobre blanco, porque apenas se lee.
- Archivo Black en párrafos largos.

## Texto para pegar en un asistente

> Crea una web estática para GitHub Pages con estilo neobrutalista: amarillo #FFE500, títulos en Archivo Black, bordes negros gruesos y sombras duras sin desenfoque. Debe funcionar entera en el navegador, sin enviar datos a ningún servidor, y verse bien en móvil.
