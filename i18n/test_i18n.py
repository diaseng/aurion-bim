import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from loader import load_locale,load_country,t,LOCALES,COUNTRIES
ref=set(load_locale("pt-BR"))
for loc in LOCALES:
    assert set(load_locale(loc))==ref, loc
for c in COUNTRIES:
    p=load_country(c); assert p["locale"] in LOCALES and p["currency"]
assert t("app.save","en")=="Save"
print("i18n parity OK",len(ref),"keys",len(COUNTRIES),"countries")
