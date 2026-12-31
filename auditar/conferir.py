"""Confronta a edição importada com o índice e os documentos oficiais do BCB."""
import argparse
import datetime as dt
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse as url
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
import conversor
import historico
from collections import defaultdict

OUT=Path("auditoria")
OUT.mkdir(exist_ok=True)
TODAY=dt.date.today().isoformat()
def write(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    with tmp.open("w",encoding="utf8") as f:
        for row in rows:f.write(json.dumps(row,ensure_ascii=False)+"\n")
    tmp.replace(path)

def fetch(address):
    with urllib.request.urlopen(address,timeout=45) as response:return response.read()

def header(doc, key):
    found=re.search(r"(?m)^"+key+r": (.*)$",doc)
    if not found:return None
    try:return json.loads(found[1])
    except ValueError:return found[1]

def index():
    files={}
    for path in Path("acervo").glob("*/*/*.md"):
        if path.name in files:raise ValueError("Nome ambíguo "+path.name)
        files[path.name]=path
    found={};start=0
    while True:
        params=dict(querytext="ContentType:normativo AND contentSource:normativos",rowlimit=500,
                    sortlist="Data1OWSDATE:ascending",refinementfilters="",startrow=start)
        address = conversor.BUSCA+"?"+url.urlencode(params,quote_via=url.quote)
        for attempt in range(3):
            try:
                data=json.loads(fetch(address))
                if not isinstance(data,dict) or not isinstance(data.get("Rows"),list) or not data.get("TotalRows"):
                    raise ValueError("Índice incompleto")
                break
            except (ValueError, TimeoutError) as exc:
                if attempt == 2:
                    raise ValueError(f"Falha no índice em startrow={start}") from exc
                time.sleep(3 * (attempt+1))
        for raw in data["Rows"]:
            row=conversor.linha_indice(raw);key=str(row["id"])
            if key in found:raise ValueError("Identificador oficial duplicado "+key)
            path=files.get(conversor.nome_arquivo(row["tipo"],row["numero"]))
            row["arquivo_acervo"]=path.as_posix() if path else None
            if path:
                meta=path.read_text(encoding="utf8").split("\n---\n",1)[0]
                row["revogada_acervo"]=header(meta,"revogada")
                row["cancelada_acervo"]=header(meta,"cancelada") or False
                row["divergencia_marcadores"]=row["revogado"]!=row["revogada_acervo"] or row["cancelado"]!=row["cancelada_acervo"]
            found[key]=row
        start+=len(data["Rows"])
        if start>=data["TotalRows"]:break
        if not data["Rows"]:raise ValueError("Paginação incompleta")
        time.sleep(.35)
    if len(found)!=data["TotalRows"]:raise ValueError("Total de identificadores divergente")
    rows=sorted(found.values(),key=lambda r:(r["tipo"]=="Comunicado",not r["arquivo_acervo"] is None,r["data"],r["id"]))
    write(OUT/"inventario.jsonl",rows)
    write(OUT/"fora-do-indice.jsonl",({"arquivo":str(p)} for p in sorted(set(files.values())-{Path(r["arquivo_acervo"]) for r in rows if r["arquivo_acervo"]})))
    write(OUT/"divergencias-marcadores.jsonl",(r for r in rows if r.get("divergencia_marcadores")))
    return rows

def verify(row, capture=None):
    kind,number=row["tipo"],row["numero"]
    query=url.urlencode({"p1":kind,"p2":number},quote_via=url.quote)
    views=["exibenormativo","exibeoutrasnormas"]
    if kind in conversor.OUTRAS_NORMAS:views.reverse()
    result={"id":row["id"],"tipo":kind,"numero":number,"arquivo_acervo":row["arquivo_acervo"],
            "consulta":TODAY,"redacao":"pendente","vigencia":"indeterminada"}
    for view in views:
        api=conversor.SITE+"/api/conteudo/app/normativos/"+view+"?"+query
        raw=fetch(api)
        if not raw.lstrip().startswith(b"{"):raise PermissionError("Portal retornou página em lugar do documento JSON")
        response=json.loads(raw)
        matches=[c for c in response.get("conteudo",[]) if str(c.get("Id"))==str(row["id"])]
        if len(matches)==1:break
    else:raise ValueError("Identidade do ato não confirmada pelo identificador oficial")
    c=matches[0]
    result.update(fonte=api,sha256_resposta=hashlib.sha256(raw).hexdigest(),versao=c.get("VersaoNormativo"),
                  atualizacoes=c.get("Atualizacoes"),publicacao=c.get("DOU"),documentos=c.get("Documentos"),
                  vigencia=("cancelamento_indicado" if c.get("Cancelado") else "revogacao_indicada" if c.get("Revogado") else "sem_revogacao_assinalada_no_portal"),
                  revogado=c.get("Revogado"),cancelado=c.get("Cancelado"))
    archived=Path(row["arquivo_acervo"]).read_text(encoding="utf8") if row["arquivo_acervo"] else ""
    meta,_,body=archived.partition("\n---\n")
    original=body.partition("\n")[2].strip()
    result["divergencia_marcadores"]=bool(archived) and (bool(c.get("Revogado"))!=header(meta,"revogada") or bool(c.get("Cancelado"))!=bool(header(meta,"cancelada")))
    official=conversor.html_para_md(c.get("Texto"))
    if len(re.sub(r"\W","",official))<200 and c.get("Documentos"):
        for pdf in conversor.pdfs_em_ordem(c["Documentos"]):
            canonical="https://normativos.bcb.gov.br/Lists/Normativos/Attachments/"+str(int(row["id"]))+"/"+url.quote(pdf,safe="")
            binary=b""
            for address in filter(None,[canonical,conversor.url_pdf(pdf,row["data"][:4])]):
                try:binary=fetch(address)
                except urllib.error.HTTPError as e:
                    if e.code in (403,404):continue
                    raise
                if binary.startswith(b"%PDF"):break
            if not binary.startswith(b"%PDF"):continue
            result.update(arquivo_oficial=address,sha256_pdf=hashlib.sha256(binary).hexdigest())
            try:
                extracted,ocr=conversor.pdf_para_texto(binary)
                if len(re.sub(r"\W","",extracted))<40:continue
                official=conversor.limpar_md(extracted);result["ocr"]=ocr;break
            except Exception as exc:result["erro_extracao"]=str(exc)
        else:official=""
    if "o comprimento do item é muito longo" in official.casefold():
        result["erro_extracao"]="Mensagem de limite do portal em lugar da íntegra"
        return result
    if len(re.sub(r"\W","",official))<20:return result
    if capture is not None:
        capture.update(doc=c, raw=raw, view=view, body=official)
        if result.get("sha256_pdf"):
            capture["pdf"]=binary
    result["clausulas_temporais"]=[s.strip()[:1100] for s in official.splitlines() if re.search(r"entra(?:rá)? em vigor|produz(?:irá)? efeitos|fica revogad",s,re.I)][:25]
    result["redacao"]=("ausente_no_acervo" if not archived else "ocr_requer_revisao_visual" if header(meta,"ocr") or result.get("ocr")
                       else "texto_coincidente" if " ".join(original.split())==" ".join(official.split()) else "texto_divergente")
    if result["redacao"] in {"ausente_no_acervo","texto_divergente"}:
        p=OUT/"redacoes"/(str(int(row["id"]))+".md");p.parent.mkdir(exist_ok=True)
        p.write_text("# "+c["Titulo"]+"\n\n"+api+"\n\n"+official,encoding="utf8")
        result["redacao_oficial_extraida"]=p.as_posix()
    return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--indice",action="store_true")
    parser.add_argument("--limite",type=int,default=400)
    args=parser.parse_args()
    if args.indice:index()
    rows=[json.loads(l) for l in (OUT/"inventario.jsonl").open(encoding="utf8")]
    done={}
    history=defaultdict(dict)
    for p in sorted((OUT/"lotes").glob("*.jsonl")):
        for l in p.open(encoding="utf8"):
            r=json.loads(l)
            historico.record(history,r)
            previous=done.get(r["id"],{})
            if r.get("consulta","")>=previous.get("consulta",""):done[r["id"]]=r
    # Recuperar falhas transitórias após a primeira passagem e preservar o histórico de consultas.
    todo=[r for r in rows if r["id"] not in done]
    # Uma versão superior já observada no portal merece nova consulta antes da rotação.
    baselines = {str(item["id"]): item["versao_portal"]
                 for arquivo in ("dou-682-20261222.json","publicacoes-436.json")
                 for item in historico.read("historico/"+arquivo)["atos"]}
    # Antecipar a reconsulta de fichas mais antigas que as provas históricas.
    # A fila termina após a consulta, inclusive se houver nova mudança no portal.
    evidencias = historico.referencias_de_revisao()
    alvos = {}
    for file in (OUT / "alteracoes-recentes").glob("*.json"):
        if not file.stem.startswith("alvos-"):
            continue
        dados = json.loads(file.read_bytes())
        for alvo in dados.get("reconsultas", []):
            path = alvo["arquivo"]
            alvos[path] = max(alvos.get(path, ""), dados["consulta"])
    def prova_posterior(row):
        ident = row["id"]
        last = done.get(ident, {})
        if last and last.get("consulta","") < alvos.get(row.get("arquivo_acervo"), ""):
            return True
        if not last or last.get("consulta","") >= "2026-12-24":
            return False
        if ident == "53089":
            return True
        return any(sha and sha != last.get("sha256_resposta")
                   for _, _, sha in evidencias.get(str(ident), ()))
    def atrasada(row):
        base = baselines.get(str(row["id"]))
        if not base:
            return False
        return float(done[row["id"]].get("versao") or 0) < float(base)
    def needs_refresh(row):
        last = done.get(row["id"], {})
        if not last or last.get("consulta", "") >= TODAY:
            return False
        markers_changed = (last.get("revogado") != row["revogado"]
                           or last.get("cancelado") != row["cancelado"])
        return last.get("redacao") == "pendente" or markers_changed or atrasada(row) or prova_posterior(row)

    changed = [row for row in rows if needs_refresh(row)]
    reserve = min(len(changed), max(1, args.limite // 20)) if args.limite > 0 else 0
    changed.sort(key=lambda row: (not prova_posterior(row),not atrasada(row),done[row["id"]].get("consulta", ""), str(row["id"])))
    todo = changed[:reserve] + todo + changed[reserve:]
    if not todo:
        # Rotação por antiguidade também alcança alterações sem marcador no índice.
        todo = sorted((row for row in rows if done[row["id"]].get("consulta", "") < TODAY),
                      key=lambda row: done[row["id"]].get("consulta", ""))
    if args.limite > 0 and len(todo) < args.limite:
        selected = {r["id"] for r in todo}
        more = [r for r in rows if r["id"] not in selected and done.get(r["id"],{}).get("consulta","") < TODAY]
        more.sort(key=lambda r: done.get(r["id"],{}).get("consulta",""))
        todo.extend(more[:args.limite-len(todo)])
    block=[];blocked=None
    def attempt(row):
        try:
            return verify(row), None
        except Exception as exc:
            if isinstance(exc, PermissionError) or getattr(exc, "code", 0) in (403, 429, 503):
                return None, str(exc)
            return dict(id=row["id"], arquivo_acervo=row["arquivo_acervo"], consulta=TODAY,
                        redacao="pendente", vigencia="indeterminada", erro=str(exc)), None

    pending = todo[:args.limite]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for offset in range(0, len(pending), 4):
            for result, error in pool.map(attempt, pending[offset:offset + 4]):
                if error:
                    blocked = error
                else:
                    block.append(result)
            if blocked:
                break
            time.sleep(0.5)
    if block:
        dest=OUT/"lotes"/(TODAY+"-"+str(block[0]["id"])+".jsonl")
        if dest.exists():
            dest=dest.with_name(dest.stem+"-"+dt.datetime.now().strftime("%H%M%S%f")+".jsonl")
        write(dest,block)
        for r in block:historico.record(history,r)
        done.update({r["id"]:r for r in block})
    active = [done[r['id']] for r in rows if r['id'] in done]
    # Uma resposta oficial pode conter apenas uma mensagem de erro, inclusive em lotes antigos.
    incompletos=[]
    for item in active:
        nome=item.get("arquivo_acervo")
        if nome and Path(nome).is_file():
            corpo=Path(nome).read_text(encoding="utf8").rsplit("---",1)[-1]
            if "o comprimento do item é muito longo" in corpo.casefold():
                item["redacao"]="pendente"
                item["erro_extracao"]="Mensagem de limite do portal em lugar da íntegra"
                incompletos.append(dict(id=item["id"],arquivo=nome,fonte=item.get("fonte")))
    (OUT/"mensagens-sem-integra.json").write_text(json.dumps(incompletos,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    consolidation=historico.consolidate(active,history)
    report=dict(historico=consolidation,consulta=TODAY,total_indice=len(rows),comparacoes_marcadores=sum(r["arquivo_acervo"] is not None for r in rows),
                marcadores_divergentes=sum(bool(r.get("divergencia_marcadores")) for r in rows),
                fichas_processadas=len(active),faltam_fichas=len(rows)-len(active),interrupcao_portal=blocked,
                resultados_redacao=dict(Counter(r["redacao"] for r in active)))
    (OUT/"resultado.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(report)
if __name__=="__main__":main()
