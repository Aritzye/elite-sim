import json, os, re, urllib.request

EQUIPOS = ["Arsenal","Real Madrid","FC Barcelona","United","Atlético de Madrid","PSG","Villarreal","Girona","Celta de Vigo","AC Milan","Sevilla","Real Sociedad","UD Ibiza","Racing Club Portuense","Badalona","Atlas","Benidor","Hércules"]
NOMBRES = {e.lower(): e for e in EQUIPOS}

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
            p = re.match(r"(.+?)\s+(\d+)\s*[-–:]\s*(\d+)\s+(.+)$", linea)
            if not (p and jornada):
                continue
            a, b = NOMBRES.get(p[1].strip().lower()), NOMBRES.get(p[4].strip().lower())
            if a and b:
                partidos[(jornada, a, b)] = {"j": jornada, "a": a, "x": int(p[2]), "y": int(p[3]), "b": b}
    return list(partidos.values())

if __name__ == "__main__":
    datos = sacar_partidos(leer_mensajes())
    with open("web/resultados.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    print(len(datos), "partidos")
