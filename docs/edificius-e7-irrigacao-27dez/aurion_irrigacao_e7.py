"""Irrigacao externa E7 - Flora/Netuno (inspiracao Edificius, engenharia reversa limpa).
Sem copiar tela/texto/dataset/biblioteca ACCA. Premissa sem fonte/data = recusa nomeada.
Zonas/emissores/vazao/pressao/reservatorio: quantitativo reconciliado atras da tela congelada.
Software e ferramenta; veredito hidraulico final do RT. Preco fora (SINAPI por estado, E8)."""
import hashlib, json, math
class Recusa(Exception): pass
TIPOS_EMISSOR={"gotejador","microaspersor","aspersor","rotor","fita_gotejadora"}
def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"): raise Recusa(nome+"_SEM_PREMISSA_FONTE_DATA")
    return p
def zona(nome, area_m2, lamina_mm_dia, eficiencia, tipo_emissor, vazao_emissor_lh,
         n_emissores, pressao_requerida_kpa, comprimento_ramal_m, premissa):
    """Zona de irrigacao. lamina/eficiencia/vazao/pressao sao premissa declarada
    (fonte/data obrigatorios: catalogo fabricante, ensaio ou RT). 1 mm x 1 m2 = 1 L."""
    _premissa(premissa,"ZONA_IRRIGACAO")
    if not nome: raise Recusa("ZONA_SEM_NOME")
    if tipo_emissor not in TIPOS_EMISSOR: raise Recusa("TIPO_EMISSOR_DESCONHECIDO")
    if area_m2<=0 or lamina_mm_dia<=0: raise Recusa("ZONA_AREA_OU_LAMINA_INVALIDA")
    if not (0<eficiencia<=1): raise Recusa("EFICIENCIA_FORA_0_1")
    if vazao_emissor_lh<=0 or n_emissores<=0 or int(n_emissores)!=n_emissores:
        raise Recusa("EMISSOR_INVALIDO")
    if pressao_requerida_kpa<=0: raise Recusa("PRESSAO_REQUERIDA_INVALIDA")
    if comprimento_ramal_m<0: raise Recusa("RAMAL_INVALIDO")
    volume_dia_l=area_m2*lamina_mm_dia/eficiencia
    vazao_zona_lh=n_emissores*vazao_emissor_lh
    tempo_h=volume_dia_l/vazao_zona_lh
    return {"nome":nome,"area_m2":round(area_m2,4),"lamina_mm_dia":lamina_mm_dia,
            "eficiencia":eficiencia,"tipo_emissor":tipo_emissor,
            "vazao_emissor_lh":vazao_emissor_lh,"n_emissores":int(n_emissores),
            "vazao_zona_lh":round(vazao_zona_lh,4),
            "precipitacao_mm_h":round(vazao_zona_lh/area_m2,4),
            "volume_dia_l":round(volume_dia_l,4),"tempo_rega_h":round(tempo_h,4),
            "pressao_requerida_kpa":pressao_requerida_kpa,
            "comprimento_ramal_m":comprimento_ramal_m,"premissa":premissa}
def rede(zonas, comprimento_principal_m, premissa_rede, grupos_simultaneos=None):
    """Rede sequencial por controlador (padrao): vazao de projeto = maior zona,
    tempo total = soma. grupos_simultaneos: lista de listas de nomes que regam
    juntas; vazao do grupo soma e pode virar a de projeto. Nome repetido/ausente recusa."""
    _premissa(premissa_rede,"REDE_IRRIGACAO")
    if not zonas: raise Recusa("REDE_SEM_ZONAS")
    nomes=[z["nome"] for z in zonas]
    if len(set(nomes))!=len(nomes): raise Recusa("ZONA_NOME_DUPLICADO")
    if comprimento_principal_m<0: raise Recusa("PRINCIPAL_INVALIDO")
    por_nome={z["nome"]:z for z in zonas}
    vazao_projeto=max(z["vazao_zona_lh"] for z in zonas)
    tempo_total=sum(z["tempo_rega_h"] for z in zonas)
    grupos=[]
    if grupos_simultaneos:
        vistos=set()
        for g in grupos_simultaneos:
            if len(g)<2: raise Recusa("GRUPO_SIMULTANEO_MENOS_2")
            for n in g:
                if n not in por_nome: raise Recusa("GRUPO_ZONA_AUSENTE")
                if n in vistos: raise Recusa("ZONA_EM_DOIS_GRUPOS")
                vistos.add(n)
            vazao_grupo=sum(por_nome[n]["vazao_zona_lh"] for n in g)
            tempo_grupo=max(por_nome[n]["tempo_rega_h"] for n in g)
            grupos.append({"zonas":list(g),"vazao_lh":round(vazao_grupo,4),
                           "tempo_h":round(tempo_grupo,4)})
            vazao_projeto=max(vazao_projeto,vazao_grupo)
            tempo_total-=sum(por_nome[n]["tempo_rega_h"] for n in g)-tempo_grupo
    return {"zonas":len(zonas),"area_irrigada_m2":round(sum(z["area_m2"] for z in zonas),4),
            "consumo_dia_l":round(sum(z["volume_dia_l"] for z in zonas),4),
            "vazao_projeto_lh":round(vazao_projeto,4),
            "tempo_total_rega_h":round(tempo_total,4),
            "pressao_requerida_max_kpa":max(z["pressao_requerida_kpa"] for z in zonas),
            "grupos_simultaneos":grupos,"premissa":premissa_rede,
            "quantitativo":{"emissores":sum(z["n_emissores"] for z in zonas),
                            "valvulas_zona":len(zonas),"controlador":1,"filtro":1,
                            "tubo_principal_m":comprimento_principal_m,
                            "tubo_ramais_m":round(sum(z["comprimento_ramal_m"] for z in zonas),4),
                            "tubo_total_m":round(comprimento_principal_m+
                                sum(z["comprimento_ramal_m"] for z in zonas),4)}}
