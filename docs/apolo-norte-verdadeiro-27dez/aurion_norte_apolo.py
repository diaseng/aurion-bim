"""Norte do projeto + Apolo solar — Aurion, atras da tela congelada.

Ordem do dono 27/12/2026 20:02-20:03: placas solares orientadas pelo
norte verdadeiro; projeto inteiro orientavel por norte verdadeiro,
norte magnetico ou norte do projeto, com conversao declarada e rotulo
em prancha, nunca mistura silenciosa.

Convencoes (declaradas, sem clamp):
- Azimute em graus, 0 = norte da referencia, sentido horario, [0,360).
- Declinacao magnetica D (graus, leste positivo, oeste negativo),
  fonte+data+coordenadas obrigatorias:
      az_verdadeiro = az_magnetico + D
- Angulo do norte do projeto A = azimute verdadeiro do norte do
  projeto (rotacao do desenho), fonte/data/declarante obrigatorios:
      az_verdadeiro = az_projeto + A
- Todo elemento carrega sua referencia; somar/comparar azimutes de
  referencias distintas sem conversao explicita = recusa nomeada.
- Geracao FV so com irradiacao fonte+data; sem isso ausencia declarada.
- Sombreamento: obstaculos OSM/vegetacao/terreno com altura declarada
  ou estimada rotulada; posicao solar astronomica simplificada
  (declinacao Cooper, angulo horario) premissa declarada.
- RT vazio, veredito do profissional; SINAPI por estado preco fora.
"""
from dataclasses import dataclass, field
import hashlib, json, math

class Recusa(Exception):
    pass

REFERENCIAS = ("verdadeiro", "magnetico", "projeto")
MODULOS = ("Topos", "Vesta", "Apolo", "Jupiter", "Flora", "Naiade",
           "Stadium", "Mercurio", "Documentacao")

def _norm(az):
    return round(float(az) % 360.0, 6)

@dataclass
class NorteProjeto:
    """Seletor de referencia de norte do projeto inteiro."""
    referencia: str = ""              # verdadeiro|magnetico|projeto
    latitude: float = None
    longitude: float = None
    declinacao_graus: float = None    # leste +, oeste -
    declinacao_fonte: str = ""
    declinacao_data: str = ""
    angulo_projeto_graus: float = None  # az. verdadeiro do norte do projeto
    angulo_projeto_fonte: str = ""    # quem declarou (levantamento/RT/usuario)
    angulo_projeto_data: str = ""
    versao: int = 1

    def validar(self):
        q = []
        if self.referencia not in REFERENCIAS:
            q.append("NORTE_REFERENCIA_INVALIDA")
        if self.latitude is None or self.longitude is None:
            q.append("NORTE_SEM_COORDENADAS")
        elif not (-90 <= self.latitude <= 90 and -180 <= self.longitude <= 180):
            q.append("NORTE_COORDENADA_FORA_FAIXA")
        # declinacao exigida sempre: e a ponte magnetico<->verdadeiro
        if self.declinacao_graus is None:
            q.append("NORTE_SEM_DECLINACAO")
        elif not (-60 <= self.declinacao_graus <= 60):
            q.append("NORTE_DECLINACAO_FORA_FAIXA")
        if not self.declinacao_fonte:
            q.append("NORTE_DECLINACAO_SEM_FONTE")
        if not self.declinacao_data:
            q.append("NORTE_DECLINACAO_SEM_DATA")
        if self.angulo_projeto_graus is None:
            q.append("NORTE_SEM_ANGULO_PROJETO")
        if not self.angulo_projeto_fonte:
            q.append("NORTE_ANGULO_PROJETO_SEM_DECLARANTE")
        if not self.angulo_projeto_data:
            q.append("NORTE_ANGULO_PROJETO_SEM_DATA")
        if q:
            raise Recusa("QUARENTENA_" + ",".join(q))
        return self

    def _offset_para_verdadeiro(self, ref):
        # az_verdadeiro = az_ref + offset
        return {"verdadeiro": 0.0,
                "magnetico": float(self.declinacao_graus),
                "projeto": float(self.angulo_projeto_graus)}[ref]

    def converter(self, azimute, de, para):
        self.validar()
        for r in (de, para):
            if r not in REFERENCIAS:
                raise Recusa("NORTE_REFERENCIA_INVALIDA_" + str(r))
        az_v = _norm(azimute + self._offset_para_verdadeiro(de))
        return _norm(az_v - self._offset_para_verdadeiro(para))

    def rotulo_prancha(self):
        self.validar()
        nome = {"verdadeiro": "NORTE VERDADEIRO",
                "magnetico": "NORTE MAGNETICO",
                "projeto": "NORTE DO PROJETO"}[self.referencia]
        return {
            "referencia": self.referencia,
            "rotulo": (f"{nome} | declinacao {self.declinacao_graus:+.2f} graus "
                       f"({self.declinacao_fonte}, {self.declinacao_data}) | "
                       f"norte do projeto a {self.angulo_projeto_graus:+.2f} graus "
                       f"do verdadeiro ({self.angulo_projeto_fonte}, "
                       f"{self.angulo_projeto_data}) | lat {self.latitude} "
                       f"lon {self.longitude} | NAO APROVADO prefeitura, RT vazio"),
            "modulos": list(MODULOS),
            "versao": self.versao,
        }

    def trocar_referencia(self, nova):
        """Troca o seletor gerando nova versao; azimutes antigos NAO sao
        reinterpretados — quem le converte explicitamente."""
        self.validar()
        if nova not in REFERENCIAS:
            raise Recusa("NORTE_REFERENCIA_INVALIDA_" + str(nova))
        return NorteProjeto(
            referencia=nova, latitude=self.latitude, longitude=self.longitude,
            declinacao_graus=self.declinacao_graus,
            declinacao_fonte=self.declinacao_fonte,
            declinacao_data=self.declinacao_data,
            angulo_projeto_graus=self.angulo_projeto_graus,
            angulo_projeto_fonte=self.angulo_projeto_fonte,
            angulo_projeto_data=self.angulo_projeto_data,
            versao=self.versao + 1)

