# traducir_renpy_v5.py - DETECTA COMILLAS INTERNAS Y ESCAPES
import re
import csv
from pathlib import Path

# === CONFIG ===
IDIOMA = "espanol"
TL_DIR = Path("game") / "tl" / IDIOMA
CSV_FILE = "traduccion.csv"
PREV_CSV = "traduccion_prev.csv"
BACKUP = True
# =============

def extraer():
    print(f"Extrayendo textos con comillas internas de {TL_DIR}...")
    filas = []
    visto = set()

    for archivo in TL_DIR.rglob("*.rpy"):
        if archivo.name.startswith("."): continue
        try:
            lineas = archivo.read_text(encoding='utf-8', errors='replace').splitlines()
        except Exception as e:
            print(f"Error {archivo}: {e}")
            continue

        i = 0
        while i < len(lineas):
            linea = lineas[i]
            num_linea = i + 1

            # 1. old "texto con \"comillas\""
            m_old = re.match(r'^\s*old\s+"(.*)"\s*(?:#.*)?$', linea, re.DOTALL)
            if m_old:
                orig = m_old.group(1)
                key = (archivo.name, orig)
                if key not in visto:
                    filas.append([archivo.name, orig, ""])
                    visto.add(key)
                i += 1
                continue

            # 2. # cualquier cosa "texto con \" y {color}" → siguiente línea: "" o s ""
            if linea.lstrip().startswith('#'):
                # Buscar TODO desde la primera " hasta la última "
                match = re.search(r'"([^"]*?)"\s*$', linea)
                if not match:
                    # Si no termina en ", buscar en múltiples líneas
                    full_text = linea
                    j = i + 1
                    while j < len(lineas) and not lineas[j].strip().endswith('""'):
                        full_text += " " + lineas[j].strip()
                        j += 1
                    match = re.search(r'"(.*)"$', full_text, re.DOTALL)
                if match:
                    orig = match.group(1)
                    key = (archivo.name, orig)
                    if key not in visto and i + 1 < len(lineas):
                        next_line = lineas[i + 1].strip()
                        if next_line == '""' or re.match(r'^[a-zA-Z_].*""$', next_line):
                            filas.append([archivo.name, orig, ""])
                            visto.add(key)
                        i += 1
            i+=1


    # Guardar
    with open(CSV_FILE, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(["archivo", "original", "traduccion"])
        writer.writerows(filas)

    print(f"ÉXITO: {len(filas)} textos únicos (incluye comillas internas) → {CSV_FILE}")

def aplicar():
    if not Path(CSV_FILE).exists():
        print("Ejecuta 'extraer' primero.")
        return

    trads = {}
    with open(CSV_FILE, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["traduccion"].strip():
                key = (row["archivo"], row["original"].strip())
                trad = row["traduccion"].strip()
                # Restaurar escapes
                trad = trad.replace('\\"', '"').replace("\\{", "{").replace("\\}", "}")
                trads[key] = trad

    modificados = 0
    for archivo in TL_DIR.rglob("*.rpy"):
        if archivo.name.startswith("."): continue
        try:
            texto = archivo.read_text(encoding='utf-8', errors='replace')
        except:
            continue

        lineas = texto.splitlines()
        nuevo = []
        i = 0
        while i < len(lineas):
            linea = lineas[i]

            # old "orig" → new "trad"
            m_old = re.match(r'^\s*old\s+"(.*)"', linea, re.DOTALL)
            if m_old:
                orig = m_old.group(1)
                key = (archivo.name, orig)
                if key in trads and i + 1 < len(lineas):
                    nextl = lineas[i + 1]
                    if 'new ' in nextl and '""' in nextl:
                        nuevo.append(linea + '\n')
                        indent = nextl[:len(nextl) - len(nextl.lstrip())]
                        trad_escaped = trads[key].replace('"', '\\"')
                        nuevo.append(f'{indent}new "{trad_escaped}"\n')
                        i += 2
                        continue

            # # "orig con \" y {color}" → s "trad"
            if linea.lstrip().startswith('#'):
                full_orig = re.search(r'"(.*)"\s*$', linea, re.DOTALL)
                if not full_orig:
                    # Multilínea
                    full_text = linea
                    j = i + 1
                    while j < len(lineas) and not re.search(r'""\s*$', lineas[j]):
                        full_text += " " + lineas[j]
                        j += 1
                    full_orig = re.search(r'"(.*)"', full_text, re.DOTALL)
                    if full_orig and j < len(lineas):
                        orig = full_orig.group(1)
                        key = (archivo.name, orig)
                        if key in trads:
                            nuevo.append(linea + '\n')
                            trad_escaped = trads[key].replace('"', '\\"')
                            nextl = lineas[j]
                            nuevo_next = re.sub(r'""', f'"{trad_escaped}"', nextl)
                            nuevo.append(nuevo_next + '\n')
                            i = j + 1
                            continue
                else:
                    orig = full_orig.group(1)
                    key = (archivo.name, orig)
                    if key in trads and i + 1 < len(lineas):
                        nextl = lineas[i + 1]
                        if nextl.strip().endswith('""'):
                            nuevo.append(linea + '\n')
                            trad_escaped = trads[key].replace('"', '\\"')
                            nuevo_next = re.sub(r'""', f'"{trad_escaped}"', nextl)
                            nuevo.append(nuevo_next + '\n')
                            i += 2
                            continue

            nuevo.append(linea + '\n')
            i += 1

        if ''.join(nuevo) != texto:
            if BACKUP:
                bak = archivo.with_suffix('.rpy.bak')
                if not bak.exists():
                    archivo.rename(bak)
            archivo.write_text(''.join(nuevo), encoding='utf-8')
            modificados += 1

    print(f"Aplicadas {len(trads)} traducciones en {modificados} archivos.")

# === MAIN ===
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("python traducir_renpy_v5.py extraer")
        print("python traducir_renpy_v5.py aplicar")
        sys.exit(1)
    cmd = sys.argv[1].lower()
    if cmd == "extraer": extraer()
    elif cmd == "aplicar": aplicar()
