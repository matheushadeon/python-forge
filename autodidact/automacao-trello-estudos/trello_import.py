#!/usr/bin/env python3
"""
trello_import.py - Cria cartões, descrições e checklists no Trello a partir de um arquivo JSON.

Uso:
  python trello_import.py lote_01.json --validar      # só confere o JSON (não acessa o Trello)
  python trello_import.py lote_01.json                # cria o que falta, sem duplicar
  python trello_import.py lote_01.json --substituir   # arquiva cartões de mesmo nome e recria do zero

Credenciais: variáveis de ambiente TRELLO_KEY e TRELLO_TOKEN.
Se não existirem, o script pede no terminal.

Requer apenas Python 3.8+ (biblioteca padrão, nada para instalar).

Formato do JSON:
{
  "board": "ESTUDANDO PROGRAMAÇÃO",
  "minimo_checklists": 15,                          (opcional; padrão 15, idiomas usam 20)
  "cards": [
    {
      "list": "Nome da lista",
      "name": "Título do cartão",
      "desc": ["linha 1", "linha 2", "..."],      (ou uma string única)
      "checklists": [
        {"name": "Nome do subtema", "items": ["passo", "passo", "..."]}
      ]
    }
  ]
}
O script adiciona sozinho os prefixos "Macro Passo NN - " e "Micro Passo NN: ".
"""
import argparse
import getpass
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
try:
    from dotenv import load_dotenv
except ImportError:          # sem python-dotenv, usa só variáveis de ambiente / prompt
    def load_dotenv(*a, **k):
        return False

API = "https://api.trello.com/1"
PAUSA = 0.12          # ~8 chamadas/s, abaixo do limite do Trello (100 a cada 10 s por token)
LIMITE_TEXTO = 16384  # limite do Trello para descrição e itens
load_dotenv()

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def norm(texto):
    return " ".join(str(texto).split()).casefold()


# ---------------------------------------------------------------- JSON

