import json, os, re, urllib.request

EQUIPOS = ["Arsenal","Real Madrid","FC Barcelona","United","Atlético de Madrid","PSG","Girona","Celta de Vigo","AC Milan","Sevilla","Real Sociedad","UD Ibiza","Real Betis","Badalona","Atlas","Hércules","Racing de Santander","Reus Reddis","Nottingham Forest","Tenerife"]
NOMBRES = {e.lower(): e for e in EQUIPOS}
NOMBRES.update({"barcelona": "FC Barcelona", "barça": "FC Barcelona", "ibiza": "UD Ibiza", "milan": "AC Milan", "betis": "Real Betis", "atletico de madrid": "Atlético de Madrid", "hercules": "Hércules", "celta": "Celta de Vigo"})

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

def sacar_partidos(mensajes):
    partidos = {}
    for m in mensajes:
        jornada = None
        for linea in m["content"].split("\n"):
            linea = linea.replace("*", "").strip()
            cab = re.match(r"jornada\s+(\d+)", linea, re.I)
            if cab:
                jornada = int(cab[1])
                continue
            h = re.match(r"(.+?)\s+(\d{1,2}:\d{2})\s+(.+)$", linea)
            r = re.match(r"(.+?)\s+(\d+)\s*[-–:]\s*(\d+)\s+(.+)$", linea)
            if not ((h or r) and jornada):
                continue
            local, visitante = (h[1], h[3]) if h else (r[1], r[4])
            a, b = NOMBRES.get(local.strip().lower()), NOMBRES.get(visitante.strip().lower())
            if a and b:
                dato = {"hora": h[2]} if h else {"x": int(r[2]), "y": int(r[3])}
                partidos[(jornada, a, b)] = {"j": jornada, "a": a, "b": b, **dato}
    return list(partidos.values())

if __name__ == "__main__":
    datos = sacar_partidos(leer_mensajes())
    with open("web/resultados.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    print(len(datos), "partidos")
