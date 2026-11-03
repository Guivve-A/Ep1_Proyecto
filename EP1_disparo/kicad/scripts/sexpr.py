# Parser y escritor minimo de S-expressions de KiCad.
# Las cadenas entre comillas se conservan como objetos Q para reescribirlas con comillas.


class Q(str):
    """Cadena que se escribe entre comillas."""


def parse(text):
    pos, n = 0, len(text)
    stack, cur = [], []
    while pos < n:
        c = text[pos]
        if c in ' \t\r\n':
            pos += 1
        elif c == '(':
            stack.append(cur)
            cur = []
            pos += 1
        elif c == ')':
            done = cur
            cur = stack.pop()
            cur.append(done)
            pos += 1
        elif c == '"':
            pos += 1
            buf = []
            while text[pos] != '"':
                if text[pos] == '\\':
                    pos += 1
                    buf.append({'n': '\n', 't': '\t'}.get(text[pos], text[pos]))
                else:
                    buf.append(text[pos])
                pos += 1
            pos += 1
            cur.append(Q(''.join(buf)))
        else:
            s = pos
            while pos < n and text[pos] not in ' \t\r\n()':
                pos += 1
            cur.append(text[s:pos])
    return cur[0] if len(cur) == 1 else cur


def _atom(x):
    if isinstance(x, Q):
        return '"' + x.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(x, float):
        s = f"{x:.4f}".rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    if isinstance(x, bool):
        return 'yes' if x else 'no'
    return str(x)


def dump(e, ind=0):
    if not isinstance(e, list):
        return _atom(e)
    simple = all(not isinstance(x, list) for x in e)
    if simple and len(e) <= 8:
        return '(' + ' '.join(_atom(x) for x in e) + ')'
    tab = '\t' * (ind + 1)
    out = '(' + ' '.join(_atom(x) for x in e if not isinstance(x, list))
    # conserva el orden original mezclando atomos y listas
    parts = ['(']
    first = True
    for x in e:
        if isinstance(x, list):
            parts.append('\n' + tab + dump(x, ind + 1))
        else:
            parts.append(('' if first else ' ') + _atom(x))
        first = False
    parts.append('\n' + '\t' * ind + ')')
    return ''.join(parts)


def find(e, key):
    """Primer hijo lista cuyo primer elemento es key."""
    for x in e:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def findall(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]


def load_symbol(lib_path, name):
    """Devuelve la definicion (lista) del simbolo 'name' de una libreria .kicad_sym."""
    tree = parse(open(lib_path, encoding='utf-8').read())
    for s in findall(tree, 'symbol'):
        if s[1] == name:
            return s, tree
    raise KeyError(f"{name} no esta en {lib_path}")
