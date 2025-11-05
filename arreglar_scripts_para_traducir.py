# arreglar_scripts_para_traducir.py
import re
from pathlib import Path
import shutil

# --- CONFIGURACIÓN ---

# Palabras clave comunes en el Screen Language de Ren'Py que indican texto visible para el usuario.
# Se usarán para identificar qué textos en las pantallas (screens) deben ser traducibles.
UI_KEYWORDS = {
    'message', 'text', 'title', 'label', 'caption', 'tooltip', 'alt',
    'what', 'subtitle', 'display', 'prompt', 'value'
}

# Lista de archivos a excluir del procesamiento.
# Generalmente, 'options.rpy' y 'gui.rpy' contienen lógica y configuraciones
# que no deben modificarse automáticamente para evitar romper la interfaz.
FILES_TO_EXCLUDE = ["options.rpy", "00gui.rpy", "gui.rpy"]

# --- LÓGICA PRINCIPAL ---

def wrap_translatable_strings_in_file(filepath: Path):
    """
    Analiza un archivo .rpy y envuelve los textos traducibles con la función _().

    Args:
        filepath: La ruta al archivo .rpy a procesar.

    Returns:
        El número de cambios realizados en el archivo.
    """
    try:
        original_content = filepath.read_text(encoding='utf-8', errors='replace')
        lines = original_content.splitlines()
    except Exception as e:
        print(f"  -> Error al leer el archivo {filepath.name}: {e}")
        return 0

    new_lines = []
    changes_count = 0

    for line_number, line in enumerate(lines):
        # Ignorar líneas que ya están traducidas, son comentarios, etiquetas, o código Python complejo.
        if '_(' in line or line.lstrip().startswith(('#', 'label', 'python:', '$', 'def', 'class', 'init', 'menu:')):
            new_lines.append(line)
            continue

        # --- CASO 1: Diálogo y Narración ---
        # Busca líneas que son narración ("...") o diálogo (personaje "...").
        # Ignora código como 'with vpunch' que pueda venir después.
        # Expresión regular:
        # ^(\s*) - Captura la sangría inicial.
        # (?:([a-zA-Z0-9_]+)\s+)? - Captura opcional del nombre del personaje.
        # ("[^"\\]*(?:\\.[^"\\]*)*") - Captura el texto entre comillas, manejando comillas escapadas (\\").
        # (.*) - Captura el resto de la línea (código, comentarios, etc.).
        match = re.match(r'^(\s*)(?:([a-zA-Z0-9_]+)\s+)?("[^"\\]*(?:\\.[^"\\]*)*")(.*)', line)

        # Evitar falsos positivos con llamadas a funciones, como `call screen you_sure("...")`
        is_false_positive = match and match.group(2) and match.group(2) in ['call', 'show', 'hide', 'scene', 'play', 'queue']

        if match and not is_false_positive:
            indent, character, text, rest_of_line = match.groups()

            # Reconstruir la línea envolviendo el texto en _()
            if character:
                # Diálogo de personaje: p _("...")
                new_line = f'{indent}{character} _({text}){rest_of_line}'
            else:
                # Narración: _("...")
                new_line = f'{indent}_({text}){rest_of_line}'

            new_lines.append(new_line)
            changes_count += 1
            continue

        # --- CASO 2: Textos de UI y asignaciones de variables ---
        # Busca 'keyword "..."' o 'variable = "..."'
        # Expresión regular:
        # ^(\s*) - Captura la sangría.
        # (\w+) - Captura la palabra clave o variable.
        # (\s*=\s*|\s+) - Captura el signo igual o espacios.
        # ("[^"\\]*(?:\\.[^"\\]*)*") - Captura el texto entre comillas.
        # (.*) - El resto de la línea.
        match = re.match(r'^(\s*)(\w+)(\s*=\s*|\s+)("[^"\\]*(?:\\.[^"\\]*)*")(.*)', line)
        if match:
            indent, keyword, separator, text, rest_of_line = match.groups()

            # Solo modificar si la palabra clave está en nuestra lista de UI_KEYWORDS.
            if keyword in UI_KEYWORDS:
                new_line = f'{indent}{keyword}{separator}_({text}){rest_of_line}'
                new_lines.append(new_line)
                changes_count += 1
                continue

        # Si ningún caso coincide, mantener la línea original.
        new_lines.append(line)

    # Si se hicieron cambios, guardar el archivo nuevo y hacer una copia de seguridad del original.
    if changes_count > 0:
        new_content = '\n'.join(new_lines)
        # Solo escribir si el contenido realmente cambió.
        if new_content != original_content:
            try:
                # Crear backup
                backup_path = filepath.with_suffix('.rpy.bak')
                if not backup_path.exists():
                    shutil.copy(filepath, backup_path)

                # Guardar el archivo modificado
                filepath.write_text(new_content, encoding='utf-8')
                print(f"  -> Modificado '{filepath.name}': {changes_count} textos preparados para traducir.")
                return changes_count
            except Exception as e:
                print(f"  -> Error al escribir en el archivo {filepath.name}: {e}")
                return 0

    return 0

def main():
    """
    Función principal que recorre los archivos del proyecto y los procesa.
    """
    print("--- Iniciando preparación de archivos para traducción de Ren'Py ---")

    game_dir = Path("game")
    if not game_dir.is_dir():
        print(f"ERROR: No se encuentra el directorio '{game_dir}'. Asegúrate de ejecutar el script en la raíz de tu proyecto Ren'Py.")
        return

    files_to_process = [f for f in game_dir.rglob("*.rpy") if f.name not in FILES_TO_EXCLUDE and not f.name.startswith('.')]

    if not files_to_process:
        print("No se encontraron archivos .rpy para procesar en el directorio 'game'.")
        return

    total_changes = 0
    files_modified_count = 0

    for filepath in files_to_process:
        print(f"Procesando: {filepath.relative_to(game_dir)}...")
        changes = wrap_translatable_strings_in_file(filepath)
        if changes > 0:
            total_changes += changes
            files_modified_count += 1

    print("\n--- Proceso finalizado ---")
    if total_changes > 0:
        print(f"¡Éxito! Se prepararon {total_changes} textos en {files_modified_count} archivos.")
        print("Ahora puedes ejecutar Ren'Py para que genere las nuevas líneas en los archivos de traducción.")
    else:
        print("No se encontraron nuevos textos que necesiten ser preparados para la traducción.")


if __name__ == "__main__":
    main()
