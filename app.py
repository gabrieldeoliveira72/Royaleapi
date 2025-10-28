import os
import urllib.parse
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, flash
import requests

load_dotenv()  # carrega .env se existir

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "troque-esta-chave-por-segura")

API_BASE = "https://api.clashroyale.com/v1"
TOKEN = os.environ.get("CR_API_TOKEN")

if not TOKEN:
    app.logger.warning("Nenhum token encontrado. Configure a variável de ambiente CR_API_TOKEN.")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}" if TOKEN else "",
    "Accept": "application/json"
}

def api_get(path, params=None):
    url = f"{API_BASE}{path}"
    r = requests.get(url, headers=HEADERS, params=params, timeout=10)
    if r.status_code == 200:
        return r.json()
    else:
        return {"error": True, "status_code": r.status_code, "text": r.text}

def normalize_tag(tag):
    tag = tag.strip()
    if tag.startswith("#"):
        tag = tag[1:]
    # clash tags são case-insensitive mas geralmente em UPPER
    return f"%23{urllib.parse.quote(tag.upper())}"

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/search", methods=["POST"])
def search():
    kind = request.form.get("kind")  # player or clan
    mode = request.form.get("mode")  # tag or name
    query = request.form.get("query", "").strip()

    if not query:
        flash("Digite algo para pesquisar.", "warning")
        return redirect(url_for("index"))

    if not TOKEN:
        flash("Token da API não configurado (CR_API_TOKEN). Configure e reinicie a aplicação.", "danger")
        return redirect(url_for("index"))

    if kind == "player":
        if mode == "tag":
            tag_enc = normalize_tag(query)
            res = api_get(f"/players/{tag_enc}")
            if res.get("error"):
                status_code = res.get('status_code')
                if status_code == 404:
                    flash(f"Jogador com tag '{query}' não encontrado. Verifique se a tag está correta.", "warning")
                elif status_code == 403:
                    flash("Token da API inválido ou sem permissão. Verifique sua configuração.", "danger")
                else:
                    flash(f"Erro {status_code}: {res.get('text')}", "danger")
                return redirect(url_for("index"))
            return render_template("result_player.html", player=res)
        else:  # name
            # A API do Clash Royale NÃO suporta busca por nome de jogador
            # Só funciona com Player Tags
            flash("A API do Clash Royale não permite busca por nome de jogador. Use a Tag do jogador (ex: #P2Y99U8) para pesquisar.", "warning")
            return redirect(url_for("index"))
    elif kind == "clan":
        if mode == "tag":
            tag_enc = normalize_tag(query)
            res = api_get(f"/clans/{tag_enc}")
            if res.get("error"):
                status_code = res.get('status_code')
                if status_code == 404:
                    flash(f"Clã com tag '{query}' não encontrado. Verifique se a tag está correta.", "warning")
                elif status_code == 403:
                    flash("Token da API inválido ou sem permissão. Verifique sua configuração.", "danger")
                else:
                    flash(f"Erro {status_code}: {res.get('text')}", "danger")
                return redirect(url_for("index"))
            # obter membros
            members = api_get(f"/clans/{tag_enc}/members")
            if not members.get("error"):
                res["members"] = members.get("items", [])
            return render_template("result_clan.html", clan=res)
        else:  # name
            res = api_get("/clans", params={"name": query})
            if res.get("error"):
                flash(f"Erro {res.get('status_code')}: {res.get('text')}", "danger")
                return redirect(url_for("index"))
            return render_template("index.html", clans=res.get("items", res))
    else:
        flash("Tipo de pesquisa inválido.", "danger")
        return redirect(url_for("index"))

if __name__ == "__main__":
    # Rodar em modo debug por padrão local
    app.run(debug=True, host="127.0.0.1", port=5000)