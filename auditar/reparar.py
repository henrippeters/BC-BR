"""Reconciliar somente redações extraídas em duas consultas ao BCB."""
import gzip
import json
import hashlib
import time
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import conferir as c
import conversor

def sha(data):
    return hashlib.sha256(data).hexdigest()

def norm(s):
    return ' '.join(s.split())

def apply(row):
    ident=str(int(row["id"]))
    prior=done[ident]
    proof=folder/(ident+".md")
    if not proof.exists():
        return None, "sem_extracao_previa"
    original=proof.read_bytes()
    evidence={}
    try:
        res=c.verify(row,evidence)
    finally:
        if proof.read_bytes()!=original:
            proof.write_bytes(original)
    if res.get("redacao") not in ("ausente_no_acervo","texto_divergente"):
        return None,"reconferir_situacao"
    if prior.get("ocr") or prior.get("erro_extracao"):
        return None,"extracao_anterior_insegura"
    title,uri,text=original.decode("utf8").split("\n\n",2)
    if not evidence or res.get("ocr") or res.get("erro_extracao"):
        return None,"extracao_inconclusiva"
    if (uri!=res["fonte"] or title!="# "+evidence["doc"]["Titulo"]
        or norm(text)!=norm(evidence["body"]) or prior.get("fonte")!=uri):
        # Uma publicação pode mudar. Reconferir a resposta atual e reter o material anterior.
        second={}
        time.sleep(1)
        try:
            repeat=c.verify(row,second)
        finally:
            if proof.read_bytes()!=original:
                proof.write_bytes(original)
        if (not second or repeat.get("ocr") or repeat.get("erro_extracao")
            or any(res.get(k)!=repeat.get(k) for k in ("fonte","sha256_pdf","versao","revogado","cancelado"))
            or evidence["body"]!=second["body"] or evidence["doc"]["Titulo"]!=second["doc"]["Titulo"]):
            return None,"consultas_oficiais_nao_coincidem"
        if len(norm(evidence["body"])) < len(norm(text))*.55:
            return None,"revisar_reducao_textual"
        (dest/(ident+"-anterior.md")).write_bytes(original)
        res["sha256_segunda_resposta"]=repeat["sha256_resposta"]
        text=evidence["body"]
    for k in ("revogado","cancelado"):
        if bool(row[k])!=bool(res[k]):
            return None,"marcador_indice_divergente"
    if res.get("sha256_pdf")!=prior.get("sha256_pdf"):
        return None,"pdf_alterado"
    if not all(k in evidence["doc"] for k in ("Revogado","Cancelado")):
        return None,"marcadores_ausentes"
    if not all(k in res and k in row and row[k] is not None for k in ("revogado","cancelado")):
        return None,"marcadores_incompletos"
    path,md,_=conversor.montar(row,dict(conteudo=[evidence["doc"]],_vista=evidence["view"]),c.TODAY,
        (evidence["body"],res.get("arquivo_oficial",""),res.get("sha256_pdf","")))
    path=Path("acervo")/path.relative_to(conversor.RAIZ)
    if row["arquivo_acervo"]:
        path=Path(row["arquivo_acervo"])
        old=path.read_bytes()
        meta=old.decode("utf8").split("\n---\n",1)[0]
        if str(c.header(meta,"numero"))!=str(row["numero"]) or c.header(meta,"ocr"):
            return None,"revisar_identidade"
    else:
        if path.exists():return None,"conflito_de_arquivo"
        old=None
    if not path.resolve().is_relative_to(Path("acervo").resolve()) or path.name!=conversor.nome_arquivo(row["tipo"],row["numero"]):
        raise ValueError("Caminho incompatível")
    if norm(md.partition("\n---\n")[2].partition("\n")[2])!=norm(text):
        raise ValueError("Conversão divergente")
    for suffix,raw in [("json.gz",gzip.compress(evidence["raw"],mtime=0)),("pdf",evidence.get("pdf"))]:
        if raw:
            (dest/(ident+"."+suffix)).write_bytes(raw)
    path.parent.mkdir(parents=True,exist_ok=True)
    if "sha256_segunda_resposta" in res:
        proof.write_text("# "+evidence["doc"]["Titulo"]+"\n\n"+res["fonte"]+"\n\n"+text,encoding="utf8")
    path.write_bytes(md.encode())
    if path.read_bytes()!=md.encode():raise RuntimeError("Falha de escrita")
    row.update(arquivo_acervo=path.as_posix(),revogada_acervo=bool(res["revogado"]),
        cancelada_acervo=bool(res["cancelado"]),divergencia_marcadores=False)
    res.update(arquivo_acervo=path.as_posix(),redacao="texto_coincidente",divergencia_marcadores=False,
        situacao_anterior=prior["redacao"],sha256_anterior=sha(old) if old else None,
        sha256_acervo=sha(md.encode()),sha256_extracao_previa=sha(original),base=base)
    return res,None

def attempt(row):
    try:return apply(row)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return None,str(exc)[:200]

base=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
folder=c.OUT/"redacoes"
dest=c.OUT/"reparos"/base[:12]
dest.mkdir(parents=True,exist_ok=True)
rows=[json.loads(l) for l in (c.OUT/"inventario.jsonl").open(encoding="utf8")]
done={}
for p in sorted((c.OUT/"lotes").glob("*.jsonl")):
    for l in p.open(encoding="utf8"):
        r=json.loads(l)
        if r["consulta"]>=done.get(r["id"],{}).get("consulta",""):done[r["id"]]=r
targets=[r for r in rows if done.get(r["id"],{}).get("redacao") in ("ausente_no_acervo","texto_divergente")]
if len(set(r["id"] for r in targets))!=len(targets):raise ValueError("Duplicidade")
good=[];bad=[]
with ThreadPoolExecutor(max_workers=4) as pool:
    for i in range(0,len(targets),4):
        batch=targets[i:i+4]
        for row,(record,error) in zip(batch,pool.map(attempt,batch)):
            if record:good.append(record)
            else:bad.append(dict(id=row["id"],erro=error))
        if i%40==0:print(i,len(good),len(bad),flush=True)
        if any("HTTP Error 429" in r["erro"] or "HTTP Error 403" in r["erro"] for r in bad):break
        time.sleep(.5)
c.write(dest/"pendencias.jsonl",bad)
c.write(dest/"confirmados.jsonl",good)
if good:
    c.write(c.OUT/"lotes"/(c.TODAY+"-zz-reparo-"+base[:12]+".jsonl"),good)
    c.write(c.OUT/"inventario.jsonl",rows)
    c.write(c.OUT/"divergencias-marcadores.jsonl",(r for r in rows if r.get("divergencia_marcadores")))
print("Selecionados",len(targets),"confirmados",len(good),"falhas",len(bad),flush=True)