def carregar(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except json.JSONDecodeError as e:
        raise SystemExit(f"JSON inválido em {caminho}: linha {e.lineno}, coluna {e.colno}: {e.msg}")

    erros = []
    if not dados.get("board"):
        erros.append("campo 'board' ausente")
    if not dados.get("cards"):
        erros.append("lista 'cards' vazia ou ausente")

    cartoes = []
    for i, c in enumerate(dados.get("cards") or [], 1):
        for campo in ("list", "name", "checklists"):
            if not c.get(campo):
                erros.append(f"cartão {i}: campo '{campo}' ausente")
        desc = c.get("desc", "")
        desc = "\n".join(desc) if isinstance(desc, list) else str(desc)
        if len(desc) > LIMITE_TEXTO:
            erros.append(f"cartão {i}: descrição com {len(desc)} caracteres (máx. {LIMITE_TEXTO})")

        checklists = []
        for j, ck in enumerate(c.get("checklists") or [], 1):
            nome = str(ck.get("name", "")).strip()
            itens = ck.get("items") or []
            if not nome:
                erros.append(f"cartão {i}, checklist {j}: sem nome")
            if not itens:
                erros.append(f"cartão {i}, checklist {j}: sem itens")
            if not nome.lower().startswith("macro passo"):
                nome = f"Macro Passo {j:02d} - {nome}"
            formatados = []
            for k, item in enumerate(itens, 1):
                item = str(item).strip()
                if not item.lower().startswith("micro passo"):
                    item = f"Micro Passo {k:02d}: {item}"
                formatados.append(item)
            checklists.append({"name": nome, "items": formatados})

        cartoes.append({"list": c.get("list"), "name": c.get("name"),
                        "desc": desc, "checklists": checklists})

    if erros:
        raise SystemExit("Problemas no JSON:\n - " + "\n - ".join(erros))
    minimo = int(dados.get("minimo_checklists", 15))
    return dados["board"], cartoes, minimo


def resumo(cartoes, minimo=15):
    total_ck = total_it = 0
    for c in cartoes:
        n_ck = len(c["checklists"])
        n_it = sum(len(ck["items"]) for ck in c["checklists"])
        menor = min(len(ck["items"]) for ck in c["checklists"])
        total_ck += n_ck
        total_it += n_it
        aviso = ""
        if n_ck < minimo:
            aviso += f"  [aviso: menos de {minimo} Macro Passos]"
        if menor < 10:
            aviso += "  [aviso: Macro Passo com menos de 10 itens]"
        print(f"  • {c['name']}  →  {c['list']}")
        print(f"      {n_ck} checklists, {n_it} itens, descrição com {len(c['desc'])} caracteres{aviso}")
    print(f"  Total: {len(cartoes)} cartões, {total_ck} checklists, {total_it} itens")
    chamadas = len(cartoes) + total_ck + total_it
    print(f"  Estimativa: ~{chamadas} chamadas à API (~{chamadas * PAUSA / 60 + 0.5:.0f} min)")


# ---------------------------------------------------------------- API

class Trello:
    def __init__(self, key, token):
        self.cab = {
            "Authorization": f'OAuth oauth_consumer_key="{key}", oauth_token="{token}"',
            "Accept": "application/json",
        }
        self.chamadas = 0

    def req(self, metodo, caminho, **params):
        url = API + caminho
        params = {k: v for k, v in params.items() if v is not None}
        dados = None
        cab = dict(self.cab)
        if metodo == "GET":
            if params:
                url += "?" + urllib.parse.urlencode(params)
        else:
            dados = urllib.parse.urlencode(params).encode("utf-8")
            cab["Content-Type"] = "application/x-www-form-urlencoded; charset=utf-8"

        for tentativa in range(6):
            pedido = urllib.request.Request(url, data=dados, headers=cab, method=metodo)
            try:
                with urllib.request.urlopen(pedido, timeout=30) as resp:
                    self.chamadas += 1
                    time.sleep(PAUSA)
                    corpo = resp.read().decode("utf-8")
                    return json.loads(corpo) if corpo else {}
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    espera = 2 ** tentativa
                    print(f"    … Trello respondeu {e.code}, aguardando {espera}s")
                    time.sleep(espera)
                    continue
                detalhe = e.read().decode("utf-8", "replace")
                if e.code in (401, 403):
                    raise SystemExit("Acesso negado (401/403). Confira a API Key e o Token.")
                raise SystemExit(f"Erro {e.code} em {metodo} {caminho}: {detalhe}")
            except urllib.error.URLError as e:
                espera = 2 ** tentativa
                print(f"    … falha de rede ({e.reason}), nova tentativa em {espera}s")
                time.sleep(espera)
        raise SystemExit(f"Falhou após várias tentativas: {metodo} {caminho}")


def achar_board(t, nome):
    boards = t.req("GET", "/members/me/boards", fields="name,closed", filter="open")
    for b in boards:
        if norm(b["name"]) == norm(nome):
            return b
    nomes = ", ".join(b["name"] for b in boards)
    raise SystemExit(f"Quadro '{nome}' não encontrado. Quadros disponíveis: {nomes}")


def preencher_checklist(t, id_card, ck, existente=None):
    if existente is None:
        existente = t.req("POST", "/checklists", idCard=id_card, name=ck["name"], pos="bottom")
        ja = set()
    else:
        ja = {norm(i["name"]) for i in existente.get("checkItems", [])}
    novos = 0
    for item in ck["items"]:
        if norm(item) in ja:
            continue
        t.req("POST", f"/checklists/{existente['id']}/checkItems", name=item, pos="bottom")
        novos += 1
    return novos


def criar(t, id_lista, c):
    card = t.req("POST", "/cards", idList=id_lista, name=c["name"], desc=c["desc"], pos="bottom")
    itens = 0
    for n, ck in enumerate(c["checklists"], 1):
        itens += preencher_checklist(t, card["id"], ck)
        print(f"    checklist {n}/{len(c['checklists'])} ok", end="\r")
    print(f"  + Criado: {c['name']} ({len(c['checklists'])} checklists, {itens} itens)      ")


def completar(t, existente, c):
    atual = t.req("GET", f"/cards/{existente['id']}", fields="desc")
    if not atual.get("desc") and c["desc"]:
        t.req("PUT", f"/cards/{existente['id']}", desc=c["desc"])
    checklists = t.req("GET", f"/cards/{existente['id']}/checklists",
                       checkItems="all", checkItem_fields="name", fields="name")
    mapa = {norm(x["name"]): x for x in checklists}
    novos_ck = novos_it = 0
    for ck in c["checklists"]:
        x = mapa.get(norm(ck["name"]))
        if x is None:
            novos_ck += 1
        novos_it += preencher_checklist(t, existente["id"], ck, x)
    if novos_ck or novos_it:
        print(f"  ~ Completado: {c['name']} (+{novos_ck} checklists, +{novos_it} itens)")
    else:
        print(f"  = Já completo: {c['name']}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Importa cartões de estudo para o Trello.")
    ap.add_argument("arquivo", help="arquivo .json do lote")
    ap.add_argument("--validar", action="store_true", help="só confere o JSON, sem acessar o Trello")
    ap.add_argument("--substituir", action="store_true",
                    help="arquiva cartões abertos com o mesmo nome e recria do zero")
    args = ap.parse_args()

    nome_board, cartoes, minimo = carregar(args.arquivo)
    print(f"Lote: {args.arquivo}  |  Quadro: {nome_board}")
    resumo(cartoes, minimo)
    if args.validar:
        print("JSON válido. Nada foi enviado ao Trello.")
        return

    key = os.getenv("TRELLO_KEY") or input("API Key do Trello: ").strip()
    token = os.getenv("TRELLO_TOKEN") or getpass.getpass("Token do Trello (não aparece ao digitar): ").strip()
    t = Trello(key, token)

    board = achar_board(t, nome_board)
    listas = {norm(l["name"]): l for l in t.req("GET", f"/boards/{board['id']}/lists", fields="name")}
    # cartões agrupados por (lista, nome): o mesmo título pode existir em listas diferentes
    por_nome = {}
    for c in t.req("GET", f"/boards/{board['id']}/cards", fields="name,idList"):
        por_nome.setdefault((c["idList"], norm(c["name"])), []).append(c)

    print("Enviando para o Trello…")
    for c in cartoes:
        lista = listas.get(norm(c["list"]))
        if lista is None:
            lista = t.req("POST", "/lists", name=c["list"], idBoard=board["id"], pos="bottom")
            listas[norm(c["list"])] = lista
            print(f"  + Lista criada: {c['list']}")

        iguais = por_nome.get((lista["id"], norm(c["name"])), [])
        if iguais and args.substituir:
            for antigo in iguais:
                t.req("PUT", f"/cards/{antigo['id']}", closed="true")
            print(f"  - Arquivado: {c['name']} (versão antiga)")
            iguais = []

        if iguais:
            completar(t, iguais[0], c)
        else:
            criar(t, lista["id"], c)

    print(f"Concluído. {t.chamadas} chamadas à API.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrompido. Rode de novo SEM --substituir para continuar de onde parou.")
        sys.exit(1)