@dataclass
class Azimute:
    graus: float
    referencia: str
    elemento: str = ""
    modulo: str = ""

    def __post_init__(self):
        if self.referencia not in REFERENCIAS:
            raise Recusa("AZIMUTE_SEM_REFERENCIA_DECLARADA")
        self.graus = _norm(self.graus)

    def para(self, norte: NorteProjeto, destino):
        return Azimute(norte.converter(self.graus, self.referencia, destino),
                       destino, self.elemento, self.modulo)

    def diferenca(self, outro, norte: NorteProjeto = None):
        """Diferenca angular assinada; referencias distintas sem norte
        para converter = mistura silenciosa recusada."""
        if self.referencia != outro.referencia:
            if norte is None:
                raise Recusa("MISTURA_REFERENCIAS_NORTE_SEM_CONVERSAO_"
                             f"{self.referencia}_x_{outro.referencia}")
            outro = outro.para(norte, self.referencia)
        d = (self.graus - outro.graus + 180.0) % 360.0 - 180.0
        return round(d, 6)

# ---------- Sol / Apolo ----------

def posicao_solar(latitude, dia_do_ano, hora_solar):
    """Altitude/azimute verdadeiro do Sol. Premissa declarada:
    declinacao de Cooper, hora solar local, sem refracao/equacao do tempo."""
    if not (1 <= dia_do_ano <= 366):
        raise Recusa("SOL_DIA_FORA_FAIXA")
    if not (0 <= hora_solar <= 24):
        raise Recusa("SOL_HORA_FORA_FAIXA")
    decl = math.radians(23.45 * math.sin(math.radians(360.0 * (284 + dia_do_ano) / 365.0)))
    lat = math.radians(latitude)
    omega = math.radians(15.0 * (hora_solar - 12.0))
    sin_alt = (math.sin(lat) * math.sin(decl)
               + math.cos(lat) * math.cos(decl) * math.cos(omega))
    alt = math.asin(max(-1.0, min(1.0, sin_alt)))
    cos_az = ((math.sin(decl) - math.sin(alt) * math.sin(lat))
              / max(1e-9, math.cos(alt) * math.cos(lat)))
    az = math.degrees(math.acos(max(-1.0, min(1.0, cos_az))))
    if hora_solar > 12:
        az = 360.0 - az
    return {"altitude_graus": round(math.degrees(alt), 4),
            "azimute_verdadeiro_graus": _norm(az),
            "declinacao_solar_graus": round(math.degrees(decl), 4),
            "premissa": "Cooper+hora solar, sem refracao/equacao do tempo"}

