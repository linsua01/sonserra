# Obra: landing por etapas

Una página con las etapas de un proyecto de obra: cada etapa con su título, fecha, descripción y galería de fotos.

## Cómo se usa

1. **Una carpeta por etapa** dentro de `etapas/`. El número del principio marca el orden: `01-estado-inicial`, `02-demolicion`, `03-estructura`…
2. **Mete las fotos** en la carpeta de su etapa (JPG, PNG o HEIC del iPhone). Salen ordenadas por nombre.
3. **El texto de la etapa** en `etapa.txt`:
   ```
   titulo: Demolición
   fecha: Febrero 2026
   ---
   Descripción de la etapa. Varios párrafos separados por una línea en blanco.
   ```
4. **Texto en una foto (opcional):** un `.txt` con el mismo nombre que la foto (`foto-01.jpg` → `foto-01.txt`), con `titulo:` y, después de `---`, la descripción. Si solo escribes una línea, es el título.
5. **Título del proyecto** en `proyecto.txt` (título, subtítulo e introducción).
6. **Generar la página:**
   ```
   python3 build.py --open
   ```
   Crea `dist/` con `index.html` y las fotos reducidas. Para publicarla, sube la carpeta `dist/` entera a cualquier hosting estático.

Para quitar una etapa sin borrarla, pon `_` delante del nombre de la carpeta (`_04-pruebas`).
