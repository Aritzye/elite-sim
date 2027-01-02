import json, os, re, urllib.error, urllib.request

EQUIPOS = ["Arsenal","Real Madrid","FC Barcelona","United","Atlético de Madrid","PSG","Girona","Celta de Vigo","AC Milan","Sevilla","Real Sociedad","UD Ibiza","Real Betis","Badalona","Atlas","Hércules","Racing de Santander","Reus Reddis","Nottingham Forest","Tenerife"]
NOMBRES = {e.lower(): e for e in EQUIPOS}
NOMBRES.update({"cd tenerife": "Tenerife", "reus": "Reus Reddis", "manchester united": "United", "barcelona": "FC Barcelona", "barça": "FC Barcelona", "ibiza": "UD Ibiza", "milan": "AC Milan", "betis": "Real Betis", "atletico de madrid": "Atlético de Madrid", "hercules": "Hércules", "celta": "Celta de Vigo"})

def leer_mensajes():
    canal, token = os.environ["CANAL_ID"].strip(), os.environ["DISCORD_TOKEN"].strip()
    todos, antes = [], ""
    while True:
        url = f"https://discord.com/api/v10/channels/{canal}/messages?limit=100{antes}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (https://github.com, 1.0)"})
        with urllib.request.urlopen(req) as r:
            lote = json.load(r)
        todos += lote
        if len(lote) < 100:
            return todos[::-1]  # del más antiguo al más nuevo
        antes = f"&before={lote[-1]['id']}"

def limpio(t):
    """Nombre sin FC/CD, mayúsculas ni espacios de más, para reconocer el equipo."""
    return " ".join(re.sub(r"\b(fc|cf|cd)\b", " ", t.lower()).split()).strip(" .")

def sacar_partidos(mensajes):
    partidos = {}
    for m in mensajes:
        jornada, comp = None, ""
        texto = re.sub(r"<a?:\w*vs\w*:\d+>|:vs:|\U0001F19A\ufe0f?|\bpor jugar\b", " vs ", m["content"], flags=re.I)
        for linea in texto.split("\n"):
            linea = linea.replace("*", "").replace("@", "").strip().lstrip("#> ").strip()
            linea = re.sub(r"(\bvs\b\.?[ \t]*){2,}", "vs ", linea, flags=re.I)
            linea = re.sub(r"\s+vs\.?\s*$", "", linea, flags=re.I)
            linea = re.sub(r"^(?:\d{1,2}[.)]\s+|[-•]\s+)", "", linea)  # listas numeradas de Discord
            cab = re.search(r"(?<![a-z])(?:jornada|fecha)[\W_]{0,4}(\d+)|(\d+)[\W_]{0,4}[ªºaᵃ]?[\W_]{0,4}(?:jornada|fecha)(?![a-z])|^j\s*(\d+)$", linea, re.I)
            if cab:
                jornada, comp = int(cab[1] or cab[2] or cab[3]), ""
                continue
            ch = re.match(r"champions\b[\s:-]*(.*)$", linea, re.I)
            if ch:
                jornada, comp = ch[1].strip() or "Champions", "champions"
                continue
            fase = r"(cuartos(?: de final)?|semi-?final(?:es)?|final|(?:(?:tercer|3(?:er|ro|º|\.º)?)(?: y (?:cuarto|4(?:to|º|\.º)?))? (?:puesto|lugar)))"
            # "... - Cuartos de final #1" al final de la línea, como lo copia Copa Fácil
            cola = re.search(r"\s+[-–]\s*" + fase + r"\s*(?:#\s*\d+)?$", linea, re.I)
            solo = re.match(fase + r"(\s+(?:ida|vuelta))?\s*:?$", linea, re.I)
            if solo:
                jornada, comp = solo[0].strip(" :"), "champions"
                continue
            if cola:
                linea = linea[:cola.start()]
                if comp != "champions":
                    jornada, comp = cola[1], "champions"
            pen = re.search(r"\s*\(?\s*(\d+)\s*-\s*(\d+)\s*pen\w*\.?\s*\)?$", linea, re.I)
            if pen:
                linea = linea[:pen.start()]
            h = re.match(r"(.+?)\s+(\d{1,2}:\d{2})\s+(.+)$", linea)
            r = re.match(r"(.*?[^\d\s])\s*(\d+)\s*[-–:xX×]\s*(\d+)\s*([^\d\s].*)$", linea)
            v = re.match(r"(.+?)\s+(?:vs\.?|-)\s+(.+)$", linea, re.I)
            if not ((h or r or v) and jornada):
                continue
            local, visitante = (h[1], h[3]) if h else (r[1], r[4]) if r else (v[1], v[2])
            claves = {limpio(k): v for k, v in NOMBRES.items()}
            a, b = claves.get(limpio(local)), claves.get(limpio(visitante))
            if not (a and b) and r:
                print("No reconozco esta línea:", linea)
            if a and b:
                dato = {"hora": h[2]} if h else {"x": int(r[2]), "y": int(r[3])} if r else {"hora": "VS"}
                if pen:
                    dato.update(pa=int(pen[1]), pb=int(pen[2]))
                clave = (comp, str(jornada).lower(), a, b)
                reves = (comp, str(jornada).lower(), b, a)
                if reves in partidos and not comp:  # mismo partido con los equipos al revés
                    if "x" in dato:
                        dato = {"x": dato["y"], "y": dato["x"]}
                    a, b, clave = b, a, reves
                if "hora" in dato and "x" in partidos.get(clave, {}):
                    continue  # un calendario no borra un resultado ya puesto
                partidos[clave] = {"c": comp, "j": jornada, "a": a, "b": b, **dato}
    return list(partidos.values())