@dataclass
class Obstaculo:
    nome: str
    tipo: str               # predio_osm|vegetacao|terreno
    altura_m: float
    altura_origem: str      # declarada|estimada_osm|levantamento
    distancia_m: float
    azimute_centro: Azimute
    largura_angular_graus: float

    def validar(self):
        q = []
        if self.tipo not in ("predio_osm", "vegetacao", "terreno"):
            q.append("OBSTACULO_TIPO_INVALIDO")
        if self.altura_m is None or self.altura_m < 0:
            q.append("OBSTACULO_SEM_ALTURA")
        if self.altura_origem not in ("declarada", "estimada_osm", "levantamento"):
            q.append("OBSTACULO_ALTURA_SEM_ORIGEM")
        if not self.distancia_m or self.distancia_m <= 0:
            q.append("OBSTACULO_SEM_DISTANCIA")
        if not self.largura_angular_graus or not (0 < self.largura_angular_graus <= 360):
            q.append("OBSTACULO_SEM_LARGURA_ANGULAR")
        if q:
            raise Recusa("QUARENTENA_" + ",".join(q))
        return self

    def angulo_obstrucao_graus(self, altura_placa_m=0.0):
        self.validar()
        return round(math.degrees(math.atan2(
            self.altura_m - altura_placa_m, self.distancia_m)), 4)

def sombreamento(norte: NorteProjeto, obstaculos, dia_do_ano,
                 horas=(9, 10, 11, 12, 13, 14, 15), altura_placa_m=0.0):
    """Fracao das horas amostradas com Sol atras de obstaculo.
    Estimativa premissa declarada, nao simulacao horaria anual."""
    norte.validar()
    detalhe, sombreadas = [], 0
    for h in horas:
        sol = posicao_solar(norte.latitude, dia_do_ano, h)
        bloqueado_por = None
        if sol["altitude_graus"] > 0:
            for ob in obstaculos:
                ob.validar()
                centro_v = ob.azimute_centro.para(norte, "verdadeiro").graus
                d = abs((sol["azimute_verdadeiro_graus"] - centro_v + 180) % 360 - 180)
                if (d <= ob.largura_angular_graus / 2.0
                        and sol["altitude_graus"] < ob.angulo_obstrucao_graus(altura_placa_m)):
                    bloqueado_por = ob.nome
                    break
        if bloqueado_por:
            sombreadas += 1
        detalhe.append({"hora_solar": h, **sol, "sombreado_por": bloqueado_por})
    return {"dia_do_ano": dia_do_ano, "horas_amostradas": list(horas),
            "horas_sombreadas": sombreadas,
            "fracao_sombreada_amostra": round(sombreadas / len(horas), 4) if horas else None,
            "detalhe": detalhe,
            "premissa": "amostra horaria, obstaculo caixa angular; nao e perda anual"}

