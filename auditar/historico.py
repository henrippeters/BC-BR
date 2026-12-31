"""Consolidação das provas por ato. A ordem de coleta não fixa a data jurídica."""
import gzip
import hashlib
import json
import re
from collections import defaultdict, Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path("auditoria")

def read(path):
    return json.loads((ROOT/path).read_bytes())

def digest(data):
    return hashlib.sha256(data).hexdigest()

def revisar(active, directory):
    visuals = {"acervo/"+x["arquivo"]:x for x in read("ocr/comparacao-visual.json")}
    special = {x["id"]:x for x in read("recuperacao-textos/resultado.json")
               if x["resultado"] in ("numero_nao_utilizado_confirmado_no_pdf","cancelado_sem_texto_no_portal")}
    evidence = []
    for item in active:
        key = item["id"]
        path = item.get("arquivo_acervo")
        if not path or item.get("erro") or item.get("erro_extracao"):
            continue
        v = visuals.get(path)
        e = special.get(key)
        if not (v or e):
            continue
        doc = Path(path).read_text(encoding="utf8")
        pdf = item.get("sha256_pdf")
        before = item["redacao"]
        status = None
        if v and v.get("pdf_identico") and pdf and pdf==v["sha256_oficial"]==v["sha256_compilacao"]:
            if v.get("transcricao_conferida")=="Número não utilizado." and v["transcricao_conferida"] in doc and v.get("sha256_pixels_pagina"):
                status = "ocr_conferido_visualmente"
        if e and path==e["arquivo_atualizado"] and item.get("cancelado") is True and item.get("fonte")==e["fonte"]:
            if pdf and pdf==e.get("sha256_pdf") and "Número não utilizado." in doc:
                status = "numero_nao_utilizado_confirmado_no_pdf"
            elif not item.get("documentos") and item.get("sha256_resposta")==e["sha256_resposta"] and e["resultado"]=="cancelado_sem_texto_no_portal":
                status = "cancelado_sem_texto_no_portal"
        if status:
            item["redacao"]=status
        evidence.append(dict(id=key,arquivo=path,consulta=item.get("consulta"),fonte=item.get("fonte"),
                             sha256_resposta=item.get("sha256_resposta"),sha256_pdf=pdf,
                             fonte_pdf=item.get("arquivo_oficial"),sha256_acervo=digest(doc.encode()),
                             revisao_visual=v.get("consulta") if v else None,
                             sha256_pixels=v.get("sha256_pixels_pagina") if v else None,
                             classificacao_bruta=before,resultado=status or "reabrir"))
    (directory/"excecoes.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    return Counter(r["resultado"] for r in evidence)

def record(history, r):
    if not r.get("sha256_resposta"):
        return
    key=(r["sha256_resposta"],r.get("sha256_pdf"),r.get("versao"))
    states=history[r["id"]]
    if key not in states:
        states[key]=dict(primeira_coleta=r["consulta"],ultima_coleta=r["consulta"],
            fonte=r.get("fonte"),pdf=r.get("arquivo_oficial"),sha256_resposta=key[0],
            sha256_pdf=key[1],versao=key[2],revogado=r.get("revogado"),
            cancelado=r.get("cancelado"),publicacao=r.get("publicacao"),
            alteracoes=r.get("atualizacoes"),clausulas=r.get("clausulas_temporais",[]))
    states[key]["ultima_coleta"]=max(states[key]["ultima_coleta"],r["consulta"])

def referencias_de_revisao():
    # Associar a prova existente à resposta exata, sem substituir a versão oficial.
    by_id = defaultdict(list)
    def link(row, name, role):
        by_id[str(row["id"])].append((name, role, row["sha256"]))
    for name, key in (("cronologia-59.json", "sequencia"), ("reconstituicoes-35.json", "modificadores")):
        for row in read("historico/" + name)["atos"]:
            link(row, name, "base")
            for event in row[key]:
                link(event, name, "modificador")
    for row in read("historico/vigencia-escalonada-22.json")["ocorrencias"]:
        link(dict(id=row["alterador"], sha256=row["sha256"]), "vigencia-escalonada-22.json", "alterador")
    return by_id

def estado_da_prova(provas, resposta):
    return [dict(arquivo="auditoria/historico/"+name, papel=role,
                 sha256_base=sha, conferir_novamente=not sha or sha!=resposta)
            for name, role, sha in sorted(set(provas))]

def vincular_revisao(links, row, proof, base):
    if not proof or not base or not proof.get("base"):
        return
    if (proof["sha256"] != row.get("sha256_resposta") or proof["versao"] != row.get("versao")
            or proof["versao_base"] != base["versao_base"] or not proof["dou"]
            or row.get("redacao") != "texto_coincidente"):
        return
    modifier = proof["alterador"]
    if digest(Path(modifier["arquivo"]).read_bytes()) != modifier["sha256_md"]:
        return
    for link in links:
        if (link["papel"] == "base" and link["arquivo"].endswith("/cronologia-59.json")
                and link["sha256_base"] == proof["base"]):
            link.update(conferir_novamente=False, reconciliacao="auditoria/historico/versoes-reconferidas.json",
                        sha256_reconferido=proof["sha256"], alterador=modifier["id"])

def consolidate(active,history):
    directory=ROOT/"historico"
    directory.mkdir(exist_ok=True)
    stats=revisar(active,directory)
    pdfs=defaultdict(list)
    for x in read("versoes-pdf/manifesto.json"):
        pdfs[str(x["id"])].append(x)
    changes={str(x["id"]):x for x in read("alteracoes-recentes/conferencias.json")}
    specific=read("alteracoes-recentes/IN-792-2026.json")
    refs={}
    for name in ("dou-682-20261222.json","publicacoes-436.json"):
        for row in read("historico/"+name)["atos"]:
            ident=str(row["id"])
            if ident in refs:
                raise ValueError("ID duplicado no histórico "+ident)
            refs[ident]=dict(arquivo="auditoria/historico/"+name,
                situacao=row.get("status","epigrafe_identificada"),
                codigo=row.get("codigo") or row.get("codigo_dou"),
                versao_base=row["versao_portal"])
    if len(refs)!=682:
        raise ValueError("Base histórica de dezembro incompleta")
    for row in read("historico/confronto-64.json")["atos"]:
        refs[str(row["id"])]["confronto_64"]=row["classe"]
    refs["51594"]["suplemento"]="auditoria/historico/suplemento-4964.json"
    provas=referencias_de_revisao()
    pendencias_hash=[]
    atualizacoes={x["id"]:x for x in read("historico/versoes-reconferidas.json")}
    summary=Counter()
    changes_required=[]
    variacoes=[]
    perfis=Counter()
    counts=Counter()
    with (directory/"versoes.jsonl.gz").open("wb") as raw, gzip.GzipFile(fileobj=raw,mode="wb",mtime=0,compresslevel=4) as stream:
        for r in sorted(active,key=lambda x:int(x["id"])):
            i=r["id"]
            versions=list(history.get(i,{}).values())
            if len(versions)>1:
                campos = ("versao","sha256_pdf","revogado","cancelado","publicacao","alteracoes","clausulas")
                distintos = [k for k in campos if any(v.get(k)!=versions[0].get(k) for v in versions[1:])]
                perfil = "mudanca_de_versao" if "versao" in distintos else (
                    "mudanca_em_campos" if distintos else "somente_hash_nos_campos_monitorados")
                perfis[perfil]+=1
                variacoes.append(dict(id=i,arquivo=r.get("arquivo_acervo"),perfil=perfil,campos=distintos,
                    versoes=[{k:v.get(k) for k in ("versao","sha256_resposta","primeira_coleta","ultima_coleta","fonte")} for v in versions]))
            counts["atos"]+=1
            counts["respostas_distintas_por_ato"]+=len(versions)
            counts["atos_com_variacao_de_resposta"]+=int(len(versions)>1)
            counts["atos_com_clausula_nos_lotes"]+=int(any(x["clausulas"] for x in versions))
            counts["atos_com_historico_pdf"]+=int(bool(pdfs.get(i)))
            counts["sem_resposta_com_hash"]+=int(not versions)
            data=dict(id=i,arquivo=r.get("arquivo_acervo"),resultado=r["redacao"],
                respostas=versions,pdfs=pdfs.get(i,[]),confronto=changes.get(i),
                efeitos_documentados=specific if i==str(specific["id"]) else None)
            if str(i) in provas:
                links=estado_da_prova(provas.pop(str(i)), r.get("sha256_resposta"))
                vincular_revisao(links, r, atualizacoes.get(i), refs.get(i))
                data["provas_historicas"]=links
                if any(link["conferir_novamente"] for link in links):
                    pendencias_hash.append(str(i))
            if str(i)=="53089":
                data["conflito_publicacao_documentado"]="auditoria/historico/reconsulta-400-20261224.json"
            if str(i) in refs:
                ref=refs.pop(str(i))
                summary[ref["situacao"]]+=1
                revisao=atualizacoes.get(str(i))
                if revisao and revisao["versao"]==r.get("versao") and revisao["sha256"]==r.get("sha256_resposta"):
                    ref["versao_reconferida"]=revisao["versao"]
                    ref["prova"]="auditoria/historico/versoes-reconferidas.json"
                elif r.get("versao")!=ref["versao_base"] or revisao:
                    changes_required.append(dict(id=i,versao_observada=r.get("versao"),versao_base=ref["versao_base"]))
                data["referencia_historica"]=ref
            stream.write((json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n").encode())
    if len(variacoes)!=counts["atos_com_variacao_de_resposta"]:
        raise ValueError("Variações não reconciliadas")
    (directory/"variacoes.json").write_text(json.dumps(dict(
        alcance="Ordem de coleta não é ordem jurídica. Mesmo perfil não assegura identidade do corpo. Ver cláusulas em versoes.jsonl.gz.",
        por_perfil=perfis,atos=variacoes),ensure_ascii=False,indent=1)+"\n",encoding="utf8")
    historical=dict(rever_hash=pendencias_hash,provas_sem_ficha=sorted(provas),situacoes=summary,fora_do_indice=sorted(refs),rever_versao=changes_required,
        alcance="Base fixa de 682 IDs. Compara a versão da última ficha coletada com a versão do estudo. Não comprova a vigência nem a permanência da redação.")
    return dict(publicacoes_dezembro=historical,indicadores=counts,excecoes=stats,arquivo="auditoria/historico/versoes.jsonl.gz",
        alcance="Respostas e cláusulas dos lotes, com referências a versões e efeitos documentados. Mudança de hash não implica mudança normativa. Ausência de revogação não comprova vigência. A data da coleta não substitui a data de eficácia.")