def api(ruta):
    token = os.environ["DISCORD_TOKEN"].strip()
    req = urllib.request.Request("https://discord.com/api/v10" + ruta, headers={"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (https://github.com, 1.0)"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

def texto_completo(m):
    """Une el texto del mensaje, el de los reenviados y el de los .txt que crea Discord al pegar textos largos."""
    partes, adjuntos = [m.get("content", "")], list(m.get("attachments", []))
    for s in m.get("message_snapshots", []):
        partes.append(s["message"].get("content", ""))
        adjuntos += s["message"].get("attachments", [])
    for a in adjuntos:
        if a.get("filename", "").lower().endswith(".txt"):
            req = urllib.request.Request(a["url"], headers={"User-Agent": "DiscordBot (https://github.com, 1.0)"})
            with urllib.request.urlopen(req) as r:
                partes.append(r.read().decode("utf-8-sig", "replace").replace("\r", ""))
    return "\n".join(partes).strip()

def mensajes_de(patron):
    """Lee los canales cuyo nombre encaje con el patrón. Devuelve sus mensajes y los nombres de los roles."""
    gid = api("/channels/" + os.environ["CANAL_ID"].strip())["guild_id"]
    roles = {r["id"]: r["name"] for r in api(f"/guilds/{gid}/roles")}
    todos = []
    for c in api(f"/guilds/{gid}/channels"):
        if c["type"] in (0, 5) and re.search(patron, c["name"], re.I):
            try:
                lote = api(f"/channels/{c['id']}/messages?limit=100")
                antes = lote
                while len(antes) == 100:
                    antes = api(f"/channels/{c['id']}/messages?limit=100&before={antes[-1]['id']}")
                    lote += antes
                todos += lote
                print("Leído el canal", c["name"])
            except urllib.error.HTTPError as e:
                print("Sin permiso en el canal", c["name"], e.code)
    return todos, roles

def club(texto):
    t = " ".join(texto.replace("@", "").split()).strip(" .!")
    return NOMBRES.get(t.lower())

def sacar_fichajes(mensajes, roles):
    lista = []
    for m in sorted(mensajes, key=lambda m: int(m.get("id", 0))):
        texto = re.sub(r"<@&(\d+)>", lambda x: "@" + roles.get(x[1], ""), m["content"])
        tipo = "Clausulazo" if re.search("clausulazo", texto, re.I) else ""
        actual = None
        for linea in texto.split("\n"):
            linea = linea.replace("*", "").strip().lstrip("#> ").strip()
            fichaje_dinero = re.match(
                r"(?:clausulazo|fichaje)\s+(.+?)\s+al\s+@?(.+?)\s*(?:#\s*)?dinero\b(.*)$",
                linea,
                re.I,
            )
            if fichaje_dinero:
                movimientos = []
                patron_dinero = r"([+-]\s*\d+(?:[.,]\d+)?)\s+(?:al\s+)?@?(.+?)(?=\s+[+-]\s*\d+(?:[.,]\d+)?\s+(?:al\s+)?@?|$)"
                for movimiento in re.finditer(patron_dinero, fichaje_dinero[3], re.I):
                    equipo = club(movimiento[2].strip()) or movimiento[2].strip().lstrip("@")
                    movimientos.append({"monto": re.sub(r"\s+", "", movimiento[1]), "equipo": equipo})
                destino = club(fichaje_dinero[2].strip()) or fichaje_dinero[2].strip().lstrip("@")
                origen = next((m["equipo"] for m in movimientos if m["monto"].startswith("+")), "")
                actual = {
                    "jugador": fichaje_dinero[1].strip(),
                    "de": origen,
                    "a": destino,
                    "precio": "",
                    "tipo": tipo,
                    "dinero": movimientos,
                }
                lista.append(actual)
                continue
            f = re.match(r"fichaje\s*:\s*(.+?)\s*[,|]\s*(.+?)\s*(?:->|→|>)\s*([^,|]+?)(?:\s*[,|]\s*(.+))?$", linea, re.I)
            if f:
                actual = {"jugador": f[1], "de": club(f[2]) or f[2], "a": club(f[3]) or f[3], "precio": f[4] or "", "tipo": tipo}
                lista.append(actual)
                continue
            precio = re.search(r"\s*[-+]?\s*(\d+(?:[.,]\d+)?)\s*M$", linea, re.I)
            resto = linea[:precio.start()].strip() if precio else linea
            f = re.match(r"(.+?)\s*(?:->|→|\sal\s)\s*(.+)$", resto, re.I)
            es_importe = f and re.fullmatch(r"[+-]?\s*\d+(?:[.,]\d+)?\s*M?", f[1].strip(), re.I)
            if f and not es_importe and club(f[2]):
                actual = {"jugador": f[1].strip(), "de": "", "a": club(f[2]), "precio": precio[1] + "M" if precio else "", "tipo": tipo}
                lista.append(actual)
            elif precio and actual:
                actual["precio"] = precio[1] + "M"
                if "+" in linea and club(resto):
                    actual["de"] = club(resto)
    return lista[::-1]

def mensajes_mercado_t8(mensajes):
    ordenados = sorted(mensajes, key=lambda m: int(m.get("id", 0)))
    inicios = [i for i, m in enumerate(ordenados) if re.search(r"\baymeric\s+laporte\b", m.get("content", ""), re.I)]
    if not inicios:
        raise ValueError("No se encontró el mensaje de Aymeric Laporte para separar el mercado de T8.")
    desde = inicios[-1]
    print("Mercado T8 desde Aymeric Laporte:", len(ordenados) - desde, "mensajes")
    return ordenados[desde:]

def guardar_fichajes(mensajes, roles):
    lista = sacar_fichajes(mensajes, roles)
    with open("web/fichajes.json", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False)
    print(len(lista), "fichajes")

def guardar_estado_mercado(mensajes):
    cerrado = False
    for m in sorted(mensajes, key=lambda m: int(m.get("id", 0))):
        for linea in m.get("content", "").splitlines():
            linea = linea.replace("*", "").strip().lstrip("#> ").strip().lower()
            estado = re.fullmatch(r"(?:mercado\s*[:\-]?\s*)?(cerrado|abierto)[!. ]*", linea)
            if estado:
                cerrado = estado[1] == "cerrado"
    with open("web/mercado.json", "w", encoding="utf-8") as f:
        json.dump({"cerrado": cerrado}, f)
    print("Mercado", "cerrado" if cerrado else "abierto")

def temporada_actual(mensajes):
    """Un mensaje que sea solo "Temporada 9" empieza temporada nueva: lo anterior deja de contar."""
    numero, desde = 8, 0
    for i, m in enumerate(mensajes):
        t = re.fullmatch(r"[#*\s]*temporada\s+(\d+)[*\s!.]*", m["content"].strip(), re.I)
        if t:
            numero, desde = int(t[1]), i + 1
    return numero, mensajes[desde:]

def guardar_periodico(mensajes, roles):
    tipos = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp"}
    os.makedirs("web/periodico", exist_ok=True)
    noticias = []
    for m in sorted(mensajes, key=lambda m: int(m["id"]), reverse=True):
        texto = re.sub(r"<@&(\d+)>", lambda x: "@" + roles.get(x[1], ""), m["content"])
        for u in m.get("mentions", []):
            texto = re.sub(rf"<@!?{u['id']}>", "@" + (u.get("global_name") or u["username"]), texto)
        texto = re.sub(r"<a?:\w+:\d+>|<#\d+>|\*|__|^#+ ", "", texto, flags=re.M).strip()
        fotos = []
        for a in m.get("attachments", []):
            if a.get("content_type") in tipos:
                nombre = f"{a['id']}.{tipos[a['content_type']]}"
                req = urllib.request.Request(a["url"], headers={"User-Agent": "DiscordBot (https://github.com, 1.0)"})
                with urllib.request.urlopen(req) as r, open("web/periodico/" + nombre, "wb") as f:
                    f.write(r.read())
                fotos.append(nombre)
        if texto or fotos:
            noticias.append({"t": texto, "f": fotos, "d": m["timestamp"]})
        if len(noticias) == 10:
            break
    with open("web/periodico.json", "w", encoding="utf-8") as f:
        json.dump(noticias, f, ensure_ascii=False)
    print(len(noticias), "noticias")

if __name__ == "__main__":
    mensajes = leer_mensajes()
    guardar_periodico(*mensajes_de("peri[oó]dico|noticias|prensa"))
    otros, roles = mensajes_de("fich|mercado|traspaso")
    ids = {m["id"] for m in otros}
    mensajes_mercado = mensajes_mercado_t8(otros + [m for m in mensajes if m["id"] not in ids])
    guardar_fichajes(mensajes_mercado, roles)
    guardar_estado_mercado(mensajes_mercado)
    numero, actuales = temporada_actual(mensajes)
    with open("web/info.json", "w") as f:
        json.dump({"t": numero}, f)
    _, roles_res = mensajes_de("^$")
    for m in actuales:
        m["content"] = re.sub(r"<@&(\d+)>", lambda x: roles_res.get(x[1], ""), m["content"])
    calendario, roles_cal = mensajes_de("jornada|calendario")
    for m in calendario:
        m["content"] = texto_completo(m)
    calendario = temporada_actual(sorted(calendario, key=lambda m: int(m["id"])))[1]
    for m in calendario:
        m["content"] = re.sub(r"<@&(\d+)>", lambda x: roles_cal.get(x[1], ""), m["content"])
    ids_res = {m["id"] for m in actuales}
    leidos = [p["j"] for p in sacar_partidos(calendario) if not p["c"]]
    for n in sorted(set(leidos)):
        print("Calendario, jornada", n, "-", leidos.count(n), "partidos")
    champions, roles_ch = mensajes_de("champions")
    champions = temporada_actual(sorted(champions, key=lambda m: int(m["id"])))[1]
    ya = {m["id"] for m in actuales}
    for m in champions:
        if m["id"] not in ya:
            texto = re.sub(r"<@&(\d+)>", lambda x: roles_ch.get(x[1], ""), texto_completo(m))
            actuales.append({**m, "content": "Champions\n" + texto})
    datos = sacar_partidos([m for m in calendario if m["id"] not in ids_res] + actuales)
    with open("web/resultados.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    print(len(datos), "partidos")