def orientar_placas(norte: NorteProjeto, azimute_placa: Azimute,
                    inclinacao_graus, kwp, obstaculos=(),
                    irradiacao=None, demanda_jupiter_kw=None,
                    performance_ratio=None, dia_sombra=355):
    """irradiacao: {valor_kwh_m2_dia, fonte, data} ou None (ausencia).
    performance_ratio: premissa declarada obrigatoria p/ gerar."""
    norte.validar()
    if inclinacao_graus is None or not (0 <= inclinacao_graus <= 90):
        raise Recusa("APOLO_INCLINACAO_FORA_FAIXA")
    if not kwp or kwp <= 0:
        raise Recusa("APOLO_SEM_KWP")
    az_v = azimute_placa.para(norte, "verdadeiro")
    # ideal: hemisferio sul -> norte verdadeiro (0); norte -> sul (180)
    ideal_v = 0.0 if norte.latitude < 0 else 180.0
    desvio = abs(az_v.diferenca(Azimute(ideal_v, "verdadeiro")))
    inclinacao_ref = round(abs(norte.latitude), 2)  # premissa declarada
    # fator cos do desvio: premissa simplificada declarada
    fator_azimute = round(math.cos(math.radians(min(desvio, 90.0))), 4)
    sombra = sombreamento(norte, list(obstaculos), dia_sombra)
    saida = {
        "modulo": "Apolo",
        "referencia_projeto": norte.referencia,
        "azimute_placa_declarado": {"graus": azimute_placa.graus,
                                    "referencia": azimute_placa.referencia},
        "azimute_placa_verdadeiro_graus": az_v.graus,
        "azimute_placa_magnetico_graus": azimute_placa.para(norte, "magnetico").graus,
        "azimute_placa_projeto_graus": azimute_placa.para(norte, "projeto").graus,
        "azimute_ideal_verdadeiro_graus": ideal_v,
        "desvio_ideal_graus": round(desvio, 4),
        "inclinacao_graus": inclinacao_graus,
        "inclinacao_referencia_latitude_graus": inclinacao_ref,
        "fator_azimute_premissa_cos": fator_azimute,
        "kwp": kwp,
        "sombreamento": sombra,
        "rotulo_prancha": norte.rotulo_prancha(),
        "rt": "vazio", "prefeitura": "NAO APROVADO",
        "sinapi": "por estado, preco fora do modulo",
    }
    if irradiacao is None:
        saida["geracao"] = None
        saida["ausencia_declarada"] = ("GERACAO_SEM_IRRADIACAO_FONTE_DATA: "
                                       "extrair SunData/CRESESB ou Atlas "
                                       "LABREN/INPE nas coordenadas e registrar")
    else:
        q = []
        if not irradiacao.get("valor_kwh_m2_dia"):
            q.append("IRRADIACAO_SEM_VALOR")
        if not irradiacao.get("fonte"):
            q.append("IRRADIACAO_SEM_FONTE")
        if not irradiacao.get("data"):
            q.append("IRRADIACAO_SEM_DATA")
        if performance_ratio is None:
            q.append("GERACAO_SEM_PERFORMANCE_RATIO_DECLARADO")
        elif not (0 < performance_ratio <= 1):
            q.append("PERFORMANCE_RATIO_FORA_FAIXA")
        if q:
            raise Recusa("QUARENTENA_" + ",".join(q))
        kwh_dia = kwp * irradiacao["valor_kwh_m2_dia"] * performance_ratio * fator_azimute
        saida["geracao"] = {
            "kwh_dia_estimado": round(kwh_dia, 4),
            "kwh_mes_estimado_30d": round(kwh_dia * 30, 4),
            "irradiacao": irradiacao, "performance_ratio": performance_ratio,
            "rotulo": "estimativa premissa declarada, nao garantia de geracao",
            "sombra_nao_descontada": "fracao amostra separada, RT decide desconto",
        }
    if demanda_jupiter_kw is not None:
        saida["ligacao_jupiter"] = {
            "demanda_kw": demanda_jupiter_kw, "kwp": kwp,
            "cobertura_potencia": round(kwp / demanda_jupiter_kw, 4)
            if demanda_jupiter_kw > 0 else None,
            "nota": "cobertura de potencia instalada, nao simultaneidade",
        }
    saida["hash"] = hashlib.sha256(json.dumps(
        {k: v for k, v in saida.items() if k != "hash"},
        sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return saida

def prova_ensaio():
    """Kitnets 12x25 Lavras/MG, valores de ENSAIO declarados (declinacao
    e angulo de projeto ficticios rotulados, nao dado do lote)."""
    norte = NorteProjeto(
        referencia="projeto", latitude=-21.245, longitude=-45.0,
        declinacao_graus=-21.0,
        declinacao_fonte="ENSAIO DECLARADO - substituir por NOAA/IGRF nas coordenadas",
        declinacao_data="2026-12-27",
        angulo_projeto_graus=12.0,
        angulo_projeto_fonte="ENSAIO DECLARADO - levantamento/RT",
        angulo_projeto_data="2026-12-27")
    placa = Azimute(348.0, "projeto", "telhado kitnets", "Apolo")  # =0 verdadeiro
    obstaculos = [
        Obstaculo("predio vizinho OSM ensaio", "predio_osm", 9.0,
                  "estimada_osm", 18.0, Azimute(0.0, "verdadeiro"), 40.0),
        Obstaculo("arvore Flora ensaio", "vegetacao", 6.0,
                  "declarada", 10.0, Azimute(330.0, "verdadeiro"), 25.0),
        Obstaculo("talude Topos ensaio", "terreno", 2.36,
                  "levantamento", 12.0, Azimute(180.0, "verdadeiro"), 90.0),
    ]
    return orientar_placas(norte, placa, inclinacao_graus=21.0, kwp=30.8,
                           obstaculos=obstaculos, irradiacao=None,
                           demanda_jupiter_kw=46.1)

if __name__ == "__main__":
    print(json.dumps(prova_ensaio(), indent=2, ensure_ascii=False))