def pressao(rede_, pressao_disponivel_kpa=None, perda_carga_kpa=None, premissa=None):
    """Confronto pressao disponivel (Netuno/rede) x requerida maxima.
    Sem premissa fonte/data ou sem valores = SEM_VEREDITO (ausencia declarada)."""
    if pressao_disponivel_kpa is None or perda_carga_kpa is None or not premissa \
            or not premissa.get("fonte") or not premissa.get("data"):
        return {"veredito":"SEM_VEREDITO","motivo":"pressao disponivel/perda sem premissa fonte/data"}
    if pressao_disponivel_kpa<=0 or perda_carga_kpa<0: raise Recusa("PRESSAO_INVALIDA")
    util=pressao_disponivel_kpa-perda_carga_kpa
    margem=util-rede_["pressao_requerida_max_kpa"]
    return {"pressao_disponivel_kpa":pressao_disponivel_kpa,"perda_carga_kpa":perda_carga_kpa,
            "pressao_util_kpa":round(util,4),
            "pressao_requerida_max_kpa":rede_["pressao_requerida_max_kpa"],
            "margem_kpa":round(margem,4),
            "veredito":"ATENDE" if margem>=0 else "NAO_ATENDE","premissa":premissa}
def reservatorio(consumo_dia_l, autonomia_dias, premissa, tamanhos_declarados_l=None):
    """Volume util = consumo diario x autonomia declarada. Tamanho comercial so
    da lista declarada (fonte/data na premissa); sem lista = ausencia declarada."""
    _premissa(premissa,"RESERVATORIO_IRRIGACAO")
    if consumo_dia_l<=0 or autonomia_dias<=0: raise Recusa("RESERVATORIO_INVALIDO")
    util=consumo_dia_l*autonomia_dias
    r={"consumo_dia_l":round(consumo_dia_l,4),"autonomia_dias":autonomia_dias,
       "volume_util_l":round(util,4),"premissa":premissa}
    if tamanhos_declarados_l:
        if any(t<=0 for t in tamanhos_declarados_l): raise Recusa("TAMANHO_RESERVATORIO_INVALIDO")
        candidatos=[t for t in sorted(tamanhos_declarados_l) if t>=util]
        r["tamanho_adotado_l"]=candidatos[0] if candidatos else None
        if not candidatos: r["motivo"]="nenhum tamanho declarado cobre o volume util"
    else:
        r["tamanho_adotado_l"]=None
        r["motivo"]="tamanhos comerciais nao declarados (ausencia declarada)"
    return r
def prova():
    prem={"fonte":"ensaio declarado","data":"2026-12-27"}
    zonas=[zona("canteiro",30.0,4.0,0.90,"gotejador",2.0,60,100.0,18.0,prem),
           zona("gramado",50.0,5.0,0.75,"aspersor",120.0,5,250.0,22.0,prem),
           zona("caminho",12.0,3.0,0.90,"microaspersor",30.0,6,150.0,12.0,prem)]
    r_=rede(zonas,25.0,prem)
    p=pressao(r_,300.0,30.0,prem)
    res=reservatorio(r_["consumo_dia_l"],2.0,prem,tamanhos_declarados_l=[500,1000,1500])
    r={"ensaio_declarado":True,"lote":"kitnets 12x25=300m2, paisagismo Flora 132m2",
       "zonas":zonas,"rede":r_,"pressao":p,"reservatorio":res,
       "rt":"vazio","prefeitura":"NAO APROVADO","sinapi":"por estado, orcamento E8"}
    r["hash"]=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:16]
    return r
if __name__=="__main__": print(json.dumps(prova(),indent=1,ensure_ascii=False))
