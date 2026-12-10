"""Modpack iFoderi Final Dawn: due versioni (leggera e potente) che si aggiornano da sole (packwiz).

Tutto parte da finaldawn/sorgente.json (l'elenco delle mod e dei pacchetti) e dai file in
finaldawn/comune e finaldawn/extra-<versione>. Lo script rifà le cartelle finaldawn/leggera e finaldawn/potente.

Uso:
  python3 tools/finaldawn.py                      rifà i due pacchetti
  python3 tools/finaldawn.py ifoderi <jar> <url>  mette il jar nuovo di iFoderi RPG e rifà i pacchetti
"""
import hashlib, json, os, re, shutil, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FD = os.path.join(ROOT, 'finaldawn')
SRC = os.path.join(FD, 'sorgente.json')
VARIANTI = {'leggera': 'iFoderi Final Dawn (Leggera)', 'potente': 'iFoderi Final Dawn (Potente)'}
# impostazioni dei giocatori: messe solo alla prima installazione, poi non si toccano piu'
SOLO_LA_PRIMA_VOLTA = ('options.txt', 'servers.dat', 'config/')
# questi invece servono alla mod e vanno sempre aggiornati
SEMPRE = ('config/inventoryprofilesnext/integrationHints/',)


def sha(p, alg):
    return hashlib.new(alg, open(p, 'rb').read()).hexdigest()


def toml_str(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def genera(dati):
    for var, nome in VARIANTI.items():
        out = os.path.join(FD, var)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for extra in ('comune', 'extra-' + var):
            base = os.path.join(FD, extra)
            for d, _, names in os.walk(base):
                for n in names:
                    dst = os.path.join(out, os.path.relpath(os.path.join(d, n), base))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copyfile(os.path.join(d, n), dst)
        for e in dati['file']:
            if var not in e['varianti']:
                continue
            stem = e.get('id') or re.sub(r'[^a-z0-9]+', '-', os.path.splitext(e['file'])[0].lower()).strip('-')
            p = os.path.join(out, e['cartella'], stem + '.pw.toml')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', newline='\n').write(
                f"name = {toml_str(e.get('nome', os.path.splitext(e['file'])[0]))}\n"
                f"filename = {toml_str(e['file'])}\nside = \"{e['side']}\"\n\n[download]\n"
                f"url = {toml_str(e['url'].replace(' ', '%20'))}\nhash-format = \"sha512\"\nhash = \"{e['sha512']}\"\n")
        files = []
        for d, _, names in os.walk(out):
            for n in names:
                files.append(os.path.relpath(os.path.join(d, n), out).replace(os.sep, '/'))
        files = sorted(f for f in files if f not in ('index.toml', 'pack.toml'))
        idx = ['hash-format = "sha256"', '']
        for f in files:
            idx += ['[[files]]', f'file = {toml_str(f)}', f'hash = "{sha(os.path.join(out, f), "sha256")}"']
            if f.endswith('.pw.toml'):
                idx.append('metafile = true')
            elif f.startswith(SOLO_LA_PRIMA_VOLTA) and not f.startswith(SEMPRE):
                idx.append('preserve = true')
            idx.append('')
        open(os.path.join(out, 'index.toml'), 'w', newline='\n').write('\n'.join(idx))
        open(os.path.join(out, 'pack.toml'), 'w', newline='\n').write(
            f'name = {toml_str(nome)}\nauthor = "KappaG_Prime"\nversion = {toml_str(dati["versione"])}\n'
            f'pack-format = "packwiz:1.1.0"\n\n[index]\nfile = "index.toml"\nhash-format = "sha256"\n'
            f'hash = "{sha(os.path.join(out, "index.toml"), "sha256")}"\n\n'
            f'[versions]\nminecraft = "{dati["minecraft"]}"\nforge = "{dati["forge"]}"\n')
        print(var, len(files), 'file, versione', dati['versione'])


def main():
    dati = json.load(open(SRC, encoding='utf-8'))
    if len(sys.argv) > 1 and sys.argv[1] == 'ifoderi':
        jar, url = sys.argv[2], sys.argv[3]
        nome = os.path.basename(jar)
        dati['file'] = [e for e in dati['file'] if not e['file'].startswith('iFoderi-RPG-')]
        dati['file'].append(dict(cartella='mods', file=nome, id='ifoderi-rpg', nome='iFoderi RPG', url=url,
                                 sha512=sha(jar, 'sha512'), side='both', varianti=list(VARIANTI)))
        dati['file'].sort(key=lambda e: (e['cartella'], e['file'].lower()))
        dati['versione'] = nome[len('iFoderi-RPG-'):-len('.jar')]
        open(SRC, 'w', encoding='utf-8', newline='\n').write(json.dumps(dati, indent=1, ensure_ascii=False) + '\n')
    genera(dati)


if __name__ == '__main__':
    main()
